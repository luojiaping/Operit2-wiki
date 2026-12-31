---
title: ESP32 固件
module: edge
platforms: [esp32]
sources: 11
date: 2026-11-11
---

## 概述

- 固件是 ESP32-2432S028 的 Operit Edge 实现，分工见 [[edge-overview|Edge 总览与产品形态]]。`edge/boards/esp32/src/main.rs:63`
- 设备信息声明平台为 `esp32`、型号为 `ESP32-2432S028`，`customName` 为 `None`。`edge/boards/esp32/src/main.rs:197`
- README 记录 ESP32 是输入、输出与传输节点，上传用户文本与麦克风 PCM 到 Core，显示 Core 文本并播放 Core 音频。`edge/boards/esp32/README.md:3`
- README 记录固件不含模型 HTTP 客户端、provider 密钥或本地聊天引擎。`edge/boards/esp32/README.md:6`
- 固件拥有原生设备服务，edge.status 的 read 返回 `boardId`、`expression`、`ipv4`、`wifiSsid` 与 `wifiConnected`，不含配对码。`edge/boards/esp32/src/device_services.rs:35`
- README 记录没有 `ToolPkg` 在 ESP32 上执行。`edge/boards/esp32/README.md:83`

## AI 速览

- `runFirmware` — ESP-IDF 目标的异步固件主流程，由 `startFirmware` 在 Host 执行器任务中调度。`edge/boards/esp32/src/main.rs:118` `edge/boards/esp32/src/main.rs:73`
- `connectOrSetup` — Wi-Fi 连接或设置入口。`edge/boards/esp32/src/wifi.rs:58`
- `Esp32WifiMode` — Station 模式或设置 AP 模式。`edge/boards/esp32/src/wifi.rs:24`
- `Esp32RuntimeStorageHost` 的 `new` — 以 NVS 分区打开硬件快照载体。`edge/boards/esp32/src/runtime_host.rs:26`
- `Esp32ServiceDiscoveryHost` 的 `new` — 初始化 mDNS。`edge/boards/esp32/src/runtime_host.rs:117`
- `DeviceSpeech` — 设备音频传输会话，上传 PCM 到 Core 并接收文本或播放音频。`edge/boards/esp32/src/device_speech.rs:27`
- `callHandler` — 构造原生设备服务调用处理，返回 `Arc<EdgeCallHandler>`。`edge/boards/esp32/src/device_services.rs:7`
- `call` — 设备 preference 配置编辑端点。`edge/boards/esp32/src/device_preferences.rs:11`
- `WORK` — 单许可信号量，界定本地 Space 工作。`edge/boards/esp32/src/space_work.rs:5`
- `beginRecognition` — 开始识别。`edge/boards/esp32/src/device_speech.rs:204`
- `synthesize` — 合成语音文本。`edge/boards/esp32/src/device_speech.rs:266`
- `takeNativeUpdate` — 原生 UI 轮询语音相位与已完成文本。`edge/boards/esp32/src/device_speech.rs:290`
- 主入口为 `startFirmware`，它挂载 EventFD VFS、启动单一 Host 执行器并在亲和任务中运行异步 `runFirmware`。`edge/boards/esp32/src/main.rs:73` `edge/boards/esp32/src/main.rs:118`
- 数据流向一句话：固件上传用户文本与麦克风 PCM 到 Core，显示 Core 文本并播放 Core 音频。`edge/boards/esp32/README.md:3`
- 数据流向一句话：Core 拥有识别、合成、模型请求、聊天上下文、历史与插件执行。`edge/boards/esp32/README.md:5`

## 核心机制

### 配对

