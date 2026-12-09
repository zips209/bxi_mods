# 本机机器人原始数据采集实现计划

本功能用于在现有 PICO 离合半身遥操中记录机器人执行轨迹，保留用于后续 VLA 数据转换的图像、状态、指令和时间信息。实现以独立录制器为中心，复用现有按键入口和 VR 视频链路。不得把磁盘写入放入机器人控制循环，不保存人的手柄姿态作为机器人训练数据。

研究日期：2026 年 10 月 30 日。本文是实施依据；现场频率、设备时间语义和头显显示效果仍须按验收步骤核实。后续执行模型指定为 GPT 6.1 Terra，推理强度 extra high；主代理负责功能和复杂度审查。

## 已确定的需求

- 单独点按并松开 A 开始一条轨迹，再次点按 A 结束；X 保留现有双臂复位。
- ABXY 校准、grip 离合、扳机控制夹爪保持现有行为。
- 每条轨迹一个文件夹，直接位于 `/home/bxi/data`，北京时间命名 `YYYYMMDDHHmm`，例如 `/home/bxi/data/202610301930`。
- 同一分钟出现多条，原子创建 `202610301930_2`、`202610301930_3`，不覆盖、不合并、不增加秒数或日期父目录。
- VR 预览显示真实录制状态；原始图像不包含状态叠字。
- RGB、深度、IMU、CAN、控制器状态及最终指令按原生接收消息保存；按用户后续澄清，关节反馈仅保存实际命令配对选中的原始样本，保留源时间与接收时间。
- 包含完整性报告、异常收尾、配置快照和时间索引；实现保持单一状态来源，不增加网页、数据库服务、通用插件框架或多层重试。

## 本机 ROS 调查结果

### 已安装的依赖与运行边界

下表记录实施初期的环境；2026-10-30 后续主代理已能访问真实 DDS 并写入
`/home/bxi/data/.validation`，最新验证结果见文末。子代理仍受旧沙箱限制。

| 项目 | 已确认的事实 | 对实现的影响 |
| --- | --- | --- |
| ROS | `/opt/ros/humble`，rosbag2_cpp 版本 0.15.16 | 按 Humble 已安装 API 编译，不能使用新发行版独有接口 |
| 机器人包 | `communication`、`hardware_elf3` 解析到 `/opt/bxi/bxi_ros2_pkg` | 使用本机消息类型，不复制生成的安装文件作为源码 |
| 录包插件 | 注册的实际存储后端有 `sqlite3`；另有测试插件，没有 MCAP | 第一版明确选择 SQLite；忽略测试插件 |
| 压缩 | 本机有 zstd 插件 | 初版默认不压缩，先验证持续写入性能；不静默换编码或降低画质 |
| 原生接口 | `rosbag2_cpp::Writer` 有 open、create_topic、write、close；StorageOptions 支持分片、缓存和存储预设 | 使用标准写入接口，避免自行实现 bag 数据库 |
| 预览依赖 | 系统 Python 有 cv2、numpy、yaml；有 OpenCV C++ 和 yaml-cpp 头文件 | 预览节点可复用系统环境，不引入新虚拟环境 |
| 配置文件 | 当前可见文件系统不存在 `/opt/bxi/robot_config.yaml`、`/etc/bxi/cameras.yaml` | 配置快照记录实际存在的文件和运行参数，缺失必须标明，不能伪造 |
| 存储目录 | 当前可见文件系统不存在 `/home/bxi/data` | 实际部署首次启动创建；权限失败直接反馈，不能自动改存到其他位置 |
| 文件权限 | 本次代理可写根为 `/opt/bxi`、`/tmp`，不包含 `/home/bxi` | 代码默认路径仍按用户指定；本次测试使用显式临时目录，不把目标目录写入成功列为已验证 |
| 在线 ROS 图 | `ros2 topic list --no-daemon -t` 报 `getifaddrs: Operation not permitted`、DDS UDP socket 创建失败 | 无法证明当前有哪些真实发布者，也无法测实时频率；只见 rosout/parameter_events 不代表机器人未运行 |

本次环境的 ROS_DOMAIN_ID 和 RMW_IMPLEMENTATION 等变量未设置，这只代表代理执行环境，不代表运行中机器人进程的环境。采集进程应继承现有 Mod 的 ROS 环境，不能自行切换 DDS domain。

### 已确认的发布和消费链路

1. 真机例程 `example_demo_hw.launch.py` 以 `hardware/` 为 topic_prefix，启动硬件节点和 Python 控制器。
2. 控制器直接订阅 `hardware/actuator_states`，在 `publish_motor_frame()` 中发布 `hardware/actuators_cmds`。此时已经经过 motor override，并包含完整的关节名、位置、速度、力矩和增益，是应录制的最终 ROS 指令。
3. 控制器发布最终指令时填写系统 ROS 时间；内部关节缓存则使用回调时刻，未传递反馈消息原始 header 时间。采集必须直接订阅源消息。
4. 双夹爪通过 `canfd_packet/rx`、`canfd_packet/tx` 独立传输。当前 Mod 配置左 bus=5、右 bus=6，电机 CAN ID=1，反馈 CAN ID=17。反馈解码含电机位置、速度、力矩及两种温度，不等于已标定的夹口毫米宽度或接触力。
5. `GripperSession._publish_target()` 构造最终夹爪指令；`BxiMotor.build_motor_packet()` 当前没有填写 header.stamp。这一处需要在实际发布入口统一补时间。
6. 已安装硬件二进制含关节反馈发布代码。反汇编构造函数看到 joint_callback 以 1 ms wall timer 调度（地址 0x292d2 设置参数 1，0x292e8 绑定 joint_callback，0x2930f 调用毫秒 timer）；这是名义回调调度周期，不是实测 1000 Hz，更不证明硬件每毫秒产生独立新样本。CAN 收发处理也有独立 1 ms timer，不可将其当成夹爪实际反馈频率。
7. IMU 在 `hardware/imu_data`；不同安装模块配置可见 200/500 Hz，但当前哪个发布端实际生效未知。禁止挑一个配置数字冒充实测。
8. 头部 RGB 默认 1920×1080@30、深度默认 848×480@30，RGB/Depth 同步和深度对齐默认关闭。多相机未映射时名称可能是 `SN_<serial>`，不能把设备枚举顺序当成安装位置。
9. 当前 `odom_callback` 标为仿真用途且为空，touch_callback 也为空。它们不作为本机已有可靠定位或接触传感器的证据。

