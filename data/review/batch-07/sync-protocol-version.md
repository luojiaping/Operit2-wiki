---
title: 协议版本与构建指纹
module: sync
platforms: [all]
sources: [10]
date: 2026-11-11
---

## 概述

- Core 与 Edge 共用一个兼容性身份，用于配对、路由和同步。`core/crates/node/runtime/src/PeerProtocol.rs:1`
- 软件发布版本和通信协议版本分别回答是否值得升级与能否正确理解对方，不同平台可以独立发布。`docs/link-access-architecture.md:26`
- 只有协议版本控制互通，配对、路由和同步共用同一兼容性身份，配对见 [[sync-discovery-join|局域网发现、配对与加入 Space]]。`core/crates/node/runtime/src/PeerProtocol.rs:1`
- 协议版本不同返回 `PEER_PROTOCOL_MISMATCH`。`core/crates/node/runtime/src/PeerProtocol.rs:13`
- 设备资料中软件版本 `coreVersion` 与协议版本 `protocolVersion` 是两个独立字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:2168`
- `core/peer-protocol.json` 是协议版本记录，构建校验当前指纹与最后一条记录一致。`core/crates/node/runtime/build_support/peer_protocol.rs:28`
- 构建递归扫描 runtime application 源码树，仅收集带路由注解的方法契约。`core/crates/node/runtime/build.rs:68`
- 指纹输入只有注解路由声明与签名集合，不做全文扫描。`core/crates/node/runtime/build.rs:25`
- 最新协议版本为 `version` 59。`core/peer-protocol.json:232`
- 协议版本不匹配返回 `PEER_PROTOCOL_MISMATCH`。`core/crates/node/runtime/src/PeerProtocol.rs:13`
- 缺少协议声明返回 `PEER_PROTOCOL_UPGRADE_REQUIRED`。`core/crates/node/runtime/src/PeerProtocol.rs:14`
- 同步总览见 [[sync-overview|同步总览：Space 持久化同步]]。`core/crates/node/runtime/src/PeerProtocol.rs:1`

## AI 速览

- `core/peer-protocol.json` — 协议版本记录，构建校验当前指纹与最后一条记录一致。`core/crates/node/runtime/build_support/peer_protocol.rs:28`
- `operit_core_route` — 构建只提取带此注解的方法签名与路由元数据。`core/crates/node/route-macros/src/lib.rs:101`
- `revisions` — 版本与 hash 的历史记录，共 58 条。`core/peer-protocol.json:2`
- 最新记录为 `version` 59，hash 为 `0a143e70a8ccf22a3bf835c626011a2fe43fd5c0bbed13cd86e62aa6d3564e65`。`core/peer-protocol.json:232` `core/peer-protocol.json:233`
- `operit-peer-session-fragments-deflate-v2` — 认证会话分块标识，是指纹的固定输入。`core/crates/node/runtime/build_support/peer_protocol.rs:9`
- `maxMessageBytes` — 逻辑载荷预算，物理会话帧可以更小并走认证分块。`core/crates/node/runtime/src/RuntimePeerService.rs:56`
- `PEER_PROTOCOL_MISMATCH` — 协议版本不匹配时返回的错误。`core/crates/node/runtime/src/PeerProtocol.rs:13`
- `PEER_PROTOCOL_UPGRADE_REQUIRED` — 缺少协议声明时返回的错误。`core/crates/node/runtime/src/PeerProtocol.rs:14`
- `protocolVersion` — 设备资料中的协议版本字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:44`
- `VERSION` — 本端协议版本常量，兼容判断只比较对端版本与它。`core/crates/node/runtime/src/PeerProtocol.rs:24`
- 主入口函数：`synchronizeConsistency`。`core/crates/node/runtime/src/SyncConsistency.rs:56`
- 数据流向一句话：构建扫描带路由注解的方法，提取签名与路由元数据算 SHA-256 指纹。`core/crates/node/runtime/build.rs:68`
- 数据流向一句话：业务同步通过 `PeerSyncMethod::Protocol` 读取最终目标的协议版本。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:731`

## 核心机制

- 构建递归扫描 runtime application 源码树，仅收集带路由注解的方法契约。`core/crates/node/runtime/build.rs:68`
- 指纹签名含目标类型与完整方法签名。`core/crates/node/runtime/build.rs:128`
- 指纹路由元数据含方法名、binding、目标类型、call/watch/event/push 类型、生命周期、权限、创建规则和反向流元素类型。`core/crates/node/runtime/build.rs:152`
- 声明与签名以有序集合收集后按 JSON 编码，生成的分发代码本身不参与哈希。`core/crates/node/runtime/build.rs:171`
- 收集路由契约时排除方法体，未注解方法不进入指纹。`core/crates/node/runtime/build.rs:68`
- 指纹输入只有注解路由声明与签名集合，不做全文扫描。`core/crates/node/runtime/build.rs:25`
- 版本账本含 v23 记录，历史记录不可改写，只能追加更高版本。`tools/tests/check_peer_protocol.py:32`
- 自动版本检查覆盖注解路由契约与认证会话分块标识。`core/crates/node/runtime/build_support/peer_protocol.rs:8`
- 签名引用类型的内部字段不自动展开，语义变化靠在同一账本追加版本声明。`core/crates/node/runtime/build_support/peer_protocol.rs:62`
- 指纹只在编译期检查，从不嵌入协议消息，运行时不比较 hash。`core/crates/node/runtime/src/PeerProtocol.rs:21`
- 认证会话分块标识 `operit-peer-session-fragments-deflate-v2` 是指纹的固定输入。`core/crates/node/runtime/build_support/peer_protocol.rs:9`
- 连接与投影都要求对端声明统一协议版本。`core/crates/node/runtime/src/PeerProtocol.rs:61`
- `maxMessageBytes` 是逻辑载荷预算，物理会话帧可以更小并走认证分块。`core/crates/node/runtime/src/RuntimePeerService.rs:56`
- hello 声明本端帧上限，transcript 同时绑定 `clientMaxFrameBytes` 与 `serverMaxFrameBytes`，通道使用两者较小值。`core/crates/node/runtime/src/HostRuntimePeerService.rs:676` `core/crates/node/runtime/src/HostRuntimePeerService.rs:754`
- 每块未压缩有效负载最多 64 KiB，达到 1024 字节且压缩后更小时载荷用 DEFLATE，载体含 TCP、HTTP、WebSocket、串口和蓝牙。`core/crates/node/runtime/src/peer/crypto.rs:22` `core/crates/node/peer-link/src/transport/mod.rs:110`
- 每块经 `$peer.session` 的 `data` 信封发送，明文前 16 字节依次为大端 u64 的完整消息字节数与带 DEFLATE 标志位的未压缩偏移（最高位为压缩标志，低位为偏移），头和内容一起加密认证，nonce 逐块递增。`core/crates/node/runtime/src/peer/crypto.rs:340` `core/crates/node/runtime/src/peer/crypto.rs:391` `core/crates/node/runtime/src/peer/crypto.rs:312`
- 接收端检查长度、偏移、认证和顺序，收齐后才交付完整的原始逻辑消息。`core/crates/node/runtime/src/peer/crypto.rs:464`
- 部分接收状态跨共享 reader 的 future 取消保留，错误或断线后释放，不交付半条消息。`core/crates/node/runtime/src/peer/crypto.rs:332`
- 接收只累积实际收到的已认证字节，不按对端声明的总长度预分配。`core/crates/node/runtime/src/peer/crypto.rs:335`
- 分块的成功写入与认证接收都递增通道活动计数，持续传输计入活动。`core/crates/node/runtime/src/peer/crypto.rs:479`
- 分块复用既有会话信封，不建立额外连接，写入失败直接向调用方报告。`core/crates/node/runtime/src/peer/crypto.rs:395`
- hash 必须是 64 位小写十六进制。`core/crates/node/runtime/build_support/peer_protocol.rs:22`
- Cargo 构建校验路由指纹与账本一致，检查脚本把账本与 PR 基线比较，拒绝改写历史。`tools/tests/check_peer_protocol.py:5`
- 本地账本检查命令为 python3 tools/tests/check_peer_protocol.py --base HEAD。`tools/tests/check_peer_protocol.py:38`
- 本地构建检查命令为 cargo check --manifest-path core/Cargo.toml -p operit-node-runtime --no-default-features --features peer-runtime。`core/crates/node/runtime/Cargo.toml:14`
- 未声明统一协议版本的对端在握手与投影阶段被拒绝并要求升级。`core/crates/node/runtime/src/PeerProtocol.rs:61`
- 软件版本更新不改变已记录的协议版本。`core/crates/persistence/store/src/CoreSpaceStore.rs:2162`
- 破坏互通的修改统一在协议账本追加更高版本，不另设兼容协商。`core/crates/node/runtime/build_support/peer_protocol.rs:28`
- 账本中 v26 的 hash 与 v24 相同，语义修订可以沿用当前 hash。`core/peer-protocol.json:105`
- 在 `revisions` 末尾追加记录并递增 `version`，仅语义变化时 hash 可以不变，历史记录保持原样。`core/crates/node/runtime/build_support/peer_protocol.rs:65`

## 关键符号

- `operit_core_route` — 构建只提取带此注解的方法签名与路由元数据。`core/crates/node/route-macros/src/lib.rs:101`
- `revisions` — 版本与 hash 的历史记录，共 58 条。`core/peer-protocol.json:2`
- `operit-peer-session-fragments-deflate-v2` — 认证会话分块标识，是指纹的固定输入。`core/crates/node/runtime/build_support/peer_protocol.rs:9`
- `maxMessageBytes` — 逻辑载荷预算，物理帧可以更小。`core/crates/node/runtime/src/RuntimePeerService.rs:56`
- `$peer.session` 的 `data` — 认证会话分块的发送信封。`core/crates/node/runtime/src/peer/crypto.rs:340`
- `PEER_PROTOCOL_MISMATCH` — 协议版本不匹配时返回的错误。`core/crates/node/runtime/src/PeerProtocol.rs:13`
- `PEER_PROTOCOL_UPGRADE_REQUIRED` — 缺少协议声明时返回的错误。`core/crates/node/runtime/src/PeerProtocol.rs:14`
- `protocolVersion` — 设备资料中的协议版本字段，拓扑状态比较它。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1535`
- `PeerSyncMethod::Protocol` — 读取最终目标协议版本的方法，适用于中继路由。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:731`
- `VERSION` — 本端协议版本常量，兼容判断只比较对端版本与它。`core/crates/node/runtime/src/PeerProtocol.rs:24`
- `consistencyReports` — 经 `callSide` 对远端与本地两端都发 `PeerSyncMethod::SyncConsistency` 取报告。`core/crates/node/runtime/src/SyncConsistency.rs:46`
- `reportsAtExchange` — 要求本地与远端报告的 `boundary` 分别等于各自收据经 `digest` 算出的值。`core/crates/node/runtime/src/SyncConsistency.rs:237`
- `verifyReports` — 先经 `checkOwnerErrors` 校验两侧报告无错误，再返回 `correctionPlans` 是否为空。`core/crates/node/runtime/src/SyncConsistency.rs:283`

## 调用链

1. 修改协议相关源码：启用 route-catalog 的构建会扫描路由并生成协议版本常量。`core/crates/node/runtime/build.rs:25`
2. 指纹变化：指纹与账本不一致时构建失败并打印应追加的版本与 hash。`core/crates/node/runtime/build_support/peer_protocol.rs:28`
3. 追加记录：在 `revisions` 末尾追加记录并递增 `version`，仅语义变化时 hash 可以不变，历史记录保持原样。`core/crates/node/runtime/build_support/peer_protocol.rs:65`
4. 回归验证：再次构建并执行 Core / Edge 互通回归；不同平台可以独立发布软件。`docs/link-access-architecture.md:26`
5. 配对与重连：新配对与已有凭据重连的 transcript 都包含协议版本字段 `protocol`。`core/crates/node/runtime/src/peer/crypto.rs:285`
6. 投影协商：空间投影协商校验对端声明的同一协议版本。`core/crates/node/runtime/src/peer/space_projection.rs:31`
7. 业务同步：业务同步通过 `PeerSyncMethod::Protocol` 读取最终目标的协议版本，适用于中继路由。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:731`
8. 拓扑比较：拓扑状态比较设备资料中的 `protocolVersion`，缺失时状态为未知。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1535`
9. 版本不匹配：协议版本不匹配返回 `PEER_PROTOCOL_MISMATCH`。`core/crates/node/runtime/src/PeerProtocol.rs:13`
10. 缺少声明：缺少协议声明返回 `PEER_PROTOCOL_UPGRADE_REQUIRED`。`core/crates/node/runtime/src/PeerProtocol.rs:14`
11. 旧资料兼容：旧设备资料缺少 `protocolVersion` 时仍能反序列化，该字段为 None。`core/crates/persistence/store/src/CoreSpaceStore.rs:2172`
12. 一致性取数：`consistencyReports` 经 `callSide` 对远端与本地两端都发 `PeerSyncMethod::SyncConsistency` 取报告。`core/crates/node/runtime/src/SyncConsistency.rs:46`
13. 边界校验：`reportsAtExchange` 要求本地与远端报告的 `boundary` 分别等于各自收据经 `digest` 算出的值。`core/crates/node/runtime/src/SyncConsistency.rs:237`
14. 完成校验：`verifyReports` 先经 `checkOwnerErrors` 校验，任一侧有错误时返回错误。`core/crates/node/runtime/src/SyncConsistency.rs:283`
15. 完成判定：有未决 `pendingOwners` 时 `verifyReports` 返回未完成。`core/crates/node/runtime/src/SyncConsistency.rs:363`

## 来源

- `docs/link-access-architecture.md`（26 行，概念文档：软件发布版本与通信协议版本独立、Core 与 Edge 依据独立协议版本判断兼容性）
- `core/peer-protocol.json`（236 行，协议版本账本：58 条 revisions，最新 version 59）
- `core/crates/node/runtime/build.rs`（709 行，路由扫描与签名/元数据收集、指纹输入编码）
- `core/crates/node/runtime/build_support/peer_protocol.rs`（68 行，指纹计算、账本校验、版本常量生成）
- `core/crates/node/runtime/src/PeerProtocol.rs`（133 行，兼容判断与错误码、指纹不嵌入消息）
- `core/crates/node/runtime/src/peer/crypto.rs`（1052 行，transcript 绑定协议版本与帧上限、认证分块发送与重组）
- `core/crates/node/runtime/src/HostRuntimePeerService.rs`（2625 行，hello 声明协议版本与帧上限、握手校验）
- `tools/tests/check_peer_protocol.py`（54 行，账本不可改写与基线比较检查）
- `core/crates/node/runtime/src/SyncConsistency.rs`（406 行，一致性报告取数、边界与完成校验）
- `core/crates/persistence/store/src/CoreSpaceStore.rs`（3190 行，设备资料协议版本字段与旧资料反序列化）
- 旧文档 docs/peer-protocol-versioning.md 已删除，本页流程表述改锚构建脚本、检查脚本与运行时源码；CI 是否调用检查脚本未在新树工作流中核到，正文只写检查脚本本身的基线比较行为。