- Edge 配对使用接收设备上显示的六位码，UART 与 TCP 连接通用。`edge/boards/esp32/README.md:39`
- README 记录 Edge 配对不需要 Edge token。`edge/boards/esp32/README.md:40`
- README 记录配对与加入 Space 是分开的，加入 Space 须批准。`edge/boards/esp32/README.md:41`
- README 记录额外的已配对 Core 不替换当前 Space，也不获得其权限。`edge/boards/esp32/README.md:41`
- README 记录离开 Space 保留直接配对，本地解配动作移除已存配对。`edge/boards/esp32/README.md:42`
- README 记录固件允许两个同时入站会话，已存对端数受 NVS 容量约束。`edge/boards/esp32/README.md:43`
- 固件通过 mDNS 通告 `_operit-link`。`edge/boards/esp32/src/runtime_host.rs:137`
- 注：README 称 mDNS 通告 `_operit-edge._tcp`，与代码通告的 `_operit-link` 不一致，以代码为准。`edge/boards/esp32/README.md:32` `edge/boards/esp32/src/runtime_host.rs:137`
- mDNS 在 Wi-Fi netif 启动后才初始化，沿用同一 HostManager 注入该能力。`edge/boards/esp32/src/main.rs:266`
- mDNS 主机名为 operit-{nodeId}，通告 `_operit-link` 服务，属性含 nodeId、displayName 与 transports=tcp。`edge/boards/esp32/src/runtime_host.rs:140`
- `localAddresses` 直接读取 `WIFI_STA_DEF` 与 `WIFI_AP_DEF` 两个 netif 的地址。`edge/boards/esp32/src/runtime_host.rs:155`
- ESP32 的 `startDiscovery` 未实现，返回未实现错误。`edge/boards/esp32/src/runtime_host.rs:195`
- ESP32 的 `subscribe` 未实现，返回未实现错误。`edge/boards/esp32/src/runtime_host.rs:198`
- `pairingState` 以 `pairedPeers()` 非空判断已配对。`edge/boards/esp32/src/main.rs:354`
- `pairingState` 从 `pairingPrompts()` 取提示并经 `pairingCodeSelection.select` 选出显示的配对码。`edge/boards/esp32/src/main.rs:354`
- 配对码每 1 秒轮询刷新一次。`edge/boards/esp32/src/main.rs:563`
- `pairingState()` 失败时清空显示的配对码并保留上次已配对状态。`edge/boards/esp32/src/main.rs:569`
- AP 或离线启动时只丢弃未完成的配对（`discardPendingPairingsForUnsynchronizedClock`），不丢弃身份与对端。`edge/boards/esp32/src/main.rs:274`
- edge_unpair 动作对每个已配对对端调用 `removePairedPeer`，再重置设备 Space 界面、聊天路由与配对码。`edge/boards/esp32/src/main.rs:461` `edge/boards/esp32/src/main.rs:478`
- 被接纳进 Space 的设备使用持久的 `edge` 身份，不需要 `storage.provide`。`edge/boards/esp32/README.md:46`

### Wi-Fi 配置

- Wi-Fi 从设置页配置，或用 `OPERIT_WIFI_SSID` 与 `OPERIT_WIFI_PASSWORD` 配置。`edge/boards/esp32/README.md:31`
- 有 Wi-Fi 配置时先试 `tryStation`，失败则停止并切换到设置 AP；无配置时直接进入设置 AP。`edge/boards/esp32/src/wifi.rs:78`
- 密码为空时 Station 认证方式为 `AuthMethod::None`，否则为 `AuthMethod::WPAWPA2Personal`。`edge/boards/esp32/src/wifi.rs:112`
- Station 连接后等待 netif 就绪（`wait_netif_up`）。`edge/boards/esp32/src/wifi.rs:122`
- 设置 AP 的 SSID 为 `Operit-ESP32-Setup`，认证方式为 `AuthMethod::None`，最大连接数 4。`edge/boards/esp32/src/wifi.rs:131`
- 设置 AP 的网关为 192.168.4.1。`edge/boards/esp32/src/wifi.rs:145`
- Station 模式下状态栏 SSID 取配置的 Wi-Fi 名，IP 取站点 IPv4，并点亮绿灯 `LED_GREEN_PIN`。`edge/boards/esp32/src/main.rs:240`
- 设置 AP 模式下状态栏 SSID 为 `Operit-ESP32-Setup`，IP 为 192.168.4.1，并点亮红灯 `LED_RED_PIN`。`edge/boards/esp32/src/main.rs:250`
- Wi-Fi 已连接状态要求处于 Station 模式且 `stationConnected()` 为真。`edge/boards/esp32/src/main.rs:230`
- `stationConnected` 要求 Wi-Fi 已连接且站点 IPv4 非全零。`edge/boards/esp32/src/wifi.rs:41`
- 时间同步 `startTimeSync()` 只在 Station 模式下启动。`edge/boards/esp32/src/main.rs:232`
- `startTimeSync()` 的时区取编译期 `OPERIT_TIMEZONE`，缺省为 `CST-8`。`edge/boards/esp32/src/wifi.rs:32`

