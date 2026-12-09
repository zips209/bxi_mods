# PICO 离合式半身遥操

`com.bxi.upper_body_clutch_teleop` 是独立的 ELF3 Mod。下半身继续由
`com.bxi.basic_actions/without_arm_policy` 控制，双臂使用 PICO、SE(3) 离合映射和
零位偏好＋连续性解析 IK（Pinocchio 仅用于机器人模型、坐标转换和正运动学校验）。

## 操作

1. 从 `normal` 状态按 `LB + LT + X` 进入遥操。
2. 只需头显和两个手柄，不需要腿部追踪器。头显 App 开启 `Head`、`Controller` 和 `Send`；身体跟踪选择 `None`，无需启动 Body Tracking 或做腿部追踪器校准。
3. 面朝希望的操作前方，按 `A+B+X+Y` 校准。无需摆模型零位；握键接合时自动记录手柄和机器人腕部锚点。
4. 按下左/右 `grip`，对应手臂接合。
5. 保持 `grip` 时，手臂跟随对应手柄的位置和姿态增量。
6. 松开 `grip`，该侧保持最后发布的七个关节目标，停止该侧 IK；操作者可自由移动手部重新摆位。
7. 再次按下 `grip`，首帧沿用该侧保持的关节命令；后续以当前手柄姿态为新锚点继续相对跟随。

进入状态时如果 `grip` 已经按下，必须先松开再按，防止误接合。

`controller_pose.py` 直接读取 SDK 的左右手柄位姿和头显位姿，不读取人体骨架。
ABXY 只用校准当时头显的水平朝向建立固定操作坐标系，竖直方向保持重力向上。
之后转头或移动头显不会单独改变双臂目标；握住离合移动身体带动手柄时，
手柄相对于固定空间的位移也会传给机器人，需要重新站位时松开离合。
更换站立朝向或头显坐标重置后，重新 ABXY 校准。

原始 PXR 坐标为右手系（X 向右、Y 向上、−Z 向前），转换为机器人
X 向前、Y 向左、Z 向上；不复用 SMPL 骨架的坐标变换。

## 右摇杆控制头部

完成 ABXY 校准后，直接拨动 PICO **右摇杆**，无需按下摇杆：前推抬头、后拉低头，
左拨向左转头、右拨向右转头；摇杆回中后保持最后目标角度，按键状态不影响转头。
头显姿态不参与本 Mod 的头部控制。双臂握键不影响头部；X 复位是否包含头部由当前位姿的 `head_joints` 决定。

进入遥操时从头部实测角度接管。进入时摇杆已偏离中心，或输入中断超过 0.2 秒，
需先让摇杆回中再推动才会继续调整；断流期间保持最后目标，不自动回零。
这里的保持指遥操状态内的位置目标保持，退出到零力矩状态后沿用该状态的行为。

`mod.yaml` 的 `head_control_enabled: true` 启用控制。默认摇杆死区 0.15，
俯仰速度上限 0.3 rad/s（约17°/s）、转头 0.5 rad/s（约29°/s），
角度软限位分别为 ±0.5 rad、±1.0 rad。
参数为 `head_stick_deadzone`、`head_pitch_speed_rad_s`、`head_yaw_speed_rad_s`、
`head_pitch_limit_rad`、`head_yaw_limit_rad`。

## 按 ID 保存和复位双臂姿态

单独短按并松开左手柄 **X**，按同目录 `arm_poses.yaml` 选择的 ID 和时长复位双臂。
若该 ID 保存了 `head_joints`，头部与双臂使用同一时钟复位，各关节可提前完成；没有此字段的旧 ID 保持仅复位双臂。
首次安装代码后需重新进入本 Mod；之后修改 YAML 不需要重启。

先进入本 Mod，将双臂摆到需要保存的姿态并保持稳定。在 `/opt/bxi` 执行：

```bash
source /opt/ros/humble/setup.bash
/usr/bin/python3 -B mods/com.bxi.upper_body_clutch_teleop/arm_pose.py save --id 1
```

