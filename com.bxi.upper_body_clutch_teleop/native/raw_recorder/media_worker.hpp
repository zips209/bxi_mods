#pragma once
#include <condition_variable>
#include <deque>
#include <functional>
#include <future>
#include <mutex>
#include <thread>

// One persistent worker per video stream. EpisodeStorage submits at most one
// task per stream per batch; batches stay owned until their futures are joined.
class MediaWorker {
public:
    explicit MediaWorker(std::function<void()> completed = {})
        : completed_(std::move(completed)), thread_([this] { run(); }) {}
    ~MediaWorker() {
        {
            std::lock_guard<std::mutex> lock(mutex_);
            stopping_ = true;
        }
        ready_.notify_one();
        thread_.join();
    }
    std::future<void> submit(std::function<void()> function) {
        std::packaged_task<void()> task(std::move(function));
        auto future = task.get_future();
        {
            std::lock_guard<std::mutex> lock(mutex_);
            tasks_.push_back(std::move(task));
        }
        ready_.notify_one();
        return future;
    }
private:
    void run() {
        for (;;) {
            std::packaged_task<void()> task;
            {
                std::unique_lock<std::mutex> lock(mutex_);
                ready_.wait(lock, [this] { return stopping_ || !tasks_.empty(); });
                if (tasks_.empty()) return;
                task = std::move(tasks_.front());
                tasks_.pop_front();
            }
            task(); // packaged_task transfers exceptions to the caller's future.
            if (completed_) completed_(); // Notify only after the future is ready.
        }
    }
    std::mutex mutex_;
    std::condition_variable ready_;
    std::deque<std::packaged_task<void()>> tasks_;
    bool stopping_ = false;
    std::function<void()> completed_;
    std::thread thread_;
};