### Core 文本/语音节点与远端聊天

- README 记录固件不含本地聊天引擎，聊天上下文由 Core 拥有。`edge/boards/esp32/README.md:6`
- README 记录旧 `chat` preference 不再启用直连模型请求，可经 `edge.preferences` 端点移除。`edge/boards/esp32/README.md:49`
- README 记录身份、配对、Space 控制与小型加密设备 preference 持久化，聊天文本不持久化。`edge/boards/esp32/README.md:47`
- README 记录瞬态 scene 不持久化。`edge/boards/esp32/README.md:47`
- README 记录 Core 拥有的 `ToolPkg` 脚本可上传 `edge.scene` 资产，ESP32 渲染并处理本地 scene 输入。`edge/boards/esp32/README.md:81`
- README 记录 scene 上限为每包 8 KiB、总缓存 16 KiB。`edge/boards/esp32/README.md:83`
- 首个会话调用显式的 `ensureRoutedChat` 创建路由，该创建是幂等的。`edge/boards/esp32/src/edge_chat.rs:588`
- 普通读与发送从不隐式创建路由对象，订阅在创建确认成功后启动。`edge/boards/esp32/src/edge_chat.rs:584` `edge/boards/esp32/src/edge_chat.rs:595`
- README 记录同一 Space 内重连恢复订阅与当前聊天 ID。`edge/boards/esp32/README.md:67`
- README 记录重连不重放发送或新聊天动作。`edge/boards/esp32/README.md:68`
- README 记录聊天记录不写入 `NVS`。`edge/boards/esp32/README.md:66`
- 初始显示保持离线，直到 Core 接纳该 Edge。`edge/boards/esp32/src/main.rs:388`
- 路由轮询间隔 500 毫秒，Space 状态繁忙时跳过该轮。`edge/boards/esp32/src/main.rs:545`
- 路由轮询调用 `chatRoute.poll`，随后用 `edge_chat::isConnected()` 更新 Edge 就绪状态。`edge/boards/esp32/src/main.rs:547`
- README 记录远程聊天显示用 `chatMessagesWindowFlow`，可见文本预算 640 字节、15 行硬性文本行、每窗口最多 12 条消息行。`edge/boards/esp32/README.md:64`
- README 记录 C 文本缓冲为 1024 字节，包含发送者标签。`edge/boards/esp32/README.md:65`
- README 记录会话目录、跨聊天选择、远端历史分页与插件诊断屏已移除。`edge/boards/esp32/README.md:60`
- README 记录 UI 保留当前聊天显示、文本发送、新聊天请求、麦克风捕获、表情、连接状态、配对与 Space 控制。`edge/boards/esp32/README.md:59`
- README 记录浏览器转发至多 16,384 字节文本，其预览使用 511 字节 C 草稿缓冲。`edge/boards/esp32/README.md:70`
- README 记录超过草稿容量的原生输入被显式拒绝。`edge/boards/esp32/README.md:71`
- 超过 2,048 字节的发送经分块 Link push 按至多 2,048 字节的 UTF-8 块发送。`edge/boards/esp32/src/edge_chat.rs:1003`
- README 记录部分或过期的长文本发送从不作为截断消息提交，也不重试。`edge/boards/esp32/README.md:73`
- 两种聊天上下文规则的对照见 [[edge-esp32-chat|ESP32 聊天实现]]。`edge/boards/esp32/README.md:67`

### 设备 preference：上限与合并

- README 记录 `edge.preferences/read|set|remove` 仍可用于通用设备配置。`edge/boards/esp32/README.md:48`
- README 规定设备 preference 最多 24 个键，明文上限 6144 字节。`edge/boards/esp32/README.md:49`
- README 记录布局分区地址保持不变。`edge/boards/esp32/README.md:50`
- `call` 只处理 target 为 `edge.preferences` 的请求，其他返回 None。`edge/boards/esp32/src/device_preferences.rs:16`
- `read` 不带 key 时返回全部 preference 值。`edge/boards/esp32/src/device_preferences.rs:29`
- `read` 带 key 时返回该键的值，缺失返回 Null。`edge/boards/esp32/src/device_preferences.rs:31`
- `keys` 返回全部 preference 键的列表。`edge/boards/esp32/src/device_preferences.rs:38`
- `set` 与 `remove` 都要求参数含 `key`，缺失时报错。`edge/boards/esp32/src/device_preferences.rs:45`
- `set` 要求参数含 `value`，缺失时报错；`remove` 以 None 值调用同一 `store.set`。`edge/boards/esp32/src/device_preferences.rs:50`
- 未知方法返回 `Unknown device preference method` 错误。`edge/boards/esp32/src/device_preferences.rs:58`
- 设备 preference 同步任务每 3 秒尝试获取 `space_work::try_acquire()` 许可，拿不到就跳过该轮，拿到才调用 `synchronizePreferences()`。`edge/boards/esp32/src/main.rs:323`

