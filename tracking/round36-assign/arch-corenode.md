# arch-corenode（batch-01）

事实总数：141，初测坏项：42，盲区 A 31 / B 0 / C 1（C 不动），纯中文无反引号 13。

## 初测坏项（机械核验 ±5 窗口未命中）
- arch-corenode.md:41 `Binding(key)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:355']
- arch-corenode.md:81 `nodeId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:134']
- arch-corenode.md:81 `generation` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:134']
- arch-corenode.md:87 `Agent` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:146']
- arch-corenode.md:87 `Space` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:146']
- arch-corenode.md:109 `switch_core(nodeId)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:155']
- arch-corenode.md:131 `admin` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:184']
- arch-corenode.md:131 `user` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:184']
- arch-corenode.md:131 `relay` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:184']
- arch-corenode.md:131 `storage.provide` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:184']
- arch-corenode.md:143 `backoffElapsed` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775']
- arch-corenode.md:143 `pendingWork` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775']
- arch-corenode.md:143 `consecutiveFailures` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775']
- arch-corenode.md:145 `authority_only` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:788']
- arch-corenode.md:155 `PEER_MESSAGE_TOO_LARGE` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:238']
- arch-corenode.md:159 `USER.md` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:252']
- arch-corenode.md:163 `Binding(chatId)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:170']
- arch-corenode.md:165 `continuation` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:171']
- arch-corenode.md:171 `Core watch` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:271']
- arch-corenode.md:171 `Core push` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:271']
- arch-corenode.md:173 `Space` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:275']
- arch-corenode.md:189 `Announced` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:320']
- arch-corenode.md:195 `nextPeer` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:327']
- arch-corenode.md:195 `RoutedLink` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:327']
- arch-corenode.md:195 `CoreCallRequest` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:327']
- arch-corenode.md:195 `LocalCoreProxy` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:327']
- arch-corenode.md:197 `CoreEvent` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:331']
- arch-corenode.md:199 `Binding` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:333']
- arch-corenode.md:199 `CoreNode` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:333']
- arch-corenode.md:201 `pushId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:338']
- arch-corenode.md:207 `LocalCoreProxy` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:353']
- arch-corenode.md:209 `Binding(key)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:355']
- arch-corenode.md:231 `Space` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:409']
- arch-corenode.md:235 `Agent` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:416']
- arch-corenode.md:243 `SQLite` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:425']
- arch-corenode.md:247 `CoreNodeRouter` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:431']
- arch-corenode.md:253 `targetNodeId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:463']
- arch-corenode.md:253 `payload` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:463']
- arch-corenode.md:257 `Agent` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:472']
- arch-corenode.md:257 `HostManager` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:472']
- arch-corenode.md:335 `LocalCoreProxy` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:353']
- arch-corenode.md:336 `Binding(key)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:355']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #20 docs/core-node-space-binding-architecture.md:98 -> mapped 102 :: 加入申请只允许合并一个与目标不同的源空间；目标 spaceId 与本地 spaceId 相同时不再提交申请。 | terms: ['spaceId']
- #21 docs/core-node-space-binding-architecture.md:104 -> mapped 108 :: 成员表分裂通过共享空间对账 node.space/reconcileSharedSpace 收敛；控制日志是唯一权威。 | terms: ['node.space', 'reconcileSharedSpace']
- #25 docs/core-node-space-binding-architecture.md:143 -> mapped 148 :: Binding 只表达一句话：这个 key 对应的下一次路由执行由哪个 CoreNode 完成。 | terms: ['Binding', 'CoreNode']
- #26 docs/core-node-space-binding-architecture.md:145 -> mapped 150 :: Binding 层不知道 key 是否来自聊天、任务或其他业务对象；聊天路由直接使用现有 chatId 作为 key。 | terms: ['Binding', 'chatId']
- #27 docs/core-node-space-binding-architecture.md:146 -> mapped 151 :: Binding 不表示业务数据位于目标节点；Agent、聊天、消息、记忆、工具结果、配置和 Binding 本身都由 Space 持久化同步服务复制到获准参与业务存储的成员。 | terms: ['Agent', 'Binding', 'Space']
- #37 docs/core-node-space-binding-architecture.md:171 -> mapped 176 :: 每次比较写入成功后 generation 单调递增，它同时标识目标节点即将执行的 continuation。 | terms: ['continuation', 'generation']
- #39 docs/core-node-space-binding-architecture.md:175 -> mapped 180 :: BindingRouteStatus 表示对话的执行节点，不表示模型推理位置或请求是否需要联网。 | terms: ['BindingRouteStatus']
- #41 docs/core-node-space-binding-architecture.md:184 -> mapped 189 :: 内置 admin、user 和 relay 角色均具有 storage.provide。 | terms: ['admin', 'relay', 'storage.provide', 'user']
- #42 docs/core-node-space-binding-architecture.md:186 -> mapped 191 :: 业务副本同步只在双方都具备 storage.provide 且实际提供 Core 存储服务时运行；后台任务和接收端均检查当前授权。 | terms: ['Core', 'storage.provide']
- #44 docs/core-node-space-binding-architecture.md:202 -> mapped 207 :: SpacePersistenceSyncService 是 CoreNode 启动后长期运行的服务，经认证路由与可达成员持续交换本地操作日志和向量时钟。 | terms: ['CoreNode', 'SpacePersistenceSyncService']
- #48 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775 -> mapped 760 :: 同步门控先检查 backoffElapsed：退避未到期时本周期不做完整交换；pendingWork 或 consecutiveFailures 大于 0 时直接安排完整交换。 | terms: ['backoffElapsed', 'consecutiveFailures', 'pendingWork']
- #49 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:788 -> mapped 773 :: 未获存储复制授权的成员走 authority_only 分支，直接继续控制交换，不发摘要探针。 | terms: ['authority_only']
- #51 docs/core-node-space-binding-architecture.md:233 -> mapped 238 :: 同步页按字节与条数双重上限导出：单侧一页最多 DEFAULT_SYNC_PAGE_BYTES（4 MiB）。 | terms: ['DEFAULT_SYNC_PAGE_BYTES']
- #53 docs/core-node-space-binding-architecture.md:238 -> mapped 243 :: 单条操作自身超过上限时，本端直接以 SYNC_OPERATION_TOO_LARGE 报错；链路层把超限与鉴权失败分开报告为 PEER_MESSAGE_TOO_LARGE。 | terms: ['PEER_MESSAGE_TOO_LARGE', 'SYNC_OPERATION_TOO_LARGE']
- #54 docs/core-node-space-binding-architecture.md:242 -> mapped 247 :: Runtime 文件的归属由 RuntimeStorageLayout 中的路径定义直接声明。 | terms: ['Runtime', 'RuntimeStorageLayout']
- #55 docs/core-node-space-binding-architecture.md:251 -> mapped 256 :: RuntimeStorageRepository 读取这份结构化元数据决定写入是否记录同步 operation。 | terms: ['RuntimeStorageRepository', 'operation']
- #59 docs/core-node-space-binding-architecture.md:275 -> mapped 280 :: 实时传输还承载 stream event、Agent turn continuation、Host interaction response、Space 路由控制消息。 | terms: ['Agent', 'Host', 'Space', 'continuation', 'event', 'interaction', 'response', 'stream', 'turn']
- #65 docs/core-node-space-binding-architecture.md:320 -> mapped 325 :: 路由结果随设备投影与 list_core_nodes 暴露给上层；非本机直连的状态标记为 Announced。 | terms: ['Announced', 'list_core_nodes']
- #66 docs/core-node-space-binding-architecture.md:321 -> mapped 326 :: ttl 每转发一次减一；无有效路径、TTL 用尽或目标不属于 Space 时属于路由失败。 | terms: ['Space']
- #68 docs/core-node-space-binding-architecture.md:327 -> mapped 332 :: 每一跳向 nextPeer 发起一个下游 call 并等待结果；目标节点解开 RoutedLink，把原始 CoreCallRequest 交给自己的 LocalCoreProxy。 | terms: ['CoreCallRequest', 'LocalCoreProxy', 'RoutedLink', 'call', 'nextPeer']
- #72 docs/core-node-space-binding-architecture.md:348 -> mapped 353 :: 本地 App 始终首先进入本机 CoreNodeRouter。 | terms: ['CoreNodeRouter']
- #76 docs/core-node-space-binding-architecture.md:371 -> mapped 376 :: 请求类型由真实 Core 方法上的 #[operit_core_route(...)] 声明，经 typed Core codegen 生成，不通过对象名、方法名或路径字符串猜测业务含义。 | terms: ['Core', 'codegen', 'operit_core_route', 'typed']
- #91 docs/core-node-space-binding-architecture.md:422 -> mapped 427 :: 启动前读取 assistant 消息的 completedExecutionGeneration，已经完成相同或更高 generation 时直接返回，不重复调用模型或工具。 | terms: ['assistant', 'completedExecutionGeneration', 'generation']
- #94 docs/core-node-space-binding-architecture.md:431 -> mapped 436 :: 响应流属于一次用户发起的 execution，不属于执行 CoreNode；最初接受请求的 CoreNodeRouter 保持上游流，当前执行节点只产生该 execution 的后续事件。 | terms: ['CoreNode', 'CoreNodeRouter', 'execution']
- #97 docs/core-node-space-binding-architecture.md:469 -> mapped 474 :: 中间节点保留真实上一跳 session 作为审计来源；目标 CoreNode 获得 origin nodeId 和经过的相邻 session 审计记录，不能把所有多跳请求折叠成最后一个中继节点的控制者身份。 | terms: ['CoreNode', 'nodeId', 'origin', 'session']
- #100 docs/core-node-space-binding-architecture.md:481 -> mapped 486 :: Binding 只决定 chat 的下一步执行节点；Binding 改变不移动数据。 | terms: ['Binding', 'chat']
- #103 docs/core-node-space-binding-architecture.md:485 -> mapped 490 :: 转发只复用已有 Link call/watch/push 身份。 | terms: ['Link', 'call', 'push', 'watch']
- #108 docs/core-node-space-binding-architecture.md:443 -> mapped 448 :: operit-link 负责 Call、Watch、Push、事件、错误和流的协议契约。 | terms: ['Call', 'Push', 'Watch', 'link', 'operit']
- #109 docs/core-node-space-binding-architecture.md:444 -> mapped 449 :: node/peer-link 负责认证连接承载、心跳、请求关联和连接生命周期。 | terms: ['link', 'node', 'peer']
- #138 core/crates/runtime/application/src/core/application/OperitApplication.rs:150 -> mapped 134 :: newWithContext(hostManager) 从 HostManager 创建应用实例。 | terms: ['HostManager', 'hostManager', 'newWithContext']
- #139 docs/core-node-space-binding-architecture.md:353 -> mapped 358 :: 普通请求（ordinary request）进入 LocalCoreProxy。 | terms: ['LocalCoreProxy', 'ordinary', 'request']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #70 docs/core-node-space-binding-architecture.md:333 :: Binding 不参与普通 watch 转发；持久化聊天界面优先观察本地同步数据，明确观察某个 CoreNode 实时状态的 watch 才发送到该节点。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #12 docs/core-node-space-binding-architecture.md:16 :: 每个身份独立拥有设备身份、直接配对记录、设备空间成员关系、聊天、配置和工作区。
- #18 docs/core-node-space-binding-architecture.md:93 :: 配对完成后不会自动加入设备空间。
- #22 docs/core-node-space-binding-architecture.md:111 :: 退出设备空间只重写本机成员记录，保留完整业务数据和直接配对记录，并创建新的单设备空间。
- #23 docs/core-node-space-binding-architecture.md:115 :: 每个身份首次启动时都会创建一个单设备空间，初始名称使用该设备的显示名称。
- #35 docs/core-node-space-binding-architecture.md:167 :: 目标引用解析按精确 ID、精确名称、大小写不敏感名称、唯一前缀的顺序进行，重名或前缀歧义时返回候选列表而不猜测。
- #43 docs/core-node-space-binding-architecture.md:191 :: 授权变更通过独立的同空间控制交换传播，不依赖业务存储授权，也不推进业务同步时钟。
- #46 docs/core-node-space-binding-architecture.md:217 :: 全量交换由变更门控调度，空闲设备不重复搬运未变化的状态。
- #50 docs/core-node-space-binding-architecture.md:230 :: 失败按对端指数退避（2 秒起、60 秒封顶），成功后复位。
- #52 docs/core-node-space-binding-architecture.md:237 :: 一个同步回合持续换页直到某次交换为空，历史完成标记只由这条空页携带；单回合页数有上限。
- #64 docs/core-node-space-binding-architecture.md:313 :: 心跳过期、连接关闭或策略断开时撤销对应连接与本机拓扑边；本机只发布自身连接事实，远端公告不能证明本机第一跳在线。
- #67 docs/core-node-space-binding-architecture.md:325 :: 转发期间先取得路由和连接句柄，释放互斥锁后再等待网络响应。
- #101 docs/core-node-space-binding-architecture.md:483 :: 工具结果持久化完成后才能交接下一轮模型调用。
- #104 docs/core-node-space-binding-architecture.md:486 :: 两两配对仍是所有直接网络信任的基础。
