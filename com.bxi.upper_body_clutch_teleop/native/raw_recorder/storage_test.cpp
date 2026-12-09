#define BXI_RECORDER_NO_MAIN
#include "raw_recorder.cpp"

class StorageTest : public EpisodeStorage {
public:
    explicit StorageTest(const fs::path &config) : EpisodeStorage(config) {
        fs::create_directories(root_);
        start_request_wall_ = 1793359800000000000LL;
        start_request_ = 100;
        start_ns_ = 200;
        topics_ = {
            {"color", "/test/image", "sensor_msgs/msg/Image", true},
            {"depth", "/test/depth", "sensor_msgs/msg/Image", true},
            {"color_info", "/test/info", "sensor_msgs/msg/CameraInfo", true},
            {"joints", "/test/joints", "communication/msg/ActuatorStates", true},
            {"commands", "/test/commands", "communication/msg/ActuatorCmds", true},
            {"can_rx", "/test/can_rx", "communication/msg/CANFDPacket", true},
            {"can_tx", "/test/can_tx", "communication/msg/CANFDPacket", true},
            {"imu", "/test/imu", "sensor_msgs/msg/Imu", true},
            {"controller", "/test/controller", "std_msgs/msg/String", true},
        };
    }
    template<class T>
    void sample(size_t topic, const T &message, int64_t source, const std::string &role = "sample") {
        auto data = std::make_shared<rclcpp::SerializedMessage>();
        rclcpp::Serialization<T> serialization;
        serialization.serialize_message(&message, data.get());
        Item item{topic, data, source, 1793359800000000300LL + int64_t(topic),
                  300 + int64_t(topic), source > 0, role};
        if constexpr (std::is_same_v<T, communication::msg::ActuatorStates>) {
            test_feedback_ = std::make_shared<FeedbackSnapshot>();
            test_feedback_->data = data;
            test_feedback_->wall = item.wall;
            test_feedback_->monotonic = item.monotonic;
            test_feedback_->source = item.source;
            test_feedback_->source_valid = item.valid;
            for (size_t i = 0; i < message.name.size(); ++i)
                test_feedback_->positions.emplace(message.name[i], message.position[i]);
            item.feedback = test_feedback_;
        }
        if constexpr (std::is_same_v<T, communication::msg::ActuatorCmds>) {
            item.source = item.wall;
            item.feedback = test_feedback_;
        }
        received_counts_[topic]++;
        write(item);
    }
    std::shared_ptr<FeedbackSnapshot> test_feedback_;
    template<class T>
    Item make_item(size_t topic, const T &message, int64_t at) {
        auto shared = std::make_shared<const T>(message);
        Item item{topic, nullptr, at + 100, 1793359800000000000LL + at, at, true, "sample"};
        set_payload<T>(item, shared);
        if constexpr (std::is_same_v<T, sensor_msgs::msg::Image>) {
            if (video_enabled() && (item.image != shared || item.data || item.byte_size() < message.data.size()))
                throw std::runtime_error("video image ownership/byte accounting changed");
        }
        ++received_counts_[topic];
        return item;
    }
    fs::path run_frame_cases() {
        topics_ = {{"joints", "/test/joints", "communication/msg/ActuatorStates", true},
                   {"commands", "/test/commands", "communication/msg/ActuatorCmds", true}};
        prepare();
        write_start_event(start_ns_);
        communication::msg::ActuatorStates feedback;
        feedback.name = {"a", "b"}; feedback.position = {1.0, 2.0};
        communication::msg::ActuatorCmds cmd;
        cmd.actuators_name = {"b", "a"}; cmd.pos = {3.0f, 4.0f};
        FeedbackHistory history;
        std::vector<Item> items;
        auto command = [&](int64_t at, int64_t cutoff) {
            auto item = make_item(1, cmd, at);
            item.source = 1793359800000000000LL + cutoff;
            item.feedback = history.choose(item.source, item.wall, item.monotonic,
                                           100000000LL, 500000000LL, item.pair_reason);
            items.push_back(std::move(item));
        };
        auto add_feedback = [&](int64_t at) {
            auto item = make_item(0, feedback, at);
            history.add(std::make_shared<communication::msg::ActuatorStates>(feedback),
                        item.source, item.wall, item.monotonic, true);
            std::string reason;
            item.feedback = history.choose(item.wall, item.wall, item.monotonic,
                                           100000000LL, 500000000LL, reason);
            item.feedback->data = item.data;
            items.push_back(std::move(item));
        };
        command(1000, 1000);
        add_feedback(2000);
        command(2001, 2001);
        command(2002, 2002);
        command(100002001, 100002001);
        add_feedback(500000000);
        command(500000001, 499999999);
        cmd.actuators_name = {"missing"}; cmd.pos = {5.0f};
        command(500000002, 500000002);
        command(500000003, 500000004);
        write_batch(items);
        stop_ns_ = 600000000;
        finalize();
        return path_;
    }
    void run_startup_feedback() {
        topics_ = {{"joints", "/test/joints", "communication/msg/ActuatorStates", true},
                   {"commands", "/test/commands", "communication/msg/ActuatorCmds", true}};
        auto feedback = std::make_shared<communication::msg::ActuatorStates>();
        feedback->name = {"a"}; feedback->position = {1.0};
        communication::msg::ActuatorCmds command;
        command.actuators_name = {"a"}; command.pos = {2.0f};
        FeedbackHistory history;
        history.add(feedback, 1793359800000000150LL, 1793359800000000150LL, 150, true);
        for (int episode = 0; episode < 2; ++episode) {
            start_ns_ = 200 + episode * 20;
            prepare();
            history.begin_episode(start_ns_);
            auto cmd = make_item(1, command, start_ns_ + 1);
            cmd.source = cmd.wall;
            cmd.feedback = history.choose(cmd.source, cmd.wall, cmd.monotonic,
                                          100000000LL, 500000000LL, cmd.pair_reason);
            if (!cmd.feedback || cmd.feedback->write_index || cmd.feedback->queued)
                throw std::runtime_error("initial feedback not isolated");
            auto context = make_item(0, *feedback, 150);
            context.source = 1793359800000000150LL;
            context.role = "context";
            context.feedback = cmd.feedback;
            cmd.feedback->queued = true;
            write_batch({context, cmd});
            stop_ns_ = start_ns_ + 10;
            finalize();
            std::cout << path_ << '\n';
        }
    }
    fs::path run_batch_split() {
        topics_ = {{"color", "/test/image", "sensor_msgs/msg/Image", true}};
        prepare();
        write_start_event(start_ns_);
        for (int group = 0; group < 2; ++group) {
            std::vector<Item> batch;
            for (int i = 0; i < 2; ++i) {
                sensor_msgs::msg::Image image;
                image.width = 120000;
                image.height = 1;
                image.step = 120000;
                image.encoding = "mono8";
                image.data.assign(120000, uint8_t(group * 2 + i));
                auto data = std::make_shared<rclcpp::SerializedMessage>();
                rclcpp::Serialization<sensor_msgs::msg::Image> serializer;
                serializer.serialize_message(&image, data.get());
                batch.push_back(Item{0, data, 10, 1793359800000000300LL + group,
                                     300 + group * 2 + i, true, "sample"});
                ++received_counts_[0];
            }
            write_batch(batch);
        }
        stop_ns_ = 400;
        finalize();
        return path_;
    }
    fs::path run_pipeline(const std::string &mode) {
        topics_ = {{"color", "/test/color", "sensor_msgs/msg/Image", true},
                   {"depth", "/test/depth", "sensor_msgs/msg/Image", true},
                   {"right_color", "/test/right_color", "sensor_msgs/msg/Image", true},
                   {"right_depth", "/test/right_depth", "sensor_msgs/msg/Image", true},
                   {"controller", "/test/controller", "std_msgs/msg/String", true}};
        prepare(); write_start_event(start_ns_);
        std::promise<void> release_depth;
        auto gate = release_depth.get_future().share();
        auto blocked = media_workers_.at(1)->submit([gate] { gate.wait(); });
        bool independent_progress = false;
        try {
            for (int n=0;n<3;++n) {
                std::vector<Item> batch;
                for(size_t t=0;t<4;++t) {
                    sensor_msgs::msg::Image image;
                    image.width=64;image.height=48;image.encoding=t%2?"16UC1":"rgb8";
                    image.step=64*(t%2?2:3);image.data.resize(image.step*image.height,uint8_t(n*31+t));
                    if(mode=="pipeline-media-fail" && n==0 && t==1) image.data.clear();
                    batch.push_back(make_item(t,image,1000000000LL+n*33333333LL+t*1000));
                }
                String state;state.data="batch_"+std::to_string(n);
                batch.push_back(make_item(4,state,1000000000LL+n*33333333LL));
                if(mode=="pipeline-sql-fail" && n==0) topics_[4].name="/test/unregistered";
                submit_batch(std::move(batch));
                topics_[4].name="/test/controller";
                if(pending_batches()!=size_t(n+1)) throw std::runtime_error("batch ownership lost");
            }
            // A deliberately stalled depth stream must not prevent the other
            // camera from encoding all three batches before the first retires.
            auto marker=media_workers_.at(0)->submit([] {});
            independent_progress=marker.wait_for(std::chrono::seconds(3))==std::future_status::ready;
            if(independent_progress) {marker.get();independent_progress=videos_.at(0)->count()==3;}
        } catch (...) { release_depth.set_value(); blocked.get(); discard_batches(); throw; }
        release_depth.set_value(); blocked.get();
        if(!independent_progress) { discard_batches(); throw std::runtime_error("cross-batch camera progress blocked"); }
        if(mode=="pipeline" || mode=="pipeline-sidecar-fail") {
            if(mode=="pipeline-sidecar-fail") timing_.close();
            try {
                finish_batch();
                if(mode=="pipeline-sidecar-fail") throw std::logic_error("sidecar failure not raised");
                if(pending_batches()!=2 || index_!=5) throw std::runtime_error("ordered batch commit failed");
            } catch(const std::exception &e) {
                if(mode!="pipeline-sidecar-fail") throw;
                reason_=std::string("write_error: ")+e.what();discard_batches();
            }
        }
        // finalize must drain all remaining accepted batches, including a stop
        // immediately after submission and errors discovered during the drain.
        stop_ns_=2000000000LL; finalize();
        if(pending_batches() || retained_numeric_bytes()) throw std::runtime_error("pipeline did not drain");
        return path_;
    }
    fs::path run_numeric_buffer(bool failure) {
        topics_ = {{"controller", "/test/controller", "std_msgs/msg/String", true}};
        prepare(); write_start_event(start_ns_);
        for (int i=0;i<10;++i) {
            String value; value.data="owned_"+std::to_string(i);
            auto item=make_item(0,value,1000000000LL+i);
            write(item);
        }
        if(writer_->transactions()>=10) throw std::runtime_error("numeric messages not coalesced");
        writer_->flush_pending();
        if(writer_->pending_bytes()) throw std::runtime_error("numeric bytes retained after flush");
        String value; value.data="deadline";
        auto item=make_item(0,value,1000000010LL); write(item);
        const auto commits=writer_->transactions();
        std::this_thread::sleep_until(writer_->flush_deadline()+std::chrono::milliseconds(1));
        writer_->flush_if_due();
        if(writer_->pending_bytes() || writer_->transactions()!=commits+1)
            throw std::runtime_error("idle numeric flush failed");
        value.data="stop_tail";
        item=make_item(0,value,1000000011LL);write(item);
        if(failure) writer_->remove_topic({"/test/controller","std_msgs/msg/String","cdr",""});
        stop_ns_=2000000000LL;
        finalize();
        return path_;
    }
    fs::path run_media(bool failure = false, bool sql_failure = false) {
        topics_ = {{"color", "/test/color", "sensor_msgs/msg/Image", true},
                   {"depth", "/test/depth", "sensor_msgs/msg/Image", true},
                   {"right_color", "/test/right_color", "sensor_msgs/msg/Image", true},
                   {"right_depth", "/test/right_depth", "sensor_msgs/msg/Image", true},
                   {"left_color", "/test/left_color", "sensor_msgs/msg/Image", true},
                   {"left_depth", "/test/left_depth", "sensor_msgs/msg/Image", true},
                   {"controller", "/test/controller", "std_msgs/msg/String", true}};
        received_counts_.clear(); reason_.clear();
        prepare(); write_start_event(start_ns_);
        for (int n = 0; n < 12; ++n) {
            std::vector<Item> batch;
            for (size_t t = 0; t < 6; ++t) {
                sensor_msgs::msg::Image image;
                image.width = 64; image.height = 48;
                image.encoding = t % 2 ? "16UC1" : "rgb8";
                image.step = 64 * (t % 2 ? 2 : 3);
                image.data.resize(image.step * image.height);
                for (size_t i = 0; i < image.data.size(); ++i) image.data[i] = uint8_t(i + n + t);
                batch.push_back(make_item(t, image, 1000000000LL + n * 33333333LL + t * 1000000LL));
            }
            String state; state.data = "{\"state\":\"teleop\"}";
            batch.push_back(make_item(6, state, 1000000000LL + n * 33333333LL));
            write_batch(batch);
        }
        if (sql_failure) {
            sensor_msgs::msg::Image image;
            image.width=64; image.height=48; image.encoding="rgb8";
            image.step=192; image.data.resize(image.step*image.height, 42);
            String state; state.data="test";
            std::vector<Item> batch{make_item(0,image,1900000000LL),make_item(6,state,1900000000LL)};
            topics_[6].name="/test/unregistered";
            try { write_batch(batch); throw std::logic_error("SQL failure not raised"); }
            catch (const std::runtime_error &e) { reason_=std::string("write_error: ")+e.what(); }
            topics_[6].name="/test/controller";
            // write_batch must have joined the still-running image task on SQL error.
            if(videos_.at(0)->count()!=13) throw std::runtime_error("encoder not joined after SQL error");
        }
        if (failure) {
            sensor_msgs::msg::Image bad; bad.width = 64; bad.height = 48; bad.encoding = "rgb8";
            try {
                auto item = make_item(0, bad, 2000000000LL); write(item);
                throw std::logic_error("invalid media accepted");
            } catch (const std::runtime_error &e) { reason_ = std::string("write_error: ") + e.what(); }
        }
        stop_ns_ = 2000000000LL; finalize(); return path_;
    }
    fs::path run(bool inject_failure = false, bool skip_depth = false,
                 std::shared_ptr<rclcpp::SerializedMessage> shared_info = nullptr) {
        prepare();
        write_start_event(start_ns_);
        std::ifstream initial(path_ / "manifest.json");
        std::string initial_text((std::istreambuf_iterator<char>(initial)), {});
        const auto initial_manifest = parse_json(initial_text);
        if (initial_manifest["status"].asString() != "in_progress" ||
            initial_manifest["start_receive_monotonic_ns"].asInt64() != start_ns_)
            throw std::runtime_error("start boundary was not persisted");
        sensor_msgs::msg::Image image;
        image.header.stamp.sec = 12;
        image.width = 2;
        image.height = 1;
        image.encoding = "rgb8";
        image.step = 6;
        image.data = {1, 2, 3, 4, 5, 6};
        if (inject_failure) {
            timing_.close();
            try {
                sample(0, image, 12000000000LL);
                throw std::runtime_error("injected sidecar failure did not fail");
            } catch (const std::ios_base::failure &) {
                reason_ = "write_error: injected sidecar failure";
            }
        } else {
            sample(0, image, 12000000000LL);
            image.encoding = "16UC1";
            image.step = 4;
            image.data = {7, 8, 9, 10};
            if (!skip_depth) sample(1, image, 0);
            sensor_msgs::msg::CameraInfo info;
            info.width = 2;
            info.height = 1;
            info.k[0] = 123;
            if (!shared_info) {
                shared_info = std::make_shared<rclcpp::SerializedMessage>();
                rclcpp::Serialization<sensor_msgs::msg::CameraInfo> serialization;
                serialization.serialize_message(&info, shared_info.get());
            }
            Item context{2, shared_info, 11, 1793359800000000302LL, 302, true, "context"};
            received_counts_[2]++;
            write(context);
            if (!shared_info->size()) throw std::runtime_error("cached CameraInfo was consumed");
            communication::msg::ActuatorStates joints;
            joints.name = {"one", "two"};
            joints.position = {0.1, 0.2};
            sample(3, joints, 13);
            communication::msg::ActuatorCmds commands;
            commands.actuators_name = {"one"};
            commands.pos = {0.5f};
            sample(4, commands, 14);
            communication::msg::CANFDPacket can;
            can.bus = 5;
            can.frame.can_id = 17;
            can.frame.len = 8;
            can.frame.data[0] = 1;
            sample(5, can, 15);
            can.bus = 6;
            can.frame.can_id = 1;
            can.frame.data[7] = 252;
            sample(6, can, 16);
            sensor_msgs::msg::Imu imu;
            imu.angular_velocity.x = 3.5;
            sample(7, imu, 17);
            String state;
            state.data = "{\"stamp_ns\":18,\"state\":\"teleop\"}";
            sample(8, state, 18);
        }
        stop_ns_ = 400;
        stop_request_ = 390;
        finalize();
        return path_;
    }
};

