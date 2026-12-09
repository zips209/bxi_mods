# 模型部署 Mod

版本 0.3 使用 `elf3-execution-v1`：机器人在 deployment 中开放引导接口，主动建立两条到服务端的持久连接。连接后等待显式 start；每次观测发送全部 31 个关节、双夹爪与按头部、右腕、左腕顺序排列的三张彩色图像。轨迹按 START 声明的 controlled_indices 执行。

进入时沿用本地默认姿态复位；stop 保持已发目标，reset 单独复位。控制失联撤销会话，重连不会自动开始。停止确认不等于物理静止，复位轨迹结束不等于实测到位。

保留现有增益、重力补偿、限位、夹爪标定、IMU 保护，以及已验收的 `arm_pose.py` 复位算法。配置仅包含硬件、默认姿态、相机和连接参数；机器人不保存模型类型或权重信息，不通过 SSH 启动服务器。

共享密钥在 `.shared_key`（安装器生成，0600），可用 `ELF3_SHARED_KEY` 覆盖；引导 GET /info 和 POST /connect 使用 X-Shared-Key。默认端口 8089，两路服务端端口由引导请求提供。两端需配置相同密钥和图像尺寸。

`control.sh` 调用 4090 HTTP API，设置 `ELF3_SERVER_URL=http://服务器IP:8088` 后使用 status/models/connect/start/stop/reset/disconnect。start 需要 --model-id，connect 需要 --robot-ip。202 仅表示提交，用 status 查看结果。

源码、完整升级回滚工具及离线验收记录：`/home/bxi/code/szp/model_deployment`。升级不主动重启主控或触发运动；重新加载后才生效。旧版 stop 自动复位，新版 stop 保持，回滚需同时使用匹配服务端协议。