### 按键和 VR 实际入口

- Mod 的 `shared_runtime_launcher.py` 将 pico-manager 路由到本目录 `auto_pose_manager.py`，不是直接运行通用 manager 主循环。
- `auto_pose_manager.py` 已使用 SingleXPressDetector，并在 `manager_state` 包里重复发送 X 复位会话、序号和事件时间。`arm_bridge.py` 已订阅该包并对复位去重。
- `manager_state` 仍带旧的 grip+A/grip+B 瞬时采集字段；本功能不消费它们，不在不同层各自再实现一套 toggle。
- 现有 Mod RTSP 节点输出 `rtsp://127.0.0.1:2212/video`，默认预览为 424×240，编码输出参数 60 FPS。该参数不代表源图像有 60 个新帧每秒。
- 本机绑定的必需 SDK API 是输入读取，没有确认可用的振动或原生 VR UI 写入接口。第一版反馈通过现有视频预览，不承诺振动。
- Mod 管理器按依赖顺序启动、逆序停止。当前多个进程仅有 3～5 秒关闭窗口；录制器必须单独设置足够的排空时间，不能沿用推流器的强杀时限。

## 数据契约

### 录制话题

话题在配置中明确列出，启动时解析并记录完整 ROS 名称。不得使用 `record -a`，不得在真机缺流时自动切到仿真。

| 默认来源 | ROS 类型 | 保存内容 | 默认要求 |
| --- | --- | --- | --- |
| `/hardware/head_depth_camera/color/image_raw` | sensor_msgs/msg/Image | 原始尺寸、encoding、step、像素、header | 必需，连续流 |
| `/hardware/head_depth_camera/depth/image_rect_raw` | sensor_msgs/msg/Image | 原始深度像素及 encoding，不转成彩色深度预览 | 必需，连续流 |
| 两路对应的 camera_info | sensor_msgs/msg/CameraInfo | 内参、畸变、投影及 frame_id | 每路至少一条有效记录；保存更新 |
| `/hardware/actuator_states` | communication/msg/ActuatorStates | 被命令帧选中的原始 name、position、velocity、effort 和两种温度；相同样本不重复保存 | 必需，订阅连续反馈 |
| `/hardware/actuators_cmds` | communication/msg/ActuatorCmds | actuators_name、pos、vel、torque、kp、kd | 必需，连续流 |
| `/canfd_packet/rx` | communication/msg/CANFDPacket | 当前双夹爪的原始反馈帧 | 左右各有新鲜有效反馈 |
| `/canfd_packet/tx` | communication/msg/CANFDPacket | 当前双夹爪目标和使能/退出原始帧 | 已能观察到双侧控制；特殊指令按事件保存 |
| `/hardware/imu_data` | sensor_msgs/msg/Imu | 原始姿态、角速度、线加速度及协方差 | 必需，连续流 |
| `/hardware/state_machine_info` | std_msgs/msg/String | 原始控制器状态 JSON | 保存；使用 JSON 内 stamp（若有效）作为源时间 |

默认 requirements 对应当前机器人配置。明确停用某个设备时只能通过采集配置调整，并在 manifest 声明缺少该模态，不自动降级。首版无需通用设备发现框架；允许指定相机逻辑名称，但开始录制前必须确认它对应真实头部相机。

全身按消息 name 保存全部可用关节，不按固定数组下标猜测。代码定义 31 关节：双臂各 7、双腿各 6、腰部 3、头部 2；头部是否启用须读实际配置和反馈。两个夹爪不属于这 31 关节。

CAN 筛选使用本 Mod 的 bus、can_id、master_id 配置。RX 核对 bus、标准 ID、长度和 payload 内电机 ID；TX 保留合法目标及使能/退出帧。保存原始帧为事实来源，解码值可离线生成，不新建冗余夹爪状态发布器。

不录制手柄位姿、扳机曲线、人体骨架、整包 PICO 数据、重复的内部关节转发、RTSP 编码输出。A 键只留下开始/停止事件所需的序号和时间。任务文字、成功/失败可在配置或后续标注中填写；按 A 停止不等于任务成功。

### QoS 和数据真实性

最终关节指令发布端使用 sensor-data QoS（BEST_EFFORT、VOLATILE、depth=1）。录制订阅不能无条件要求 RELIABLE，否则可能完全收不到指令。图像、关节、IMU 等高频录制订阅采用兼容的 sensor-data QoS，并使用有界接收深度；CAN 和状态字符串按实际发布端兼容设置。将实际 offered QoS 写入 bag 元数据/manifest。

