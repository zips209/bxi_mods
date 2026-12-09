#pragma once
extern "C" {
#include <libavutil/error.h>
#include <libavutil/mem.h>
}
#include <cstdint>
#include <new>
#include <stdexcept>
#include <string>

namespace recording_video {
inline void check(int result, const char *operation) {
    if (result < 0) {
        char error[AV_ERROR_MAX_STRING_SIZE];
        av_strerror(result, error, sizeof(error));
        throw std::runtime_error(std::string(operation) + ": " + error);
    }
}
}  // namespace recording_video
