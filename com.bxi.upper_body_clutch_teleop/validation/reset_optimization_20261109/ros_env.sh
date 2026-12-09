source /opt/ros/humble/setup.bash
source /opt/bxi/bxi_ros2_pkg/setup.bash
export ROS_DOMAIN_ID=22 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI='<CycloneDDS><Domain Id="any"><General><Interfaces><NetworkInterface name="lo" multicast="true"/></Interfaces><AllowMulticast>true</AllowMulticast></General></Domain></CycloneDDS>'