有 header 的消息原样保留。记录端收到一条消息不能证明电机已经执行它；协议也没有给每条关节指令的执行确认。`effort` 按 SDK 字段含义保存，不擅自称为实测接触力。

## 简洁实现结构

### 进程和职责

```text
现有 PICO manager  单独 A 短按事件
        ↓ 现有 manager_state（session + sequence + monotonic_ns）
现有 arm bridge   转成一个 ROS 录制请求，保持事件身份
        ↓ /pico_clutch/recording/request
独立 raw recorder  唯一录制状态机 + 有界队列 + 单个磁盘线程
        ├── 原始 ROS 话题 → rosbag2 SQLite + 时间索引
        └── /pico_clutch/recording/status
                    ↓
独立 preview overlay  状态叠字 + 预览缩放
                    ↓ /pico_clutch/recording/preview
现有 RTSP 节点 → MediaMTX → VR
```

录制器使用 C++17 和本机 rosbag2_cpp，图像热路径不经过 Python JSON/base64。已知类型采用类型化订阅、提取 header、序列化一次后入队；单个磁盘线程调用 Writer 并写索引。JSON/YAML 处理尽量复用本机依赖，禁止为简单状态引入完整服务框架。预览节点可使用系统 Python/OpenCV，先缩到预览尺寸再绘制，避免处理全分辨率图像文字。

保留五个录制状态：IDLE、STARTING、RECORDING、FINALIZING、ERROR。READY/BLOCKED 是 IDLE 下展示的就绪情况，不再建一套状态机。SAVED 是最近一次结果提示，不是第六个持久状态。磁盘线程只报告工作结果，不另行处理 A 键。

请求和状态采用 std_msgs/msg/String JSON，避免修改已安装 communication 包。请求仅含 schema_version、manager_session、sequence、requested_monotonic_ns；动作语义固定为 toggle。状态包含录制器会话、状态、episode_id/path、elapsed_sec、简短 reason、最后处理的请求 ID、心跳时间。状态按 5 Hz 发布并在变化时立即发布，RELIABLE + TRANSIENT_LOCAL depth=1；预览收到旧 latched 状态后仍需等新心跳才能认为在线。

### A 键可靠性

新增独立 SingleAPressDetector，复用 X 的短按规则，默认最长 0.8 秒；A 与任意其他面键重叠即取消本次按压资格。启动已经按住 A 不触发；必须先观察到释放。不要把 grip/trigger 当成面键冲突。

每个 manager 会话独立递增 sequence，在 manager_state 中持续发送最新 A 事件身份，不发一次即失的布尔脉冲。bridge 建立基线后只转发新事件；新会话不会重放旧事件。录制器再按事件身份去重并拒绝过期请求（建议初值 1 秒）；遇到序号跳跃不得猜测执行多次 toggle，报告控制事件缺失，录制中按异常结束。无应用级无限重试，无按压请求队列。

STARTING/FINALIZING 中的额外 A 请求立即标为 busy 并消费，不延迟到之后执行。ERROR 条件消除后下一次新的 A 可以开始；恢复前不缓存按钮。停止请求不要求校准仍然有效。启动要求当前校准/遥操状态有效；退出遥操或重新校准期间正在录制的轨迹按中断收尾。

### 轨迹边界和启动

录制器进入 Mod 时提前建立订阅并维护少量最后观测及新鲜度，未录制时不缓存连续图像历史。A 到达后：

1. 在录制请求回调检查 required streams、时间基本有效性、目录和空间条件；进入 STARTING。
2. 由磁盘线程独占创建轨迹目录及 bag，写初始 manifest（status=in_progress）和配置快照。
3. 磁盘线程准备完成后，录制器确定 `start_receive_monotonic_ns` 并开启接收门，发布 RECORDING。记录请求时间与真实开始时间的差；不声称从物理按钮接触的瞬间已经录下数据。
4. 把先前收到的 camera_info 等静态上下文保存，并保留原始时间，索引标记 role=context。不得把缓存消息伪装成新到的数据。
5. 停止时立即确定 `stop_receive_monotonic_ns`，关闭接收门，进入 FINALIZING；只排空已接收且属于该轨迹的数据。区间明确为接收时间上的 `[start, stop)`。

用互斥回调组或同一短锁将请求和接收门切换串行化；磁盘 I/O 在锁外。首版不做录前视频缓存；开始时若缺前置关节样本，对齐工具标记无法匹配，不填零或跨轨迹借数据。

## 文件与写入契约

```text
/home/bxi/data/
├── 202610301930/
│   ├── bag/
│   │   ├── metadata.yaml
│   │   ├── raw_0.db3
│   │   └── raw_1.db3
│   ├── manifest.json
│   ├── timing.jsonl
│   ├── frames.jsonl
│   ├── events.jsonl
│   ├── quality.json
│   └── config/
└── 202610301930_2/
```

bag 分片文件实际前缀由 rosbag2 URI 决定，读者按 metadata.yaml 枚举，不能依赖示意的 raw_0 文件名。目录时间使用 Asia/Shanghai，以被接受的开始请求时间生成，真实边界另存纳秒值。目录创建用排他 mkdir 并在冲突时递增序号，不能先 exists 后覆盖。用根目录进程锁阻止两个录制器同时消费相同事件和写同一采集根；这是唯一录制器锁，不扩展成分布式锁。

