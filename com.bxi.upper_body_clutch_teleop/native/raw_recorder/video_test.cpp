#include "video_writer.hpp"
#include <json/json.h>
#include <filesystem>
#include <fstream>
#include <iostream>

// Test-only pixel oracle: compare decoded uint16 values directly, without hashes.
static void check_pixels(const std::string &file, int expected, bool depth) {
    AVFormatContext *input=nullptr;
    recording_video::check(avformat_open_input(&input,file.c_str(),nullptr,nullptr),"open test depth");
    recording_video::check(avformat_find_stream_info(input,nullptr),"depth info");
    const int stream=av_find_best_stream(input,AVMEDIA_TYPE_VIDEO,-1,-1,nullptr,0);
    recording_video::check(stream,"depth stream");
    auto *parameters=input->streams[stream]->codecpar;
    auto *decoder=avcodec_alloc_context3(avcodec_find_decoder(parameters->codec_id));
    recording_video::check(avcodec_parameters_to_context(decoder,parameters),"depth decoder parameters");
    recording_video::check(avcodec_open2(decoder,decoder->codec,nullptr),"open depth decoder");
    AVPacket *packet=av_packet_alloc(); AVFrame *frame=av_frame_alloc(); int count=0;
    SwsContext *rgb_scale=nullptr;
    std::vector<uint8_t> rgb(64*48*3);
    auto drain=[&] {
        for(;;){
            int result=avcodec_receive_frame(decoder,frame);
            if(result==AVERROR(EAGAIN)||result==AVERROR_EOF)return;
            recording_video::check(result,"decode test depth");
            if((depth && frame->format!=AV_PIX_FMT_GRAY16LE)||frame->width!=64||frame->height!=48)
                throw std::runtime_error("depth pixel format changed");
            if (depth) for(int y=0;y<48;++y)for(int x=0;x<64;++x){
                const auto *p=frame->data[0]+y*frame->linesize[0]+x*2;
                if(uint16_t(p[0]|(p[1]<<8))!=uint16_t(count*3072+y*64+x))
                    throw std::runtime_error("decoded depth value changed");
            }
            else {
                rgb_scale=sws_getCachedContext(rgb_scale,64,48,AVPixelFormat(frame->format),64,48,AV_PIX_FMT_BGR24,SWS_BILINEAR,nullptr,nullptr,nullptr);
                if(!rgb_scale) throw std::runtime_error("RGB verification conversion");
                uint8_t *planes[]={rgb.data(),nullptr,nullptr,nullptr};int stride[]={64*3,0,0,0};
                if(sws_scale(rgb_scale,frame->data,frame->linesize,0,48,planes,stride)!=48)
                    throw std::runtime_error("RGB verification failed");
                const int expected_rgb[]={32*3,24*5,int(uint8_t(count*10))};
                for(int channel=0;channel<3;++channel)
                    if(std::abs(int(rgb[(24*64+32)*3+channel])-expected_rgb[channel])>12)
                        throw std::runtime_error("RGB frame content/order changed");
            }
            ++count;av_frame_unref(frame);
        }
    };
    int result;
    while((result=av_read_frame(input,packet))>=0){
        if(packet->stream_index==stream){
            recording_video::check(avcodec_send_packet(decoder,packet),"send depth packet");drain();
        }
        av_packet_unref(packet);
    }
    if(result!=AVERROR_EOF)recording_video::check(result,"read depth packet");
    recording_video::check(avcodec_send_packet(decoder,nullptr),"flush depth decoder");drain();
    sws_freeContext(rgb_scale);
    av_packet_free(&packet);av_frame_free(&frame);avcodec_free_context(&decoder);avformat_close_input(&input);
    if(count!=expected)throw std::runtime_error("depth frame count changed");
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 5) return 2;
    try {
        std::filesystem::create_directories(argv[1]);
        for (bool depth : {false, true}) {
            const std::string file = std::string(argv[1]) + (depth ? "/depth.mkv" : "/color.mp4");
            const int width = 64, height = 48, stride = width * (depth ? 2 : 3) + 8;
            std::vector<uint8_t> data(height * stride, 193);
            recording_video::ImageView image{width, height, uint32_t(stride), depth ? "16UC1" : "bgr8", false, data.data(), data.size()};
            recording_video::Config config; config.encoder = argc >= 3 ? argv[2] : "libx264";
            if (argc >= 5) config.rgb_conversion = argv[4];
            recording_video::Writer writer(file, depth, image, config);
            if (!depth && config.rgb_conversion == "qsv" && writer.conversion() != "vaapi_vpp")
                throw std::runtime_error("QSV conversion not active");
            std::ofstream index(file + ".jsonl");
            for (int n = 0; n < (argc >= 4 ? std::stoi(argv[3]) : 24); ++n) {
                // Cover all uint16 values across these frames, both byte orders, row padding,
                // zeros/65535 and non-uniform intervals. No image scaling or clipping allowed.
                image.big_endian = depth && (n % 2);
                for (int y = 0; y < height; ++y)
                    for (int x = 0; x < width; ++x) {
                        auto *p = data.data() + y * stride + x * (depth ? 2 : 3);
                        if (depth) {
                            const uint16_t value = uint16_t(n * width * height + y * width + x);
                            p[image.big_endian ? 1 : 0] = value & 255;
                            p[image.big_endian ? 0 : 1] = value >> 8;
                        } else { p[0] = x * 3; p[1] = y * 5; p[2] = n * 10; }
                    }
                const auto ref = writer.write(image, 1000000000LL + n * 33333333LL + (n % 3) * 1000000LL);
                Json::Value row;
                row["frame_index"] = Json::UInt64(ref.index); row["pts"] = Json::Int64(ref.pts);
                row["time_base_num"] = writer.time_base().num; row["time_base_den"] = writer.time_base().den;
                Json::StreamWriterBuilder builder; builder["indentation"] = "";
                index << Json::writeString(builder, row) << '\n';
            }
            bool rejected = false;
            try { writer.write(image, 1000000000LL); } catch (const std::runtime_error &) { rejected = true; }
            if (!rejected) throw std::runtime_error("backward PTS accepted");
            auto broken = image; broken.size = 1;
            rejected = false;
            try { writer.write(broken, 3000000000LL); } catch (const std::runtime_error &) { rejected = true; }
            if (!rejected) throw std::runtime_error("truncated frame accepted");
            writer.close(); writer.close();
            check_pixels(file, argc >= 4 ? std::stoi(argv[3]) : 24, depth);
        }
    } catch (const std::exception &e) { std::cerr << e.what() << '\n'; return 1; }
    return 0;
}