static void test_request_decisions() {
    int64_t session = 0, sequence = 0;
    auto decide = [&](const std::string &state, int64_t manager, int64_t seq, int64_t stamp) {
        return decide_request(state, manager, seq, stamp, 1000, 100, session, sequence);
    };
    if (decide("IDLE", 1, 1, 990) != RequestDecision::toggle) throw std::runtime_error("start not accepted");
    if (decide("STARTING", 1, 2, 990) != RequestDecision::busy) throw std::runtime_error("starting not busy");
    if (decide("RECORDING", 1, 2, 990) != RequestDecision::duplicate) throw std::runtime_error("busy event replayed");
    if (decide("RECORDING", 1, 3, 990) != RequestDecision::toggle) throw std::runtime_error("stop not accepted");
    if (decide("FINALIZING", 1, 4, 0) != RequestDecision::busy) throw std::runtime_error("finalizing not busy");
    if (decide("IDLE", 1, 4, 990) != RequestDecision::duplicate) throw std::runtime_error("finalizing event replayed");
    if (decide("IDLE", 1, 5, 1) != RequestDecision::stale) throw std::runtime_error("old request accepted");
    if (decide("IDLE", 1, 5, 990) != RequestDecision::duplicate) throw std::runtime_error("stale event replayed");
    if (decide("RECORDING", 1, 7, 990) != RequestDecision::missing) throw std::runtime_error("gap not detected");
    if (decide("IDLE", 2, 1, 990) != RequestDecision::toggle) throw std::runtime_error("new session rejected");
}
static void test_feedback_history_clear() {
    FeedbackHistory history;
    auto feedback = std::make_shared<communication::msg::ActuatorStates>();
    feedback->name = {"a"}; feedback->position = {1};
    history.add(feedback, 10, 100, 100, true);
    std::string reason;
    if (!history.choose(101, 101, 101, 100, 100, reason)) throw std::runtime_error("fresh feedback missing");
    history.clear();
    if (history.choose(101, 101, 101, 100, 100, reason) || reason != "missing_feedback")
        throw std::runtime_error("feedback crossed episode boundary");
}
static void test_feedback_history_begin_episode() {
    FeedbackHistory history;
    history.set_retention(600);
    auto feedback = std::make_shared<communication::msg::ActuatorStates>();
    feedback->name = {"a"}; feedback->position = {1};
    history.add(feedback, 90, 100, 100, true);
    std::string reason;
    auto old = history.choose(101, 101, 101, 100, 100, reason);
    old->queued = true;
    old->write_index = 17;
    old->data = std::make_shared<rclcpp::SerializedMessage>();
    history.begin_episode(110);
    auto fresh = history.choose(111, 112, 112, 100, 100, reason);
    if (!fresh || fresh == old || fresh->queued || fresh->write_index || fresh->data)
        throw std::runtime_error("episode storage reference leaked into initial feedback");
    if (fresh->wall != 100 || fresh->monotonic != 100 || fresh->message != feedback)
        throw std::runtime_error("initial feedback lost original observation");
    if (!old->queued || old->write_index != 17 || !old->data)
        throw std::runtime_error("previous episode snapshot mutated");
    if (history.choose(99, 112, 112, 100, 100, reason) || reason != "missing_feedback")
        throw std::runtime_error("future feedback selected");
    if (history.choose(201, 201, 201, 100, 100, reason) || reason != "stale_feedback")
        throw std::runtime_error("old feedback made fresh at episode start");
    history.begin_episode(701);
    if (history.choose(702, 702, 702, 100, 100, reason) || reason != "missing_feedback")
        throw std::runtime_error("expired initial feedback retained");
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3) return 2;
    try {
        if (argc == 3) {
            if (std::string(argv[2]) == "requests") {
                MediaWorker worker;
                std::thread::id first;
                worker.submit([&] { first=std::this_thread::get_id(); }).get();
                try { worker.submit([] { throw std::runtime_error("expected"); }).get(); }
                catch (const std::runtime_error &) {}
                worker.submit([&] {
                    if(first!=std::this_thread::get_id()) throw std::runtime_error("worker thread not reused");
                }).get();
                test_request_decisions();
                test_feedback_history_clear();
                test_feedback_history_begin_episode();
                return 0;
            }
            StorageTest trial(argv[1]);
            if (std::string(argv[2]).find("pipeline")==0) {
                std::cout << trial.run_pipeline(argv[2]) << '\n';
                return 0;
            }
            if (std::string(argv[2]) == "numeric" || std::string(argv[2]) == "numeric-fail") {
                std::cout << trial.run_numeric_buffer(std::string(argv[2]) == "numeric-fail") << '\n';
                return 0;
            }
            if (std::string(argv[2]) == "startup") {
                trial.run_startup_feedback();
                return 0;
            }
            if (std::string(argv[2]) == "media" || std::string(argv[2]) == "media-fail" || std::string(argv[2]) == "media-sql-fail") {
                std::cout << trial.run_media(std::string(argv[2]) == "media-fail", std::string(argv[2]) == "media-sql-fail") << '\n';
                if (std::string(argv[2]) == "media") std::cout << trial.run_media() << '\n';
                return 0;
            }
            if (std::string(argv[2]) == "frames") {
                std::cout << trial.run_frame_cases() << '\n';
                return 0;
            }
            if (std::string(argv[2]) == "batch") {
                std::cout << trial.run_batch_split() << '\n';
                return 0;
            }
            const bool missing = std::string(argv[2]) == "missing";
            std::cout << trial.run(!missing, missing) << '\n';
            return 0;
        }
        sensor_msgs::msg::CameraInfo info;
        info.width = 2;
        info.height = 1;
        info.k[0] = 123;
        auto shared_info = std::make_shared<rclcpp::SerializedMessage>();
        rclcpp::Serialization<sensor_msgs::msg::CameraInfo> serialization;
        serialization.serialize_message(&info, shared_info.get());
        StorageTest first(argv[1]);
        auto a = first.run(false, false, shared_info);
        StorageTest second(argv[1]);
        auto b = second.run(false, false, shared_info);
        if (b.string() != a.string() + "_2") return 3;
        std::cout << a << '\n' << b << '\n';
        return 0;
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