`manifest.json` 至少包含 schema_version、episode_id、timezone、开始/结束请求时间、实际边界、录制状态（in_progress/complete/incomplete）、reason、task_text、task_outcome=unknown、话题类型与名称、关节布局、CAN 映射、时钟语义、软件/配置快照来源。任务失败与录制不完整是两个不同字段。

`timing.jsonl` 每条成功写入消息一条记录，包含 write_index、topic、topic_sequence、source_stamp_ns（可 null）、source_clock、receive_wall_ns、receive_monotonic_ns、timestamp_valid、role。write_index 对应写入顺序；关联 bag 时使用每话题记录序号和 bag timestamp，不假定 SQLite 的全局自增 ID 跨分片连续。同一时间戳多条消息允许存在，不篡改原时间制造唯一键。

采用 rosbag2 SQLite，serialization_format=cdr；默认分片 2 GiB。已有单一有界队列时关闭 rosbag2 的额外异步缓存，避免消息悄悄留在第二层不可观测队列。使用 resilient 预设并在 `sqlite.yaml` 显式配置 PERSIST 日志、NORMAL 同步和32 MiB SQLite页缓存；一个有界应用队列由单磁盘线程以同步批事务写入，不使用 OFF/MEMORY 或额外 rosbag 异步消息缓存。索引跟随成功写入生成并批量 flush，不对每条消息 fsync。`batch_delay_ms=20` 表示开始写入前最长聚合等待，并不保证以固定 50 Hz 提交；状态—动作帧与批提交频率是两回事。

正常结束的顺序是：关闭录制门 → 排空队列 → Writer.close 生成 metadata → flush/close 索引和事件 → 生成质量报告 → 原子替换最终 manifest → 发布 SAVED。必要的落盘同步在收尾完成，不把仅进入内存队列称为保存成功。

崩溃后留下 in_progress 即代表未完成；下次启动扫描这类轨迹并标记 interrupted，不自动删除、覆盖或无提示修复。只有需要时调用离线检查/reindex，不把每次启动都变成全盘重读。bag 和 sidecar 非跨文件事务，异常轨迹必须验证计数并标记缺口，不能承诺断电后零损失。

## 时间戳与离线对齐

### 时钟约定

- 原消息 header 不改写。没有 header 的状态消息可提取内部 stamp，并记录来源；解析失败保存原消息和空源时间。
- 在订阅回调入口同时采集系统 wall time 和 CLOCK_MONOTONIC；bag timestamp 用 receive_wall_ns。monotonic 用于边界、时长、超时及时钟跳变判断。
- 同时保存接收 wall 与 monotonic 的差值，检测系统时间跳变。明显跳变结束本条并标记不完整，不把跳变前后的 wall 时间强行拼成一条正常轨迹。
- 源时间只有在其时钟域和含义已确认后才能用于跨流精确匹配；时间数值接近 Unix 时间并不自动证明它是曝光时间。
- 夹爪所有实际发送入口（目标、使能、退出）填写同一 ROS 系统时间。反馈 header 语义需要验证驱动；现有 Python 解码中的 received_at 是回调 monotonic 时间，不是电机采样时间。
- camera_info 只提供相机内参等，不等于机器人到相机的外参。保存 URDF 中的安装变换及其来源，标明名义模型值；不得冒充实机标定。

保留 raw data 时不强求所有流同频。根据用户后续澄清，每条最终指令产生一个状态—动作帧；只读对齐工具按命令帧构造匹配索引或预览，不覆盖 bag，不在本阶段生成完整训练集。索引输出应分清 source-time 匹配与 receive-time 近似匹配；不同模式不能静默混用。

### 命令帧与因果截止（用户后续澄清）

`frames.jsonl` 每条对应一条实际最终关节指令，按名称保存弧度单位的 `q` 和 `q_target`、双方时间和 bag 索引；没有可配对反馈、反馈超龄或命令时钟关系不成立时 `q=null` 且标记原因。帧率由指令实际发布频率决定，目标约50 Hz，不能把这个目标当成已实测。反馈只缓存短时历史，以命令 header 的系统时钟时间为截止，选择此前录制器已收到的最近有效反馈；相同反馈复用时 bag 只保存一次。系统时钟是当前配置假设，现场须核对 `use_sim_time`。quality 的反馈写入计数是被选中样本；另外的回调频率可能包含硬件重复数据，不能称为独立新样本频率。

视觉对齐以命令帧为主轴，使用命令截止前已到达的最近 RGB，标记年龄和有效性，可为多条命令复用；深度需同时在 RGB 容差内且在对应命令截止前已到达。源时间模式还需明确确认跨流时钟域，且不能以较早的图像 header 掩盖较晚的接收时间。

### 对齐规则

| 流 | 离线规则 |
| --- | --- |
| 关节反馈 | 按名字匹配命令前已收到、且不超龄的最近有效反馈；不使用之后收到的数据、不跨轨迹借用 |
| 命令 | 每条实际最终指令产生一帧动作，记录发送/接收时间和配对索引，不平均离散事件 |
| 夹爪 | 按左右 bus 分开解码；连续反馈与离散使能/退出分开处理，保留原帧依据 |
| 深度 | 在命令截止前可用、与 RGB 最近且在容差内的深度可用于多帧，保留原始索引及 delta_ns |
| camera_info | 使用对该帧生效的参数版本；参数改变保留记录 |
| IMU | 索引命令截止前最近可用样本及年龄，不插值或估计 |

