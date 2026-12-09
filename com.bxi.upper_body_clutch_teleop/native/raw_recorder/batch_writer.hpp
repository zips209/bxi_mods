#pragma once

#include <algorithm>
#include <chrono>
#include <exception>
#include <memory>
#include <stdexcept>
#include <vector>

#include <rosbag2_cpp/writers/sequential_writer.hpp>
#include <rosbag2_storage/serialized_bag_message.hpp>

// Humble's SequentialWriter has no synchronous batch API. Keep its standard
// storage, topic registration, split and metadata handling, but commit each
// bounded group in the existing writer thread via the storage vector API.
class BatchWriter : public rosbag2_cpp::writers::SequentialWriter {
public:
    ~BatchWriter() override { try { close(); } catch (...) {} }
    // Coalesce small numeric messages independently of video batch boundaries.
    // These are commit triggers, never admission limits or stop conditions.
    void buffer_batch(const std::vector<std::shared_ptr<const rosbag2_storage::SerializedBagMessage>> &messages) {
        validate(messages);
        for (const auto &message : messages) {
            if (pending_.empty()) deadline_ = std::chrono::steady_clock::now() + std::chrono::milliseconds(100);
            pending_.push_back(message);
            pending_bytes_ += message->serialized_data->buffer_length;
            if (pending_bytes_ >= 1024 * 1024) flush_pending();
        }
        flush_if_due();
    }
    size_t pending_bytes() const { return pending_bytes_; }
    auto flush_deadline() const { return deadline_; }
    uint64_t transactions() const { return transactions_; }
    void flush_if_due() {
        if (!pending_.empty() && std::chrono::steady_clock::now() >= deadline_) flush_pending();
    }
    void flush_pending() {
        if (pending_.empty()) return;
        // Never retry a potentially partially committed transaction on close.
        auto messages = std::move(pending_);
        pending_.clear(); pending_bytes_ = 0;
        try { write_batch(messages); }
        catch (...) { failed_ = true; throw; }
    }
    void close() override {
        if (closed_) return;
        std::exception_ptr error;
        try { flush_pending(); } catch (...) { error = std::current_exception(); }
        try { rosbag2_cpp::writers::SequentialWriter::close(); }
        catch (...) { if (!error) error = std::current_exception(); }
        closed_ = true;
        if (error) std::rethrow_exception(error);
    }
    void write_batch(const std::vector<std::shared_ptr<const rosbag2_storage::SerializedBagMessage>> &messages) {
        if (messages.empty()) return;
        validate(messages);
        auto first = time_point(messages.front()->time_stamp);
        if (should_split_bagfile(first)) {
            split_bagfile();
            file_latest_ = std::chrono::high_resolution_clock::time_point::min();
        }
        // The SQLite plugin performs a transaction for this vector. On an
        // exception it may have written a partial batch; callers must mark the
        // episode incomplete and check bag/sidecar counts, not claim rollback.
        storage_->write(messages);
        ++transactions_;
        for (const auto &message : messages) {
            const auto time = time_point(message->time_stamp);
            auto &file = metadata_.files.back();
            metadata_.starting_time = std::min(metadata_.starting_time, time);
            file.starting_time = std::min(file.starting_time, time);
            latest_ = std::max(latest_, time);
            file_latest_ = std::max(file_latest_, time);
            metadata_.duration = latest_ - metadata_.starting_time;
            file.duration = file_latest_ - file.starting_time;
            ++file.message_count;
            ++topics_names_to_info_.at(message->topic_name).message_count;
        }
    }
private:
    void validate(const std::vector<std::shared_ptr<const rosbag2_storage::SerializedBagMessage>> &messages) const {
        if (failed_ || closed_) throw std::runtime_error("numeric writer failed or closed");
        if (!storage_ || use_cache_ || storage_options_.snapshot_mode || converter_)
            throw std::runtime_error("batch writer requires open, uncached CDR storage");
        for (const auto &message : messages) {
            if (!topics_names_to_info_.count(message->topic_name))
                throw std::runtime_error("batch contains an unregistered topic");
        }
    }
    std::vector<std::shared_ptr<const rosbag2_storage::SerializedBagMessage>> pending_;
    size_t pending_bytes_ = 0;
    uint64_t transactions_ = 0;
    bool failed_ = false, closed_ = false;
    std::chrono::steady_clock::time_point deadline_{};
    using Clock = std::chrono::high_resolution_clock;
    static Clock::time_point time_point(int64_t ns) {
        return Clock::time_point(std::chrono::nanoseconds(ns));
    }
    Clock::time_point latest_ = Clock::time_point::min();
    Clock::time_point file_latest_ = Clock::time_point::min();
};
