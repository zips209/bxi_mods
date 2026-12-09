#define BXI_RECORDER_NO_MAIN
#define BXI_RECORDER_WORK_TEST
#include "raw_recorder.cpp"
#include <iostream>

// Exercise the actual Recorder worker loop in an isolated ROS domain. No
// executor is spun, no camera/robot is started, and only the temp root is used.
class RecorderWorkTest {
public:
    template<class Predicate> static void wait(Recorder &node, Predicate predicate) {
        for(int i=0;i<1000;++i) {
            { std::lock_guard<std::mutex> lock(node.mu_); if(predicate()) return; }
            std::this_thread::sleep_for(5ms);
        }
        throw std::runtime_error("recorder worker did not make progress");
    }
    template<class Message> static void enqueue(Recorder &node,size_t topic,const Message &message,int64_t at) {
        Item item{topic,nullptr,at,wall(),at,true,"sample"};
        node.set_payload<Message>(item,std::make_shared<const Message>(message));
        std::lock_guard<std::mutex> state(node.state_mu_);node.enqueue(std::move(item));
    }
    static void run(const fs::path &config,const std::string &mode) {
        auto node=std::make_unique<Recorder>(config);
        node->topics_={{"color","/test/color","sensor_msgs/msg/Image",true},
                       {"depth","/test/depth","sensor_msgs/msg/Image",true},
                       {"controller","/test/controller","std_msgs/msg/String",true}};
        const auto now = mono();
        node->on_input(R"({"valid":true,"manager_session":1})");
        node->cfg_["topics"]["can_rx"]["required"] = false;
        node->cfg_["topics"]["can_tx"]["required"] = false;
        for (auto &topic : node->topics_) {
            topic.observed = true;
            topic.last = now;
        }
        if (node->readiness(now) != "missing_gripper_calibration")
            throw std::runtime_error("recording ready before receiving gripper calibration");
        node->on_gripper_calibration(R"({
            "logical_closed":0,"logical_open":1,"can_id":1,"master_id":17,
            "left":{"bus":5,"closed_rad":0.1,"open_rad":5.1},
            "right":{"bus":6,"closed_rad":-0.2,"open_rad":4.8}
        })");
        Json::Value request;
        request["schema_version"] = 1;
        request["manager_session"] = 1;
        request["sequence"] = 1;
        request["requested_monotonic_ns"] = Json::Int64(now);
        node->batch_limit_ = 10000;
        node->on_request(json_text(request));
        if (node->state_ != "STARTING")
            throw std::runtime_error("recording request failed: " + node->reason_);
        wait(*node,[&]{return node->worker_ready_||!node->worker_error_.empty();});
        if(!node->worker_error_.empty())throw std::runtime_error(node->worker_error_);
        {
            std::lock_guard<std::mutex> state(node->state_mu_);node->state_="RECORDING";
            node->start_ns_ = mono();
            Item event{};event.start_event=true;event.monotonic=node->start_ns_;node->enqueue(event);
        }
        auto pair=[&](int n,bool bad=false) {
            for(size_t topic=0;topic<2;++topic){
                sensor_msgs::msg::Image image;image.width=64;image.height=48;
                image.encoding=topic?"16UC1":"bgr8";image.step=64*(topic?2:3);
                image.data.resize(image.step*48,uint8_t(n*31+topic));
                if(bad&&topic)image.data.clear();
                enqueue(*node,topic,image,mono());
            }
        };
        std::promise<void> release;auto gate=release.get_future().share();
        auto blocked=node->media_workers_.at(1)->submit([gate]{gate.wait();});
        bool progressed=false;
        try {
            for(int n=0;n<3;++n){pair(n);std::this_thread::sleep_for(1ms);}
            for(int i=0;i<100 && !progressed;++i){
                uint64_t count=0;
                node->media_workers_.at(0)->submit([&]{if(node->videos_.at(0))count=node->videos_.at(0)->count();}).get();
                progressed=count==3;
                if(!progressed)std::this_thread::sleep_for(5ms);
            }
        }catch(...){release.set_value();blocked.get();throw;}
        release.set_value();blocked.get();
        if(!progressed)throw std::runtime_error("actual worker did not pipeline camera frames");
        // No producer event follows this wait: completion notification must wake
        // the consumer and retire the last image batches on its own.
        wait(*node,[&]{return node->queued_bytes_==0;});
        String state;state.data="idle_flush";enqueue(*node,2,state,mono());
        wait(*node,[&]{return node->queued_bytes_==0;});
        if(mode=="worker-controller-gap") {
            const auto now=mono();
            {
                std::lock_guard<std::mutex> state_lock(node->state_mu_);
                node->input_valid_=true;node->input_ns_=now;
                node->wall_offset_=wall()-now;
                node->cfg_["topics"]["can_rx"]["required"]=false;
                node->cfg_["topics"]["can_tx"]["required"]=false;
                for(auto &topic:node->topics_){topic.observed=true;topic.last=now;}
                // A state snapshot is allowed to pause while control remains live.
                node->topics_[2].last=now-10000000000LL;
                for(const auto *state:{"IDLE","STARTING","RECORDING"}){
                    node->state_=state;
                    const auto reason=node->readiness(now);
                    if(!reason.empty())throw std::runtime_error(std::string(state)+": old status snapshot blocked recording: "+reason);
                }
                // Preserve the existing first-observation and image checks.
                node->topics_[2].observed=false;
                if(node->readiness(now)!="missing_controller")throw std::runtime_error("missing status check changed");
                node->topics_[2].observed=true;
                node->topics_[1].last=now-10000000000LL;
                if(node->readiness(now)!="stale_depth")throw std::runtime_error("depth freshness check changed");
                node->topics_[1].last=now;
            }
            node->tick();
            if(node->state_!="RECORDING")throw std::runtime_error("status gap stopped live recording");
        }
        pair(3);std::this_thread::sleep_for(1ms);pair(4,mode=="worker-fail");
        const auto path=node->path_;
        if(mode=="worker-shutdown")node.reset();
        else {
            if(mode!="worker-fail"){
                std::lock_guard<std::mutex> state_lock(node->state_mu_);node->finish("");
            }
            wait(*node,[&]{return node->worker_done_;});
            {std::lock_guard<std::mutex> lock(node->mu_);
             if(node->queued_bytes_ || !node->queue_.empty())throw std::runtime_error("queue budget not released");}
            node.reset();
        }
        std::cout<<path<<'\n';
    }
};
int main(int argc,char **argv){
    if(argc!=3)return 2;
    try{rclcpp::init(argc,argv);RecorderWorkTest::run(argv[1],argv[2]);rclcpp::shutdown();return 0;}
    catch(const std::exception&e){std::cerr<<e.what()<<'\n';if(rclcpp::ok())rclcpp::shutdown();return 1;}
}
