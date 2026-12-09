#include <rclcpp/rclcpp.hpp>
#include <rclcpp/serialization.hpp>
#include "batch_writer.hpp"
#include "video_writer.hpp"
#include "media_worker.hpp"
#include "joint_pair.hpp"
#include "request_gate.hpp"
#include <rosbag2_storage/storage_options.hpp>
#include <rosbag2_transport/qos.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <sensor_msgs/msg/camera_info.hpp>
#include <sensor_msgs/msg/imu.hpp>
#include <std_msgs/msg/string.hpp>
#include <communication/msg/actuator_states.hpp>
#include <communication/msg/actuator_cmds.hpp>
#include <communication/msg/canfd_packet.hpp>
#include <yaml-cpp/yaml.h>
#include <json/json.h>
#include <sys/file.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <unordered_map>
#include <unordered_set>
#include <condition_variable>
#include <deque>
#include <filesystem>
#include <fstream>
#include <future>
#include <map>
#include <mutex>
#include <optional>
#include <sstream>
#include <thread>

namespace fs = std::filesystem;
using namespace std::chrono_literals;
using String = std_msgs::msg::String;
static int64_t mono() {
    timespec t{};
    clock_gettime(CLOCK_MONOTONIC, &t);
    return int64_t(t.tv_sec) * 1000000000LL + t.tv_nsec;
}
static int64_t wall() {
    timespec t{};
    clock_gettime(CLOCK_REALTIME, &t);
    return int64_t(t.tv_sec) * 1000000000LL + t.tv_nsec;
}
static std::string json_text(const Json::Value &value) {
    Json::StreamWriterBuilder builder;
    builder["indentation"] = "";
    return Json::writeString(builder, value);
}
static Json::Value parse_json(const std::string &text) {
    Json::CharReaderBuilder builder;
    Json::Value result;
    std::string errors;
    std::istringstream input(text);
    if (!Json::parseFromStream(builder, input, &result, &errors))
        throw std::runtime_error("invalid JSON: " + errors);
    return result;
}
static void atomic_write(const fs::path &p, const std::string &s) {
    auto tmp = p;
    tmp += ".tmp";
    {
        std::ofstream f(tmp);
        f.exceptions(std::ios::failbit | std::ios::badbit);
        f << s << '\n';
        f.flush();
    }
    fs::rename(tmp, p);
}
static void sync_file(const fs::path &p) {
    int fd = ::open(p.c_str(), O_RDONLY);
    if (fd < 0 || ::fsync(fd)) {
        if (fd >= 0)
            ::close(fd);
        throw std::runtime_error("fsync failed: " + p.string());
    }
    ::close(fd);
}
static int64_t stamp(const builtin_interfaces::msg::Time &t) {
    return t.nanosec < 1000000000U ? int64_t(t.sec) * 1000000000LL + t.nanosec : 0;
}
struct Topic {
    std::string key, name, type;
    bool required;
    int64_t last = 0;
    bool observed = false;
    std::string offered_qos;
};
struct Stats {
    uint64_t written = 0, samples = 0, invalid = 0, backwards = 0;
    int64_t first = 0, last = 0, max_gap = 0, last_source = 0;
};
struct FeedbackObservation {
    uint64_t count = 0;
    int64_t first = 0, last = 0, max_gap = 0;
};
struct Item {
    size_t topic;
    std::shared_ptr<rclcpp::SerializedMessage> data;
    int64_t source, wall, monotonic;
    bool valid;
    std::string role;
    bool start_event = false;
    std::shared_ptr<FeedbackSnapshot> feedback = nullptr;
    std::string pair_reason = {};
    sensor_msgs::msg::Image::ConstSharedPtr image = nullptr;
    size_t byte_size() const {
        if (start_event) return 0;
        if (image) return sizeof(*image) + image->data.capacity() +
                          image->encoding.size() + image->header.frame_id.size();
        return data->size();
    }
};