### 原生设备服务

- `callHandler` 构造原生设备服务调用处理。`edge/boards/esp32/src/device_services.rs:7`
- 调用处理按 target 分发 `edge.status`、`edge.scene`、`edge.ui`，其他 target 返回 None。`edge/boards/esp32/src/device_services.rs:13`
- edge.status 的 `health` 方法返回 `runtimeHealthSnapshot()` 的快照。`edge/boards/esp32/src/device_services.rs:28`
- edge.status 的 read 返回 `boardId`、`expression`、`ipv4`、`wifiSsid` 与 `wifiConnected`。`edge/boards/esp32/src/device_services.rs:35`
- edge.ui 的 `chat` 动作返回 `edge_chat::snapshot()`。`edge/boards/esp32/src/device_services.rs:47`
- UI 调试参数超过 120 字节或含 NUL 字节时被拒绝。`edge/boards/esp32/src/device_services.rs:53`
- UI 调试请求带 2 秒截止期，超时未确认则不重试。`edge/boards/esp32/src/device_services.rs:59`
- UI 调试回复等待 3 秒超时。`edge/boards/esp32/src/device_services.rs:61`
- `pumpUi` 只在回复通道未关闭且未过截止期时执行挂起的 UI 请求，否则报告过期请求未执行。`edge/boards/esp32/src/device_services.rs:67`
- 健康快照含 `uptimeMs`、`heapFreeBytes`、`currentTaskStackHighWaterMark` 等字段。`edge/boards/esp32/src/main.rs:622`
- 健康快照的 `currentTaskStackHighWaterMark` 是响应请求的任务的栈高水位，不总是 UI 或主任务。`edge/boards/esp32/src/main.rs:626`

### 存储与内存

- 运行时 NVS 命名空间为 `operit_link`，快照键为 `snapshot_v2`。`edge/boards/esp32/src/runtime_host.rs:16`
- 检测到旧版 `snapshot_v1` 或 `files` 数据时拒绝过时存储格式，数据保持原样。`edge/boards/esp32/src/runtime_host.rs:38`
- 快照超过 NVS 条目预算时返回容量耗尽错误，写明所需与可用条目数。`edge/boards/esp32/src/runtime_host.rs:89`
- 存储仍用 `ONV3` 信封，逻辑存储上限为 12 KiB。`edge/boards/esp32/src/runtime_storage_codec.rs:3`
- 打包记录格式 2 使用存于 Flash 的不可变公开字段名字典，格式 0 与 1 仍可读。`edge/boards/esp32/src/runtime_storage_pack.rs:8`
- 打包记录字典不得重排或编辑，除非分配新的格式字节。`edge/boards/esp32/src/runtime_storage_pack.rs:9`
- 分配失败证据以 `ALLOCATION_FAILURE` 静态数组存于 `.rtc_noinit` 的 RTC RAM，在 panic 重启后保留。`edge/boards/esp32/src/main.rs:38`
- README 记录模拟器工作流保持 256 KiB 堆与 16/24/20 KiB 受守护任务栈。`edge/boards/esp32/README.md:161`
- README 记录模拟器工作流采样峰值堆为 203,752 字节且零分配失败。`edge/boards/esp32/README.md:161`
- README 记录模拟器把 Rust 堆限制为 256 KiB 并使用受守护任务栈。`edge/boards/esp32/README.md:177`
- 固件为整个生命周期挂载 EventFD VFS（`MountedEventfs::mount(8)`），供 Mio/Tokio 设备执行器唤醒使用。`edge/boards/esp32/src/main.rs:81`
- README 记录板不再在启动时分配未用的 76,800 字节 `RGB332` Wi-Fi 镜像，TFT 写入直达 SPI。`edge/boards/esp32/README.md:182`
- 串口 UART0 波特率 115_200，接收 FIFO 8192 字节。`edge/boards/esp32/src/main.rs:167`

