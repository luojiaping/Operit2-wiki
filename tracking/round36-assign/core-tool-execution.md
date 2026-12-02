# core-tool-execution（batch-02）

事实总数：124，初测坏项：3，盲区 A 2 / B 0 / C 1（C 不动），纯中文无反引号 6。

## 初测坏项（机械核验 ±5 窗口未命中）
- core-tool-execution.md:151 `ai_permission_mode` not within ±5 of any ref ['core/crates/tool/services/src/tools/ToolPermissionSystem.rs:112']
- core-tool-execution.md:155 `ALLOW_SESSION` not within ±5 of any ref ['core/crates/tool/services/src/tools/ToolPermissionSystem.rs:254']
- core-tool-execution.md:156 `checkSandboxEscapeApprovalAsync` not within ±5 of any ref ['core/crates/tool/services/src/tools/ToolPermissionSystem.rs:193']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #97 core/crates/tool/services/src/tools/ToolPermissionSystem.rs:112 -> mapped 104 :: 权限模式以 ai_permission_mode 为键持久化。 | terms: ['ai_permission_mode']
- #102 core/crates/tool/services/src/tools/ToolPermissionSystem.rs:193 -> mapped 185 :: checkSandboxEscapeApprovalAsync 是沙箱逃逸审批的异步入口。 | terms: ['checkSandboxEscapeApprovalAsync']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #101 core/crates/tool/services/src/tools/ToolPermissionSystem.rs:254 :: ALLOW_SESSION 把工具名记入会话批准集，本会话内后续调用不再询问。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #46 core/crates/tool/services/src/tools/AIToolHandler.rs:1175 :: 曝光检查以原始请求判定，在代理目标解析之后、拦截检查之前执行。
- #53 core/crates/tool/services/src/tools/AIToolHandler.rs:1171 :: 执行器返回空结果时，整个调用以错误结束。
- #83 core/crates/tool/services/src/tools/AIToolHandler.rs:783 :: 包工具按 包名:工具名 的格式注册。
- #99 core/crates/tool/services/src/tools/ToolPermissionSystem.rs:215 :: 沙箱逃逸审批先查会话批准集：同一工具在本会话已批准则直接放行。
- #108 core/crates/tool/services/src/tools/AIToolHandler.rs:834 :: 权限模式不允许该效果时，执行前发起沙箱逃逸审批。
- #109 core/crates/tool/services/src/tools/AIToolHandler.rs:839 :: 工作区边界要求审批时，执行前发起沙箱逃逸审批。