class EpisodeStorage {
    public:
        explicit EpisodeStorage(const fs::path &config)
            : config_path_(config), cfg_(YAML::LoadFile(config.string())) {
            root_ = cfg_["root"].as<std::string>();
            const YAML::Node &settings = cfg_;
            const auto options = settings["video"];
            video_enabled_ = options && options["enabled"].as<bool>(false);
            if (video_enabled_) {
                video_config_.encoder = options["rgb_encoder"].as<std::string>("auto");
                video_config_.fps = options["nominal_fps"].as<int>(30);
                video_config_.gop = options["gop"].as<int>(2);
                video_config_.threads = options["encoder_threads"].as<int>(2);
                video_config_.quality = options["quality"].as<int>(22);
                video_config_.rgb_conversion = options["rgb_conversion"].as<std::string>("auto");
            }
        }
        ~EpisodeStorage() { discard_batches(); media_workers_.clear(); }
    protected:
        std::string manifest(const std::string &status, const std::string &reason) {
            Json::Value m(Json::objectValue);
            m["schema_version"] = video_enabled() ? 2 : 1;
            m["media"] = media_metadata_;
            m["media_index"] = "timing.jsonl; write_index covers bag and media, not bag position";
            m["episode_id"] = episode_;
            m["timezone"] = "Asia/Shanghai";
            m["status"] = status;
            m["reason"] = reason;
            m["task_text"] = cfg_["task_text"].as<std::string>();
            m["task_outcome"] = "unknown";
            m["frame_semantics"] = "one frame per final command; feedback received by recorder at or before command source stamp, assuming same system clock; selected feedback only; fresh pre-start feedback stored as context";
            m["frame_command_clock"] = cfg_["frame_command_clock"].as<std::string>();
            m["frame_feedback_max_age_s"] = cfg_["frame_feedback_max_age_s"].as<double>();
            m["start_request_monotonic_ns"] = Json::Int64(start_request_);
            m["start_request_wall_ns"] = Json::Int64(start_request_wall_);
            m["stop_request_monotonic_ns"] = Json::Int64(stop_request_);
            m["stop_request_wall_ns"] = Json::Int64(stop_request_wall_);
            m["start_receive_monotonic_ns"] = Json::Int64(start_ns_);
            m["stop_receive_monotonic_ns"] = Json::Int64(stop_ns_);
            m["start_manager_session"] = Json::Int64(start_session_);
            m["start_sequence"] = Json::Int64(start_sequence_);
            m["stop_manager_session"] = Json::Int64(stop_session_);
            m["stop_sequence"] = Json::Int64(stop_sequence_);
            m["storage"] = "SQLite PERSIST journal, synchronous NORMAL, 32 MiB SQLite cache; no rosbag message cache; numeric transactions coalesced at 1 MiB or 100 ms";
            m["clock_semantics"] = "bag timestamp is receive wall; source header domain unverified; monotonic defines [start, stop)";
            m["joint_layout"] = "named feedback joints; nominal URDF is not measured calibration";
            for (const char *key : {"left_bus", "right_bus", "can_id", "master_id"})
                m["can_mapping"][key] = cfg_["grippers"][key].as<int>();
            m["topics"] = Json::Value(Json::arrayValue);
            for (const auto &t : topics_) {
                Json::Value topic(Json::objectValue);
                topic["key"] = t.key;
                topic["name"] = t.name;
                topic["type"] = t.type;
                topic["required"] = t.required;
                topic["storage"] = media_topic(t) ? "video" : "bag";
                topic["offered_qos_yaml"] = t.offered_qos;
                m["topics"].append(topic);
            }
            m["joint_names"] = Json::Value(Json::arrayValue);
            for (const auto &name : joint_names_) m["joint_names"].append(name);
            m["snapshot_sources"] = Json::Value(Json::arrayValue);
            for (const auto &source : snapshot_sources_) {
                Json::Value entry(Json::objectValue);
                entry["path"] = source.first;
                entry["present"] = source.second;
                m["snapshot_sources"].append(entry);
            }
            m["runtime_parameters"] = runtime_parameters_;
            return json_text(m);
        }
        bool video_enabled() const { return video_enabled_; }
        void save_in_progress_manifest() {
            std::string snapshot;
            {
                std::lock_guard<std::mutex> lock(state_mu_);
                snapshot = manifest("in_progress", "");
            }
            atomic_write(path_ / "manifest.json", snapshot);
        }
        bool media_topic(const Topic &topic) const {
            return video_enabled() && topic.type == "sensor_msgs/msg/Image";
        }
        template<class T>
        void set_payload(Item &item, typename T::ConstSharedPtr message) {
            if constexpr (std::is_same_v<T, sensor_msgs::msg::Image>) {
                if (video_enabled()) {
                    item.image = std::move(message);
                    return;
                }
            }
            item.data = std::make_shared<rclcpp::SerializedMessage>();
            rclcpp::Serialization<T> serializer;
            serializer.serialize_message(message.get(), item.data.get());
        }
        Json::Value write_media(const Item &item) {
            const auto &topic = topics_[item.topic];
            const auto &image = *item.image;
            const bool depth = topic.key == "depth" || topic.key == "right_depth" || topic.key == "left_depth";
            const std::string file = "videos/" + topic.key + (depth ? ".mkv" : ".mp4");
            recording_video::ImageView view{image.width, image.height, image.step, image.encoding,
                                            bool(image.is_bigendian), image.data.data(), image.data.size()};
            auto &encoder = videos_.at(item.topic);
            if (!encoder) {
                const auto &config = video_config_;
                encoder = std::make_unique<recording_video::Writer>((path_ / file).string(), depth, view, config);
                Json::Value info(Json::objectValue);
                info["path"] = file; info["codec"] = depth ? "ffv1" : "h264";
                info["encoder"] = encoder->encoder(); info["fallback_reason"] = encoder->fallback();
                info["rgb_conversion"] = encoder->conversion();
                info["conversion_fallback_reason"] = encoder->conversion_fallback();
                info["width"] = image.width; info["height"] = image.height;
                info["original_encoding"] = image.encoding; info["lossless"] = depth;
                info["pixel_format"] = depth ? "gray16le" : "yuv420p";
                info["nominal_fps"] = config.fps;
                info["gop"] = depth ? 1 : config.gop; info["quality"] = depth ? Json::Value() : Json::Value(config.quality);
                info["encoder_threads"] = config.threads;
                info["time_base_num"] = encoder->time_base().num;
                info["time_base_den"] = encoder->time_base().den;
                info["origin_receive_monotonic_ns"] = Json::Int64(item.monotonic);
                info["timestamp_semantics"] = "VFR PTS from receive_monotonic minus stream origin; original timestamps retained per frame";
                if (depth) info["depth_semantics"] = "original uint16 values, no scaling or quantization";
                std::lock_guard<std::mutex> lock(state_mu_);
                media_metadata_[topic.name] = info;
                media_metadata_dirty_ = true;
            }
            const auto frame = encoder->write(view, item.monotonic);
            Json::Value ref(Json::objectValue);
            ref["path"] = file; ref["frame_index"] = Json::UInt64(frame.index);
            ref["pts"] = Json::Int64(frame.pts);
            ref["time_base_num"] = encoder->time_base().num;
            ref["time_base_den"] = encoder->time_base().den;
            ref["frame_id"] = image.header.frame_id;
            ref["original_step"] = image.step;
            ref["original_bigendian"] = bool(image.is_bigendian);
            return ref;
        }
        void prepare(const Json::Value &gripper_calibration = {}) {
            discard_batches();
            media_workers_.clear();
            videos_.clear();
            for (size_t i = 0; i < topics_.size(); ++i) {
                if (!media_topic(topics_[i])) continue;
                videos_.emplace(i, nullptr);
                media_workers_.emplace(i, std::make_unique<MediaWorker>(media_completed_));
            }
            {
                std::lock_guard<std::mutex> lock(state_mu_);
                media_metadata_ = Json::Value(Json::objectValue);
                media_metadata_dirty_ = false;
            }
            int64_t request_wall;
            {
                std::lock_guard<std::mutex> state_lock(state_mu_);
                request_wall = start_request_wall_;
            }
            time_t sec = request_wall / 1000000000LL;
            tm t{};
            sec += 8 * 3600;
            gmtime_r(&sec, &t);
            char name[32];
            strftime(name, sizeof(name), "%Y%m%d%H%M%S", &t);
            std::string created_episode = name;
            fs::path created_path = root_ / created_episode;
            for (int suffix = 2; !fs::create_directory(created_path); ++suffix) {
                created_episode = std::string(name) + "_" + std::to_string(suffix);
                created_path = root_ / created_episode;
            }
            {
                std::lock_guard<std::mutex> state_lock(state_mu_);
                episode_ = created_episode;
                path_ = created_path;
            }
            fs::create_directory(path_ / "config");
            if (gripper_calibration.isObject())
                atomic_write(path_ / "config" / "gripper_calibration.json", json_text(gripper_calibration));
            if (video_enabled()) fs::create_directory(path_ / "videos");
            atomic_write(path_ / "config" / "runtime_parameters.json", json_text(runtime_parameters_));
            fs::path base = BXI_MOD_ROOT;
            const std::vector<std::pair<fs::path, std::string> > sources = {
                {config_path_, "recording.yaml"},
                {base / "mod.yaml", "mod.yaml"},
                {base / "sqlite.yaml", "sqlite.yaml"},
                {base / "assets/elf3-dof31.urdf", "elf3-dof31.urdf"},
                {"/opt/bxi/robot_config.yaml", "robot_config.yaml"},
                {"/etc/bxi/cameras.yaml", "cameras.yaml"},
                {"/opt/bxi/bxi_rl_controller_ros2_example/share/bxi_depth_camera/config/default.yaml", "camera-default.yaml"},
                {"/opt/bxi/bxi_ros2_pkg/share/communication/msg/ActuatorStates.msg",
                 "ActuatorStates.msg"},
                {"/opt/bxi/bxi_ros2_pkg/share/communication/msg/ActuatorCmds.msg",
                 "ActuatorCmds.msg"},
                {"/opt/bxi/bxi_ros2_pkg/share/communication/msg/CANFDPacket.msg",
                 "CANFDPacket.msg"},
                {"/opt/bxi/bxi_ros2_pkg/share/communication/msg/CANFD.msg", "CANFD.msg"},
                {"/opt/ros/humble/share/sensor_msgs/msg/Image.msg", "Image.msg"},
                {"/opt/ros/humble/share/sensor_msgs/msg/CameraInfo.msg", "CameraInfo.msg"},
                {"/opt/ros/humble/share/sensor_msgs/msg/Imu.msg", "Imu.msg"},
            };
            std::vector<std::pair<std::string, bool> > snapshots;
            for (const auto &source : sources) {
                const bool present = fs::exists(source.first);
                if (present)
                    fs::copy_file(source.first, path_ / "config" / source.second);
                snapshots.emplace_back(source.first.string(), present);
            }
            {
                std::lock_guard<std::mutex> state_lock(state_mu_);
                snapshot_sources_ = std::move(snapshots);
            }
            save_in_progress_manifest();
            rosbag2_storage::StorageOptions opt;
            opt.uri = (path_ / "bag").string();
            opt.storage_id = "sqlite3";
            opt.max_bagfile_size = cfg_["split_bytes"].as<uint64_t>();
            opt.max_cache_size = 0;
            opt.storage_preset_profile = "resilient";
            opt.storage_config_uri = (fs::path(BXI_MOD_ROOT) / "sqlite.yaml").string();
            writer_ = std::make_unique<BatchWriter>();
            writer_->open(opt, rosbag2_cpp::ConverterOptions{});
            for (auto &t:topics_)
                if (!media_topic(t)) writer_->create_topic({t.name, t.type, "cdr", t.offered_qos});
            timing_.open(path_ / "timing.jsonl");
            timing_.exceptions(std::ios::failbit | std::ios::badbit);
            frames_.open(path_ / "frames.jsonl");
            frames_.exceptions(std::ios::failbit | std::ios::badbit);
            events_.open(path_ / "events.jsonl");
            events_.exceptions(std::ios::failbit | std::ios::badbit);
            Json::Value event(Json::objectValue);
            event["event"] = "start_request";
            event["monotonic_ns"] = Json::Int64(start_request_);
            event["wall_ns"] = Json::Int64(request_wall);
            event["manager_session"] = Json::Int64(start_session_);
            event["sequence"] = Json::Int64(start_sequence_);
            events_ << json_text(event) << '\n';
            events_.flush();
            index_ = 0;
            counts_.clear();
            stats_.clear();
            frame_count_ = valid_frame_count_ = 0;
            invalid_frame_reasons_.clear();
        }
        void write_start_event(int64_t start) {
            Json::Value event(Json::objectValue);
            event["event"] = "recording_start";
            event["monotonic_ns"] = Json::Int64(start);
            events_ << json_text(event) << '\n';
            events_.flush();
            save_in_progress_manifest();
        }
        struct PendingBatch {
            std::vector<Item> items;
            std::vector<Json::Value> media;
            std::vector<std::future<void>> encoders;
            std::exception_ptr error;
            size_t bytes = 0, numeric_bytes = 0;
        };
        size_t pending_batches() const { return pending_.size(); }
        bool batch_ready() const {
            if (pending_.empty()) return false;
            for (const auto &task : pending_.front()->encoders)
                if (task.wait_for(0s) != std::future_status::ready) return false;
            return true;
        }
        size_t retained_numeric_bytes() const {
            const auto bytes = writer_ ? writer_->pending_bytes() : 0;
            // Both sets are suffixes of the same submitted numeric stream.
            // Charge only buffered SQL payload not already owned by pending batches.
            return bytes > pending_numeric_bytes_ ? bytes - pending_numeric_bytes_ : 0;
        }
        void submit_batch(std::vector<Item> values) {
            auto owned = std::make_unique<PendingBatch>();
            owned->items = std::move(values);
            owned->media.resize(owned->items.size());
            for (const auto &item : owned->items) {
                owned->bytes += item.byte_size();
                if (!media_topic(topics_[item.topic])) owned->numeric_bytes += item.byte_size();
            }
            // Register ownership before any task can reference the batch.
            auto *batch = owned.get();
            pending_.push_back(std::move(owned));
            pending_numeric_bytes_ += batch->numeric_bytes;
            const auto &items = batch->items;
            auto &encoders = batch->encoders;
            auto &write_error = batch->error;
            try {
                std::vector<std::shared_ptr<const rosbag2_storage::SerializedBagMessage>> messages;
                messages.reserve(items.size());

                std::map<size_t, std::vector<size_t>> channels;
                for (size_t i = 0; i < items.size(); ++i)
                    if (media_topic(topics_[items[i].topic])) channels[items[i].topic].push_back(i);
                // Different cameras encode concurrently; each codec retains strict frame order.
                // The existing byte-bounded queue includes this in-flight batch.

                encoders.reserve(channels.size());

                for (const auto &channel : channels) {
                    encoders.push_back(media_workers_.at(channel.first)->submit(
                        [this, batch, indices = channel.second] {
                            for (auto i : indices) batch->media[i] = write_media(batch->items[i]);
                        }));
                }
                // Numeric bag writes can overlap independent video encoders.
                for (const auto &item : items) {
                    if (media_topic(topics_[item.topic])) continue;
                    std::shared_ptr<const rclcpp::SerializedMessage> data = item.data;
                    auto message = std::make_shared<rosbag2_storage::SerializedBagMessage>();
                    message->topic_name = topics_[item.topic].name;
                    message->time_stamp = item.wall;
                    // Keep cached CameraInfo and source buffers owned by their items.
                    message->serialized_data = std::shared_ptr<rcutils_uint8_array_t>(
                        new rcutils_uint8_array_t(data->get_rcl_serialized_message()),
                        [data](rcutils_uint8_array_t *buffer) { delete buffer; });
                    messages.push_back(std::move(message));
                }
                if (video_enabled()) writer_->buffer_batch(messages);
                else if (!messages.empty()) writer_->write_batch(messages);
            } catch (...) { write_error = std::current_exception(); }
        }
        static void join_batch(PendingBatch &batch) noexcept {
            for (auto &task : batch.encoders) {
                if (!task.valid()) continue;
                try { task.get(); }
                catch (...) { if (!batch.error) batch.error = std::current_exception(); }
            }
        }
        void discard_batches() noexcept {
            for (auto &batch : pending_) join_batch(*batch);
            pending_.clear(); pending_numeric_bytes_ = 0;
        }
        size_t finish_batch() {
            auto batch = std::move(pending_.front()); pending_.pop_front();
            pending_numeric_bytes_ -= batch->numeric_bytes;
            join_batch(*batch);
            if (batch->error) std::rethrow_exception(batch->error);
            const auto &items = batch->items;
            const auto &media = batch->media;
            bool metadata_dirty;
            {
                std::lock_guard<std::mutex> lock(state_mu_);
                metadata_dirty = media_metadata_dirty_;
                media_metadata_dirty_ = false;
            }
            if (metadata_dirty) save_in_progress_manifest();
            for (size_t i = 0; i < items.size(); ++i) write_index(items[i], media[i]);
            // Publish a consistent worker snapshot; never read worker counters
            // directly from the ROS status thread.
            auto summary = frame_quality();
            std::lock_guard<std::mutex> lock(state_mu_);
            frame_quality_ = std::move(summary);
            return batch->bytes;
        }
        void write_batch(const std::vector<Item> &items) {
            submit_batch(items);
            while (pending_batches()) finish_batch();
        }
        void write(Item &item) { write_batch({item}); }
        void write_index(const Item &item, const Json::Value &media = Json::Value()) {
            Json::Value line(Json::objectValue);
            line["write_index"] = Json::UInt64(index_);
            line["topic"] = topics_[item.topic].name;
            line["topic_sequence"] = Json::UInt64(counts_[item.topic]);
            if (item.valid) line["source_stamp_ns"] = Json::Int64(item.source);
            else line["source_stamp_ns"] = Json::Value();
            line["source_clock"] = topics_[item.topic].key == "controller" ? "json_stamp_unverified" : "header_unverified";
            line["receive_wall_ns"] = Json::Int64(item.wall);
            line["receive_monotonic_ns"] = Json::Int64(item.monotonic);
            line["timestamp_valid"] = item.valid;
            line["role"] = item.role;
            line["storage"] = media.isNull() ? "bag" : "video";
            if (!media.isNull()) line["media"] = media;
            timing_ << json_text(line) << '\n';
            const auto written_index = index_;
            ++index_;
            ++counts_[item.topic];
            auto &stat = stats_[item.topic];
            ++stat.written;
            if (!item.valid)
                ++stat.invalid;
            if (item.valid && stat.last_source && item.source < stat.last_source)
                ++stat.backwards;
            if (item.valid)
                stat.last_source = item.source;
            if (item.role == "sample") {
                ++stat.samples;
                if (!stat.first)
                    stat.first = item.monotonic;
                if (stat.last)
                    stat.max_gap = std::max(stat.max_gap, item.monotonic - stat.last);
                stat.last = item.monotonic;
            }
            if (item.role == "sample" || topics_[item.topic].key == "joints")
                update_frames(item, written_index);
        }
        void update_frames(const Item &item, uint64_t written_index) {
            const auto &key = topics_[item.topic].key;
            if (key == "joints") {
                if (item.feedback) item.feedback->write_index = written_index;
                return;
            }
            if (key != "commands") return;
            communication::msg::ActuatorCmds command;
            rclcpp::Serialization<communication::msg::ActuatorCmds> serializer;
            serializer.deserialize_message(item.data.get(), &command);
            Json::Value frame(Json::objectValue);
            frame["frame_index"] = Json::UInt64(frame_count_);
            frame["command_write_index"] = Json::UInt64(written_index);
            frame["command_source_stamp_ns"] = item.valid ? Json::Value(Json::Int64(item.source)) : Json::Value();
            frame["command_source_clock_assumed"] = cfg_["frame_command_clock"].as<std::string>();
            frame["feedback_receive_wall_cutoff_ns"] = item.valid ? Json::Value(Json::Int64(item.source)) : Json::Value();
            frame["command_receive_wall_ns"] = Json::Int64(item.wall);
            frame["command_transport_delay_ns"] = item.valid ? Json::Value(Json::Int64(item.wall - item.source)) : Json::Value();
            frame["command_receive_monotonic_ns"] = Json::Int64(item.monotonic);
            frame["joint_names"] = Json::Value(Json::arrayValue);
            frame["q_target"] = Json::Value(Json::arrayValue);
            Json::Value q(Json::arrayValue);
            std::string invalid = item.pair_reason;
            if (command.actuators_name.empty() || command.actuators_name.size() != command.pos.size())
                invalid = "invalid_command_layout";
            std::unordered_set<std::string> names;
            for (const auto &name : command.actuators_name) {
                frame["joint_names"].append(name);
                if (!names.insert(name).second) invalid = "invalid_command_layout";
            }
            for (float position : command.pos) {
                if (!std::isfinite(position)) invalid = "invalid_command_position";
                frame["q_target"].append(std::isfinite(position) ? Json::Value(position) : Json::Value());
            }
            if (!item.feedback || !item.feedback->write_index) {
                if (invalid.empty()) invalid = "missing_feedback";
                frame["feedback_write_index"] = Json::Value();
                frame["feedback_source_stamp_ns"] = Json::Value();
                frame["feedback_receive_wall_ns"] = Json::Value();
                frame["feedback_receive_monotonic_ns"] = Json::Value();
                frame["feedback_age_ns"] = Json::Value();
                frame["feedback_to_command_receive_ns"] = Json::Value();
            } else {
                const auto &feedback = *item.feedback;
                const auto age = item.source - feedback.wall;
                frame["feedback_write_index"] = Json::UInt64(*feedback.write_index);
                frame["feedback_source_stamp_ns"] = feedback.source_valid ? Json::Value(Json::Int64(feedback.source)) : Json::Value();
                frame["feedback_receive_wall_ns"] = Json::Int64(feedback.wall);
                frame["feedback_receive_monotonic_ns"] = Json::Int64(feedback.monotonic);
                frame["feedback_age_ns"] = Json::Int64(age);
                frame["feedback_to_command_receive_ns"] = Json::Int64(item.monotonic - feedback.monotonic);
                if (invalid.empty() && (age < 0 || age > int64_t(cfg_["frame_feedback_max_age_s"].as<double>() * 1e9)))
                    invalid = "stale_feedback";
                if (invalid.empty()) {
                    for (const auto &name : command.actuators_name) {
                        auto found = feedback.positions.find(name);
                        if (found == feedback.positions.end()) { invalid = "missing_joint"; break; }
                        q.append(found->second);
                    }
                }
            }
            frame["valid"] = invalid.empty();
            frame["reason"] = invalid;
            frame["q"] = invalid.empty() ? q : Json::Value();
            frames_ << json_text(frame) << '\n';
            ++frame_count_;
            if (invalid.empty()) ++valid_frame_count_;
            else ++invalid_frame_reasons_[invalid];
        }
        Json::Value frame_quality() const {
            Json::Value value(Json::objectValue);
            value["scope"] = "joint_command_pairing";
            value["frames"] = Json::UInt64(frame_count_);
            value["valid_frames"] = Json::UInt64(valid_frame_count_);
            value["invalid_frames"] = Json::UInt64(frame_count_ - valid_frame_count_);
            value["invalid_reasons"] = Json::Value(Json::objectValue);
            for (const auto &entry : invalid_frame_reasons_)
                value["invalid_reasons"][entry.first] = Json::UInt64(entry.second);
            return value;
        }
        void finalize() {
            try { while (pending_batches()) finish_batch(); }
            catch (const std::exception &e) {
                discard_batches();
                std::lock_guard<std::mutex> lock(state_mu_);
                if (reason_.empty()) reason_ = std::string("write_error: ") + e.what();
            }
            std::string final_reason, final_manifest;
            int64_t final_stop, final_stop_request, final_stop_session,
                    final_stop_sequence;
            size_t final_peak;
            std::map<size_t, uint64_t> received;
            FeedbackObservation observed;
            {
                std::lock_guard<std::mutex> state_lock(state_mu_);
                final_reason = reason_;
                observed = feedback_observed_;
                final_stop = stop_ns_;
                final_stop_request = stop_request_;
                final_stop_session = stop_session_;
                final_stop_sequence = stop_sequence_;
                final_manifest = manifest(final_reason.empty()?"complete":"incomplete",
                                          final_reason);
            }
            {
                std::lock_guard<std::mutex> queue_lock(mu_);
                final_peak = peak_bytes_;
                received = received_counts_;
            }
            if (final_reason.empty()) {
                for (size_t i = 0; i < topics_.size(); ++i) {
                    if (topics_[i].required && stats_[i].written == 0) {
                        final_reason = "missing_episode_" + topics_[i].key;
                        break;
                    }
                }
            }
            auto fail = [&](const std::exception &e) {
                            if (final_reason.empty())
                                final_reason = std::string("write_error: ") + e.what();
                        };
            try {
                if (writer_)
                    writer_->close();
            }
            catch (const std::exception &e) {
                fail(e);
            }
            writer_.reset();
            media_workers_.clear();
            for (auto &entry : videos_) {
                try {
                    if (!entry.second) continue;
                    entry.second->close();
                    std::lock_guard<std::mutex> lock(state_mu_);
                    auto &info = media_metadata_[topics_[entry.first].name];
                    info["frames"] = Json::UInt64(entry.second->count());
                    info["finalized"] = true;
                } catch (const std::exception &e) { fail(e); }
            }
            videos_.clear();
            try {
                if (events_.is_open()) {
                    Json::Value event(Json::objectValue);
                    if (final_stop_request) {
                        event["event"] = "stop_request";
                        event["monotonic_ns"] = Json::Int64(final_stop_request);
                        event["manager_session"] = Json::Int64(final_stop_session);
                        event["sequence"] = Json::Int64(final_stop_sequence);
                        events_ << json_text(event) << '\n';
                    }
                    event = Json::Value(Json::objectValue);
                    event["event"] = "stop";
                    event["monotonic_ns"] = Json::Int64(final_stop);
                    event["reason"] = final_reason;
                    events_ << json_text(event) << '\n';
                    events_.flush();
                    events_.close();
                }
            }
            catch (const std::exception &e) {
                fail(e);
                events_.exceptions(std::ios::goodbit);
                events_.close();
            }
            try {
                if (timing_.is_open()) {
                    timing_.flush();
                    timing_.close();
                }
            }
            catch (const std::exception &e) {
                fail(e);
                timing_.exceptions(std::ios::goodbit);
                timing_.close();
            }
            try {
                if (frames_.is_open()) { frames_.flush(); frames_.close(); }
            } catch (const std::exception &e) {
                fail(e);
                frames_.exceptions(std::ios::goodbit);
                frames_.close();
            }
            {
                std::lock_guard<std::mutex> state_lock(state_mu_);
                reason_ = final_reason;
                final_manifest = manifest(final_reason.empty() ? "complete" : "incomplete",
                                          final_reason);
            }
            if (path_.empty())
                return;
            Json::Value quality(Json::objectValue);
            quality["status"] = final_reason.empty() ? "complete" : "incomplete";
            quality["reason"] = final_reason;
            quality["messages"] = Json::UInt64(index_);
            quality["media"] = media_metadata_;
            quality["overflow_policy"] = "stop and mark incomplete; never silently drop encoder frames";
            quality["frames"] = Json::UInt64(frame_count_);
            quality["valid_frames"] = Json::UInt64(valid_frame_count_);
            quality["frame_quality"] = frame_quality();
            Json::Value feedback(Json::objectValue);
            feedback["callback_count"] = Json::UInt64(observed.count);
            const double feedback_duration = (observed.last - observed.first) / 1e9;
            feedback["callback_hz"] = feedback_duration > 0 ? (observed.count - 1) / feedback_duration : 0;
            feedback["max_gap_ns"] = Json::Int64(observed.max_gap);
            feedback["note"] = "subscriber callback frequency; may include repeated hardware samples";
            quality["feedback_observed"] = feedback;
            quality["peak_queue_bytes"] = Json::UInt64(final_peak);
            quality["topics"] = Json::Value(Json::objectValue);
            for (size_t i = 0; i < topics_.size(); ++i) {
                const auto &stat = stats_[i];
                const double duration = (stat.last - stat.first) / 1e9;
                Json::Value item(Json::objectValue);
                item["count_semantics"] = topics_[i].key == "joints" ? "selected_feedback" : "recorded_stream";
                item["received"] = Json::UInt64(received[i]);
                item["written"] = Json::UInt64(stat.written);
                item["receive_hz"] = duration > 0 ? (stat.samples - 1) / duration : 0;
                item["max_gap_ns"] = Json::Int64(stat.max_gap);
                item["invalid_source_stamp"] = Json::UInt64(stat.invalid);
                item["source_backwards"] = Json::UInt64(stat.backwards);
                quality["topics"][topics_[i].name] = item;
            }
            atomic_write(path_ / "quality.json", json_text(quality));
            for (auto &e:fs::recursive_directory_iterator(path_))
                if (e.is_regular_file())
                    sync_file(e.path());
            atomic_write(path_ / "manifest.json", final_manifest);
            sync_file(path_ / "manifest.json");
            sync_file(path_ / "bag");
            sync_file(path_ / "config");
            if (video_enabled()) sync_file(path_ / "videos");
            sync_file(path_);
            sync_file(root_);
        }