### HTTP 与传输边界

- README 记录本产品省略可选的 HTTP 发现目录 `peer-directory`，mDNS、已存端点、TCP 与 UART 仍可用。`edge/boards/esp32/README.md:35`
- README 记录明文 HTTP 设置页保留，模型 HTTPS 请求属于 Core。`edge/boards/esp32/README.md:33`
- README 记录串口 Link 可离线使用，TCP Link 需要 Station 连接。`edge/boards/esp32/README.md:32`
- README 记录本板使用 IPv4，其 ESP-IDF 构建禁用 IPv6。`edge/boards/esp32/README.md:34`
- README 记录 SDK 默认仍为其他产品启用 HTTP 目录支持。`edge/boards/esp32/README.md:36`
- HostManager 注入串口、运行时存储与调度宿主，未注入设备 HTTP 宿主。`edge/boards/esp32/src/main.rs:213`
- README 记录浏览器使用固定 C UI，草稿设计器、AI 编辑面板及其部署 UI 已移除。`edge/boards/esp32/README.md:24`
- README 记录源码编辑与模拟器的 HTTP/USB 检查工具仍可用于二次开发。`edge/boards/esp32/README.md:25`
- README 记录模拟器复用板 TCP 适配器及其可失败的 512 字节读缓冲。`edge/boards/esp32/README.md:123`
- README 记录模拟器 TCP 适配器含取消与关闭行为，不用桌面 16 KiB 缓冲。`edge/boards/esp32/README.md:124`
- README 记录启动直连配置的 SSID，不做只供已禁用日志的额外全扫描。`edge/boards/esp32/README.md:128`

### 语音传输

- README 记录 `operit.device.speech` 保留 `requests` watch 与 `results` push。`edge/boards/esp32/README.md:75`
- README 记录 Edge 处理有界音频块、背压、取消与播放，Core 处理识别与合成。`edge/boards/esp32/README.md:76`
- README 记录语音断开使会话身份退役，迟到结果不能进入新请求。`edge/boards/esp32/README.md:77`
- README 记录完整音频往返需要 Core 语音处理器，与文本聊天路由相互独立。`edge/boards/esp32/README.md:78`
- 语音端点 target 为 `operit.device.speech`，音频块常量 `BLOCK` 为 4096 字节。`edge/boards/esp32/src/device_speech.rs:11`
- `watch` 只接受 target 为 operit.device.speech 且属性为 `requests` 的请求。`edge/boards/esp32/src/device_speech.rs:94`
- 语音处理器会话名非空且不超过 128 字节。`edge/boards/esp32/src/device_speech.rs:99`
- 已有语音处理器连接时，新的 `watch` 连接被拒绝。`edge/boards/esp32/src/device_speech.rs:98`
- 就绪事件携带协议号 2（`protocol` 为 2）。`edge/boards/esp32/src/device_speech.rs:108`
- `beginRecognition` 发送 `stt.begin`，参数为采样率 16000、单声道、16 位采样。`edge/boards/esp32/src/device_speech.rs:205`
- 已有进行中的语音任务时，新的 `begin` 返回请先结束当前语音任务的错误。`edge/boards/esp32/src/device_speech.rs:187`
- `synthesize` 拒绝空文本与超过 4096 字节的文本。`edge/boards/esp32/src/device_speech.rs:266`
- PCM 块须非空、不超过 `BLOCK`（4096 字节）且长度为偶数。`edge/boards/esp32/src/device_speech.rs:252`
- 识别文本按 `stt.text` 分块到达，每块不超过 2048 字节，累计待发布文本不超过 16384 字节。`edge/boards/esp32/src/device_speech.rs:329`
- `stt.result` 把累计文本作为完整结果发布，清空待发布缓冲并结束当前任务。`edge/boards/esp32/src/device_speech.rs:339`
- `takeNativeUpdate` 的 phase 为录音中 1、任务进行中 3、空闲 0，同一结果只随 `resultId` 变化取走一次。`edge/boards/esp32/src/device_speech.rs:290`
- 取消当前语音任务时记录错误、`resultId` 加一并排空播放队列。`edge/boards/esp32/src/device_speech.rs:279`
- TTS 音频块须非空且不超过 `BLOCK`（4096 字节），否则返回无效合成音频块错误。`edge/boards/esp32/src/device_speech.rs:370`
- 播放通道为 4 槽 `mpsc` 通道。`edge/boards/esp32/src/device_speech.rs:36`
- 语音处理器事件流为 4 槽有界通道（`boundedChannel(4)`）。`edge/boards/esp32/src/device_speech.rs:106`
- 收到与当前任务 ID 不符的语音响应时返回语音请求已过期错误，迟到结果不能进入新任务。`edge/boards/esp32/src/device_speech.rs:322`
- README 记录捕获以 512 字节块经 `DeviceSpeech` 传输流式发送。`edge/boards/esp32/README.md:280`
- README 记录录音限制为 300 秒，识别需要已接纳的 Core 语音处理器。`edge/boards/esp32/README.md:281`
- README 记录 USB `audio --text status|record|stop` 暴露现有音频状态。`edge/boards/esp32/README.md:297`