脚本只订阅 `pico_clutch_control_joint_states`，不发布运动命令。它等待最多5秒，
取得一帧新鲜、完整的双臂实测关节角，将14个具名关节写入 `arm_poses.yaml`。
相同 ID 会覆盖双臂关节，并保留已保存的头部角度；其他 ID、当前选择和时长保留。
可用 `--config 路径`、`--topic 话题`、`--timeout 秒数` 指定保存参数。
X 键始终读取 Mod 同目录的 `arm_poses.yaml`，另存文件不会自动切换运行配置。

只将当前头部实测角度加入当前选中的 ID，保留其双臂角度：

```bash
/usr/bin/python3 -B mods/com.bxi.upper_body_clutch_teleop/arm_pose.py save-head
# 也可指定 --id 3；默认只订阅 /hardware/actuator_states，不发布运动命令。
```

保存要求同一帧内具备俯仰 `head_y_joint` 和偏航 `head_z_joint`，且反馈不超过0.2秒。
缺失、超时、非有限值或机械限位以外的角度会使保存失败，原配置保留。
当前 ID=3 的 `head_joints` 来自 2026-11-05 19:26:37（北京时间）的稳定实测反馈。

在 YAML 顶部选择目标 ID 和轨迹时间上限：

```yaml
pose_id: 1
reset_duration_s: 4.0
poses:
  1:
    joints: # 下方14个关节名及弧度值由脚本填入
      # ...
```

当前 ID 1 已保存 normal 使用的 `ELF3_ISAAC_PARAMETERS` 默认双臂姿态，来源为
`bxi_example_py_elf3/policies/joints.py`，属于配置值而非实时采样。
可用保存脚本覆盖或新增其他 ID；ID 不存在、数据缺失、
数值非有限、关节超限、反馈或最终指令过期、时长过短时，复位请求会被拒绝并记录原因。

X 短按在松开时触发（按住不超过0.8秒）；程序启动时已经按着 X、长按 X，
以及参与其他面键组合的 X 均不触发。`ABXY` 校准和握键/扳机功能保留。
复位期间再次按 X 会被忽略，既不取消也不排队。

复位开始时固定记录最近最终下发的双臂位置；当前 ID 3 同时记录头部最终指令。
触发端将起点、目标和时长一次性发到 `pico_clutch_control_joint_commands/reset`
（`trajectory_msgs/JointTrajectory`，起点/终点两个点）；复位执行不依赖 PICO 数据包持续到达。
执行控制器使用自身每个控制周期的时间计算位置和对应速度；双臂与头部共用起始时刻，各关节独立推进。
默认时间上限为4秒，各关节按自己的位移选择时长，提前完成后保持目标。
规划名义速度0.3 rad/s、加速度1.5 rad/s²，非零小位移至少用0.4秒平滑起停；
首尾加减速段各不超过0.3秒，也不超过该关节时长的四分之一。
请求更短的上限时会压缩轨迹，但仍执行既有硬件速度限制检查。
normal 与当前3号姿态之间，右腕 Z 轴约0.61秒、肘部约3.7秒，避免把小位移也拉长到4秒。
位置、速度、加速度连续，保持原有 PD 增益和双臂重力补偿。
桥接端继续发布带复位标记的参考用于诊断；已接受复位计划的控制器不再用这些离散帧推进轨迹，
避免两个50Hz循环不同步造成重复指令后再跨步。

时间结束即完成复位并保持目标，**不等待实测位置/速度达到阈值，不因残余误差阻塞后续操作**。
松开再握对应 grip 后恢复该侧遥操，离合锚点和关节参考同步更新。
保留基本的无效目标/关节限位检查，以及0.2秒反馈断流和0.12rad单步保护；
异常时保持最后指令，不追赶中断的轨迹。`JointTrajectory` 的空 `points` 用于取消并保持。
最终指令默认订阅 `/hardware/actuators_cmds`；复位起点沿用最终指令，避免直接切回实测位置。
此更新需要重新加载主控制程序和桥接进程。