        fs::path config_path_, root_, path_;
        YAML::Node cfg_;
        std::vector<Topic> topics_;
        std::string reason_, episode_;
        FeedbackObservation feedback_observed_;
        std::vector<std::string> joint_names_;
        std::vector<std::pair<std::string, bool> > snapshot_sources_;
        Json::Value runtime_parameters_{Json::objectValue};
        int64_t start_session_ = 0, start_sequence_ = 0, stop_session_ = 0, stop_sequence_ = 0;
        int64_t start_request_ = 0, start_request_wall_ = 0, stop_request_ = 0, stop_request_wall_ =
            0;
        int64_t start_ns_ = 0, stop_ns_ = 0;
        std::mutex state_mu_;
        std::mutex mu_;
        size_t peak_bytes_ = 0;
        std::unique_ptr<BatchWriter> writer_;
        bool video_enabled_ = false, media_metadata_dirty_ = false;
        recording_video::Config video_config_;
        std::map<size_t, std::unique_ptr<recording_video::Writer>> videos_;
        std::map<size_t, std::unique_ptr<MediaWorker>> media_workers_;
        std::function<void()> media_completed_;
        std::deque<std::unique_ptr<PendingBatch>> pending_;
        size_t pending_numeric_bytes_ = 0;
        Json::Value media_metadata_{Json::objectValue};
        Json::Value frame_quality_;
        std::map<std::string, uint64_t> invalid_frame_reasons_;
        std::ofstream timing_, events_, frames_;
        uint64_t index_ = 0, frame_count_ = 0, valid_frame_count_ = 0;
        std::map<size_t, uint64_t> counts_, received_counts_;
        std::map<size_t, Stats> stats_;
};

