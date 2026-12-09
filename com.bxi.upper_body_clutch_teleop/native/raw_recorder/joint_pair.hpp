#pragma once
#include <cmath>
#include <cstdint>
#include <deque>
#include <memory>
#include <optional>
#include <string>
#include <unordered_map>
#include <rclcpp/serialized_message.hpp>
#include <communication/msg/actuator_states.hpp>

// Keep a bounded receive history; storage references belong to one episode.
// The callback owns queued; the disk thread alone sets write_index.
struct FeedbackSnapshot {
    communication::msg::ActuatorStates::ConstSharedPtr message;
    std::shared_ptr<rclcpp::SerializedMessage> data;
    bool validated = false, usable = false;
    std::unordered_map<std::string, double> positions;
    int64_t source = 0, wall = 0, monotonic = 0;
    bool source_valid = false, queued = false;
    std::optional<uint64_t> write_index;
};
class FeedbackHistory {
public:
    void clear() { samples_.clear(); }
    void begin_episode(int64_t now) {
        prune(now);
        // Do not mutate snapshots still referenced by a previous episode.
        // Retain only the raw observation and its original reception times.
        for (auto &sample : samples_) {
            auto fresh = std::make_shared<FeedbackSnapshot>();
            fresh->message = sample->message;
            fresh->source = sample->source;
            fresh->wall = sample->wall;
            fresh->monotonic = sample->monotonic;
            fresh->source_valid = sample->source_valid;
            sample = std::move(fresh);
        }
    }
    void set_retention(int64_t ns) { retention_ns_ = ns; }
    void add(communication::msg::ActuatorStates::ConstSharedPtr message,
             int64_t source, int64_t wall, int64_t monotonic, bool valid) {
        if (message->name.empty() || message->name.size() != message->position.size()) return;
        auto sample = std::make_shared<FeedbackSnapshot>();
        sample->message = std::move(message);
        sample->source = source; sample->wall = wall; sample->monotonic = monotonic;
        sample->source_valid = valid;
        samples_.push_back(std::move(sample));
        prune(monotonic);
    }
    std::shared_ptr<FeedbackSnapshot> choose(int64_t command_source, int64_t command_wall,
                                             int64_t command_monotonic, int64_t max_age,
                                             int64_t max_delay, std::string &reason) {
        prune(command_monotonic);
        if (command_source <= 0 || command_source > command_wall ||
            command_wall - command_source > max_delay) {
            reason = "command_clock_unconfirmed";
            return nullptr;
        }
        for (auto it = samples_.rbegin(); it != samples_.rend(); ++it) {
            const auto &sample = *it;
            if (sample->wall > command_source || sample->monotonic > command_monotonic) continue;
            if (command_source - sample->wall > max_age) {
                reason = "stale_feedback";
                return nullptr;
            }
            if (!sample->validated) {
                sample->validated = true;
                sample->usable = true;
                for (size_t i = 0; i < sample->message->name.size(); ++i) {
                    if (!std::isfinite(sample->message->position[i]) ||
                        !sample->positions.emplace(sample->message->name[i], sample->message->position[i]).second) {
                        sample->usable = false;
                        break;
                    }
                }
            }
            if (!sample->usable) continue;
            reason.clear();
            return sample;
        }
        reason = "missing_feedback";
        return nullptr;
    }
private:
    void prune(int64_t now) {
        while (!samples_.empty() && (samples_.size() > 2048 ||
               now - samples_.front()->monotonic > retention_ns_)) samples_.pop_front();
    }
    int64_t retention_ns_ = 600000000LL;
    std::deque<std::shared_ptr<FeedbackSnapshot>> samples_;
};