复位沿用现有双臂命令发布器和重力补偿；头部摇杆通过独立的
`pico_clutch/head_stick`（`sensor_msgs/Joy`）判断时效。包含头部的复位期间，
头部轨迹优先于摇杆；轨迹结束或中止后保持最后头部目标，需让右摇杆回中
再推动才能继续调头，无需按下摇杆。仅双臂复位仍不影响头部摇杆。
头部目标随具名 JointTrajectory 传递，桥接端的 JointState 保留诊断镜像，并沿用现有头部 PD 增益；
头部反馈或最终命令缺失/过期会拒绝启动，头部反馈断流或单步目标超过0.12rad
会连同双臂轨迹中止。状态层另外检查头部软限位、消息时效和单步变化，
轨迹完成不要求实测到位。
2026-11-09 已通过底层接口完成三轮真机往返，现场确认卡顿明显减轻、整体顺滑。
排查证据、验收数据及保留版本见 [复位优化记录](validation/reset_optimization_20261109/RECORD.md)。
内部 `JointState.header.frame_id` 的
`pico_clutch/arm_pose_reset` 标记使状态层直接使用复位轨迹；它不是 TF 空间坐标系。

历史版本（已由2026-11-09控制周期复位方案替代）：
2026-11-05：按简化要求撤回五次轨迹、轨迹速度参考及其额外超时处理，
恢复4秒配置。旧仿真对比与撤回版本保留在 `validation/arm_reset_20261105/`，
不代表当前简单方案的效果。新版本需重新加载控制程序及遥操桥后生效，尚未真机验收。
随后修正接管连续性：不再每帧混入实测角度，改用固定的最终指令起点做简单线性插值，
头部也使用同一个时间比例。此版本与宇树示例的反馈混合公式不同。

YAML 依赖见 `requirements-arm-pose.txt`，IK 独立 Python 环境也需安装。
当前环境已离线复用本机 `/usr/local/lib/python3.10/dist-packages` 的 PyYAML 6.0.2。

## 离合行为

每只手臂维护独立的机器人锚点和手部锚点：

```text
p_robot_target = p_robot_anchor + (p_hand_current - p_hand_anchor)
R_robot_target = R_robot_anchor * transpose(R_hand_anchor) * R_hand_current
```

平移增量直接使用躯干锚点坐标系，不受机器人腕部姿态影响。旋转增量默认
解释为腕部局部动作，再作用到机器人腕部锚点；如果需要验证世界轴解释，可将
`clutch_rotation_mode` 改为 `world`。

松开离合时保持该侧最后发布的关节命令 `q_hold`，另一侧可以独立求解。
再次接合时使用 `T_robot_anchor = FK_waist(q_hold)`，更新 `T_hand_anchor`，
首帧不对该侧重新求 IK。这样不会继续追赶松手前尚未到达的理想位姿目标。

