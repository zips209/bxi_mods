#pragma once
#include <cstdint>
extern "C" {
#include <libavfilter/avfilter.h>
#include <libavfilter/buffersink.h>
#include <libavfilter/buffersrc.h>
#include <libavutil/hwcontext.h>
#include <libavutil/opt.h>
#include <libswscale/swscale.h>
}
#include "video_common.hpp"
#include <string>

namespace recording_video {
// RGB24 -> BGRA is only a SIMD byte-layout conversion on the CPU. VAAPI VPP performs
// RGB -> NV12 on the GPU, then hwmap shares the surfaces directly with QSV.
class GpuConverter {
public:
    GpuConverter(int width, int height, bool bgr, int fps) : width_(width), height_(height) {
        try {
            check(av_hwdevice_ctx_create(&device_, AV_HWDEVICE_TYPE_VAAPI, "/dev/dri/renderD128", nullptr, 0),
                  "create GPU conversion device");
            graph_ = avfilter_graph_alloc();
            if (!graph_) throw std::bad_alloc();
            graph_->nb_threads = 1;
            const auto args = "video_size=" + std::to_string(width) + "x" + std::to_string(height) +
                ":pix_fmt=bgra:time_base=1/90000:pixel_aspect=1/1:frame_rate=" + std::to_string(fps) + "/1";
            check(avfilter_graph_create_filter(&input_, avfilter_get_by_name("buffer"), "input",
                                               args.c_str(), nullptr, graph_), "create VPP input");
            auto *filter = avfilter_get_by_name("scale_vaapi");
            if (!filter) throw std::runtime_error("VAAPI VPP filter unavailable");
            auto *vpp = avfilter_graph_alloc_filter(graph_, filter, "conversion");
            if (!vpp) throw std::bad_alloc();
            vpp->hw_device_ctx = av_buffer_ref(device_);
            if (!vpp->hw_device_ctx) throw std::bad_alloc();
            check(avfilter_init_str(vpp, "format=nv12:mode=fast:out_color_matrix=bt470bg:out_range=limited"), "initialize VPP conversion");
            check(avfilter_graph_create_filter(&output_, avfilter_get_by_name("buffersink"), "output",
                                               nullptr, nullptr, graph_), "create VPP output");
            const AVPixelFormat formats[] = {AV_PIX_FMT_QSV, AV_PIX_FMT_NONE};
            check(av_opt_set_int_list(output_, "pix_fmts", formats, AV_PIX_FMT_NONE,
                                      AV_OPT_SEARCH_CHILDREN), "set VPP surface format");
            auto *upload_filter = avfilter_get_by_name("hwupload");
            if (!upload_filter) throw std::runtime_error("hardware upload filter unavailable");
            auto *upload = avfilter_graph_alloc_filter(graph_, upload_filter, "upload");
            if (!upload) throw std::bad_alloc();
            upload->hw_device_ctx = av_buffer_ref(device_);
            if (!upload->hw_device_ctx) throw std::bad_alloc();
            check(avfilter_init_str(upload, "extra_hw_frames=8"), "initialize GPU upload");
            check(avfilter_link(input_, 0, upload, 0), "connect GPU upload");
            check(avfilter_link(upload, 0, vpp, 0), "connect VPP input");
            AVFilterContext *mapping = nullptr;
            check(avfilter_graph_create_filter(&mapping, avfilter_get_by_name("hwmap"), "map_qsv",
                                               "derive_device=qsv:mode=read+direct", nullptr, graph_), "create QSV surface mapping");
            check(avfilter_link(vpp, 0, mapping, 0), "connect VPP mapping");
            check(avfilter_link(mapping, 0, output_, 0), "connect QSV output");
            check(avfilter_graph_config(graph_, nullptr), "configure VPP graph");
            packed_ = av_frame_alloc(); converted_ = av_frame_alloc();
            if (!packed_ || !converted_) throw std::bad_alloc();
            packed_->format = AV_PIX_FMT_BGRA;
            // Keep hardware upload rows padded even after make_writable replaces
            // a shared buffer. Frame views below still use the original crop.
            packed_->width = (width + 31) & ~31;
            packed_->height = (height + 31) & ~31;
            check(av_frame_get_buffer(packed_, 32), "allocate packed RGB frame");
            pack_ = sws_getContext(width, height, bgr ? AV_PIX_FMT_BGR24 : AV_PIX_FMT_RGB24,
                                  width, height, AV_PIX_FMT_BGRA, SWS_POINT, nullptr, nullptr, nullptr);
            if (!pack_) throw std::runtime_error("create RGB packing conversion");
        } catch (...) { cleanup(); throw; }
    }
    GpuConverter(const GpuConverter &) = delete;
    GpuConverter &operator=(const GpuConverter &) = delete;
    ~GpuConverter() { cleanup(); }
    AVBufferRef *frames() const { return av_buffersink_get_hw_frames_ctx(output_); }
    AVFrame *convert(const uint8_t *pixels, int stride, int64_t pts) {
        av_frame_unref(converted_);
        check(av_frame_make_writable(packed_), "make packed RGB writable");
        const uint8_t *planes[] = {pixels, nullptr, nullptr, nullptr};
        int strides[] = {stride, 0, 0, 0};
        if (sws_scale(pack_, planes, strides, 0, height_, packed_->data, packed_->linesize) != height_)
            throw std::runtime_error("pack RGB frame failed");
        packed_->pts = pts;
        packed_->width = width_; packed_->height = height_;
        const int submitted = av_buffersrc_add_frame_flags(input_, packed_, AV_BUFFERSRC_FLAG_KEEP_REF);
        packed_->width = (width_ + 31) & ~31; packed_->height = (height_ + 31) & ~31;
        check(submitted, "submit VPP frame");
        check(av_buffersink_get_frame(output_, converted_), "receive VPP frame");
        // This graph changes only pixel layout/colour, never frame rate. Keep
        // receive-time PTS explicitly when passing the shared surface to QSV.
        converted_->pts = pts;
        return converted_;
    }
    void close() {
        if (closed_) return;
        check(av_buffersrc_add_frame_flags(input_, nullptr, 0), "flush VPP input");
        av_frame_unref(converted_);
        const int result = av_buffersink_get_frame(output_, converted_);
        if (result != AVERROR_EOF) {
            if (result < 0) check(result, "drain VPP");
            throw std::runtime_error("unexpected buffered VPP output");
        }
        closed_ = true;
    }
private:
    void cleanup() {
        sws_freeContext(pack_); pack_ = nullptr;
        av_frame_free(&packed_); av_frame_free(&converted_);
        avfilter_graph_free(&graph_); av_buffer_unref(&device_);
    }
    int width_, height_;
    bool closed_ = false;
    AVBufferRef *device_ = nullptr;
    AVFilterGraph *graph_ = nullptr;
    AVFilterContext *input_ = nullptr, *output_ = nullptr;
    AVFrame *packed_ = nullptr, *converted_ = nullptr;
    SwsContext *pack_ = nullptr;
};
} // namespace recording_video