初始深度与 RGB 匹配容差为 20 ms，关节反馈相对命令发出时间的最大年龄为 100 ms；二者是可配置工程起点，最终按实测频率和误差确定，不是硬件精度声明。未确认源时间时显式降为接收时间近似。

训练 observation 必须符合部署可用性：只使用当时已收到的样本，不将后到数据当作当时在线可用。未来 action 窗口和控制延迟偏移由训练导出定义，raw 层不猜测。

## VR 显示和失联处理

预览节点订阅原始 RGB 以及录制器状态，复制/缩放后叠字到新话题；只把当前 Mod 的 RTSP hardware_topic 改到该预览话题。源图、源 header 和录包路径保持独立。真机推流使用显式 hardware 源；仿真测试单独配置，不能因为真机图像丢失而自动显示仿真画面。

| 显示 | 含义 |
| --- | --- |
| READY A TO RECORD | 所需流和存储条件就绪 |
| BLOCKED + reason | 缺流、未校准、路径不可写等明确原因 |
| STARTING | 正在创建本条记录 |
| 红点 REC + 轨迹名 + 时长 | 录制器确认已开始，心跳有效 |
| SAVING | 已停止接收，正在完成保存 |
| SAVED | 文件关闭并提交最终元数据成功，短暂展示 |
| REC ERROR + reason | 轨迹不完整或请求失败 |
| RECORDER OFFLINE | 状态心跳超过 1 秒未更新 |

用本地接收 monotonic 时间判断心跳，不只看 JSON 时间。预览定时刷新，即使相机停止出帧也能在最后帧或黑底显示 CAMERA STALE/录制错误，不能一直冻结旧 REC。预览节点本身或 RTSP 断开无法保证头显仍显示提示，必须在现场验收中明确；不在软件报告里把头显显示成功当作已验证。

## 缓冲 容量和异常策略

- 单个有界写入队列按字节计费，初始上限 256 MiB；订阅回调不能等待磁盘释放容量。超限停止本条并标记 queue_overflow，不能无声丢弃旧数据继续显示正常。
- 开始时和录制中检查磁盘空间。初始最低预留 10 GiB，可配置；为队列排空和元数据保留空间，不自动删历史轨迹。
- 默认新鲜度工程初值：图像/深度/关节/命令/IMU 0.5 秒，左右夹爪反馈 0.3 秒，状态字符串 1 秒；camera_info 是静态上下文，不使用连续流超时。CAN 使能/退出是事件，不能要求每周期出现。结合实测调整，不把边界值散落各模块。
- 若 required stream 在录制中超时、manager/bridge 失联、写入失败或退出 Mod，关闭录制门并按 incomplete 收尾。故障不发布机器人运动命令、不触发复位或刹车；现有控制链路负责机器人行为。
- 录制器启动后不自动继续上一条；恢复后必须有新的 A 事件。无无限重试、自动换盘、自动降画质、后台补录等隐式行为。
- 原图按 BGR8/RGB8 1080p30 加 848×480 16 位深度30估算：186624000 + 24422400 = 211046400 B/s，约 12.66 GB/分钟。计算只适用于该 encoding；运行时按实际 step×height×频率核算。
- 当前可见分区约 409 GiB 可用，持续写入带宽尚未实测。先跑短期可读回的合成负载，再做至少 10 分钟持续负载，要求应用队列不持续增长、无应用丢弃且关闭后全部读回。不能通过大缓存掩盖磁盘速度不足。

## 文件级实现任务

以下路径均相对 `mods/com.bxi.upper_body_clutch_teleop`。命名可按邻近代码小幅调整，职责不得重复。

| 文件 | 改动 |
| --- | --- |
| `pico/gear_sonic/utils/teleop/face_combo.py` | 增加 A 短按检测，X 和组合键行为保留 |
| `auto_pose_manager.py` | 增加 A 会话/序号/时间字段，manager_state 重复携带；不消费旧 toggle 字段 |
| `arm_bridge.py` | 读取 A 事件并转发 ROS 请求/必要的输入存活状态，重启建立新基线；不执行录包 |
| `gripper_session.py` | 给目标、使能、退出的实际发送消息统一填写 header.stamp；保持控制参数不变 |
| `native/raw_recorder/` | CMake 和 C++ 录制器，实现固定类型订阅、单状态机、队列、Writer、文件生命周期及索引 |
| `tools/build_raw_recorder.py` | 使用系统 ROS 环境构建到本 Mod 平台 bin，参考已有原生推流器构建方法 |
| `recording_preview.py` | 独立预览叠字节点，支持无图像时仍更新状态 |
| `recording.yaml` | 唯一采集配置：默认根目录、topic 映射、required 流、缓冲和时间参数、任务文字 |
| `tools/check_recording.py` | 只读 bag/索引一致性检查、频率/缺口统计，以及受限的时间匹配索引生成 |
| `mod.yaml` | 注册录制器和预览节点，调整该 Mod RTSP 输入、依赖和退出时限 |
| `tests/` | 针对按键、边界、异常、读回和叠字不污染源图的回归测试 |
| `README.md` | A 操作、命名规则、VR 含义、raw 格式和只读检查命令 |

