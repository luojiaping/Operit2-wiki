---
title: 局域网发现、配对与加入 Space
module: sync
platforms: [android, ios, macos, windows, linux, ohos]
sources: [4]
date: 2026-11-11
---

## 概述

- 本页讲同一局域网内的设备如何被发现、如何配对、如何加入对方的 Space。`core/crates/node/runtime/src/peer/discovery.rs:187`
- 发现查询 `_operit-link._tcp.local.`，不枚举 IP 地址。`core/crates/node/runtime/src/peer/discovery.rs:187`
- 设备仅在已配置的网络监听器运行且 `discoveryEnabled` 启用时才广播。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1546`
- 默认监听器为 HTTP 与 WebSocket，监听 OS 分配的端口并绑定 `0.0.0.0`。`core/crates/node/runtime/src/PeerStateStore.rs:180`
- 已发现的 `nodeId` 只是拨号提示，不是授权依据。`core/crates/node/runtime/src/peer/discovery.rs:298`
- 配对本身不授予 Space 成员资格与业务权限：配对授权方向、Space 成员准入、业务权限分别检查，单向配对不产生反向授权。`docs/link-access-architecture.md:12`
- 加入复用任一方向的当前配对，配对建立方向只是传输历史，不是申请人权限；配对侧的批准仍是唯一的成员同意。`core/crates/node/runtime/src/peer/space_join.rs:173`
- 加入成功后成员关系进入 Space 同步，见 [[sync-overview|同步总览：Space 持久化同步]]。`core/crates/node/runtime/src/peer/space_join.rs:1333`

## AI 速览

- `subscribeDiscovery` — 经 Host 订阅局域网发现服务并缓存记录。`core/crates/node/runtime/src/peer/discovery.rs:187`
- `rememberDiscoveryRecords` — 为已配对与未配对节点保留当前服务端的端点。`core/crates/node/runtime/src/peer/discovery.rs:114`
- `reconnectionEndpoints` — 在已保存端点之前尝试 `discoveredPeerEndpoints` 返回的新发现地址，保留非网络载体。`core/crates/node/runtime/src/peer/discovery.rs:319`
- `saveAuthenticatedEndpoint` — 只提交已认证的地址。`core/crates/node/runtime/src/peer/discovery.rs:338`
- `DiscoveryState` — LAN 与目录两路发现记录的共享缓存。`core/crates/node/runtime/src/peer/discovery.rs:8`
- `refreshDiscovery` — 并行刷新 LAN、目录与 relay 三路发现来源。`core/crates/node/runtime/src/peer/discovery.rs:205`
- `discoveredPeerEndpoints` — 按 `nodeId` 筛选已发现对端并映射 transport。`core/crates/node/runtime/src/peer/discovery.rs:300`
- `PeerMessage` — Transport 公共消息，其未加标签的序列化直接保留 Link 信封。`core/crates/node/peer-link/src/lib.rs:54`
- `CoreLinkRequest` — Link 请求，含 Call、Watch、Push 三个变体。`core/crates/foundation/link/src/session.rs:45`
- `CoreLinkResponse` — Link 响应，含 Call、Watch、Push 三个变体。`core/crates/foundation/link/src/session.rs:45`
- `CoreLinkClient` — Link 客户端，入口为 `call`、`watchSnapshot`、`watch`、`openPush`。`core/crates/foundation/link/README.md:23`
- `CoreLinkSharedClient` — 共享 Link 客户端，入口与 `CoreLinkClient` 相同。`core/crates/foundation/link/src/lib.rs:23`
- `RoutedCoreRequest<T>` — 带 Space 路由元数据的请求，字段含 `spaceId`、`originNodeId`、`targetNodeId`、`ttl`、`routeKind`、`payload`。`core/crates/node/runtime/src/NodeSpaceService.rs:804`
- `refresh` — 加入请求的轮询入口：提交、查状态、采纳已批准的成员关系。`core/crates/node/runtime/src/peer/space_join.rs:1307`
- `request` — 加入请求入口，先执行 `prepareRequest`，再执行 `refresh`。`core/crates/node/runtime/src/peer/space_join.rs:556`
- `prepareSubmission` — 新建加入请求并保存到 OUTBOUND。`core/crates/node/runtime/src/peer/space_join.rs:615`
- `receive` — 网关侧接收加入命令的入口，接受 `requestJoin`、`cancelJoin` 与 `joinStatus`。`core/crates/node/runtime/src/peer/space_join.rs:745`
- `reconcile` — 加入记录的对账入口，依次执行 `expire`、`recoverCommittedApproval` 与 `assign`。`core/crates/node/runtime/src/peer/space_join.rs:314`
- `assignReviewer` — 评审员指派，本地节点有评审能力时优先选本地节点。`core/crates/node/runtime/src/peer/space_join.rs:233`
- `canReview` — 评审能力判定，要求节点未断开且同时具备加入与批准能力。`core/crates/node/runtime/src/peer/space_join.rs:167`
- `joinSnapshot` — 读取对端 Space 快照。`core/crates/node/runtime/src/peer/space_join.rs:1439`
- `callPeerSpace` — 在直接配对的对端上调用一个明确的 Space 方法。`core/crates/node/runtime/src/peer/space_projection.rs:314`
- `adoptApprovedMembership` — 采纳已批准的成员关系。`core/crates/node/runtime/src/peer/space_join.rs:1329`
- `cancel` — 取消加入请求，先持久化取消意图再发送取消。`core/crates/node/runtime/src/peer/space_join.rs:1423`
- `purgeDevice` — 配对被遗忘时退役加入申请与评审状态。`core/crates/node/runtime/src/peer/space_join.rs:687`
- `decide` — 评审员决策入口，要求本设备具备评审能力。`core/crates/node/runtime/src/peer/space_join.rs:1223`
- 主入口函数：`request`。`core/crates/node/runtime/src/peer/space_join.rs:556`
- 数据流向一句话：mDNS 发现提供拨号提示，配对建立已认证会话，`refresh` 轮询加入请求直至采纳已批准的成员关系。`core/crates/node/runtime/src/peer/space_join.rs:1307`

## 核心机制

- TXT 元数据必须包含 `nodeId`、`displayName` 与 `transports`。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1751`
- 不完整的广播被拒绝并给出诊断信息，不编造协议数据。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1751`
- 添加设备对话框执行 5 秒主动扫描。`apps/flutter/app/lib/ui/common/DeviceSpaceDiscoveryPanel.dart:287`
- 刷新时重启共享查询，同时保留订阅句柄，不只读旧快照，也不创建竞争的浏览器。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:243`
- 本地设备与已配对设备被有意排除在添加设备结果之外，包括当前离线的已配对设备。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1758`
- 被排除设备的已解析端点仍可供连接层使用。`core/crates/node/runtime/src/peer/discovery.rs:298`
- 可用性工作线程即使在添加设备对话框关闭时也订阅同一个 Host 浏览器。`core/crates/node/runtime/src/peer/availability.rs:118`
- 离线的已配对网络设备用排序后的已发现地址重连，已保存地址作为后备。`core/crates/node/runtime/src/peer/discovery.rs:314`
- 备选地址连接竞速（最多 3 路并发打开，有非 Relay 端点时 Relay 延迟 250 毫秒），打开后逐个有界认证（多端点 5 秒、单端点 20 秒），失败继续下一个。`core/crates/node/runtime/src/HostRuntimePeerService.rs:616`
- 可用性工作线程在已允许的出站网络对端离线时最多每 15 秒主动刷新共享浏览器，用 3 秒扫描覆盖全部对端；活通道消失时立即重查缓存路由并刷新发现。`core/crates/node/runtime/src/peer/availability.rs:238`
- 主动刷新可恢复错过的端口变更通告，失败的初始订阅在刷新中重试；扫描经 `startDiscovery` 启动查询、等待收集窗口后读快照，收集期间让出 Host 工作线程且可取消，不延迟关闭，健康通道不触发主动扫描。`core/crates/node/runtime/src/peer/discovery.rs:277`
- 会话握手核验期望节点并证明持有已有配对密钥后，运行时把成功的地址与 transport 持久化到出站配对记录。`core/crates/node/runtime/src/HostRuntimePeerService.rs:964`
- 端点持久化包含 OS 分配监听端口的变化，不需要新的配对码。`core/crates/node/runtime/src/peer/discovery.rs:338`
- 认证失败时已保存的端点保持不变。`core/crates/node/runtime/src/HostRuntimePeerService.rs:964`
- 并发的解除配对或凭据替换不会被进行中的连接撤销。`core/crates/node/runtime/src/peer/discovery.rs:341`
- 已建立的通道复用到失败为止，发现不会为在线对端再开一条通道。`core/crates/node/runtime/src/HostRuntimePeerService.rs:906`
- Windows、Linux、Android 与 OHOS 使用共享的原生 mDNS 提供方。`hosts/windows/src/lib.rs:84`
- Android 在守护进程打开套接字前获取 Wi-Fi 组播锁，在关闭后释放。`hosts/android/src/service_discovery.rs:13`
- 纯以太网 Android 硬件没有 Wi-Fi 组播过滤器可获取。`hosts/android/src/service_discovery.rs:28`
- iOS 与 macOS 使用系统 Bonjour DNS-SD 守护进程，不使用应用自有的 UDP 组播套接字。`hosts/apple/src/service_discovery.rs:1`
- 发现提供方可限制到嵌入方选定的接口地址，IPv4 与 IPv6 地址均可作为该接口。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:290`
- Flutter 应用在 iOS 与 macOS 上声明 `_operit-link._tcp` 与本地网络权限说明。`apps/flutter/app/ios/Runner/Info.plist:100`
- `ServiceDiscovery` 日志记录所选的原生浏览接口、已解析地址与端口、守护进程错误、广播与扫描总数。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:198`
- Apple 权限拒绝被明确报告，不会变成一次空的成功扫描。`hosts/apple/src/service_discovery.rs:764`
- 运行时记录本地、已配对、无效、可添加四类发现过滤总数。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1778`
- 两端都必须放行本地组播 DNS 流量（UDP 5353 到 224.0.0.251 / ff02::fb）与到已广播监听端口的入站连接。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:402`
- AP/客户端隔离、组播过滤与防火墙策略属于网络配置问题，不由另一发现协议绕过。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:402`
- v2 连接码携带节点 ID、显示名、实时网络地址与 5 分钟有效的随机邀请密钥。`core/crates/node/runtime/src/PeerConnectionCode.rs:15`
- 扫描器经连接码直接发起配对，打开连接前不要求手动输入配对码。`apps/flutter/app/lib/ui/common/DeviceSpaceDiscoveryPanel.dart:326`
- 二维码确认经已有的 SPAKE2 配对交换认证并提交 Space 加入请求，该路径两端都不显示手动配对码对话框。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:240`
- 同意绑定到所显示的 Space 与当前配对，旧邀请不能授权加入另一 Space。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1453`
- 二维码地址来自活动监听套接字与 Host 当前网络接口，通配符绑定、端口 0、环回与无作用域 IPv6 链路本地地址从不发布。`core/crates/node/runtime/src/PeerConnectionCode.rs:145`
- Host 枚举接口时不启动 mDNS 浏览器或广播，因此二维码连接在发现关闭时仍可用。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:625`
- 连接码不绕过防火墙，也不在隔离网络之间建立连通性。`core/crates/node/runtime/src/PeerConnectionCode.rs:145`
- CLI 命令 `operit2 cli link qr` 渲染黑白终端二维码。`apps/cli/src/cli/link.rs:248`
- Link 的三个基础操作是 Call、Watch、Push。`docs/link-access-architecture.md:16`
- 当前五种 transport 已统一承载标准 Link 消息，共享客户端具备完整三个操作族；路由行为和 Host 边界仍有待清理项。`core/crates/node/peer-link/src/transport/stream.rs:32`
- `CoreLinkRequest` 的 Call 变体为 `CoreCallRequest`。`edge/sdk/node/src/lib.rs:694`
- `CoreLinkRequest` 的 Watch 变体为 Snapshot、Open、Close。`core/crates/foundation/link/src/session.rs:45`
- `CoreLinkRequest` 的 Push 变体为 Open、Item、Close。`core/crates/foundation/link/src/session.rs:45`
- `CoreLinkResponse` 的 Watch 变体为 Snapshot、Opened、Event、Closed 或错误。`core/crates/foundation/link/src/session.rs:45`
- `CoreLinkResponse` 的 Push 变体为 Opened、ItemAccepted、Closed 或错误。`core/crates/foundation/link/src/session.rs:45`
- `watchSnapshot` 属于 Watch，`openPush`、发送 item 与关闭属于 Push 的生命周期，不增加基础操作族。`core/crates/node/runtime/src/CoreNodeRouter.rs:3306`
- `RuntimePeerService` 与 `PeerRouter` 都具备对应的节点通信入口。`edge/sdk/node/src/peer.rs:13`
- `SessionSpaceClient` 的 `openPush` 为输入流分配独立请求 ID，重校绑定的 Space 接入身份，再经同一已认证 Peer runtime 打开 Push。`core/crates/node/runtime/src/peer/space_client.rs:91`
- 控制目标 `$peer.pairing` 用于身份握手与配对确认。`core/crates/node/runtime/src/HostRuntimePeerService.rs:33`
- 控制目标 `$peer.session` / `data` 承载加密后的标准 Link 消息。`core/crates/node/runtime/src/peer/crypto.rs:341`
- Space 连接协商目标为 `node.space.connections`（`SPACE_CONNECTION_TARGET`），经普通路由 Call 进行；原 $peer.space-channel 已不存在。`core/crates/node/runtime/src/PeerRouter.rs:22`
- 会话保活经控制目标 $peer.channel 的 `ping` 方法进行；原 $peer.keepalive 已不存在。`core/crates/node/runtime/src/peer/crypto.rs:844`
- 会话先编码内层 `PeerMessage` 并加密，再用目标 `$peer.session`、方法 `data` 的 Call 二进制 args 发送；接收侧检查序号与认证标签，解密后恢复原始 Call、Watch、Push 消息。`core/crates/node/runtime/src/peer/crypto.rs:341`
- 匿名连接不能进入普通业务 dispatch，认证后每个业务入口仍重校授权。`core/crates/node/runtime/src/peer/dispatch.rs:140`
- `PeerStateStore` 的 `PAIRING_SERVICE_VERSION` 为 1，是持久化凭据格式，已有配对继续有效。`core/crates/node/runtime/src/HostRuntimePeerService.rs:6`
- `Hello` 的 `pairingProtocol` 与 `HelloReply` 的 `pairingProtocol` 协商新配对流程，当前为 2；新建配对要求双方都支持 2。`core/crates/node/runtime/src/HostRuntimePeerService.rs:218`
- 旧版本配对收到 `PAIRING_PROTOCOL_UPGRADE_REQUIRED`，需要先升级，而不是静默退回旧确认方式。`core/crates/node/runtime/src/HostRuntimePeerService.rs:41`
- finish 阶段把六位配对码作为 SPAKE2（Ed25519 group）口令，不再发送可用 root 离线校验的 HMAC。`core/crates/node/runtime/src/HostRuntimePeerService.rs:669`
- 确认次数受跨会话令牌桶限制（全局与单来源），新建配对的 start 也受创建速率限制。`core/crates/node/runtime/src/peer/pairing_throttle.rs:18`
- routeKind 取值为 Target、SpaceRoute、SpaceBinding、BindingWatch { generation } 四种。`core/crates/foundation/link/src/protocol.rs:1060`
- peer/dispatch.rs 在 Call、Watch、Push Open 的标准请求 args 中编码完整的 `RoutedCoreRequest`。`core/crates/node/runtime/src/peer/dispatch.rs:38`
- HTTP、WebSocket、TCP、Serial、Bluetooth 五种 transport 共用 `FramedPeerConnection` 消息层。`core/crates/node/peer-link/src/transport/stream.rs:32`
- MessagePack 是产品 Link 的统一编码。`core/crates/foundation/link/src/codec.rs:199`
- HTTP、WebSocket、TCP 使用同一个网络监听端口，每种 transport 只注册自己的处理器。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1546`
- 端口为 0 时只分配一次，后续 transport 使用实际端口；移除一种 transport 保留其它处理器，最后一种关闭后才释放端口。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1530`
- 裸 `ip:port` 用一次一次性 TCP 探测连接分类，发送 WebSocket 升级请求后按首个响应判定载体。`core/crates/node/peer-link/src/lib.rs:187`
- 探测判定规则为：`HTTP/…` 且状态 `101` 是 WebSocket，任何其他 `HTTP/…` 状态是 HTTP，无字节即断开是 TCP。`core/crates/node/peer-link/src/lib.rs:191`
- 判定后地址按载体规范化，pending 配对记录保存规范化后的端点，后续重拨与观测地址刷新使用同一路径。`core/crates/node/runtime/src/HostRuntimePeerService.rs:450`
- Transport 只通过 Host API 执行 I/O，不持有配对、Space 策略或业务 dispatch。`docs/link-access-architecture.md:7`
- 目标不可达必须保持目标语义并明确报告错误，禁止静默改成本机执行。`docs/link-access-architecture.md:24`
- 待清理项：不可达 Binding 改成本机，位置在 CoreNodeRouter 的 `effectiveBinding`，本次请求的有效执行节点被静默替换。`core/crates/node/runtime/src/CoreNodeRouter.rs:462`
- 待清理项：部分路由失败后更换下一跳重发，位置在 route_forwarding 的 `forwardOperation`，普通 target 可重提交，设备工具与硬件 target 被排除。`core/crates/node/runtime/src/route_forwarding.rs:109`
- 待清理项：串口地址规范化包含平台判断，位置在 serial transport 的 `endpointKey`，Windows 端口规范化仍位于 transport，Host 边界未完全收敛。`core/crates/node/peer-link/src/transport/serial.rs:13`
- Transport 消息协议与共享 Link 客户端已覆盖 Call、Watch、Push，Router 执行路径与 Host 边界仍需要代码层整改。`docs/link-access-architecture.md:7`
- `subscribeDiscovery` 的回调把每条记录交给 `rememberDiscoveryRecords`。`core/crates/node/runtime/src/peer/discovery.rs:192`
- `reconnectionEndpoints` 仅在已保存 transport 满足 `isDiscoverableTransport` 或为 `PeerTransport::Ice` 时使用已发现记录。`core/crates/node/runtime/src/peer/discovery.rs:319`
- `discoveredPeerEndpoints` 按 `nodeId` 等于目标节点筛选已发现对端。`core/crates/node/runtime/src/peer/discovery.rs:300`
- 已发现对端地址按 URL scheme 映射为 `PeerTransport`：`http`/`https` 为 Http，`ws`/`wss` 为 WebSocket，其余为 Tcp。`core/crates/node/runtime/src/peer/discovery.rs:304`
- 非 `PeerTransport::Ice` 的已保存端点在未包含于列表时作为后备追加到末尾，`PeerTransport::Ice` 的已保存端点不追加。`core/crates/node/runtime/src/peer/discovery.rs:329`
- `saveAuthenticatedEndpoint` 在当前 `sessionId` 或 `sessionSecret` 与原始记录不同时返回 `PEER_PAIRING_CHANGED` 错误。`core/crates/node/runtime/src/peer/discovery.rs:341`
- saveAuthenticatedEndpoint 在当前端点或 transport 已被操作员改动时直接返回成功，不覆盖操作员的改动。`core/crates/node/runtime/src/peer/discovery.rs:347`
- saveAuthenticatedEndpoint 在当前端点与 transport 已等于新地址时直接返回成功，不重复写回。`core/crates/node/runtime/src/peer/discovery.rs:348`
- saveAuthenticatedEndpoint 经 `updateOutboundEndpointLocked` 写回新端点与 transport。`core/crates/node/runtime/src/peer/discovery.rs:350`
- `DiscoveryState` 把 LAN 与目录两路发现记录收进同一个缓存。`core/crates/node/runtime/src/peer/discovery.rs:8`
- `CachedService` 的 `expires` 为空表示记录不过期。`core/crates/node/runtime/src/peer/discovery.rs:36`
- `rememberDiscoveryRecords` 把 LAN 记录以 `expires` 为空记入缓存。`core/crates/node/runtime/src/peer/discovery.rs:118`
- `refreshDiscovery` 并行刷新 LAN、目录与 relay 三路，交互与后台调用方用同一来源与部分失败语义。`core/crates/node/runtime/src/peer/discovery.rs:205`
- 目录通告记入缓存时过期时间取通告 TTL 与 `LEASE_MS` 的较小值。`core/crates/node/runtime/src/peer/discovery.rs:154`
- 目录缓存的未过期条目数达到 `MAX_PEERS` 时跳过新通告。`core/crates/node/runtime/src/peer/discovery.rs:145`
- 加入请求的存活期常量 `LIFETIME_MS` 为 15 分钟。`core/crates/node/runtime/src/peer/space_join.rs:22`
- 评审员离线宽限期常量 `OFFLINE_GRACE_MS` 为 30000 毫秒。`core/crates/node/runtime/src/peer/space_join.rs:23`
- 入站、出站、收件箱与结果四类加入记录分别由 `INBOUND`、`OUTBOUND`、`INBOX`、`RESULTS` 四个常量指向各自的运行时路径。`core/crates/node/runtime/src/peer/space_join.rs:18`
- `prepareRequest` 先以 `PairingDirection` 的 Either 校验与目标设备的当前配对。`core/crates/node/runtime/src/peer/space_join.rs:565`
- `prepareRequest` 在存在到同一设备的活动出站请求时直接返回该请求的 requestId，不新建请求。`core/crates/node/runtime/src/peer/space_join.rs:566`
- 新建的 `SpaceJoinRequest` 状态为 Pending，`expiresAt` 为当前时间加 `LIFETIME_MS`。`core/crates/node/runtime/src/peer/space_join.rs:636`
- 新建记录经 `saveRecord` 保存到 OUTBOUND。`core/crates/node/runtime/src/peer/space_join.rs:641`
- `prepareSubmission` 持 `MUTATION` 锁重校配对，要求源 Space 的 spaceId 与 spaceRevision 未变，并复用已有的活动出站请求。`core/crates/node/runtime/src/peer/space_join.rs:618`
- 在 `cancelRequested` 为真时先执行 `cancelRemote`，结果非活动时直接返回该结果。`core/crates/node/runtime/src/peer/space_join.rs:1309`
- 调用对端前以 `PairingDirection` 的 Either 重新校验与目标设备的配对。`core/crates/node/runtime/src/peer/space_join.rs:1315`
- 已提交时调用 `joinStatus` 并传入请求 id，未提交时调用 `requestJoin` 并传入 `submissionValue` 的提交内容。`core/crates/node/runtime/src/peer/space_join.rs:1317`
- 经 `callPeerSpace` 调用目标设备，并用 `remote.validate` 校验远端回复。`core/crates/node/runtime/src/peer/space_join.rs:1321`
- 重读最新本地记录，本地状态已非活动、已请求取消或状态已变化时直接返回最新本地请求，不应用远端回复。`core/crates/node/runtime/src/peer/space_join.rs:1323`
- 远端状态为 Approved 时要求附带成员收据，经 `adoptApprovedMembership` 采纳成员关系后把状态置为 Joined。`core/crates/node/runtime/src/peer/space_join.rs:1329`
- 发布前把远端请求的 `canApprove` 置为 false。`core/crates/node/runtime/src/peer/space_join.rs:1332`
- 经 `publishOutgoingResponse` 发布状态，发布结果为 Joined 时调用 `afterJoined`，其失败只记警告日志，不让刷新失败。`core/crates/node/runtime/src/peer/space_join.rs:1333`
- 收据的 Space id 须等于目标 Space id，且本地设备与目标设备都是该 Space 成员。`core/crates/node/runtime/src/peer/space_join.rs:1346`
- 采纳前经 `joinSnapshot` 重读当前目标快照，不用过时的批准快照，并校验目标 Space 仍包含申请人。`core/crates/node/runtime/src/peer/space_join.rs:1355`
- 源 Space 于批准后新增成员时（`currentMembers` 不是 `approvedMembers` 的子集）拒绝采纳，要求提交新的合并请求。`core/crates/node/runtime/src/peer/space_join.rs:1363`
- 采纳时导入设备画像与拓扑记录，应用控制操作后执行 `adopt` 采纳快照的 Space。`core/crates/node/runtime/src/peer/space_join.rs:1368`
- `receive` 在分派前以 `PairingDirection` 的 Either 校验与对端的当前配对。`core/crates/node/runtime/src/peer/space_join.rs:742`
- 入站待处理加入请求达到 64 个活动未过期请求时返回 Too many pending join requests 错误。`core/crates/node/runtime/src/peer/space_join.rs:882`
- 同一申请人到同一目标已有活动加入请求时返回 An active join request already exists 错误。`core/crates/node/runtime/src/peer/space_join.rs:885`
- `expire` 把目标 Space id 与当前 Space id 不符的 Pending 请求置为 Cancelled，把 `expiresAt` 已到的 Pending 请求置为 Expired。`core/crates/node/runtime/src/peer/space_join.rs:90`
- `canReview` 要求节点未断开，且同时具备 `network.members.join` 与 `network.approval` 能力。`core/crates/node/runtime/src/peer/space_join.rs:167`
- 当前评审员有能力且可达时保持指派并清空 `unavailableSince`，不在同等接近的对端之间来回切换。`core/crates/node/runtime/src/peer/space_join.rs:242`
- 评审员不可达且未满 `OFFLINE_GRACE_MS` 时保持原指派。`core/crates/node/runtime/src/peer/space_join.rs:248`
- 本地节点有评审能力时优先选本地节点，跳数为 0。`core/crates/node/runtime/src/peer/space_join.rs:251`
- 评审员变更时 `assignmentVersion` 加一。`core/crates/node/runtime/src/peer/space_join.rs:270`
- `reviewerHops` 等于所选节点的跳数加一。`core/crates/node/runtime/src/peer/space_join.rs:278`
- 快照读取要求对端支持快照分页，否则返回 `SPACE_PROTOCOL_INCOMPATIBLE` 错误。`core/crates/node/runtime/src/peer/space_join.rs:1446`
- 导出读取最多尝试 3 次（`0..3`）。`core/crates/node/runtime/src/peer/space_projection.rs:292`
- 仅在导出变化（`SPACE_EXPORT_CHANGED`）时重读，否则返回当次结果。`core/crates/node/runtime/src/peer/space_projection.rs:306`
- 取消发送后请求仍活动时调用 `refresh` 继续轮询。`core/crates/node/runtime/src/peer/space_join.rs:1429`
- purgePeerRecords 删除该设备的 INBOUND、OUTBOUND 与 INBOX 三类加入记录。`core/crates/node/runtime/src/peer/space_join.rs:707`
- `decide` 要求本设备具备评审能力，否则返回 This device cannot approve Space join requests 错误。`core/crates/node/runtime/src/peer/space_join.rs:1223`
- 网关在本地评审员有能力且 `qrJoinConsent` 匹配当前 Space 且未过期时直接批准该加入请求。`core/crates/node/runtime/src/peer/space_join.rs:830`

## 关键符号

- `subscribeDiscovery` — 经 Host 订阅 `_operit-link._tcp.local.`，回调把记录交给 `rememberDiscoveryRecords`。`core/crates/node/runtime/src/peer/discovery.rs:187`
- `rememberDiscoveryRecords` — 为已配对与未配对节点保留当前服务端的端点。`core/crates/node/runtime/src/peer/discovery.rs:114`
- `reconnectionEndpoints` — 在已保存端点之前尝试 `discoveredPeerEndpoints` 返回的新发现地址，保留非网络载体。`core/crates/node/runtime/src/peer/discovery.rs:319`
- `saveAuthenticatedEndpoint` — 只提交已认证的地址，不恢复已删除或已替换的凭据。`core/crates/node/runtime/src/peer/discovery.rs:338`
- `DiscoveryState` — LAN 与目录两路发现记录的共享缓存。`core/crates/node/runtime/src/peer/discovery.rs:8`
- `refreshDiscovery` — 并行刷新 LAN、目录与 relay 三路，交互与后台调用方用同一来源与部分失败语义。`core/crates/node/runtime/src/peer/discovery.rs:205`
- `discoveredPeerEndpoints` — 按 `nodeId` 筛选已发现对端，地址按 URL scheme 映射 transport。`core/crates/node/runtime/src/peer/discovery.rs:300`
- `PeerMessage` — Transport 公共消息，其未加标签的序列化直接保留 Link 信封。`core/crates/node/peer-link/src/lib.rs:54`
- `CoreLinkRequest` — Link 请求，Call 变体为 `CoreCallRequest`，Watch 变体为 Snapshot、Open、Close，Push 变体为 Open、Item、Close。`edge/sdk/node/src/lib.rs:694`
- `CoreLinkResponse` — Link 响应，Watch 变体为 Snapshot、Opened、Event、Closed 或错误，Push 变体为 Opened、ItemAccepted、Closed 或错误。`core/crates/foundation/link/src/session.rs:45`
- `CoreLinkClient` — Link 客户端，入口为 `call`、`watchSnapshot`、`watch`、`openPush`。`core/crates/foundation/link/README.md:23`
- `CoreLinkSharedClient` — 共享 Link 客户端，入口与 `CoreLinkClient` 相同。`core/crates/foundation/link/src/lib.rs:23`
- `SessionSpaceClient` 的 `openPush` — 为输入流分配独立请求 ID，重校绑定的 Space 接入身份，再经同一已认证 Peer runtime 打开 Push。`core/crates/node/runtime/src/peer/space_client.rs:91`
- `RoutedCoreRequest<T>` — 带 Space 路由元数据的请求，字段含 `spaceId`、`originNodeId`、`targetNodeId`、`ttl`、`routeKind`、`payload`。`core/crates/node/runtime/src/NodeSpaceService.rs:804`
- `FramedPeerConnection` — 五种 transport 共用的消息层。`core/crates/node/peer-link/src/transport/stream.rs:32`
- `PAIRING_SERVICE_VERSION` — `PeerStateStore` 的持久化凭据格式版本，值为 1。`core/crates/node/runtime/src/HostRuntimePeerService.rs:6`
- `LIFETIME_MS` — 加入请求的存活期常量，为 15 分钟。`core/crates/node/runtime/src/peer/space_join.rs:22`
- `OFFLINE_GRACE_MS` — 评审员离线宽限期常量，为 30000 毫秒。`core/crates/node/runtime/src/peer/space_join.rs:23`
- `INBOUND` — 入站加入记录的运行时路径常量。`core/crates/node/runtime/src/peer/space_join.rs:18`
- `OUTBOUND` — 出站加入记录的运行时路径常量。`core/crates/node/runtime/src/peer/space_join.rs:18`
- `INBOX` — 收件箱加入记录的运行时路径常量。`core/crates/node/runtime/src/peer/space_join.rs:18`
- `RESULTS` — 结果加入记录的运行时路径常量。`core/crates/node/runtime/src/peer/space_join.rs:18`
- `request` — 加入请求入口，先执行 `prepareRequest`，再执行 `refresh`。`core/crates/node/runtime/src/peer/space_join.rs:556`
- `refresh` — 加入请求的轮询入口。`core/crates/node/runtime/src/peer/space_join.rs:1307`
- `prepareRequest` — 加入请求准备入口，先校验当前配对。`core/crates/node/runtime/src/peer/space_join.rs:565`
- `prepareSubmission` — 新建加入请求并保存到 OUTBOUND。`core/crates/node/runtime/src/peer/space_join.rs:615`
- `prepareSubmission` — 持 `MUTATION` 锁重校配对与源 Space，复用已有活动出站请求。`core/crates/node/runtime/src/peer/space_join.rs:618`
- `receive` — 网关侧接收加入命令的入口。`core/crates/node/runtime/src/peer/space_join.rs:745`
- `reconcile` — 加入记录的对账入口。`core/crates/node/runtime/src/peer/space_join.rs:314`
- `expire` — Pending 请求的过期与取消处理。`core/crates/node/runtime/src/peer/space_join.rs:90`
- `canReview` — 评审能力判定。`core/crates/node/runtime/src/peer/space_join.rs:167`
- `assignReviewer` — 评审员指派。`core/crates/node/runtime/src/peer/space_join.rs:233`
- `paired` — 任一方向当前配对的校验。`core/crates/node/runtime/src/peer/space_join.rs:173`
- `joinSnapshot` — 读取对端 Space 快照。`core/crates/node/runtime/src/peer/space_join.rs:1439`
- `callPeerSpace` — 在直接配对的对端上调用一个明确的 Space 方法。`core/crates/node/runtime/src/peer/space_projection.rs:314`
- `adoptApprovedMembership` — 采纳已批准的成员关系。`core/crates/node/runtime/src/peer/space_join.rs:1329`
- `cancel` — 取消加入请求。`core/crates/node/runtime/src/peer/space_join.rs:1416`
- `purgeDevice` — 配对被遗忘时退役加入申请与评审状态。`core/crates/node/runtime/src/peer/space_join.rs:687`
- `decide` — 评审员决策入口。`core/crates/node/runtime/src/peer/space_join.rs:1223`

## 调用链

1. 发现订阅：`subscribeDiscovery` 经 Host 订阅 `_operit-link._tcp.local.`。`core/crates/node/runtime/src/peer/discovery.rs:187`
2. 记录缓存：回调把每条记录交给 `rememberDiscoveryRecords`。`core/crates/node/runtime/src/peer/discovery.rs:192`
3. 后台刷新：可用性工作线程在出站网络对端离线时经 `refreshDiscovery` 并行刷新 LAN、目录与 relay。`core/crates/node/runtime/src/peer/discovery.rs:205`
4. 重连选址：reconnectionEndpoints 在已保存的非 Ice 端点之前尝试新发现的地址，非 Ice 已保存端点作为后备追加到末尾。`core/crates/node/runtime/src/peer/discovery.rs:329`
5. 地址提交：握手认证成功后 saveAuthenticatedEndpoint 经 `updateOutboundEndpointLocked` 写回新端点与 transport。`core/crates/node/runtime/src/peer/discovery.rs:350`
6. 发起加入：`request` 先执行 `prepareRequest`，再执行 `refresh`。`core/crates/node/runtime/src/peer/space_join.rs:556`
7. 准备提交：`prepareRequest` 先以 `PairingDirection` 的 Either 校验与目标设备的当前配对。`core/crates/node/runtime/src/peer/space_join.rs:565`
8. 新建记录：新建的 `SpaceJoinRequest` 状态为 Pending，`expiresAt` 为当前时间加 `LIFETIME_MS`，经 `saveRecord` 保存到 OUTBOUND。`core/crates/node/runtime/src/peer/space_join.rs:635``core/crates/node/runtime/src/peer/space_join.rs:641`
9. 轮询入口：从 OUTBOUND 读取同意投影，状态非活动时直接返回本地请求。`core/crates/node/runtime/src/peer/space_join.rs:1307`
10. 取消优先：在 `cancelRequested` 为真时先执行 `cancelRemote`，结果非活动时直接返回该结果。`core/crates/node/runtime/src/peer/space_join.rs:1309`
11. 配对重校：调用对端前以 `PairingDirection` 的 Either 重新校验与目标设备的配对。`core/crates/node/runtime/src/peer/space_join.rs:1315`
12. 提交或查状态：已提交时调用 `joinStatus` 并传入请求 id，未提交时调用 `requestJoin` 并传入 `submissionValue` 的提交内容。`core/crates/node/runtime/src/peer/space_join.rs:1317`
13. 远端调用与校验：经 `callPeerSpace` 调用目标设备，并用 `remote.validate` 校验远端回复。`core/crates/node/runtime/src/peer/space_join.rs:1321`
14. 本地优先：重读最新本地记录，本地状态已非活动、已请求取消或状态已变化时直接返回最新本地请求，不应用远端回复。`core/crates/node/runtime/src/peer/space_join.rs:1323`
15. 批准采纳：远端状态为 Approved 时要求附带成员收据，经 `adoptApprovedMembership` 采纳成员关系后把状态置为 Joined。`core/crates/node/runtime/src/peer/space_join.rs:1329`
16. 发布状态：经 `publishOutgoingResponse` 发布状态，发布结果为 Joined 时调用 `afterJoined`，其失败只记警告日志，不让刷新失败。`core/crates/node/runtime/src/peer/space_join.rs:1333`
17. 网关接收：`receive` 接受 `requestJoin`、`cancelJoin` 与 `joinStatus` 三种方法。`core/crates/node/runtime/src/peer/space_join.rs:745`
18. 网关对账：`reconcile` 依次执行 `expire`、`recoverCommittedApproval` 与 `assign`。`core/crates/node/runtime/src/peer/space_join.rs:314`
19. 评审指派：当前评审员有能力且可达时保持指派并清空 `unavailableSince`。`core/crates/node/runtime/src/peer/space_join.rs:242`
20. 评审决策：`decide` 要求本设备具备评审能力，否则返回 This device cannot approve Space join requests 错误。`core/crates/node/runtime/src/peer/space_join.rs:1223`

## 来源

- `docs/link-access-architecture.md`（26 行）
- `core/crates/node/runtime/src/peer/discovery.rs`（357 行）
- `core/crates/node/runtime/src/peer/space_join.rs`（1565 行）
- `core/crates/node/runtime/src/HostRuntimePeerService.rs`（2617 行）
- `core/crates/node/runtime/src/PeerConnectionCode.rs`（242 行）
- `core/crates/node/runtime/src/peer/availability.rs`（260 行）
- `core/crates/node/runtime/src/peer/crypto.rs`（1052 行）
- `core/crates/node/runtime/src/peer/dispatch.rs`（464 行）
- `core/crates/node/runtime/src/peer/pairing_throttle.rs`（202 行）
- `hosts/common/operit-host-native-common/src/ServiceDiscovery.rs`（632 行）
- `hosts/apple/src/service_discovery.rs`（878 行）
- `hosts/android/src/service_discovery.rs`（68 行）
- `apps/flutter/app/lib/ui/common/DeviceSpaceDiscoveryPanel.dart`（1163 行）
