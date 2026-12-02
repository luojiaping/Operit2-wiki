# core-runtime-data（batch-03）

事实总数：128，初测坏项：63，盲区 A 16 / B 4 / C 7（C 不动），纯中文无反引号 2。

## 初测坏项（机械核验 ±5 窗口未命中）
- core-runtime-data.md:24 `snapshot()` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75']
- core-runtime-data.md:25 `CHAT_LIFECYCLE_BEFORE_CREATE` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:20']
- core-runtime-data.md:25 `before_create` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:20']
- core-runtime-data.md:121 `CHAT_LIFECYCLE_RUNTIME` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:17']
- core-runtime-data.md:121 `OperitApplication` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:17']
- core-runtime-data.md:122 `CHAT_LIFECYCLE_BEFORE_CREATE` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:20']
- core-runtime-data.md:122 `before_create` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:20']
- core-runtime-data.md:123 `ToolPkgChatCreationKind` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:28']
- core-runtime-data.md:124 `id` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:39']
- core-runtime-data.md:124 `title` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:39']
- core-runtime-data.md:125 `ToolPkgChatCreationDraft` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50']
- core-runtime-data.md:125 `creationKind` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50']
- core-runtime-data.md:125 `sourceChatId` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50']
- core-runtime-data.md:127 `register` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:66']
- core-runtime-data.md:128 `snapshot` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75']
- core-runtime-data.md:128 `ToolPkgChatLifecycleDispatchContext` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75']
- core-runtime-data.md:129 `Chat lifecycle runtime is not registered` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:86']
- core-runtime-data.md:130 `dispatchBeforeCreate` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:97']
- core-runtime-data.md:130 `validateCreationDraft` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:97']
- core-runtime-data.md:131 `BTreeMap` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:102']
- core-runtime-data.md:132 `getToolPkgPreHookTimeoutSeconds` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:107']
- core-runtime-data.md:132 `ToolPkgPreHookTimeout::fromSeconds` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:107']
- core-runtime-data.md:133 `ToolPkgPreHookTimeout::runHook` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:114']
- core-runtime-data.md:133 `TOOLPKG_EVENT_CHAT_LIFECYCLE` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:114']
- core-runtime-data.md:133 `CHAT_LIFECYCLE_BEFORE_CREATE` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:114']
- core-runtime-data.md:134 `Duplicate chat lifecycle hook owner` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:132']
- core-runtime-data.md:137 `New` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:205']
- core-runtime-data.md:137 `sourceMessageTimestamp` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:205']
- core-runtime-data.md:138 `Branch` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:217']
- core-runtime-data.md:138 `sourceChatId` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:217']
- core-runtime-data.md:138 `sourceMessageTimestamp` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:217']
- core-runtime-data.md:138 `parentChatId` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:217']
- core-runtime-data.md:138 `sourceChatId` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:217']
- core-runtime-data.md:139 `collectLifecycleHooks` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:233']
- core-runtime-data.md:142 `Duplicate chat lifecycle hook owner` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:258']
- core-runtime-data.md:143 `sourceExtension` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:281']
- core-runtime-data.md:144 `eventName` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293']
- core-runtime-data.md:144 `chat` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293']
- core-runtime-data.md:144 `sourceChatId` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293']
- core-runtime-data.md:144 `sourceMessageTimestamp` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293']
- core-runtime-data.md:144 `input` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293']
- core-runtime-data.md:144 `sourceExtension` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293']
- core-runtime-data.md:145 `undefined` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:299']
- core-runtime-data.md:145 `Lifecycle handler returned undefined` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:299']
- core-runtime-data.md:146 `extension` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:308']
- core-runtime-data.md:147 `extension` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:316']
- core-runtime-data.md:147 `Some` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:316']
- core-runtime-data.md:147 `null` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:316']
- core-runtime-data.md:147 `None` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:316']
- core-runtime-data.md:149 `#[cfg(test)]` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:318']
- core-runtime-data.md:166 `snapshot()` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75']
- core-runtime-data.md:168 `ToolPkgChatCreationDraft` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50']
- core-runtime-data.md:169 `validateCreationDraft` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:180']
- core-runtime-data.md:170 `collectLifecycleHooks` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:233']
- core-runtime-data.md:171 `parseCreationResult` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:297']
- core-runtime-data.md:191 `register` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:66']
- core-runtime-data.md:192 `snapshot()` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75']
- core-runtime-data.md:193 `dispatchBeforeCreate` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:97']
- core-runtime-data.md:193 `validateCreationDraft` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:97']
- core-runtime-data.md:194 `BTreeMap` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:102']
- core-runtime-data.md:195 `getToolPkgPreHookTimeoutSeconds` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:107']
- core-runtime-data.md:196 `ToolPkgPreHookTimeout::runHook` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:114']
- core-runtime-data.md:197 `parseCreationResult` not within ±5 of any ref ['core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:297']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #97 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:20 -> mapped 14 :: CHAT_LIFECYCLE_BEFORE_CREATE 为 before_create，是唯一支持的创建生命周期阶段。 | terms: ['CHAT_LIFECYCLE_BEFORE_CREATE', 'before_create']
- #99 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:39 -> mapped 33 :: ToolPkgChatCreationChat 含 id、title、workspaceId、parentChatId，只携带通用已分配草稿身份。 | terms: ['ToolPkgChatCreationChat', 'parentChatId', 'title', 'workspaceId']
- #100 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50 -> mapped 44 :: ToolPkgChatCreationDraft 含 creationKind、chat、sourceChatId、sourceMessageTimestamp、input，不含角色、群组、记忆或完整扩展映射字段。 | terms: ['ToolPkgChatCreationDraft', 'chat', 'creationKind', 'input', 'sourceChatId', 'sourceMessageTimestamp']
- #105 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:97 -> mapped 70 :: dispatchBeforeCreate 先调 validateCreationDraft 校验草稿，再按序执行各所有者钩子。 | terms: ['dispatchBeforeCreate', 'validateCreationDraft']
- #106 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:102 -> mapped 75 :: 无钩子时直接返回空 BTreeMap。 | terms: ['BTreeMap']
- #107 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:107 -> mapped 80 :: 钩子超时预算取自 ApiPreferences::getToolPkgPreHookTimeoutSeconds，经 ToolPkgPreHookTimeout::fromSeconds 换算。 | terms: ['ApiPreferences', 'ToolPkgPreHookTimeout', 'fromSeconds', 'getToolPkgPreHookTimeoutSeconds']
- #108 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:114 -> mapped 87 :: 每个钩子经 ToolPkgPreHookTimeout::runHook 以 TOOLPKG_EVENT_CHAT_LIFECYCLE 与 CHAT_LIFECYCLE_BEFORE_CREATE 事件执行。 | terms: ['CHAT_LIFECYCLE_BEFORE_CREATE', 'TOOLPKG_EVENT_CHAT_LIFECYCLE', 'ToolPkgPreHookTimeout', 'runHook']
- #110 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:180 -> mapped 153 :: validateCreationDraft 要求草稿 id 非空。 | terms: ['validateCreationDraft']
- #113 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:217 -> mapped 190 :: Branch 创建必须带 sourceChatId 与正数 sourceMessageTimestamp，且 parentChatId 等于 sourceChatId。 | terms: ['Branch', 'parentChatId', 'sourceChatId', 'sourceMessageTimestamp']
- #119 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:293 -> mapped 266 :: 创建载荷含 eventName、creationKind、chat、sourceChatId、sourceMessageTimestamp、input、sourceExtension 七个键。 | terms: ['chat', 'creationKind', 'eventName', 'input', 'sourceChatId', 'sourceExtension', 'sourceMessageTimestamp']
- #120 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:299 -> mapped 272 :: 钩子返回 undefined 时 parseCreationResult 报错 Lifecycle handler returned undefined。 | terms: ['Lifecycle', 'handler', 'parseCreationResult', 'returned', 'undefined']
- #121 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:308 -> mapped 281 :: 钩子须返回恰好含 extension 一个字段的 JSON 对象。 | terms: ['JSON', 'extension']
- #122 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:316 -> mapped 289 :: extension 为对象时返回 Some，为 null 时返回 None，其他类型报错。 | terms: ['None', 'Some', 'extension', 'null']
- #123 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:318 -> mapped 291 :: ToolPkgChatLifecycleHookBridge.rs 末尾含 #[cfg(test)] 测试模块。 | terms: ['ToolPkgChatLifecycleHookBridge.rs', 'test']
- #125 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:475 -> mapped 448 :: 测试 source_extensions_are_strictly_isolated_by_real_owner 断言每个所有者只看到自己的命名空间。 | terms: ['source_extensions_are_strictly_isolated_by_real_owner']
- #126 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:551 -> mapped 524 :: 测试 duplicate_owner_handlers_are_errors_before_any_dispatch 断言同一所有者多个钩子在分发前即报错。 | terms: ['duplicate_owner_handlers_are_errors_before_any_dispatch']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #96 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:17 -> mapped None :: CHAT_LIFECYCLE_RUNTIME 是进程级 Mutex<Option<ToolPkgBridgeRuntime>>，OperitApplication 为进程级所有者，主、浮窗、分离聊天槽共享同一运行时。 | terms: ['CHAT_LIFECYCLE_RUNTIME', 'Mutex', 'OperitApplication', 'Option', 'ToolPkgBridgeRuntime']
- #102 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:66 -> mapped None :: ToolPkgChatLifecycleHookBridge::register 覆盖当前运行时，应用重启后合法替换前任所有者。 | terms: ['ToolPkgChatLifecycleHookBridge', 'register']
- #103 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75 -> mapped None :: snapshot 返回 ToolPkgChatLifecycleDispatchContext。 | terms: ['ToolPkgChatLifecycleDispatchContext', 'snapshot']
- #104 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:86 -> mapped None :: 运行时未注册时报错 Chat lifecycle runtime is not registered。 | terms: ['Chat', 'lifecycle', 'registered', 'runtime']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #20 core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:127 :: Operit1SnapshotPreview.detectedDomains 报告源中实际检测到的域，包括恢复时永不采纳的旧域。
- #24 core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:150 :: Operit1SnapshotImportResult.importedMemories 计数角色插件实际采纳的记忆记录。
- #25 core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:152 :: Operit1SnapshotImportResult.importedMemoryLinks 计数采纳的记忆链接数，不是源快照中存在的链接数。
- #28 core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:198 :: 完成导入进度 stage 为 completed，progress 为 1.0，active 为 false。
- #79 core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:956 :: SQLite 边车条目仅当快照中存在对应条目时才暂存。
- #112 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:205 :: New 创建不得带 sourceMessageTimestamp。
- #114 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:233 :: collectLifecycleHooks 跳过无钩子的容器，空包名报错。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #116 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:245 :: 钩子 id 或函数为空时报错。
- #118 core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:281 :: 只把选中所有者自己的源扩展放进载荷，非对象源扩展报错。