### 2026-12-02 验证记录

- README 记录 2026-12-02 测得完整 Core 文本/音频应用为 3,216,400 字节（3.07 MiB）。`edge/boards/esp32/README.md:103`
- README 记录当前应用比初始的 3,997,552 字节小 781,152 字节（19.54%）。`edge/boards/esp32/README.md:104`
- README 记录 3,997,696 字节应用分区有 781,296 字节空闲。`edge/boards/esp32/README.md:105`
- README 记录 2026-12-02 验证中 Link 默认 60 个、compact 63 个测试与 peer-link 79 个测试通过。`edge/boards/esp32/README.md:141`
- README 记录本次清理未声称物理测试，桌面计时与分配器结果不测整板内存。`edge/boards/esp32/README.md:180`

## 关键符号

- `runFirmware` — ESP-IDF 目标的异步固件主流程，由 `startFirmware` 在 Host 执行器任务中调度。`edge/boards/esp32/src/main.rs:118` `edge/boards/esp32/src/main.rs:73`
- `connectOrSetup` — Wi-Fi 连接或设置入口。`edge/boards/esp32/src/wifi.rs:58`
- `Esp32WifiMode` — Station 模式或设置 AP 模式。`edge/boards/esp32/src/wifi.rs:24`
- `Esp32RuntimeStorageHost` 的 `new` — 以 NVS 分区打开硬件快照载体。`edge/boards/esp32/src/runtime_host.rs:26`
- `Esp32ServiceDiscoveryHost` 的 `new` — 初始化 mDNS。`edge/boards/esp32/src/runtime_host.rs:117`
- `DeviceSpeech` — 设备音频传输会话。`edge/boards/esp32/src/device_speech.rs:27`
- `callHandler` — 构造原生设备服务调用处理，返回 `Arc<EdgeCallHandler>`。`edge/boards/esp32/src/device_services.rs:7`
- `call` — 设备 preference 配置编辑端点。`edge/boards/esp32/src/device_preferences.rs:11`
- `WORK` — 单许可信号量，界定本地 Space 工作。`edge/boards/esp32/src/space_work.rs:5`
- `acquire` — 等待本地 Space 工作许可。`edge/boards/esp32/src/space_work.rs:7`
- `try_acquire` — 非阻塞获取本地 Space 工作许可，拿不到返回 None。`edge/boards/esp32/src/space_work.rs:11`
- `is_busy` — 以可用许可数为 0 判断本地 Space 工作繁忙。`edge/boards/esp32/src/space_work.rs:15`
- `beginRecognition` — 开始识别。`edge/boards/esp32/src/device_speech.rs:204`
- `synthesize` — 合成语音文本。`edge/boards/esp32/src/device_speech.rs:266`
- `takeNativeUpdate` — 原生 UI 轮询语音相位与已完成文本。`edge/boards/esp32/src/device_speech.rs:290`
- `runtimeHealthSnapshot` — 健康快照。`edge/boards/esp32/src/main.rs:610`
- `ensureRoutedChat` — 首个会话调用的显式创建路由。`edge/boards/esp32/src/edge_chat.rs:588`

## 调用链

