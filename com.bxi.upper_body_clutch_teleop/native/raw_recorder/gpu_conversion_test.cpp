#include "gpu_converter.hpp"
#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <vector>
int main() {
    try {
        int max_error=0;
        for(auto size : {std::pair<int,int>{64,48}, {848,480}, {1920,1080}}) for(bool bgr : {false,true}) {
            const auto w=size.first,h=size.second;const int stride=w*3+13;
            std::vector<uint8_t> pixels(size_t(stride)*h,193);
            const uint8_t bars[8][3]={{0,0,0},{255,255,255},{255,0,0},{0,255,0},{0,0,255},{0,255,255},{255,0,255},{255,255,0}};
            for(int y=0;y<h;++y)for(int x=0;x<w;++x)for(int k=0;k<3;++k)
                pixels[size_t(y)*stride+x*3+k]=bars[x*8/w][bgr?2-k:k];
            std::cerr << "color case " << w << "x" << h << " bgr=" << bgr << std::endl;
            recording_video::GpuConverter gpu(w,h,bgr,30);
            AVFrame *download=av_frame_alloc(),*reference=av_frame_alloc();
            reference->width=w;reference->height=h;reference->format=AV_PIX_FMT_NV12;
            recording_video::check(av_frame_get_buffer(reference,32),"reference buffer");
            SwsContext *scale=sws_getContext(w,h,bgr?AV_PIX_FMT_BGR24:AV_PIX_FMT_RGB24,w,h,AV_PIX_FMT_NV12,SWS_BILINEAR,nullptr,nullptr,nullptr);
            const uint8_t *planes[]={pixels.data(),nullptr,nullptr,nullptr};int strides[]={stride,0,0,0};
            if(sws_scale(scale,planes,strides,0,h,reference->data,reference->linesize)!=h)throw std::runtime_error("reference conversion");
            for(int n=0;n<3;++n){
                auto *out=gpu.convert(pixels.data(),stride,n*3033);
                if(out->pts!=n*3033||out->width<w||out->height<h||out->width>=w+32||out->height>=h+32)throw std::runtime_error("GPU layout/PTS mismatch: expected="+std::to_string(w)+"x"+std::to_string(h)+" actual="+std::to_string(out->width)+"x"+std::to_string(out->height)+" pts="+std::to_string(out->pts));
                recording_video::check(av_hwframe_transfer_data(download,out,0),"download test surface");
                for(int j=0;j<8;++j)for(int p=0;p<2;++p){
                    int x=((j*2+1)*w/16)/2*2,y=(h/2)/(p+1);
                    for(int k=0;k<(p?2:1);++k){
                        int e=std::abs(int(download->data[p][y*download->linesize[p]+x+k])-int(reference->data[p][y*reference->linesize[p]+x+k]));
                        max_error=std::max(max_error,e);
                        if(e>4)throw std::runtime_error("GPU color mismatch bar="+std::to_string(j)+" plane="+std::to_string(p)+" error="+std::to_string(e));
                    }
                }
                av_frame_unref(download);
            }
            gpu.close();gpu.close();sws_freeContext(scale);av_frame_free(&download);av_frame_free(&reference);
        }
        std::cout << "RGB/BGR padded color bars at 64x48, 848x480, 1920x1080: max YUV center error=" << max_error << '\n';
    }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
}