录制器与预览独立于机器人控制进程，以 background affinity 运行，依靠状态心跳协调，不要求严格进程启动次序。现有 pico_manager、arm_ik_bridge 不得 depends_on 录制器，预览也不依赖录制器存活；本机管理器会停止故障节点的依赖者，这种依赖会把采集故障扩散到遥操并阻止 OFFLINE 显示。录制器等待输入心跳就绪，统一退出时自己完成收尾。SIGINT 收尾窗口初值 15 秒，强杀上限 30 秒；只有真实卡死才到强杀，正常不等待完整超时。进程异常重启只回到待机，原条标记 incomplete。整体不修改其他 Mod、不改关节控制频率、不重构 IK。

## 实施顺序和验收

1. **离线基线与格式**：构建本机 Writer 最小读写验证，明确环境和依赖；实现目录创建、SQLite 分片、manifest/索引、只读检查。此阶段不连接或启动硬件。
2. **录制核心**：实现已有类型的订阅/筛选、source/receive 时间、单状态机和写线程；用合成消息验证内容逐条等价和计数一致。
3. **按键接入**：A 事件经现有 manager_state 到录制请求；验证组合键隔离、去重、重连、busy 时不排队。保留 X 复位测试。
4. **夹爪时间与配置**：所有实际发送入口带时间，加入配置/URDF/消息定义快照。无法读取的运行参数明确记录，不影响已有静态证据。
5. **预览与生命周期**：叠字接入现有 RTSP，检查源图字节未改变；验证退出、相机断流、状态失联、重新进入。
6. **性能与现场验证**：做磁盘合成负载和仿真输入测试，再在真实 DDS 环境只读核实话题/序列号/频率/QoS/源时钟。真实头显验收由实际可连接环境完成，报告不得混淆离线和现场结果。

测试矩阵：

| 范围 | 必须通过的场景 |
| --- | --- |
| 按键 | A 短按一次/两次、长按、启动按住、ABXY、A+X、grip+A、重复包、过期包、会话改变 |
| 边界 | STARTING 不假报 REC、FINALIZING 不接下一条、停止边界无漏写队列内消息、不跨轨迹串数据 |
| 路径 | 分钟命名、同分钟后缀、已存在目录不覆盖、只读目录错误、不自动换根目录 |
| 数据 | 每种消息读回内容一致，左右夹爪筛选正确，camera_info 被缓存时保留源时间 |
| 时间 | 零/无/回跳源时间、系统时间跳变、重复时间戳、单调时间正常、跨流匹配超限标缺失 |
| 异常 | 队列满、磁盘空间低、写入错误、关键流断流、SIGINT、异常重启后不自动续录 |
| VR | 状态和录制器一致、停止后才 SAVED、心跳过期 OFFLINE、图像断流仍提示、原始图像无叠字 |
| 性能 | 合成持续负载无持续积压、应用计数一致、异常可收尾；实机控制延迟不因录制显著恶化 |

所有回放验证优先用 SequentialReader 直接读文件或隔离 ROS domain 的合成/仿真环境。bag 包含动作命令和 CAN TX，禁止为了查看数据直接向真实硬件 domain 执行不加筛选的 `ros2 bag play`。

现场只读调查参考命令（在已加载真实机器人环境的终端执行，不启动新硬件节点）：

```bash
ros2 topic list -t
ros2 topic info /hardware/actuator_states --verbose
ros2 topic info /hardware/actuators_cmds --verbose
ros2 topic info /hardware/head_depth_camera/color/image_raw --verbose
timeout 15s ros2 topic hz /hardware/actuator_states
timeout 15s ros2 topic hz /hardware/actuators_cmds
timeout 15s ros2 topic hz /hardware/head_depth_camera/color/image_raw
ros2 param dump /depth_camera_manager
```

hz 是该订阅端观察频率，额外订阅会增加负载；测量应逐路进行，并与录制器内部计数对照。图像不要用全量 echo 输出像素。

## 审查标准

功能审查以本文件的需求、数据契约和测试矩阵为准。复杂度审查要求：只有录制器拥有录制状态；只用一个写入队列；不为可控的内部输入重复做多层校验；必要边界校验集中在入口；不吞异常后继续显示成功；不引入未被需求使用的通用抽象或备用通道。

录制门、有限队列、空间检查、事件去重和正确异常收尾属于真实边界需求，应保留。自动故障恢复策略、跨平台大框架、多种录制后端、无界重试、每帧重复文件检查、未经需求授权的机器人保护动作属于额外复杂度，应删除。每次新增防御分支必须对应本机已知边界或测试场景，并能解释失败时对用户可见的行为。

最终交付须列明实现文件、实际测试结果、已修复审查项、尚未执行的现场检查。未经实时 DDS、实际磁盘目标路径或头显验证的项目不能标为通过。

## 证据索引

本机路径均以 `/opt/bxi` 为根，实施前以实际代码为准。

