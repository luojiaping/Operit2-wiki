# arch-routing（batch-01）

事实总数：94，初测坏项：35，盲区 A 17 / B 0 / C 0（C 不动），纯中文无反引号 3。

## 初测坏项（机械核验 ±5 窗口未命中）
- arch-routing.md:58 `Binding(key)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:354']
- arch-routing.md:66 `CoreNodeRouter` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:373']
- arch-routing.md:71 `CorePushItem` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:285']
- arch-routing.md:72 `spaceId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:289']
- arch-routing.md:72 `targetNodeId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:289']
- arch-routing.md:72 `ttl` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:289']
- arch-routing.md:72 `payload` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:289']
- arch-routing.md:74 `spaceId` not within ±5 of any ref ['core/crates/foundation/link/src/protocol.rs:987']
- arch-routing.md:74 `originNodeId` not within ±5 of any ref ['core/crates/foundation/link/src/protocol.rs:987']
- arch-routing.md:74 `targetNodeId` not within ±5 of any ref ['core/crates/foundation/link/src/protocol.rs:987']
- arch-routing.md:74 `ttl` not within ±5 of any ref ['core/crates/foundation/link/src/protocol.rs:987']
- arch-routing.md:74 `routeKind` not within ±5 of any ref ['core/crates/foundation/link/src/protocol.rs:987']
- arch-routing.md:74 `payload` not within ±5 of any ref ['core/crates/foundation/link/src/protocol.rs:987']
- arch-routing.md:97 `Announced` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:320']
- arch-routing.md:104 `RouteTable` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:126']
- arch-routing.md:125 `CoreCallRequest` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:329']
- arch-routing.md:125 `LocalCoreProxy` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:329']
- arch-routing.md:155 `synchronizeReachablePeerForReason` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1074']
- arch-routing.md:156 `Binding` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1086']
- arch-routing.md:156 `bindingStore.compareAndSet` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1086']
- arch-routing.md:157 `installRouteBindingOnTarget` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1110']
- arch-routing.md:158 `AfterChangeRoute` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1129']
- arch-routing.md:158 `callChatCoreLifecycle` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1129']
- arch-routing.md:158 `AfterChangeRoute` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1129']
- arch-routing.md:159 `CoreRouteResumeContext` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:935']
- arch-routing.md:169 `completedExecutionGeneration` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:420']
- arch-routing.md:173 `CoreNodeRouter` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:431']
- arch-routing.md:186 `targetNodeId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:463']
- arch-routing.md:186 `payload` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:463']
- arch-routing.md:254 `CoreNodeRouter` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:371']
- arch-routing.md:257 `payload` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:463']
- arch-routing.md:259 `CoreCallRequest` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:329']
- arch-routing.md:259 `LocalCoreProxy` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:329']
- arch-routing.md:271 `AfterChangeRoute` not within ±5 of any ref ['core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1129']
- arch-routing.md:272 `CoreRouteResumeContext` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:935']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #5 docs/core-node-space-binding-architecture.md:289 -> mapped 294 :: 架构文档的 RoutedLink 图示只列 spaceId、targetNodeId、ttl、payload 四个字段。 | terms: ['RoutedLink', 'payload', 'spaceId', 'targetNodeId']
- #6 core/crates/foundation/link/src/protocol.rs:984 -> mapped 1021 :: 代码中的 RoutedCoreRequest<T> 包含 spaceId、originNodeId、targetNodeId、ttl、routeKind、payload 六个字段。 | terms: ['RoutedCoreRequest', 'originNodeId', 'payload', 'routeKind', 'spaceId', 'targetNodeId']
- #9 docs/core-node-space-binding-architecture.md:307 -> mapped 312 :: 响应沿正在等待的逐跳调用链返回，标准 Link 的 requestId 和 pushId 继续标识逻辑调用与流，不建立第二套流身份。 | terms: ['Link', 'pushId', 'requestId']
- #13 docs/core-node-space-binding-architecture.md:320 -> mapped 325 :: 路由结果随设备投影与 list_core_nodes 暴露给上层，非本机直连的状态标记为 Announced，表示由其他成员宣告。 | terms: ['Announced', 'list_core_nodes']
- #14 docs/core-node-space-binding-architecture.md:321 -> mapped 326 :: ttl 每转发一次减一；无有效路径、TTL 用尽或目标不属于 Space 时属于路由失败。 | terms: ['Space']
- #15 docs/core-node-space-binding-architecture.md:322 -> mapped 327 :: 当前实现与目标约束的差异统一记录在 link-access-architecture.md 第 9 节“当前实现的待清理项”。 | terms: ['access', 'architecture.md', 'link']
- #18 docs/core-node-space-binding-architecture.md:127 -> mapped 132 :: RouteTable 是运行时实现，不是领域概念。 | terms: ['RouteTable']
- #21 docs/core-node-space-binding-architecture.md:337 -> mapped 342 :: Binding 不参与普通 watch 转发；持久化聊天界面优先观察本地同步数据，明确观察某个 CoreNode 实时状态的 watch 才发送到该节点。 | terms: ['Binding', 'CoreNode', 'watch']
- #25 docs/core-node-space-binding-architecture.md:371 -> mapped 376 :: 请求类型由真实 Core 方法上的 #[operit_core_route(...)] 声明，经 typed Core codegen 生成，不通过对象名、方法名或路径字符串猜测业务含义。 | terms: ['Core', 'codegen', 'operit_core_route', 'typed']
- #35 core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1074 -> mapped 1156 :: 路由变更在提交前先同步目标节点，调用 synchronizeReachablePeerForReason 同步目标节点。 | terms: ['synchronizeReachablePeerForReason']
- #36 core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1086 -> mapped 1168 :: 路由变更用 bindingStore.compareAndSet 比较写入 Binding，提交后校验新归属等于目标节点。 | terms: ['Binding', 'bindingStore.compareAndSet']
- #38 core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1129 -> mapped 1211 :: 调用 callChatCoreLifecycle 触发目标节点的 AfterChangeRoute 生命周期回调，传入交接上下文。 | terms: ['AfterChangeRoute', 'callChatCoreLifecycle']
- #40 core/crates/runtime/application/src/services/ChatServiceCore.rs:935 -> mapped 939 :: 目标节点 resumeFromRouteContext 接收 CoreRouteResumeContext。 | terms: ['CoreRouteResumeContext', 'resumeFromRouteContext']
- #42 core/crates/runtime/application/src/services/ChatServiceCore.rs:982 -> mapped 986 :: resumeFromRouteContext 把执行 lease 和交接上下文交给 sendRoutedContinuation 续接。 | terms: ['lease', 'resumeFromRouteContext', 'sendRoutedContinuation']
- #46 docs/core-node-space-binding-architecture.md:431 -> mapped 436 :: 响应流属于一次用户发起的 execution，不属于执行 CoreNode；最初接受请求的 CoreNodeRouter 保持上游流，当前执行节点只产生该 execution 的后续事件。 | terms: ['CoreNode', 'CoreNodeRouter', 'execution']
- #48 docs/core-node-space-binding-architecture.md:469 -> mapped 474 :: 中间节点保留真实上一跳 session 作为审计来源；目标 CoreNode 获得 origin nodeId 和经过的相邻 session 审计记录，不能把所有多跳请求折叠成最后一个中继节点的控制者身份。 | terms: ['CoreNode', 'nodeId', 'origin', 'session']
- #50 docs/core-node-space-binding-architecture.md:481 -> mapped 486 :: Binding 只决定 chat 的下一步执行节点；Binding 改变不移动数据。 | terms: ['Binding', 'chat']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #11 docs/core-node-space-binding-architecture.md:313 :: 心跳过期、连接关闭或策略断开时撤销对应连接与本机拓扑边；本机只发布自身连接事实，远端公告不能证明本机第一跳在线。
- #12 docs/core-node-space-binding-architecture.md:316 :: 路由按有效边计算加权最短路径，等价路径使用确定的第一跳顺序。
- #16 docs/core-node-space-binding-architecture.md:325 :: 转发期间先取得路由和连接句柄，释放互斥锁后再等待网络响应。