class Recorder : public rclcpp::Node, private EpisodeStorage {
#ifdef BXI_RECORDER_WORK_TEST
    friend class RecorderWorkTest;
#endif
    public:
        explicit Recorder(const fs::path &config) : Node("raw_recorder"), EpisodeStorage(config) {
            root_ = cfg_["root"].as<std::string>();
            queue_limit_ = cfg_["queue_bytes"].as<uint64_t>();
            min_free_ = cfg_["minimum_free_bytes"].as<uint64_t>();
            batch_limit_ = cfg_["batch_bytes"].as<uint64_t>();
            batch_delay_ = std::chrono::milliseconds(cfg_["batch_delay_ms"].as<int>());
            feedback_history_.set_retention(int64_t((cfg_["frame_feedback_max_age_s"].as<double>() +
                cfg_["frame_command_max_receive_delay_s"].as<double>()) * 1e9));
            check_storage();
            add<sensor_msgs::msg::Image>("color");
            add<sensor_msgs::msg::Image>("depth");
            add<sensor_msgs::msg::CameraInfo>("color_info");
            add<sensor_msgs::msg::CameraInfo>("depth_info");
            add<sensor_msgs::msg::Image>("right_color");
            add<sensor_msgs::msg::Image>("right_depth");
            add<sensor_msgs::msg::CameraInfo>("right_color_info");
            add<sensor_msgs::msg::CameraInfo>("right_depth_info");
            add<sensor_msgs::msg::Image>("left_color");
            add<sensor_msgs::msg::Image>("left_depth");
            add<sensor_msgs::msg::CameraInfo>("left_color_info");
            add<sensor_msgs::msg::CameraInfo>("left_depth_info");
            add<communication::msg::ActuatorStates>("joints");
            add<communication::msg::ActuatorCmds>("commands");
            add<communication::msg::CANFDPacket>("can_rx");
            add<communication::msg::CANFDPacket>("can_tx");
            add<sensor_msgs::msg::Imu>("imu");
            add<String>("controller");
            status_ = create_publisher<String>("/pico_clutch/recording/status", rclcpp::QoS(
                                                   1).reliable().transient_local());
            request_ = create_subscription<String>("/pico_clutch/recording/request", 10, [this](
                                                       String::ConstSharedPtr m){
            on_request(m->data);
        });
            input_ = create_subscription<String>("/pico_clutch/recording/input", 10, [this](
                                                     String::ConstSharedPtr m){
            on_input(m->data);
        });
            gripper_calibration_sub_ = create_subscription<String>(
                "/pico_clutch/recording/gripper_calibration",
                rclcpp::QoS(1).reliable().transient_local(),
                [this](String::ConstSharedPtr m) { on_gripper_calibration(m->data); });
            parameters_ = std::make_shared<rclcpp::AsyncParametersClient>(this, "/depth_camera_manager");
            media_completed_ = [this] {
                std::lock_guard<std::mutex> lock(mu_);
                cv_.notify_one();
            };
            worker_ = std::thread(&Recorder::work, this);
            timer_ = create_wall_timer(200ms, [this] {
            tick();
        });
        }
        ~Recorder() override {
            {
                std::lock_guard<std::mutex> state_lock(state_mu_);
                std::lock_guard<std::mutex> l(mu_);
                if (state_ == "RECORDING" || state_ == "STARTING") {
                    stop_ns_ = mono();
                    reason_ = "mod_shutdown";
                    state_ = "FINALIZING";
                    finish_ = true;
                }
                quit_ = true;
                cv_.notify_one();
            }
            if (worker_.joinable())
                worker_.join();
            media_workers_.clear(); // Completion callbacks refer to this node's CV.
            if (lock_fd_ >= 0)
                ::close(lock_fd_);
        }
    private:
        template<class T> void add(const std::string &key) {
            auto n = cfg_["topics"][key];
            Topic t{key, get_node_topics_interface()->resolve_topic_name(
                        n["name"].as<std::string>()), rosidl_generator_traits::name<T>(),
                    n["required"].as<bool>(), 0, false, ""};
            size_t i = topics_.size();
            topics_.push_back(t);
            if (key == "joints") joint_topic_ = i;
            auto sub = create_subscription<T>(t.name, rclcpp::SensorDataQoS().keep_last(16), [this,
                                                                                              i](
                                                  typename T::ConstSharedPtr m){
            receive<T>(i, m);
        });
            subscriptions_.push_back(sub);
        }
        template<class T> int64_t source_stamp(const T &m) {
            return stamp(m.header.stamp);
        }
        int64_t source_stamp(const String &message) {
            try {
                const auto value = parse_json(message.data);
                if (value["stamp_ns"].isInt64()) return value["stamp_ns"].asInt64();
                const auto stamp_value = value["stamp"];
                if (stamp_value.isInt64()) return stamp_value.asInt64();
                if (stamp_value["sec"].isInt64() && stamp_value["nanosec"].isUInt() &&
                    stamp_value["nanosec"].asUInt() < 1000000000U)
                    return stamp_value["sec"].asInt64() * 1000000000LL + stamp_value["nanosec"].asInt64();
            } catch (const std::exception &) {}
            return 0;
        }
        template<class T> bool accepted(size_t, const T &) {
            return true;
        }
        bool accepted(size_t, const sensor_msgs::msg::CameraInfo &m) {
            return m.width > 0 && m.height > 0 && m.k[0] > 0;
        }
        bool accepted(size_t i, const communication::msg::CANFDPacket &m) {
            auto g = cfg_["grippers"];
            int b = m.bus;
            if (b != g["left_bus"].as<int>() && b != g["right_bus"].as<int>())
                return false;
            auto &f = m.frame;
            if (f.can_id > 0x7ff || f.len != 8)
                return false;
            if (topics_[i].key == "can_rx") {
                if (f.can_id != g["master_id"].as<unsigned>() || f.data[0] !=
                    g["can_id"].as<unsigned>())
                    return false;
                rx_[b] = mono();
            }
            else {
                if (f.can_id != g["can_id"].as<unsigned>())
                    return false;
                const bool special = std::all_of(f.data.begin(), f.data.begin() + 7,
                                                 [](uint8_t byte) { return byte == 0xff; });
                if (special && f.data[7] != 0xfc && f.data[7] != 0xfd) return false;
                if (!special) tx_[b] = true;
            }
            return true;
        }
        template<class T> void capture_joint_names(const T &) {
        }
        void capture_joint_names(const communication::msg::ActuatorStates &m) {
            if (joint_names_ != m.name) joint_names_ = m.name;
        }
        template<class T> void receive(size_t i, typename T::ConstSharedPtr message) {
            const T &m = *message;
            const auto mn = mono(), wn = wall();
            std::lock_guard<std::mutex> state_lock(state_mu_);
            if (state_ == "RECORDING" &&
                std::llabs((wn - mn) - wall_offset_) > int64_t(cfg_["wall_jump_tolerance_s"].as<double>() * 1e9)) {
                finish("wall_clock_jump");
                return;
            }
            if (!accepted(i, m))
                return;
            Topic &t = topics_[i];
            capture_joint_names(m);
            t.last = mn;
            t.observed = true;
            bool context = t.type == "sensor_msgs/msg/CameraInfo";
            auto src = source_stamp(m);
            if constexpr (std::is_same_v<T, communication::msg::ActuatorStates>) {
                feedback_history_.add(message, src, wn, mn, src > 0);
                if (state_ == "RECORDING") {
                    ++feedback_observed_.count;
                    if (!feedback_observed_.first) feedback_observed_.first = mn;
                    if (feedback_observed_.last) feedback_observed_.max_gap =
                        std::max(feedback_observed_.max_gap, mn - feedback_observed_.last);
                    feedback_observed_.last = mn;
                }
                return;
            }
            if (state_ != "RECORDING" && !context)
                return;
            Item item{i, nullptr, src, wn, mn, src > 0, context?"context":"sample"};
            set_payload<T>(item, message);
            if constexpr (std::is_same_v<T, communication::msg::ActuatorCmds>) {
                if (cfg_["frame_command_clock"].as<std::string>() != "system") {
                    item.pair_reason = "command_clock_unconfirmed";
                } else {
                    item.feedback = feedback_history_.choose(src, wn, mn,
                        int64_t(cfg_["frame_feedback_max_age_s"].as<double>() * 1e9),
                        int64_t(cfg_["frame_command_max_receive_delay_s"].as<double>() * 1e9),
                        item.pair_reason);
                }
                if (item.feedback && !item.feedback->queued) {
                    auto selected = item.feedback;
                    selected->data = std::make_shared<rclcpp::SerializedMessage>();
                    rclcpp::Serialization<communication::msg::ActuatorStates> feedback_serializer;
                    feedback_serializer.serialize_message(selected->message.get(), selected->data.get());
                    Item feedback_item{joint_topic_, selected->data, selected->source, selected->wall,
                                       selected->monotonic, selected->source_valid,
                                       selected->monotonic < start_ns_ ? "context" : "sample"};
                    feedback_item.feedback = selected;
                    enqueue(std::move(feedback_item));
                    selected->queued = true;
                }
                if (state_ != "RECORDING") return;
            }
            if (context)
                context_[i] = item;
            if (state_ == "RECORDING") {
                item.role = "sample";
                enqueue(std::move(item));
            }
        }
        void enqueue(Item item) {
            std::lock_guard<std::mutex> l(mu_);
            if (!item.start_event) ++received_counts_[item.topic];
            auto bytes = item.byte_size();
            if (write_failed_ || queued_bytes_ + bytes > queue_limit_) {
                reason_ = write_failed_ ? "write_error" : "queue_overflow";
                stop_ns_ = mono();
                state_ = "FINALIZING";
                finish_ = true;
                cv_.notify_one();
                return;
            }
            queued_bytes_ += bytes;
            peak_bytes_ = std::max(peak_bytes_, queued_bytes_);
            queue_.push_back(std::move(item));
            cv_.notify_one();
        }
        void check_storage() {
            if (lock_fd_ >= 0)
                return;
            try {
                fs::create_directories(root_);
                int fd = ::open((root_ / ".raw_recorder.lock").c_str(), O_CREAT | O_RDWR, 0644);
                if (fd < 0)
                    throw std::runtime_error("cannot open recording root lock");
                if (flock(fd, LOCK_EX | LOCK_NB)) {
                    ::close(fd);
                    throw std::runtime_error("recording root already locked");
                }
                lock_fd_ = fd;
                recover();
                storage_error_.clear();
            }
            catch (const std::exception &e) {
                if (lock_fd_ >= 0) {
                    ::close(lock_fd_);
                    lock_fd_ = -1;
                }
                auto error = std::string("storage_unavailable: ") + e.what();
                if (storage_error_ != error)
                    RCLCPP_ERROR(get_logger(), "%s", error.c_str());
                storage_error_ = error;
            }
        }
        std::string readiness(int64_t now) {
            if (lock_fd_ < 0)
                return storage_error_;
            if (!input_valid_ || now - input_ns_ > int64_t(cfg_["input_timeout_s"].as<double>() *
                                                           1e9))
                return "teleop_not_ready";
            if (!active_gripper_calibration_.isObject())
                return "missing_gripper_calibration";
            for (auto &t:topics_) if (t.required) {
                    if (!t.observed)
                        return "missing_" + t.key;
                    if (t.type == "sensor_msgs/msg/CameraInfo" || t.key == "can_rx" ||
                        t.key == "can_tx")
                        continue;
                    // Controller snapshots may skip publication while control is busy.
                    // They are recorded as context, not used as a heartbeat.
                    if (t.key == "controller") continue;
                    double timeout = cfg_["stream_timeout_s"].as<double>();
                    if (now - t.last > int64_t(timeout * 1e9))
                        return "stale_" + t.key;
                }
            auto g = cfg_["grippers"];
            for (const char *side:{"left_bus", "right_bus"}) {
                int b = g[side].as<int>();
                if (cfg_["topics"]["can_rx"]["required"].as<bool>() && (!rx_.count(b) || now -
                                                                        rx_[b] > int64_t(
                                                                            cfg_["gripper_timeout_s"
                                                                            ].as<double>() * 1e9)))
                    return std::string("stale_gripper_") + side;
                if (cfg_["topics"]["can_tx"]["required"].as<bool>() && !tx_[b])
                    return std::string("missing_gripper_command_") + side;
            }
            try {
                if (fs::space(root_).available < min_free_)
                    return "low_disk_space";
            }
            catch (const std::exception &) {
                return "storage_unavailable";
            }
            return "";
        }
        void on_gripper_calibration(const std::string &s) {
            try {
                auto calibration = parse_json(s);
                if (!calibration.isNull() && !calibration.isObject())
                    throw std::runtime_error("expected gripper calibration object or null");
                std::lock_guard<std::mutex> state_lock(state_mu_);
                if ((state_ == "STARTING" || state_ == "RECORDING") &&
                    calibration != episode_gripper_calibration_)
                    finish("gripper_calibration_changed");
                active_gripper_calibration_ = std::move(calibration);
            }
            catch (const std::exception &e) {
                RCLCPP_WARN(get_logger(), "invalid gripper calibration: %s", e.what());
            }
        }
        void on_input(const std::string &s) {
            std::lock_guard<std::mutex> state_lock(state_mu_);
            try {
                const auto value = parse_json(s);
                if (!value["valid"].isBool() || !value["manager_session"].isInt64()) return;
                input_ns_ = mono();
                input_valid_ = value["valid"].asBool();
                input_session_ = value["manager_session"].asInt64();
            }
            catch (const std::exception &) {}
        }
        void on_request(const std::string &s) {
            std::lock_guard<std::mutex> state_lock(state_mu_);
            try {
                const auto value = parse_json(s);
                if (value["schema_version"].asInt() != 1 || !value["manager_session"].isInt64() ||
                    !value["sequence"].isInt64() || !value["requested_monotonic_ns"].isInt64())
                    throw std::runtime_error("invalid request fields");
                auto session = value["manager_session"].asInt64();
                auto seq = value["sequence"].asInt64();
                auto requested = value["requested_monotonic_ns"].asInt64();
                auto now = mono();
                const auto decision = decide_request(state_, session, seq, requested, now,
                    int64_t(cfg_["request_max_age_s"].as<double>() * 1e9), last_session_, last_seq_);
                if (decision == RequestDecision::duplicate) return;
                last_request_result_ = "accepted";
                if (decision == RequestDecision::busy) {
                    last_request_result_ = "busy";
                    publish();
                    return;
                }
                if (decision == RequestDecision::missing) {
                    last_request_result_ = "control_event_missing";
                    if (state_ == "RECORDING") finish("control_event_missing");
                    else {
                        state_ = "ERROR";
                        reason_ = "control_event_missing";
                    }
                    publish();
                    return;
                }
                if (decision == RequestDecision::stale) {
                    last_request_result_ = "stale_request";
                    publish();
                    return;
                }
                if (state_ == "RECORDING") {
                    stop_request_ = requested;
                    stop_request_wall_ = wall();
                    stop_session_ = session;
                    stop_sequence_ = seq;
                    finish("");
                    publish();
                    return;
                }
                if (lock_fd_ < 0)
                    check_storage();
                auto why = readiness(now);
                if (!why.empty()) {
                    state_ = "ERROR";
                    reason_ = why;
                    last_request_result_ = why;
                    publish();
                    return;
                }
                episode_gripper_calibration_ = active_gripper_calibration_;
                state_ = "STARTING";
                feedback_observed_ = {};
                frame_quality_ = Json::Value();
                media_metadata_ = Json::Value(Json::objectValue);
                reason_.clear();
                start_request_ = requested;
                start_session_ = session;
                start_sequence_ = seq;
                stop_session_ = stop_sequence_ = 0;
                start_request_wall_ = wall();
                stop_request_ = 0;
                stop_request_wall_ = 0;
                start_ns_ = stop_ns_ = 0;
                episode_.clear();
                path_.clear();
                peak_bytes_ = 0;
                received_counts_.clear();
                for (auto &topic : topics_) {
                    YAML::Node profiles(YAML::NodeType::Sequence);
                    for (const auto &info : get_publishers_info_by_topic(topic.name))
                        profiles.push_back(rosbag2_transport::Rosbag2QoS(info.qos_profile()));
                    YAML::Emitter emitter;
                    emitter << profiles;
                    topic.offered_qos = emitter.c_str();
                }
                input_start_session_ = session;
                saved_until_ = 0;
                {
                    std::lock_guard<std::mutex> l(mu_);
                    start_job_ = true;
                    cv_.notify_one();
                }
                publish();
            }
            catch (const std::exception &e) {
                RCLCPP_WARN(get_logger(), "invalid recording request: %s", e.what());
            }
        }
        void finish(const std::string &why) {
            std::lock_guard<std::mutex> l(mu_);
            if (state_ != "RECORDING" && state_ != "STARTING")
                return;
            stop_ns_ = mono();
            reason_ = why;
            state_ = "FINALIZING";
            finish_ = true;
            cv_.notify_one();
        }
        void tick() {
            std::lock_guard<std::mutex> state_lock(state_mu_);
            bool ready = false, done = false;
            std::string error;
            {
                std::lock_guard<std::mutex> l(mu_);
                ready = worker_ready_;
                worker_ready_ = false;
                done = worker_done_;
                worker_done_ = false;
                error = worker_error_;
                worker_error_.clear();
            }
            if (!error.empty()) {
                if (state_ == "RECORDING" || state_ == "STARTING")
                    finish("write_error: " + error);
                else
                    reason_ = "write_error: " + error;
            }
            if (ready && state_ == "STARTING") {
                auto why = readiness(mono());
                if (!why.empty() || input_start_session_ != input_session_)
                    finish(why.empty()?"manager_session_changed":why);
                else {
                    start_ns_ = mono();
                    wall_offset_ = wall() - start_ns_;
                    state_ = "RECORDING";
                    feedback_history_.begin_episode(start_ns_);
                    feedback_observed_ = {};
                    enqueue(Item{0, nullptr, 0, 0, start_ns_, false, "", true});
                    for (auto &v:context_) {
                        if (state_ != "RECORDING") break;
                        enqueue(v.second);
                    }
                    publish();
                }
            }
            if (done) {
                state_ = reason_.empty()?"IDLE":"ERROR";
                if (reason_.empty())
                    saved_until_ = mono() + 3000000000LL;
                publish();
            }
            if (state_ == "RECORDING") {
                auto why = readiness(mono());
                if (input_start_session_ != input_session_)
                    why = "manager_session_changed";
                if (std::llabs((wall() - mono()) - wall_offset_) > int64_t(
                        cfg_["wall_jump_tolerance_s"].as<double>() * 1e9))
                    why = "wall_clock_jump";
                if (!why.empty()) {
                    finish(why);
                    publish();
                }
            }
            publish();
        }
        void publish() {
            const auto now = mono();
            const auto why = state_ == "IDLE" ? readiness(now) : reason_;
            Json::Value value(Json::objectValue);
            value["schema_version"] = 1;
            value["recorder_session"] = Json::Int64(session_);
            value["state"] = state_;
            value["ready"] = why.empty();
            value["saved"] = now < saved_until_;
            value["episode_id"] = episode_;
            value["path"] = path_.string();
            value["elapsed_sec"] = start_ns_ ? double((stop_ns_ ? stop_ns_ : now) - start_ns_) / 1e9 : 0;
            value["reason"] = why;
            value["frame_quality"] = frame_quality_;
            value["encoders"] = Json::Value(Json::objectValue);
            for (const auto &topic : topics_) {
                if (!media_metadata_.isMember(topic.name)) continue;
                const auto &media = media_metadata_[topic.name];
                auto &encoder = value["encoders"][topic.key];
                encoder["name"] = media["encoder"];
                encoder["fallback_reason"] = media["fallback_reason"];
            }
            value["last_manager_session"] = Json::Int64(last_session_);
            value["last_sequence"] = Json::Int64(last_seq_);
            value["last_request_result"] = last_request_result_;
            value["heartbeat_monotonic_ns"] = Json::Int64(now);
            String message;
            message.data = json_text(value);
            status_->publish(message);
        }
        void recover() {
            for (auto &entry:fs::directory_iterator(root_)) {
                if (!entry.is_directory())
                    continue;
                auto p = entry.path() / "manifest.json";
                if (!fs::exists(p))
                    continue;
                try {
                    std::ifstream f(p);
                    std::string content((std::istreambuf_iterator<char>(f)), {});
                    auto value = parse_json(content);
                    if (value["status"].asString() == "in_progress") {
                        value["status"] = "incomplete";
                        value["reason"] = "interrupted";
                        atomic_write(p, json_text(value));
                    }
                }
                catch (const std::exception &e) {
                    RCLCPP_WARN(get_logger(), "cannot inspect %s: %s", p.c_str(), e.what());
                }
            }
        }
        void capture_runtime_parameters() {
            Json::Value snapshot(Json::objectValue);
            snapshot["node"] = "/depth_camera_manager";
            try {
                if (!parameters_->wait_for_service(300ms))
                    throw std::runtime_error("parameter service unavailable");
                auto names = parameters_->list_parameters({}, 0);
                if (names.wait_for(350ms) != std::future_status::ready)
                    throw std::runtime_error("list_parameters timed out");
                auto values = parameters_->get_parameters(names.get().names);
                if (values.wait_for(350ms) != std::future_status::ready)
                    throw std::runtime_error("get_parameters timed out");
                snapshot["status"] = "captured";
                snapshot["values"] = Json::Value(Json::objectValue);
                for (const auto &parameter : values.get()) {
                    Json::Value entry(Json::objectValue);
                    entry["type"] = int(parameter.get_type());
                    entry["value"] = parameter.value_to_string();
                    snapshot["values"][parameter.get_name()] = entry;
                }
            } catch (const std::exception &e) {
                snapshot["status"] = "unavailable";
                snapshot["reason"] = e.what();
            }
            std::lock_guard<std::mutex> lock(state_mu_);
            runtime_parameters_ = std::move(snapshot);
        }
        void work() {
            // Sliding window, not a barrier: retire the oldest batch and replace
            // it immediately. All waiting and in-flight payload shares queue_limit_.
            constexpr size_t pipeline_depth = 4;
            for (;;) {
                std::unique_lock<std::mutex> lock(mu_);
                const auto ready = [this] {
                    return quit_ || start_job_ || finish_ ||
                        (!write_failed_ && (!queue_.empty() || batch_ready()));
                };
                if (writer_ && writer_->pending_bytes() && !write_failed_)
                    cv_.wait_until(lock, writer_->flush_deadline(), ready);
                else cv_.wait(lock, ready);
                if (start_job_) {
                    start_job_ = false; write_failed_ = false;
                    lock.unlock();
                    try {
                        capture_runtime_parameters();
                        prepare(episode_gripper_calibration_);
                        lock.lock(); worker_ready_ = true;
                    } catch (const std::exception &e) {
                        lock.lock(); worker_error_ = e.what();
                    }
                    continue;
                }
                if (!write_failed_ && !queue_.empty() && pending_batches() < pipeline_depth) {
                    if (queue_.front().start_event) {
                        auto start = queue_.front().monotonic; queue_.pop_front();
                        lock.unlock();
                        try { write_start_event(start); }
                        catch (const std::exception &e) { worker_failure(e.what()); }
                        continue;
                    }
                    // Coalesce an idle writer's input. A running pipeline feeds
                    // the next batch immediately instead of adding another delay.
                    if (!pending_batches()) cv_.wait_for(lock, batch_delay_, [this] {
                        return finish_ || quit_ || write_failed_ || queued_bytes_ >= batch_limit_;
                    });
                    std::vector<Item> batch;
                    size_t bytes = 0;
                    while (!queue_.empty() && !queue_.front().start_event && batch.size() < 4096) {
                        auto n = queue_.front().byte_size();
                        if (!batch.empty() && bytes + n > batch_limit_) break;
                        bytes += n; batch.push_back(std::move(queue_.front())); queue_.pop_front();
                    }
                    lock.unlock();
                    try {
                        const auto retained_before = retained_numeric_bytes();
                        submit_batch(std::move(batch));
                        const auto retained_after = retained_numeric_bytes();
                        lock.lock();
                        queued_bytes_ = queued_bytes_ - retained_before + retained_after;
                    } catch (const std::exception &e) { worker_failure(e.what()); }
                    continue;
                }
                if (!write_failed_ && pending_batches() &&
                    (batch_ready() || pending_batches() >= pipeline_depth || finish_ || quit_)) {
                    lock.unlock();
                    try {
                        const auto retained_before = retained_numeric_bytes();
                        const auto bytes = finish_batch();
                        const auto retained_after = retained_numeric_bytes();
                        lock.lock();
                        queued_bytes_ = queued_bytes_ - bytes - retained_before + retained_after;
                    } catch (const std::exception &e) { worker_failure(e.what()); }
                    continue;
                }
                if (!finish_ && !quit_ && !write_failed_ && writer_ && writer_->pending_bytes()) {
                    const auto retained_before = retained_numeric_bytes();
                    lock.unlock();
                    try {
                        writer_->flush_if_due();
                        const auto retained_after = retained_numeric_bytes();
                        lock.lock(); queued_bytes_ = queued_bytes_ - retained_before + retained_after;
                    } catch (const std::exception &e) { worker_failure(e.what()); }
                    continue;
                }
                if (finish_) {
                    finish_ = false; lock.unlock();
                    try { finalize(); }
                    catch (const std::exception &e) {
                        lock.lock(); worker_error_ = e.what(); lock.unlock();
                    }
                    lock.lock(); queued_bytes_ = 0; worker_done_ = true;
                    continue;
                }
                if (quit_) break;
            }
        }
        void worker_failure(const std::string &error) {
            discard_batches(); // Join all accepted tasks before finalizing any encoder.
            {
                std::lock_guard<std::mutex> lock(mu_);
                worker_error_ = error;
                write_failed_ = true;
                queue_.clear();
                queued_bytes_ = 0;
            }
            std::lock_guard<std::mutex> state_lock(state_mu_);
            if (state_ == "RECORDING" || state_ == "STARTING")
                finish("write_error: " + error);
            else if (state_ == "FINALIZING")
                reason_ = "write_error: " + error;
        }
        int lock_fd_ = -1;
        std::string storage_error_;
        uint64_t queue_limit_ = 0, min_free_ = 0, batch_limit_ = 0;
        std::chrono::milliseconds batch_delay_{20};
        int64_t session_ = mono();
        std::vector<rclcpp::SubscriptionBase::SharedPtr> subscriptions_;
        rclcpp::Publisher<String>::SharedPtr status_;
        rclcpp::Subscription<String>::SharedPtr request_, input_, gripper_calibration_sub_;
        Json::Value active_gripper_calibration_, episode_gripper_calibration_;
        rclcpp::TimerBase::SharedPtr timer_;
        rclcpp::AsyncParametersClient::SharedPtr parameters_;
        std::string state_ = "IDLE", last_request_result_;
        int64_t last_session_ = 0, last_seq_ = 0, input_session_ = 0, input_start_session_ = 0,
                input_ns_ = 0, wall_offset_ = 0, saved_until_ = 0;
        bool input_valid_ = false;
        std::map<int, int64_t> rx_;
        std::map<int, bool> tx_;
        std::map<size_t, Item> context_;
        FeedbackHistory feedback_history_;
        size_t joint_topic_ = 0;
        std::thread worker_;
        std::condition_variable cv_;
        std::deque<Item> queue_;
        size_t queued_bytes_ = 0;
        bool start_job_ = false, finish_ = false, quit_ = false, worker_ready_ = false,
             worker_done_ = false, write_failed_ = false;
        std::string worker_error_;
};
#ifndef BXI_RECORDER_NO_MAIN
int main(int argc, char **argv) {
    if (argc != 2) {
        std::cerr << "usage: raw_recorder /absolute/path/recording.yaml\n";
        return 64;
    }
    try {
        rclcpp::init(argc, argv);
        auto node = std::make_shared<Recorder>(fs::absolute(argv[1]));
        rclcpp::spin(node);
        node.reset();
        rclcpp::shutdown();
        return 0;
    }
    catch (const std::exception &e) {
        std::cerr << "raw recorder: " << e.what() << '\n';
        return 1;
    }
}

#endif