- [关节反馈消息](/opt/bxi/bxi_ros2_pkg/share/communication/msg/ActuatorStates.msg)
- [关节指令消息](/opt/bxi/bxi_ros2_pkg/share/communication/msg/ActuatorCmds.msg)
- [CAN 包定义](/opt/bxi/bxi_ros2_pkg/share/communication/msg/CANFDPacket.msg)
- [控制器最终命令与反馈回调](/opt/bxi/bxi_rl_controller_ros2_example/lib/python3.10/site-packages/bxi_example_py_elf3/bxi_example_demo.py)
- [硬件启动参数解析](/opt/bxi/bxi_rl_controller_ros2_example/lib/python3.10/site-packages/bxi_example_py_elf3/framework/mod_api/hardware_launch.py)
- [当前 Mod 清单](/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/mod.yaml)
- [实际 PICO 入口](/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/auto_pose_manager.py)
- [现有短按与组合键判定](/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/pico/gear_sonic/utils/teleop/face_combo.py)
- [按键包消费及 IK 桥](/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/arm_bridge.py)
- [夹爪发送与反馈订阅](/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/gripper_session.py)
- [夹爪打包与解码](/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/gripper.py)
- [相机默认配置](/opt/bxi/bxi_rl_controller_ros2_example/share/bxi_depth_camera/config/default.yaml)
- [相机发布语义与命名](/opt/bxi/bxi_rl_controller_ros2_example/share/bxi_depth_camera/README.md)
- [平台进程生命周期](/opt/bxi/bxi_rl_controller_ros2_example/lib/python3.10/site-packages/bxi_example_py_elf3/framework/runtime/mod_nodes.py)
- [本机 rosbag2 Writer 头文件](/opt/ros/humble/include/rosbag2_cpp/rosbag2_cpp/writer.hpp)
- [ROS 官方 Humble rosbag2 文档](https://github.com/ros2/rosbag2/tree/humble)：分片、SQLite、存储预设、QoS 及回放行为。



## 2026-10-30 离线实施与验收记录

- 原 WAL/NORMAL 逐条写入双图短测，约 19.4 组/秒，140 条后等效积压超过 256 MiB。PERSIST/NORMAL、32 MiB SQLite 页缓存及同步批事务的 30 秒混合压力试验完成 83,100 条，全部读回且图像像素一致；这只能证明短测。
- 在当前代理环境后台 CPU 8–15，双图 30 Hz、合成关节反馈回调 1000 Hz、命令 50 Hz、IMU 500 Hz、CAN 各 100 Hz、状态 10 Hz、仅保存命令选中的反馈；512 MiB 队列诊断约 363.68 秒后溢出。此前队列一度回落，但约 350 秒后快速增长，峰值 535,470,786 字节；36 个分片的 SQLite、metadata、timing 和 quality 均为 312,652 条，17,969 个状态—动作帧均标有效。该轨迹为 incomplete；这不是十分钟持续验收通过。上述频率仅为合成压力参数，不能作为真机频率。
- 默认队列仍为 256 MiB，不因 512 MiB 诊断失败而宣称扩大队列能解决吞吐。当前 SSD 上原始图像规格的长期持续采集未验证通过；不得降低图像质量或采样率掩盖。PERSIST/NORMAL 的含义和断电持久性以 [SQLite 官方 PRAGMA 文档](https://www.sqlite.org/pragma.html#pragma_synchronous) 为准。
- 运行架构是独立录制进程、单磁盘线程和有界队列；桥接只发布轻量事件，不等待录制器，也不与写线程共用控制锁。该结构不证明共享 CPU、内存和磁盘对实时控制零影响。
- 现场延迟验收须在相同场景和动作下多轮交替比较原遥操链路、新功能 IDLE 和 RECORDING 三组，记录控制周期 p50/p95/p99/max、deadline miss、及头显视频端到端延迟。已有框架 timing 诊断提供 p99/max、预算超限和 deadline miss；其余指标须按实际环境补测。真实 DDS、目标目录、头显与控制延迟均未在受限环境验证。

### 用户确认及功能回归

用户已知悉当前持续吞吐测试结果，并明确接受现阶段写入表现，停止继续做吞吐
调优和压测，转入功能联调；这不等于十分钟持续性能指标通过，也不证明录制
时控制延迟没有变化。

主代理最新独立复测：录制相关离线回归 24 项通过（1.49 秒），覆盖面键冲突、请求去重/忙碌/过期与跳号、
两条同分钟轨迹及相机参数复用、反馈缓存隔离、命令帧与因果时间、批次分片、
索引一致性、受控 sidecar 失败，以及预览状态和图像副本。它们没有创建真实
录制 ROS 图或驱动设备。原有 clutch、arm_pose_reset、posture_continuity 和
latency_path 测试在现有 launcher 选定的 PICO Python 环境与 Pinocchio 2.7 下
共 33 项通过（0.79 秒）。两组分别在所需运行环境执行，合计 57 项通过；这些仍是离线回归，不能替代真实硬件运行。

预览发布改用 `array('B', frame.tobytes())`，避免 ROS Python 图像字段赋值时
逐字节检查；新增测试确认发布像素与渲染结果完全一致。这不代表端到端视频
延迟已完成测量。

后续真实设备验收须核对话题、控制器时钟、QoS 和相机映射，并验证真实 A
启停、重复/组合键、轨迹、VR 状态及三组控制延迟。用户当前仅测试主控，
上述真实遥操与头显项目尚未执行，不得用合成 DDS 结果代替。


### 2026-10-30 隔离 DDS 与主控只读观测

- 隔离 DDS 测试使用 domain 173、CycloneDDS loopback 和独立合成话题，未启动
  真实硬件、控制器或 PICO。真实录制器及预览进程完成两条正常轨迹和一条
  SIGINT 中断轨迹：状态分别为 `complete`、`complete`、
  `incomplete/mod_shutdown`；各 30 个命令帧均有效，消息数分别为 512、502、
  502。busy/重复请求、bag 与索引计数、因果配对及原始 RGB 字节检查通过。
  预览 ROS 输出中观察到 READY、STARTING、REC、SAVING、SAVED、OFFLINE 与
  CAMERA_STALE。请求由合成发布者模拟桥接后的事件，不等于真实手柄 A 测试；
  预览话题的图像检查也不等于真实头显显示验收。报告保存在
  [隔离验证报告](/home/bxi/data/.validation/v20261030204005d0ef5793/report.json)，
  验证数据位于该 `.validation` 子目录，不混入正式轨迹。
- 生产 domain 22 在 normal 主控状态下只读观测约 12 秒，收到 12,001 条关节
  反馈和 600 条最终指令；该轮反馈含 29 个关节，未见头部关节。按接收时间
  进行的只读配对检查中，600 对有效、0 对无效，反馈年龄中位数 0.5072635 ms、
  p99 1.010885 ms、最大 1.061333 ms。这是该订阅端的观测和配对结果，不证明
  电机执行或控制器内部实际使用了同一条反馈。控制诊断增量为 595 个周期、
  2 次 deadline miss、0 次 budget overrun、0 次 skipped，fatal 为 null；没有
  录制前后对照，不能据此判断录制对延迟的影响。相关证据由主代理保存在
  `/home/bxi/data/.validation/live_main_202610302043/`。
- 本轮未收到任何真实相机帧，不能宣称真实相机采集通过；用户当前仅测试主控，
  真实 A 按键、PICO 遥操、头显预览以及原链路/IDLE/RECORDING 三组延迟对照
  均未测。隔离测试在 `.validation` 子目录写入成功，不代表正式录制路径和
  真实相机链路已完成现场验收。上述历史持续吞吐未达十分钟的限制仍然成立。

### 2026-10-30 头部相机恢复

此前未收帧已定位为 RealSense D435i（序列号 261222075719）开流超时后
持续 UVC/USB 控制错误。暂停相机管理器对此设备的重试，经 SDK
`hardware_reset()` 单独复位相机，再恢复原 `serial_no` 空值；未重启主控，
未改驱动源码或分辨率。20 秒实际观测：RGB 1920×1080 BGR8，582 帧、
约 29.134 Hz；深度 848×480 16UC1，595 帧、约 29.834 Hz；两路
CameraInfo 同时恢复。实际 RGB 截图已查看，现有 video_node 仍订阅该
彩色话题；尚未直接验证用户 App/头显端画面，也未确定故障最初诱因。
[恢复证据与截图](/home/bxi/data/.validation/head_camera_recovery_20261030/report.json)。

### 2026-10-30 后续相机断连与复位修正

20:54 内核先后报告 D435i、下级 USB Hub、读卡器和网卡断连；21:14:44
上级 Hub 重新枚举，21:14:45 D435i 重新出现，原相机管理器自动恢复。
本次未执行软件复位。直接订阅原始话题的 20 秒测试收到彩色 547 帧
（27.355 Hz）和深度 597 帧（29.826 Hz）；随后录制器 `ready=true`。
RTSP 输入是录制预览，它在断流时仍发送错误提示画面，因此 RTSP 30 Hz
不能作为原始相机出帧证据。
[此次相机恢复证据](/home/bxi/data/.validation/head_camera_reconnect_202610302114/report.json)。

复位按用户要求改为 5 秒；三次关节空间曲线保持起终点速度为零，起点取
最新最终下发目标，避免从指令切回实测导致目标回跳。现场只读保持状态中
观察到指令与实测最大约 0.0395 rad 偏差；这不证明是所有卡顿的唯一原因。
新代码需退出后重新进入遥操加载，真实动作流畅度尚未验证；X 短按松开
触发、A 录制的映射不变。

### 2026-10-30 更换 Hub 后的短测

现场换成 GenesysLogic 05e3:0626 USB3.1 Hub；D435i 以 USB 3（5000M）
连接，原相机进程自动恢复。主代理实际观察约 42 秒，彩色收到 1159 帧、
深度 1244 帧，端口过流计数均为 0，录制器 READY。随后用户要求停止长时间
观察并进入真实 A 键录制验收；计划的 6 分钟稳定性测试未完成。
[短测报告](/home/bxi/data/.validation/replacement_hub_20261030213440/report.json)。
复位时长已按用户最新要求改为 4 秒，原有 Python 插值逻辑不变。

### 2026-10-30 首条真实 A 键轨迹验收

现场确认前次误按其他键后，重新短按右手柄 A 两次。日志记录两次独立 A
按下/松开，轨迹 `/home/bxi/data/202610302139/` 正常结束为 `complete`，
请求序号为 1、2，时长 6.996 秒。离线读回检查通过：10 路话题合计
6480 条消息，bag 与 timing 索引计数及时间一致，350 条最终关节指令
对应 350 帧，实测约 50.027 Hz。349 帧关节配对有效；第 0 帧缺少
指令源时刻之前的本轨迹反馈，`q=null, valid=false, reason=missing_feedback`，
没有借用未来反馈。有效配对反馈年龄中位数 0.618 ms、p99 8.906 ms、
最大 10.727 ms。

彩色原始图像 199 帧、28.372 Hz，深度 210 帧、29.984 Hz；IMU、双夹爪
CAN 和相机参数均保存。按现有接收时间规则离线对齐，350 帧均有此前
RGB，285 帧有满足默认 20 ms RGB/深度容差且在动作前可用的深度，
其余 65 帧明确缺失配对，原始深度消息仍保留。左右夹爪反馈各匹配
349 帧。此次证明真实按键启停及落盘有效，不代表头显状态 UI 或
动作流畅度、录制前后延迟对照已验收。
[验收报告](/home/bxi/data/.validation/acceptance_202610302136/summary_202610302139.json)。
