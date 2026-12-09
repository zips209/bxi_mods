#include "video_common.hpp"
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
}
#include <json/json.h>
#include <iostream>

// Decode every frame; no robot/DDS initialization. Used by check_recording.py.
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    AVFormatContext *input = nullptr;
    AVCodecContext *decoder = nullptr;
    AVPacket *packet = av_packet_alloc();
    AVFrame *frame = av_frame_alloc();
    int status = 0;
    try {
        if (!packet || !frame) throw std::bad_alloc();
        recording_video::check(avformat_open_input(&input, argv[1], nullptr, nullptr), "open video");
        recording_video::check(avformat_find_stream_info(input, nullptr), "read video info");
        const int stream = av_find_best_stream(input, AVMEDIA_TYPE_VIDEO, -1, -1, nullptr, 0);
        recording_video::check(stream, "find video stream");
        const auto *parameters = input->streams[stream]->codecpar;
        const auto *codec = avcodec_find_decoder(parameters->codec_id);
        if (!codec) throw std::runtime_error("video decoder unavailable");
        decoder = avcodec_alloc_context3(codec);
        if (!decoder) throw std::bad_alloc();
        recording_video::check(avcodec_parameters_to_context(decoder, parameters), "decoder parameters");
        decoder->err_recognition = AV_EF_CRCCHECK | AV_EF_EXPLODE;
        recording_video::check(avcodec_open2(decoder, codec, nullptr), "open decoder");
        uint64_t count = 0;
        Json::StreamWriterBuilder builder;
        builder["indentation"] = "";
        auto drain = [&]() {
            for (;;) {
                const int result = avcodec_receive_frame(decoder, frame);
                if (result == AVERROR(EAGAIN) || result == AVERROR_EOF) return;
                recording_video::check(result, "decode frame");
                if (frame->decode_error_flags) throw std::runtime_error("corrupt decoded frame");
                Json::Value row;
                row["frame_index"] = Json::UInt64(count++);
                row["pts"] = Json::Int64(frame->best_effort_timestamp);
                row["time_base_num"] = input->streams[stream]->time_base.num;
                row["time_base_den"] = input->streams[stream]->time_base.den;
                row["width"] = frame->width; row["height"] = frame->height;
                row["codec"] = avcodec_get_name(parameters->codec_id);
                std::cout << Json::writeString(builder, row) << '\n';
                av_frame_unref(frame);
            }
        };
        int result;
        while ((result = av_read_frame(input, packet)) >= 0) {
            if (packet->stream_index == stream) {
                recording_video::check(avcodec_send_packet(decoder, packet), "send packet");
                drain();
            }
            av_packet_unref(packet);
        }
        if (result != AVERROR_EOF) recording_video::check(result, "read packet");
        recording_video::check(avcodec_send_packet(decoder, nullptr), "flush decoder");
        drain();
        if (!count) throw std::runtime_error("empty video");
    } catch (const std::exception &e) { std::cerr << e.what() << '\n'; status = 1; }
    av_frame_free(&frame); av_packet_free(&packet); avcodec_free_context(&decoder);
    avformat_close_input(&input);
    return status;
}