1. 启动时挂载 EventFD VFS（`MountedEventfs::mount(8)`），供 Mio/Tokio 设备执行器唤醒使用。`edge/boards/esp32/src/main.rs:81`
2. `connectOrSetup` 连接 Station Wi-Fi，失败或无配置时回落到设置 AP。`edge/boards/esp32/src/wifi.rs:58`
3. 时间同步只在 Station 模式下启动。`edge/boards/esp32/src/main.rs:232`
4. Station 模式下状态栏显示配置 SSID 与站点 IPv4，绿灯亮。`edge/boards/esp32/src/main.rs:240`
5. mDNS 在 Wi-Fi netif 启动后初始化。`edge/boards/esp32/src/main.rs:266`
6. 固件通告 `_operit-link`，配对使用接收设备上显示的六位码。`edge/boards/esp32/src/runtime_host.rs:137` `edge/boards/esp32/README.md:39`
7. 配对与加入 Space 是分开的，加入 Space 须批准。`edge/boards/esp32/README.md:41`
8. 接纳后 preference 同步任务每 3 秒尝试取 `space_work` 许可同步设备 preference。`edge/boards/esp32/src/main.rs:323`
9. 文本聊天：固件上传用户文本到 Core 并显示 Core 文本，不含本地聊天引擎。`edge/boards/esp32/README.md:3` `edge/boards/esp32/README.md:6`
10. 远端聊天：首个会话调用显式的 `ensureRoutedChat` 创建路由。`edge/boards/esp32/src/edge_chat.rs:588`
11. 路由轮询间隔 500 毫秒，Space 状态繁忙时跳过该轮。`edge/boards/esp32/src/main.rs:545`
12. 路由轮询调用 `chatRoute.poll`，随后用 `edge_chat::isConnected()` 更新 Edge 就绪状态。`edge/boards/esp32/src/main.rs:547`
13. 语音识别由 `beginRecognition` 以 `stt.begin` 发起。`edge/boards/esp32/src/device_speech.rs:205`
14. 识别文本按 `stt.text` 分块到达，每块不超过 2048 字节，累计待发布文本不超过 16384 字节。`edge/boards/esp32/src/device_speech.rs:329`
15. `stt.result` 把累计文本作为完整结果发布，清空待发布缓冲并结束当前任务。`edge/boards/esp32/src/device_speech.rs:339`
16. 解配：edge_unpair 对每个已配对对端调用 `removePairedPeer`。`edge/boards/esp32/src/main.rs:461`

## 来源

- `edge/boards/esp32/README.md`：固件说明文档，全文 313 行。
- `edge/boards/esp32/src/main.rs`：固件入口与主循环，全文 632 行。
- `edge/boards/esp32/src/runtime_host.rs`：NVS 存储后端与 mDNS 通告，全文 205 行。
- `edge/boards/esp32/src/wifi.rs`：Station 连接与设置 AP，全文 153 行。
- `edge/boards/esp32/src/device_services.rs`：原生设备服务分发，全文 74 行。
- `edge/boards/esp32/src/device_preferences.rs`：设备 preference 配置编辑端点，全文 67 行。
- `edge/boards/esp32/src/device_speech.rs`：设备音频传输协议，全文 656 行。
- `edge/boards/esp32/src/space_work.rs`：本地 Space 工作信号量，全文 17 行。
- `edge/boards/esp32/src/edge_chat.rs`：只引路由创建与长文本分块发送相关行，全文 1215 行，完整实现细节见 [[edge-esp32-chat|ESP32 聊天实现]]。
- `edge/boards/esp32/src/runtime_storage_codec.rs`：只引存储信封与逻辑上限相关行，全文 1049 行。
- `edge/boards/esp32/src/runtime_storage_pack.rs`：只引打包记录格式与字典相关行，全文 360 行。
- 范围说明：标有“README 记录/规定”的断言只以 README 文档为据，未在 seed 代码中逐行验证；其中 24 键与 6144 字节上限在 seed 文件内的 device_preferences.rs 中无对应常量，只以 README 为据；2026-12-02 的应用体积、测试通过数与堆峰值是 README 记录的当次验证结果，不是本次写作的实测。
- 本页“未注入设备 HTTP 宿主”以 main.rs 中 HostManager 构建链的注入项为据核验。
- 未读文件：除上述文件外，edge/boards/esp32/src/ 下其余 .rs 文件（如 audio.rs、settings.rs）不在本页 seed 范围内，未读未引。
