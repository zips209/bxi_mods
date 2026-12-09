#define BXI_RECORDER_NO_MAIN
#include "raw_recorder.cpp"
#include <atomic>
#include <iostream>

// Offline producer/writer stress harness. Rates are synthetic pressure, not
// claims about hardware. Uses the same EpisodeStorage::write_batch path.
class Load : public EpisodeStorage {
public:
    explicit Load(const fs::path &config) : EpisodeStorage(config) {
        fs::create_directories(root_);
        start_request_wall_ = wall();
        start_request_ = start_ns_ = mono();
        topics_ = {
            {"color", "/test/color", "sensor_msgs/msg/Image", true},
            {"depth", "/test/depth", "sensor_msgs/msg/Image", true},
            {"joints", "/test/joints", "communication/msg/ActuatorStates", true},
            {"commands", "/test/commands", "communication/msg/ActuatorCmds", true},
            {"imu", "/test/imu", "sensor_msgs/msg/Imu", true},
            {"can_rx", "/test/can_rx", "communication/msg/CANFDPacket", true},
            {"can_tx", "/test/can_tx", "communication/msg/CANFDPacket", true},
            {"controller", "/test/controller", "std_msgs/msg/String", true},
        };
        limit_ = cfg_["queue_bytes"].as<size_t>();
        batch_limit_ = cfg_["batch_bytes"].as<size_t>();
        batch_delay_ = std::chrono::milliseconds(cfg_["batch_delay_ms"].as<int>());
    }
    void push(Item item) {
        std::lock_guard<std::mutex> lock(mu_);
        if (stopped_) return;
        ++received_counts_[item.topic];
        if (queued_ + item.byte_size() > limit_) {
            error_ = "queue_overflow";
            stopped_ = true;
            cv_.notify_one();
            return;
        }
        queued_ += item.byte_size();
        peak_bytes_ = std::max(peak_bytes_, queued_);
        queue_.push_back(std::move(item));
        cv_.notify_one();
    }
    template<class T> std::shared_ptr<rclcpp::SerializedMessage> serialize(const T &value) {
        auto data = std::make_shared<rclcpp::SerializedMessage>();
        rclcpp::Serialization<T> serializer;
        serializer.serialize_message(&value, data.get());
        return data;
    }
    template<class T> void add(size_t topic, const T &value) {
        const auto mn = mono(), wn = wall();
        Item item{topic, nullptr, 0, wn, mn, false, "sample"};
        set_payload<T>(item, std::make_shared<const T>(value));
        push(std::move(item));
    }
    void observe(const communication::msg::ActuatorStates &value) {
        auto message = std::make_shared<communication::msg::ActuatorStates>(value);
        const auto mn = mono(), wn = wall();
        ++feedback_observed_.count;
        if (!feedback_observed_.first) feedback_observed_.first = mn;
        if (feedback_observed_.last) feedback_observed_.max_gap =
            std::max(feedback_observed_.max_gap, mn - feedback_observed_.last);
        feedback_observed_.last = mn;
        history_.add(message, 0, wn, mn, false);
    }
    void add_command(const communication::msg::ActuatorCmds &value) {
        auto command = value;
        const auto sent = wall();
        command.header.stamp.sec = int32_t(sent / 1000000000LL);
        command.header.stamp.nanosec = uint32_t(sent % 1000000000LL);
        auto data = serialize(command);
        const auto mn = mono(), wn = wall();
        const auto source = stamp(command.header.stamp);
        Item item{3, data, source, wn, mn, true, "sample"};
        item.feedback = history_.choose(source, wn, mn, 100000000LL, 500000000LL, item.pair_reason);
        if (item.feedback && !item.feedback->queued) {
            auto selected = item.feedback;
            selected->data = serialize(*selected->message);
            Item sample{2, selected->data, selected->source, selected->wall,
                        selected->monotonic, selected->source_valid, "sample"};
            sample.feedback = selected;
            push(std::move(sample));
            selected->queued = true;
        }
        push(std::move(item));
    }
    void consume() {
        for (;;) {
            std::unique_lock<std::mutex> lock(mu_);
            cv_.wait(lock, [this] { return stopped_ || !queue_.empty(); });
            if (queue_.empty() && stopped_) return;
            cv_.wait_for(lock, batch_delay_, [this] { return stopped_ || queued_ >= batch_limit_; });
            std::vector<Item> batch;
            size_t bytes = 0;
            while (!queue_.empty() && batch.size() < 4096) {
                size_t n = queue_.front().byte_size();
                if (!batch.empty() && bytes + n > batch_limit_) break;
                bytes += n;
                batch.push_back(std::move(queue_.front()));
                queue_.pop_front();
            }
            lock.unlock();
            auto commit_started = std::chrono::steady_clock::now();
            try { write_batch(batch); }
            catch (const std::exception &e) {
                lock.lock();
                error_ = std::string("write_error: ") + e.what();
                stopped_ = true;
                queue_.clear();
                queued_ = 0;
                return;
            }
            lock.lock();
            queued_ -= bytes;
            const double commit_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - commit_started).count();
            max_commit_s_ = std::max(max_commit_s_, commit_s);
            ++batches_;
        }
    }
    void run(int seconds) {
        prepare();
        write_start_event(start_ns_);
        sensor_msgs::msg::Image color, depth;
        color.width = 1920; color.height = 1080; color.encoding = "bgr8";
        color.step = color.width * 3; color.data.resize(color.step * color.height, 42);
        depth.width = 848; depth.height = 480; depth.encoding = "16UC1";
        depth.step = depth.width * 2; depth.data.resize(depth.step * depth.height, 17);
        communication::msg::ActuatorStates joints;
        communication::msg::ActuatorCmds commands;
        for (int i = 0; i < 31; ++i) {
            joints.name.push_back("joint_" + std::to_string(i));
            joints.position.push_back(i * .01); joints.velocity.push_back(.1); joints.effort.push_back(.2);
            joints.driver_temperature.push_back(30); joints.motor_temperature.push_back(31);
            commands.actuators_name.push_back("joint_" + std::to_string(i));
            commands.pos.push_back(i * .01f); commands.vel.push_back(.1f); commands.torque.push_back(.2f);
            commands.kp.push_back(10); commands.kd.push_back(1);
        }
        sensor_msgs::msg::Imu imu;
        communication::msg::CANFDPacket can;
        can.bus = 5; can.frame.len = 8; can.frame.data[0] = 1;
        String state; state.data = "{\"state\":\"synthetic\"}";
        std::thread consumer(&Load::consume, this);
        const auto begin = std::chrono::steady_clock::now();
        int frame = 0;
        double max_producer_lag = 0;
        for (int tick = 0; tick < seconds * 1000 && !stopped_; ++tick) {
            const auto deadline = begin + std::chrono::milliseconds(tick);
            std::this_thread::sleep_until(deadline);
            max_producer_lag = std::max(max_producer_lag,
                std::chrono::duration<double>(std::chrono::steady_clock::now() - deadline).count());
            if (tick && tick % 10000 == 0) {
                std::lock_guard<std::mutex> lock(mu_);
                std::cout << "progress_seconds=" << tick / 1000 << " queue_bytes=" << queued_
                          << " peak_bytes=" << peak_bytes_ << " batches=" << batches_
                          << " max_batch_s=" << max_commit_s_ << std::endl;
            }
            observe(joints);
            if (tick % 20 == 0) add_command(commands);
            if (tick % 2 == 0) add(4, imu);
            if (tick % 10 == 0) { add(5, can); add(6, can); }
            if (tick % 100 == 0) add(7, state);
            if (tick * 30 >= frame * 1000) { add(0, color); add(1, depth); ++frame; }
        }
        {
            std::lock_guard<std::mutex> lock(mu_);
            stopped_ = true;
            cv_.notify_one();
        }
        consumer.join();
        stop_ns_ = mono();
        reason_ = error_;
        const auto close_start = std::chrono::steady_clock::now();
        finalize();
        double close_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - close_start).count();
        std::cout << "episode=" << path_ << " messages=" << index_ << " batches=" << batches_
                  << " peak_queue_bytes=" << peak_bytes_ << " max_producer_lag_s=" << max_producer_lag
                  << " max_batch_s=" << max_commit_s_ << " close_s=" << close_s
                  << " feedback_callbacks=" << feedback_observed_.count
                  << " frames=" << frame_count_ << " valid_frames=" << valid_frame_count_
                  << " reason=" << reason_ << std::endl;
        for (size_t i = 0; i < topics_.size(); ++i)
            std::cout << topics_[i].key << " received=" << received_counts_[i] << " written=" << stats_[i].written << '\n';
        if (!reason_.empty()) throw std::runtime_error(reason_);
    }
private:
    size_t limit_ = 0, batch_limit_ = 0, queued_ = 0;
    std::chrono::milliseconds batch_delay_{20};
    std::deque<Item> queue_;
    std::condition_variable cv_;
    std::atomic_bool stopped_{false};
    std::string error_;
    FeedbackHistory history_;
    size_t batches_ = 0;
    double max_commit_s_ = 0;
};
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    try { Load load(argv[1]); load.run(std::stoi(argv[2])); return 0; }
    catch (const std::exception &e) { std::cerr << e.what() << std::endl; return 1; }
}