双臂由 `skeleton_ik.py` 中的独立解析核心求解。腕部六维目标确定肩—腕之间
的肘部圆；解析解出肩 Y-X-Z、肘 Y、腕 X-Y-Z 关节，在 URDF 限位和现有
步长约束下，按 `0.02 * sum(q**2) + 0.1 * sum((q-q_prev)**2)` 选择候选解。
`q` 是该侧七关节角（弧度），`q_prev` 是上一条已发布命令。
第一项偏好机器人关节零位，第二项偏好连续运动；零位只是同一腕部目标下
选择肘位的偏好，不是把手臂命令直接归零。候选角先粗搜，再局部细化。
这两项权重参考 [Unitree XR 遥操 IK](https://github.com/unitreerobotics/xr_teleoperate/blob/817fb00c63cde15e5f24a0f8fa08e1e33ed89d3b/teleop/robot_control/robot_arm_ik.py)，
此处保留现有解析求解，没有引入其数值求解器或输出滤波器。
该几何表示采用 [SEW 肩肘腕冗余参数化](https://arxiv.org/abs/2307.13122) 的思路，
实现针对当前 ELF3 URDF；启动时验证轴序和肩、腕轴是否相交。

当前桥接器不再使用人体肘部参考。保持离合时，即使手腕不动，肘位也可能
继续沿冗余方向趋向零位偏好。松开离合和重新接合首帧保持原命令不动。
手腕目标增量直接来自 PICO 手柄，启动、ABXY 校准和运行均不依赖腿部追踪器。

保留当前 URDF 关节限位、0.12 rad/帧的最大关节步长和腕部误差诊断。
大幅腕部目标用统一比例限制该侧关节步长；超出臂长时按实际肘关节范围
投影到可达距离。没有找到合法解析分支时保持该侧，不输出越界关节。
实际发布命令经过正运动学检验；诊断中的残差对应限幅后的命令。
有限候选角搜索不保证找到所有很窄的可行区间；零位偏好不是碰撞约束，
也不保证所有腕部目标下都呈现自然肘位。

不增加进程、网络跳转、历史平均或等待帧。旧启动器缓存的 DLS 参数仅为
升级兼容接受并忽略，不参与新求解；新 `mod.yaml` 已移除这些参数。
手腕位置和旋转的离合映射保持原配置。

PICO 数据超时后，已接合手臂保持最后目标；再次接合前必须先松开 `grip`。

## 数据接口

- `pico_clutch_control_joint_states`: 机器人状态反馈给 IK 桥。
- `pico_clutch_control_joint_commands`: 离合映射和 IK 后的双臂关节参考。
- `pico_clutch/left_grip`, `pico_clutch/right_grip`: 离合输入。
- `pico_clutch/left_trigger`, `pico_clutch/right_trigger`: 夹爪输入。
- `pico_clutch/status`: 50 Hz 离合状态和目标位姿 JSON。
- `pico_clutch/events`: `engaged`, `disengaged`, `stale_disengage` 事件 JSON。
- `pico_clutch/diagnostics`: 10 Hz 手部位姿、机器人实测腕位姿、离合目标、
  IK 残差和实际关节命令 JSON。

PICO `pose` 包保留现有1280字节消息头、`vr_position`、`vr_orientation`、
`frame_index`、握键、扳机、右摇杆、时间戳和校准状态。三点依次为左手柄、
右手柄、头显，IK 只使用前两点；四元数为 wxyz。
当前发送器不再生成 `arm_elbow`、SMPL 历史或人体关节目标。
`manager_state` 中的 A 录制和 X 复位事件保持原协议。
诊断含 `ik.solver=zero_posture_analytic_v1`、`skeleton_reference_present` 和
`skeleton_reference_used=false`；`present` 只表示输入字段存在。

录制器保存机器人原始消息及命令配对结果；上面的内部离合诊断不自动录制。

## 测试

完整测试需要现有 ROS 2、机器人学 Pinocchio、PyYAML、SciPy、msgpack 和 pytest 环境。
发送链路测试使用 Mod 的 PICO Python 依赖；测试中替换 SDK 和 ROS 输出，不启动设备。
`test_posture_continuity.py` 使用 ELF3 URDF 与模拟发布器，不创建 ROS 节点或发送运动命令。
`test_zero_posture_ik.py` 检查零位偏好、人体肘部输入无关性、重复闭环、
旋转腰部和奇异姿态下的腕部误差及连续性。
`test_controller_pose.py` 验证无骨架启动和 ABXY 校准、坐标与旋转方向、
转头不带动手臂、设备重复帧/断流，以及真实协议到离合与 IK 的衔接。

```bash
python3 -m pytest -q tests
python3 -m py_compile arm_bridge.py skeleton_ik.py skeleton_reference.py clutch.py state.py plugin.py
```

`test_arm_pose.py` 验证 ID 存储、配置拒绝、原子写入、定时轨迹和 X/ABXY 按键冲突；
`test_arm_pose_reset.py` 使用真实 ELF3 运动学和模拟反馈验证复位、保持、重新接合及状态层接管。
`test_skeleton_ik.py` 使用独立 Pinocchio FK 检查400组随机双臂姿态、
腰部旋转、肩肘奇异位姿、固定腕部纠正内拐、轨迹回环、协议和坐标变换。
这些测试不创建控制 ROS 节点或驱动真机，不能替代动力学仿真和现场验收。

真机测试必须先完成仿真验证，并使用吊架、急停和清空的双臂活动范围。

## 2026-10-30 离线测量

本机单 BLAS 线程、双臂360帧轨迹，新核心 P95 2.50 ms，旧 DLS 为4.03 ms；
静止时新核心仍检查肘位，P95 2.49 ms，旧实现0.83 ms。骨架提取 P95 0.15 ms。
112帧真实 PICO 数据（约5秒，以静止为主）的 CPU 回放，提取加双臂求解
P95 2.89 ms，最大单帧关节变化0.11995 rad。50 Hz 控制周期为20 ms。
这些数字不包含头显感知、无线传输和电机响应，不能作为端到端延迟或真机验收。

升级后需退出并重新进入本 Mod，让 PICO 管理器与 IK 桥同时加载新文件；
安装文件本身不会替换已运行进程中的 Python 代码。

## 响应链路审查（0.2.1）

- 去掉离合内部矩阵每帧重复的正交性、行列式及齐次行检查；保留入口的形状、有限值检查。
- 三点转换只处理实际使用的4个节点；转换函数不修改输入，去掉重复的全骨架/逐节点复制。
- IK 不再生成受当前腕部限位排除的另一组 XYZ 分支；腕部目标和肘位均未变化时直接沿用已有解。
- 去掉“骨架格式错误就静默当作无参考”的异常吞掉逻辑；缺失参考、伸直退化和非有限的单侧参考仍按原规则处理。
- 去掉首次启动/重新校准时等待10帧历史及连续3帧准入。第一份已校准数据即可进入离合处理；仍要求先松开 grip 再接合。
- 重复的设备时间戳在 SMPL/手部计算前返回；接收端丢弃积压的旧 pose 包后，只解码最新一包。复位事件仍逐个处理。
- 命令先于状态/诊断 JSON 发布。修复 `numpy.bool_` 导致诊断 JSON 序列化失败的错误；求解结果现在返回 Python `bool`。

74项离线测试通过；312份输入（112帧实采、200份随机姿态）的三点转换结果与修改前一致，输入数据未被改写。
在实际 PICO Python 环境、单 BLAS 线程下，用112帧实采数据循环模拟50 Hz、测量370帧：
命令发布前的整条 CPU 路径 P95 从17.92 ms降至8.88 ms（包含发送端处理、解包、离合及 IK）。
旧版本诊断布尔类型错误在基准程序中临时转换，才能完成同口径性能比较。
模拟首次已校准采样后的额外等帧从240 ms降至0；这是人为等待，不代表硬件端到端延迟为零。

仍会影响响应的现有行为：50 Hz 调度、0.12 rad/帧关节步长、首次接管0.4秒过渡。
上述为骨架输入版本的历史测量；当前直接手柄输入版本不再发送 SMPL 数据。
URDF 限位、模型结构验证、奇异位置处理、断流保持和离合首帧不跳变均保留。

## 机器人原始轨迹录制

进入本 Mod 并完成 ABXY 校准后，独立短按并松开 A 开始一条轨迹，再短按 A
停止。A 与其他面键重叠不会触发录制；X 短按仍用于双臂复位，grip 和扳机
行为不变。进入 STARTING 或 SAVING 时按 A 会被忽略，不会排队。

默认保存到 `/home/bxi/data/YYYYMMDDHHmmss`（北京时间），同秒的后续轨迹
使用 `_2`、`_3` 等后缀。`recording.yaml` 配置目录、需要的流、话题、夹爪
映射、空间预留及超时；生产环境请先确认相机逻辑名对应真实头部相机。
缺失必需流、遥操未就绪或空间不足会阻止开始；录制中发生断流、写入失败、
空间不足、按键事件丢失或退出 Mod 时会标记不完整。录制状态不发送运动命令。

VR 画面显示 READY、BLOCKED、STARTING、REC、SAVING、SAVED、REC ERROR
或 RECORDER OFFLINE；相机停帧会显示 CAMERA STALE。预览叠字使用独立图像，
原始录包图像不含文字；预览节点或 RTSP 故障时不能保证头显显示提示。

SQLite 使用 `sqlite.yaml` 中的 PERSIST 回滚日志、NORMAL 同步和 32 MiB SQLite
页缓存，rosbag 消息缓存关闭；中断后仍可能丢失最后一部分数据并须检查索引。

每条轨迹包含 `bag/`（SQLite rosbag2）、`videos/`、`manifest.json`、`timing.jsonl`、
`frames.jsonl`、`events.jsonl`、`quality.json` 和 `config/`。默认启用视频存储：
头部/右腕 RGB 使用 H.264 MP4，深度使用 FFV1 Matroska（`gray16le`），不再向 bag
重复写入原始 Image。CameraInfo、最终关节指令、双夹爪 CAN、IMU 和控制器状态
仍按原始消息保存在 bag。旧配置缺少 `video` 或设置 `video.enabled: false` 时保留原始 bag 行为。
关节反馈只保存被命令配对选中的原始样本，重复选中同一个样本时只写一次；
不保存 PICO 人体姿态。

`frames.jsonl` 每条对应一条实际收到的最终关节指令，按名称排列弧度单位的 `q` 和
`q_target`。指令源时间作为截止，只匹配截止前已被录制器收到的最新有效
反馈；缺失、超龄或时钟关系不成立时 `q` 为 null 并说明原因。帧保留双方
原始时间、接收时间、差值和 bag 索引；不借用轨迹外或之后的反馈。目标帧率
由最终指令实际发布频率决定，不由独立定时器强制采样。默认假设指令 header
使用系统时钟，现场须核对控制器 `use_sim_time`；未确认跨流源时钟之前不要
宣称它是精确设备采样时间。`quality.json` 中关节的写入统计仅指选中的反馈，
另列的订阅回调频率可能包含重复硬件数据，不是设备独立新样本频率。

bag 时间是接收 wall 时间，索引同时保留源时间和接收 monotonic 时间。
夹爪 CAN 原帧不是已标定夹口宽度；指令被接收不代表电机已执行。URDF 相机
变换是名义模型，不能当作实机标定。`complete` 只表示录制完整，任务结果
仍为 `unknown`。写入以有界队列和后台批事务执行；20 ms 是写入前最多聚合等待，不是固定
50 Hz 的磁盘提交周期。当前 SSD 的十分钟合成持续负载尚未通过，实际吞吐和
遥操延迟仍须在目标机器分别验证。

### 视频采集第一阶段

2026-11-04：x86_64 录制启动器从 `/opt/bxi/third_party/intel-media-23.1.5/`
加载持久化 Intel MediaStack，仅对录制进程设置库路径、VA 驱动路径和
`INTEL_MEDIA_RUNTIME=ONEVPL`。包来源为 Intel 官方
https://github.com/intel/vpl-gpu-rt/releases/tag/intel-onevpl-23.1.5 ，
保留包内许可证；缺包时启动器明确报错。该依赖须随部署保留，不能放在 `/tmp`。
使用 Cyclone DDS 时，启动器在原网络配置后追加 `recording_dds.xml`，
要求 16 MiB socket 接收缓冲（系统 `net.core.rmem_max` 至少为 16777216）。
该缓冲处理图像 UDP 突发，与 `recording.yaml` 的 512 MiB 落盘队列独立。

- 保留相机发布的尺寸和全部收到的帧，不缩放、不人为降帧；名义帧率为 30。
  RGB 支持 `rgb8`/`bgr8`，尺寸须为偶数；深度支持 `16UC1`。不支持的编码、
  同一轨迹内尺寸/编码变化及无法表达的重复/倒退视频时间会使录制报错，不静默转换。
- `video.rgb_encoder: auto` 先尝试 Intel `h264_qsv`，初始化失败才回退 `libx264`。
  可以显式指定 `h264_qsv` 禁止软件回退；实际编码器与回退原因记入 manifest。
  软件设置为 CRF 22、veryfast、GOP 2、无 B 帧；QSV 使用质量值 22、fast、GOP 2。
  两类编码器的质量数值并不等价，部署前应验证图像细节和吞吐。
- 深度始终采用 FFV1 level 3 无损编码，保留 0～65535 原始像素值，包含零值；
  无裁剪、无 12 位量化、无单位换算。兼容输入大小端及行填充。
  `depth_sha256` 对去除行填充后的紧凑小端 uint16 像素计算，检查器解码后逐帧验证。
  原始行填充字节不保存；像素值无损。物理距离单位遵循相机驱动，不能由 16UC1 单独推断。
- 每个视频流从其首帧接收 monotonic 时间起算可变帧率 PTS；软件 RGB 时间基为微秒，QSV 为 1/90000 秒，
  Matroska 通常为毫秒。`timing.jsonl` 保留纳秒级源时间、接收时间、帧号、PTS、
  时间基、原始 frame_id/step/字节序，不能用 `帧号/30` 替代真实采集时间。
- 不同相机/深度流在后台批次内并行编码；同一流严格保持帧顺序。原有 `queue_bytes`
  同时约束待写和正在写入的原始数据，编码内部另有缓冲。超限沿用 `queue_overflow`
  停止并标记不完整，不丢帧后继续报告成功。编码/封装/关闭错误同样标记不完整。
- RGB 使用 fragmented MP4 缩小异常中断的损失范围；恢复出的片段仍不能当作完整轨迹。
  正常结束需要编码器 flush、关闭并同步文件；manifest 的 `complete` 不代表任务成功。
- 新格式 `schema_version: 2`，此处是本采集归档的版本号，**不是 LeRobot 的版本号**。
  `write_index` 是 bag 与视频共用的消息索引，不是 bag 内位置；视频条目通过 `media`
  定位文件。`frames.jsonl` 的关节/指令语义保持不变。
- `check_recording.py` 默认完整解码所有视频、核对帧数和 PTS、校验深度哈希；
  `--alignment` 同时输出头部、右腕和左腕的 `cameras` 对齐结果及视频定位信息，保留原来的头部字段。

本阶段生成压缩采集归档，后续按选定训练时间轴导出 LeRobot v3.0。
不能直接把含不同原始频率的视频目录当作已对齐的 LeRobot 数据集。导出时需要明确
关节/夹爪动作定义、单位、任务文字、成功/失败标签；保留源归档中的深度精度。

参考：
- https://huggingface.co/docs/lerobot/v0.6.1/video_encoding_parameters
- https://huggingface.co/docs/lerobot/v0.6.1/streaming_video_encoding
- https://huggingface.co/docs/lerobot/main/lerobot-dataset-v3
- https://www.ffmpeg.org/~michael/ffv1.html

在目标平台安装 ROS、communication、rosbag2、SQLite、yaml-cpp、JsonCpp、pkg-config
和 FFmpeg 开发库（libavcodec/libavformat/libavutil/libswscale）
后构建本机架构的可执行文件，并加载工作环境：

```bash
source /opt/ros/humble/setup.bash
source /opt/bxi/bxi_ros2_pkg/setup.bash
/usr/bin/python3 -B tools/build_raw_recorder.py
/usr/bin/python3 -B -m pytest -q tests/test_recording_controls.py tests/test_recording_bridge.py tests/test_recording_gripper_timestamps.py tests/test_recording_preview.py tests/test_recording_alignment.py tests/test_recording_storage.py tests/test_recording_video.py
/usr/bin/python3 -B tools/check_recording.py /home/bxi/data/202610301930
/usr/bin/python3 -B tools/check_recording.py /home/bxi/data/202610301930 --alignment /tmp/alignment.jsonl
```

检查工具只读 bag 和索引，输出计数、接收频率、最大间隔与无效源时间；
对齐文件以命令帧为主轴，选该命令截止前可用的最近 RGB，并可复用到相邻
帧；深度既须接近 RGB，也须在命令截止前已可用。对齐文件不会覆盖现有文件，
默认使用接收时间近似。源时间对齐必须先确认
跨流时钟域并显式提供 `--clock source --source-clock-confirmed`。不完整轨迹、
源时间回跳或接收 wall 时间回跳不生成对齐文件。bag 含真实命令与 CAN TX，
不要向真机 domain 无筛选回放。重新进入 Mod 后才加载更新。

## 内网采集状态页

进入本 Mod 的遥操作状态后，访问 `http://机器人IP:8083/`（当前 Wi-Fi 地址：
`http://192.168.2.103:8083/`）。`recording_status_web` 节点随遥操作状态启动，退出时关闭。
控制器需要加载更新后的 `mod.yaml`；若已有控制器缓存旧配置，需在安全停止遥操后重新加载。

页面每 500 ms 查询真实录制状态，显示未采集/就绪、正在启动、正在采集及计时、
已停止采集/正在保存、保存完成和具体失败原因。状态心跳超时或网络断开时显示未知。
网页仅查看状态，采集仍使用手柄 A 操作，无需修改或重新安装 PICO App。

实现：`recording_status_web.py` + `recording_status.html`，复用 `recording_feedback.py`
的状态校验；直接订阅 `/pico_clutch/recording/status`，不依赖 UDP 桥进程。
仅服务 `/` 与 `/api/status`，无外部网页资源或新增运行时依赖，用于可信内网。
HTTP 服务基于 [Python 标准库](https://docs.python.org/3/library/http.server.html)。
验证：`python3 -B -m pytest -q tests/test_recording_status_web.py`。
