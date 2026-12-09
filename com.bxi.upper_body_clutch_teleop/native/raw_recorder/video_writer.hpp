#pragma once
// FFmpeg send/receive API; independent of ROS so codec paths can be tested offline.
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libswscale/swscale.h>
}
#include "video_common.hpp"
#include "gpu_converter.hpp"
#include <memory>
#include <cstdint>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace recording_video {
struct ImageView {
    uint32_t width, height, step;
    std::string encoding;
    bool big_endian;
    const uint8_t *data;
    size_t size;
};
struct Config {
    std::string encoder = "auto";
    std::string rgb_conversion = "auto";
    int fps = 30, gop = 2, threads = 2, quality = 22;
};
struct FrameIndex {
    uint64_t index;
    int64_t pts;
};
class Writer {
public:
    Writer(const std::string &path, bool depth, const ImageView &image, const Config &config)
        : depth_(depth), width_(image.width), height_(image.height), encoding_(image.encoding) {
        try {
            validate(image);
            if (config.rgb_conversion != "auto" && config.rgb_conversion != "cpu" && config.rgb_conversion != "qsv")
                throw std::runtime_error("RGB conversion must be auto, cpu or qsv");
            if (config.fps <= 0 || config.gop <= 0 || config.threads <= 0 ||
                config.quality < 0 || config.quality > 51)
                throw std::runtime_error("invalid video encoder configuration");
            check(avformat_alloc_output_context2(&format_, nullptr, depth ? "matroska" : "mp4",
                                                  path.c_str()), "create video container");
            if (!format_) throw std::runtime_error("missing video container");
            std::vector<std::string> candidates;
            if (depth) candidates = {"ffv1"};
            else if (config.encoder == "auto") candidates = {"h264_qsv", "libx264"};
            else if (config.encoder == "h264_qsv" || config.encoder == "libx264")
                candidates = {config.encoder};
            else throw std::runtime_error("RGB encoder must be auto, h264_qsv or libx264");
            for (const auto &name : candidates) {
                if (name == "h264_qsv" && config.rgb_conversion != "cpu") {
                    try { gpu_ = std::make_unique<GpuConverter>(width_, height_, image.encoding == "bgr8", config.fps); }
                    catch (const std::exception &e) {
                        if (config.rgb_conversion == "qsv") throw;
                        conversion_fallback_ = e.what();
                    }
                }
                const AVCodec *codec = avcodec_find_encoder_by_name(name.c_str());
                int result = AVERROR_ENCODER_NOT_FOUND;
                for (int attempt = 0; codec && attempt < 2; ++attempt) {
                    codec_ = avcodec_alloc_context3(codec);
                    if (!codec_) throw std::bad_alloc();
                    codec_->width = width_; codec_->height = height_;
                    codec_->pix_fmt = depth ? AV_PIX_FMT_GRAY16LE :
                        (gpu_ ? AV_PIX_FMT_QSV : (name == "h264_qsv" ? AV_PIX_FMT_NV12 : AV_PIX_FMT_YUV420P));
                    if (gpu_) {
                        codec_->hw_frames_ctx = av_buffer_ref(gpu_->frames());
                        if (!codec_->hw_frames_ctx) throw std::bad_alloc();
                    }
                    // QSV passes PTS through the Media SDK's 90 kHz clock.
                    // Match it so encoded packet and sidecar timestamps agree.
                    codec_->time_base = name == "h264_qsv" ? AVRational{1, 90000}
                                                          : AVRational{1, 1000000};
                    codec_->framerate = AVRational{config.fps, 1};
                    codec_->gop_size = depth ? 1 : config.gop;
                    codec_->max_b_frames = 0;
                    codec_->thread_count = config.threads;
                    if (format_->oformat->flags & AVFMT_GLOBALHEADER)
                        codec_->flags |= AV_CODEC_FLAG_GLOBAL_HEADER;
                    AVDictionary *options = nullptr;
                    if (depth) {
                        codec_->level = 3;
                        av_dict_set(&options, "coder", "1", 0);
                        av_dict_set(&options, "context", "1", 0);
                        av_dict_set(&options, "slicecrc", "1", 0);
                    } else if (name == "libx264") {
                        av_dict_set(&options, "preset", "veryfast", 0);
                        av_dict_set(&options, "tune", "zerolatency", 0);
                        av_dict_set(&options, "crf", std::to_string(config.quality).c_str(), 0);
                    } else {
                        codec_->global_quality = config.quality;
                        av_dict_set(&options, "preset", "fast", 0);
                        // Keep multiple GPU submissions in flight; close() drains all frames.
                        av_dict_set(&options, "async_depth", "4", 0);
                        av_dict_set(&options, "look_ahead", "0", 0);
                    }
                    result = avcodec_open2(codec_, codec, &options);
                    av_dict_free(&options);
                    if (result >= 0 || !gpu_ || config.rgb_conversion == "qsv") break;
                    conversion_fallback_ = "QSV surface encoder initialization: " + std::to_string(result);
                    avcodec_free_context(&codec_);
                    gpu_.reset();
                }
                if (result >= 0) { encoder_ = name; break; }
                avcodec_free_context(&codec_);
                gpu_.reset();
                fallback_ += name + ": " + std::to_string(result) + "; ";
            }
            if (!codec_) throw std::runtime_error("no usable video encoder: " + fallback_);
            stream_ = avformat_new_stream(format_, nullptr);
            if (!stream_) throw std::bad_alloc();
            stream_->time_base = codec_->time_base;
            stream_->avg_frame_rate = codec_->framerate;
            check(avcodec_parameters_from_context(stream_->codecpar, codec_), "video parameters");
            check(avio_open(&format_->pb, path.c_str(), AVIO_FLAG_WRITE), "open video file");
            AVDictionary *options = nullptr;
            // Write recoverable fragments during recording; normal close still required.
            if (!depth) av_dict_set(&options, "movflags", "frag_keyframe+empty_moov+default_base_moof", 0);
            const int header_result = avformat_write_header(format_, &options);
            av_dict_free(&options);
            check(header_result, "write video header");
            frame_ = av_frame_alloc(); packet_ = av_packet_alloc();
            if (!frame_ || !packet_) throw std::bad_alloc();
            if (!gpu_) {
                frame_->format = codec_->pix_fmt; frame_->width = width_; frame_->height = height_;
                check(av_frame_get_buffer(frame_, 32), "allocate video frame");
            }
            if (!depth && !gpu_) {
                scale_ = sws_getContext(width_, height_, image.encoding == "bgr8" ? AV_PIX_FMT_BGR24 : AV_PIX_FMT_RGB24,
                                        width_, height_, codec_->pix_fmt, SWS_BILINEAR, nullptr, nullptr, nullptr);
                if (!scale_) throw std::runtime_error("create RGB conversion");
            }
        } catch (...) { cleanup(); throw; }
    }
    Writer(const Writer &) = delete;
    Writer &operator=(const Writer &) = delete;
    ~Writer() { cleanup(); }
    FrameIndex write(const ImageView &image, int64_t monotonic_ns) {
        if (closed_) throw std::runtime_error("write to closed video");
        validate(image);
        if (!count_) origin_ns_ = monotonic_ns;
        const auto codec_pts = av_rescale_q(monotonic_ns - origin_ns_, AVRational{1, 1000000000}, codec_->time_base);
        const auto stream_pts = av_rescale_q(codec_pts, codec_->time_base, stream_->time_base);
        if (count_ && (monotonic_ns <= last_ns_ || stream_pts <= last_pts_))
            throw std::runtime_error("non-increasing video timestamp");
        if (!gpu_) check(av_frame_make_writable(frame_), "make video frame writable");
        AVFrame *encoded = frame_;
        FrameIndex result{count_, stream_pts};
        if (depth_) {
            for (int y = 0; y < height_; ++y) {
                auto *out = frame_->data[0] + y * frame_->linesize[0];
                const auto *in = image.data + size_t(y) * image.step;
                if (!image.big_endian) std::memcpy(out, in, size_t(width_) * 2);
                else for (int x = 0; x < width_; ++x) { out[2*x] = in[2*x+1]; out[2*x+1] = in[2*x]; }
            }
        } else if (gpu_) {
            encoded = gpu_->convert(image.data, int(image.step), codec_pts);
        } else {
            const uint8_t *planes[] = {image.data, nullptr, nullptr, nullptr};
            int strides[] = {int(image.step), 0, 0, 0};
            if (sws_scale(scale_, planes, strides, 0, height_, frame_->data, frame_->linesize) != height_)
                throw std::runtime_error("RGB conversion failed");
        }
        encoded->pts = codec_pts;
        check(avcodec_send_frame(codec_, encoded), "encode video frame");
        drain(false);
        ++count_; last_ns_ = monotonic_ns; last_pts_ = stream_pts;
        return result;
    }
    void close() {
        if (closed_) return;
        if (gpu_) gpu_->close();
        check(avcodec_send_frame(codec_, nullptr), "flush video encoder");
        drain(true);
        if (packets_ != count_) throw std::runtime_error("video encoded frame count mismatch");
        check(av_write_trailer(format_), "write video trailer");
        check(avio_closep(&format_->pb), "close video file");
        closed_ = true;
    }
    AVRational time_base() const { return stream_->time_base; }
    const std::string &encoder() const { return encoder_; }
    const std::string &fallback() const { return fallback_; }
    uint64_t count() const { return count_; }
    std::string conversion() const { return depth_ ? "none" : (gpu_ ? "vaapi_vpp" : "swscale"); }
    const std::string &conversion_fallback() const { return conversion_fallback_; }
private:
    void validate(const ImageView &image) const {
        if (!image.width || !image.height || image.width > 16384 || image.height > 16384 ||
            int(image.width) != width_ || int(image.height) != height_ || image.encoding != encoding_ ||
            (depth_ ? image.encoding != "16UC1" : (image.encoding != "rgb8" && image.encoding != "bgr8")) ||
            (!depth_ && ((image.width % 2) || (image.height % 2))) ||
            image.step < image.width * (depth_ ? 2U : 3U) || image.step > uint32_t(std::numeric_limits<int>::max()) ||
            image.size < uint64_t(image.step) * image.height || !image.data)
            throw std::runtime_error("unsupported or changed video image layout");
    }
    void drain(bool flushing) {
        for (;;) {
            const int result = avcodec_receive_packet(codec_, packet_);
            if (result == AVERROR_EOF) return;
            if (result == AVERROR(EAGAIN)) {
                if (flushing) throw std::runtime_error("encoder did not finish flush");
                return;
            }
            check(result, "receive video packet");
            av_packet_rescale_ts(packet_, codec_->time_base, stream_->time_base);
            packet_->stream_index = stream_->index;
            const int written = av_interleaved_write_frame(format_, packet_);
            av_packet_unref(packet_);
            check(written, "write video packet");
            ++packets_;
        }
    }
    void cleanup() {
        sws_freeContext(scale_); scale_ = nullptr;
        av_frame_free(&frame_); av_packet_free(&packet_); avcodec_free_context(&codec_);
        gpu_.reset();
        if (format_) { if (format_->pb) avio_closep(&format_->pb); avformat_free_context(format_); format_ = nullptr; }
    }
    std::unique_ptr<GpuConverter> gpu_;
    std::string conversion_fallback_;
    bool depth_, closed_ = false;
    int width_, height_;
    std::string encoding_, encoder_, fallback_;
    AVFormatContext *format_ = nullptr;
    AVCodecContext *codec_ = nullptr;
    AVStream *stream_ = nullptr;
    AVFrame *frame_ = nullptr;
    AVPacket *packet_ = nullptr;
    SwsContext *scale_ = nullptr;
    uint64_t count_ = 0, packets_ = 0;
    int64_t origin_ns_ = 0, last_ns_ = 0, last_pts_ = -1;
};
}  // namespace recording_video
