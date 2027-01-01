---
title: MCP 集成
module: plugins
platforms: [all]
sources: [10]
date: 2026-11-11
---

## 概述

- 转成的 `ToolPackage` 的 `category` 为 `MCP`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:118`
- 工具的 `script` 为 MCPJS 占位脚本，由 `generateScriptPlaceholder` 生成。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:103`
- 占位脚本含服务器名、工具名与 endpoint，标记为 `MCPJS`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:124`
- MCP 服务器的工具经 `toToolPackage` 转成 `ToolPackage`，成为 Agent 可调用的工具。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:73`
- `MCPToolExecutor` 实现 `AsyncToolExecutor`，承接 Agent 的工具调用。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:457`
- MCP 服务器的本地配置由 `MCPLocalServer` 管理。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:12`
- MCP 服务器的安装由 `MCPRepository` 负责。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:26`
- MCP 服务器的运行期注册表与桥接客户端缓存由 `MCPManager` 持有。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:11`
- 执行路径独立：MCP 走 `MCPToolExecutor`，不走 ToolPkg 脚本执行，ToolPkg 的总览见 [[plugin-toolpkg-overview|ToolPkg 2.0.0 总览]]。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:457`

## AI 速览

- `MCPManager` — 按 runtime storage owner 隔离共享的服务器注册表与桥接客户端缓存。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:11`
- `MCPServerConfig` — 一台 MCP 服务器的注册配置。`core/crates/tool/services/src/tools/mcp/MCPServerConfig.rs:6`
- `MCPPackage` — 一台服务器的工具集合视图。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:11`
- `MCPTool` — 一个 MCP 工具的名称、描述与参数。`core/crates/tool/services/src/tools/mcp/MCPTool.rs:4`
- `MCPToolParameter` — 一个 MCP 工具参数的名称、类型、描述、必填与默认值。`core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs:4`
- `MCPToolExecutor` — MCP 工具的执行器，实现 `AsyncToolExecutor`。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:457`
- `MCPLocalServer` — MCP 服务器配置、元数据与运行状态的本地存储。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:12`
- `MCPRepository` — MCP 服务器的安装仓库。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:26`
- `MCPConfig` — 本地 MCP 配置文档，含服务器表与插件元数据表。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:20`
- `ServerConfig` — 一台服务器的启动命令或远程地址等部署字段。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:28`
- `ServerStatus` — 一台服务器的运行状态与缓存工具。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:85`
- `MCPBridgeClient` — 与一台 MCP 服务器通信的桥接客户端。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:30`
- 主入口函数：MCPManager 的 `getInstance`。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:36`
- 数据流向一句话：工具元数据经 `toToolPackage` 转成 `ToolPackage` 供 Agent 调用。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:73`

## 核心机制

- mcp 模块导出 `MCPPackage`、`MCPManager`、`MCPServerConfig`。`core/crates/tool/services/src/tools/mcp/mod.rs:5`
- mcp 模块导出 `MCPTool`、`MCPToolExecutor`、`MCPToolParameter`。`core/crates/tool/services/src/tools/mcp/mod.rs:14`
- mcp_runtime 模块导出 `MCPLocalServer`、`MCPRepository` 与 `plugins`。`core/crates/tool/services/src/tools/mcp_runtime/mod.rs:4`
- `MCPServerConfig` 的字段为 `name`、`endpoint`、`description`、`capabilities`、`extraData`。`core/crates/tool/services/src/tools/mcp/MCPServerConfig.rs:6`
- MCPManager 的 `registerServerFromEndpoint` 从服务器名、endpoint 与描述注册服务器。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:148`
- 从 endpoint 注册服务器时，默认 `capabilities` 含 `"tools"`。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:160`
- MCPManager 的 `registerServer` 注册或替换服务器配置并清除该服务器的失败原因。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:137`
- 注册服务器时，该服务器的 `clientCache` 缓存客户端被移除。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:142`
- MCPManager 的 `getInstance` 按 runtime storage owner 返回共享管理器，不同 owner 隔离。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:36`
- MCPLocalServer 的 `addOrUpdateMCPServer` 添加或替换命令型服务器条目。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:216`
- `addOrUpdateMCPServer` 在命令为空时返回错误。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:216`
- MCPLocalServer 的 `addOrUpdateMCPServerConfig` 先经 `sanitizeServerConfig` 校验再添加或替换完整服务器配置。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:256` `core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:262`
- 在 `command` 为空且 `url` 缺失时判定配置无效。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:628`
- MCPLocalServer 的 `mergeConfigFromJson` 从 JSON 配置导入服务器条目，`mcpServers` 为空时返回错误。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:298`
- 返回 `addedCount` 作为成功写入的服务器条目数（含覆盖同名已有条目）。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:310`
- MCPLocalServer 的 `getConfigFilePath` 返回配置文件的绝对路径。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:323`
- MCPLocalServer 的 `getConfigDirectory` 返回本地 MCP 插件运行文件目录。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:329`
- MCPLocalServer 的 `removeMCPServer` 删除服务器配置、元数据与运行状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:273`
- 删除服务器时，该服务器的 `pluginDir` 经 `deleteFile` 一并删除。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:285`
- MCPLocalServer 的 `isServerEnabled` 按 `disabled` 取反，未配置的服务器返回 `true`。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:479`
- MCPLocalServer 的 `setServerEnabled` 通过改写 `disabled` 启用或禁用服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:488`
- 只在 `toolsCachedTime` 距今不足 24 小时时认可缓存。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:454`
- MCPLocalServer 的 `recordStartSuccess` 存储某服务器最新发现的工具。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:410`
- MCPLocalServer 的 `getCachedTools` 返回某服务器缓存的工具元数据。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:431`
- 缓存工具时，`toolsCachedTime` 更新为当前时间。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:410`
- MCPLocalServer 的 `getServerStatus` 返回单个服务器的运行状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:467`
- MCPLocalServer 的 `getAllServerStatus` 返回全部服务器的运行状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:473`
- MCPManager 的 `getLastConnectionFailureReason` 返回某服务器最近一次连接失败详情。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:100`
- MCPManager 的 `unregisterServer` 移除服务器配置与失败原因并断开缓存客户端。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:168`
- MCPManager 的 `shutdown` 断开全部缓存的桥接客户端。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:182`
- MCPRepository 的 `installMCPServerWithObject` 从仓库 URL 与元数据对象安装 MCP 服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:77`
- MCPRepository 的 `installMCPServerFromZip` 从本地 zip 与元数据对象安装 MCP 服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:98`
- `installMCPServerWithObjectForFlutter` 供 Flutter 桥调用，从仓库 URL 安装 MCP 服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:119`
- `installMCPServerFromZipForFlutter` 供 Flutter 桥调用，从本地 zip 安装 MCP 服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:141`
- `extractOwnerAndRepo` 只接受 `github.com` 及其子域。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:500` `core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:507`
- 仓库 zip 按默认分支从 GitHub 归档地址下载。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:315`
- `getGithubDefaultBranch` 查询 `api.github.com` 的仓库接口取默认分支。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:553`
- 仓库下载的 `API_REQUEST_TIMEOUT_SECONDS` 为 15 秒、`ARCHIVE_DOWNLOAD_TIMEOUT_SECONDS` 为 30 秒。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:21`
- `resolvePluginRoot` 要求归档解压后恰好含一个根目录。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:328`
- `deployInstalledPlugin` 在 `mcpConfig` 为空时从项目生成配置。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:354`
- 安装部署时，插件的服务器配置经 `addOrUpdateMCPServerConfig` 写入。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:368`
- 安装部署时，插件元数据经 `savePluginMetadata` 保存。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:369`
- 安装部署完成后调用 `reloadConfigurations` 重载配置。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:370`
- 部署步骤失败时安装返回 `InstallResult` 的 `Error`。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:86`
- `InstallResult` 分 `Success` 与 `Error` 两种结果。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:36`
- `InstallProgress` 含 `Preparing`、`Downloading`、`Extracting` 进度事件。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:49`
- `InstallProgress` 含 `Finished` 进度事件。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:49`
- MCPLocalServer 的 `readMCPConfig` 只读 `extensionStore()` 中激活的 `mcp` 记录。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:708` `core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:710`
- `scope` 为 `space` 的记录只接受远程服务器：`url` 缺失或为空、或 `command` 非空时写入均被拒（同时声明 `url` 与 `command` 也会被拒），报错为 `Local MCP can only belong to this device:` 后接记录 id。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:735`
- 导入的每台服务器恰好声明 `command` 与 `url` 其一，否则返回错误。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:789`
- `scope` 为 `space` 时命令型本地服务器导入被拒绝，报错为 `Local MCP can only belong to this device:` 后接服务器 id。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:794`
- `scope` 为 `space` 的导入完成后调用 `moveScope` 迁移记录归属。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:806`
- 已存在的服务器 id 重复导入时返回 MCP already exists 错误。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:782`
- 缺失元数据的服务器会被补一份默认 `metadata`。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:690`
- 补全的默认元数据以服务器 id 生成显示名，`author` 为 `Unknown`、`version` 为 `1.0.0`。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:695`
- MCPLocalServer 的 `exportConfigAsJson` 把 MCP 配置与服务器状态导出为一个 JSON 文档。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:554`
- MCPLocalServer 的 `importConfigFromJson` 从导出的 JSON 文档导入 MCP 配置与服务器状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:566`
- MCPLocalServer 的 `getPluginConfig` 把单个插件服务器配置导出为 JSON 文档。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:520`
- MCPLocalServer 的 `savePluginConfig` 接受完整 MCP 配置 JSON 或单个服务器 JSON 保存插件配置。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:531`
- MCPPackage 的 `loadFromServer` 新建 `MCPBridgeClient` 并连接服务器，连接失败时返回带 `errorMessage` 的 `LoadResult`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:29`
- 连接失败时，`errorMessage` 取自桥接客户端的 `getLastConnectionFailureDetail`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:35`
- MCPPackage 的 `fromToolMetadata` 不做同步网络 I/O，直接用传入的工具元数据构建包。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:48`
- `fromToolMetadata` 在工具元数据为空时返回含空 `mcpTools` 的 `MCPPackage` 且无错误。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:49`
- `parseMcpTool` 要求工具含非空 `name`，缺失或为空的工具被丢弃。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:134`
- 从 `inputSchema` 的 `properties` 解析参数，从 `required` 解析必填参数名集合。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:144`
- 在参数未声明类型时默认 `parameter_type` 为 `string`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:174`
- 按 `required` 集合设定每个参数的 `required`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:176`
- MCPToolParameter 的 `smartConvert` 按声明的 `typeName` 转换字符串参数：`string` 原样保留，`number` 解析为数值，`boolean` 按是否等于 `true` 转换，`integer` 解析为整数。`core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs:31`
- 声明为 `float` 或 `double` 的字符串解析为浮点数，声明为 `array` 与 `object` 的解析为 JSON 数组与对象。`core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs:40`
- MCPToolParameter 的 `convertParameterValue` 只对字符串值调用 `smartConvert`。`core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs:13`
- MCPToolExecutor 的 `getToolInfo` 从元数据客户端取指定工具的定义。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:284`
- `convertParameterTypes` 在无可用 `properties` 时保留参数而不猜测过滤。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:294`
- `properties` 未声明的顶层参数名被过滤掉。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:304`
- 参数转换按声明的 `type` 调用 `smartConvert` 转换参数值。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:312`
- MCPToolExecutor 的 `validateParameters` 校验工具名是否符合 `server_name:tool_name` 格式。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:458`
- 含 U+FFFD 替换字符的参数在调用前被拦截，不会到达 MCP 服务器。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:485`
- MCPToolExecutor 的 `accessSpec` 声明 `effect` 为 `ToolEffect` 的 `WRITE`、`boundary` 为 `ToolBoundary` 的 `None`。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:499`
- 调用成功时用 `extractContentFromResult` 提取结果内容。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:416`
- 结果中 `content` 之外的字段作为元数据文本保留。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:141`
- 把 `type` 为 `text` 的内容项转为文本。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:168`
- 处理 `image` 内容项。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:181`
- 处理 `resource` 内容项，优先返回其中 `text`。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:232`
- resource 内容项无文本时返回 `uri` 标注。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:240`
- `decodeValidatedImage` 只接受 PNG、JPEG、GIF、WebP 四种图片格式。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:255`
- `registerImageBytes` 把图片字节注册进 `ImagePoolManager` 并返回媒体链接。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:267`
- `imageFileExtension` 按图片格式取文件扩展名，JPEG 取 `jpg`、GIF 取 `gif`、WebP 取 `webp`、其余取 `png`。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:275`
- `save` 把图片写进调用方当前文件目录，文件名为 mcp-{timestampMs}-{uuid}.{extension}。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:61`
- `resolve` 在无 turn 快照时返回 `None`。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:48`
- `resolve` 取 turn 快照的文件目录作为图片保存目标。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:48`
- `prepareTextResult`（承接已删除的 truncateResult）按 `ToolExecutionLimits` 的 `MAX_TEXT_RESULT_LENGTH` 处理过长结果：未超限原样返回；超限时先把完整文本落盘到 VFS 的 clean_on_exit 目录（`RUNTIME_CLEAN_ON_EXIT_DIR_PATH`）下 `mcp-result-<uuid>.txt`，再返回前 `MAX_TEXT_RESULT_LENGTH` 字符的预览，预览头注明总字符数、完整结果路径与 `read_file` 分页指引（offset 为 1 起的行号、limit=200）。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:83` `core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:90` `core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:106`

## 关键符号

- `MCPManager` — 按 runtime storage owner 隔离共享的服务器注册表与桥接客户端缓存。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:11`
- MCPManager 的 `getInstance` — 返回该 runtime storage owner 的共享管理器。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:36`
- MCPManager 的 `registerServer` — 注册或替换服务器配置。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:137`
- MCPManager 的 `registerServerFromEndpoint` — 从 endpoint 注册服务器。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:148`
- MCPManager 的 `getOrCreateClient` — 取缓存客户端或新建并连接。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:118`
- MCPManager 的 `getClientForMetadata` — 取元数据客户端，不发起网络 I/O。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:109`
- MCPManager 的 `getRegisteredServers` — 返回全部已注册服务器配置。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:91`
- MCPManager 的 `isServerRegistered` — 判断服务器是否已注册。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:60`
- MCPManager 的 `getLastConnectionFailureReason` — 取最近连接失败详情。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:100`
- MCPManager 的 `unregisterServer` — 移除服务器并断开客户端。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:168`
- MCPManager 的 `shutdown` — 断开全部缓存客户端。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:182`
- `MCPServerConfig` — 服务器注册配置，字段 `name`、`endpoint`、`description`、`capabilities`、`extraData`。`core/crates/tool/services/src/tools/mcp/MCPServerConfig.rs:6`
- `MCPPackage` — 一台服务器的工具集合视图。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:11`
- MCPPackage 的 `loadFromServer` — 连接服务器并加载工具。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:29`
- MCPPackage 的 `fromToolMetadata` — 用工具元数据构建包，不做网络 I/O。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:48`
- MCPPackage 的 `toToolPackage` — 把 MCP 工具转成 `ToolPackage`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:73`
- `MCPTool` — 工具的名称、描述与参数。`core/crates/tool/services/src/tools/mcp/MCPTool.rs:4`
- `MCPToolParameter` — 工具参数的名称、类型、描述、必填与默认值。`core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs:4`
- MCPToolParameter 的 `smartConvert` — 按声明类型转换字符串参数。`core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs:26`
- `MCPToolExecutor` — MCP 工具的执行器。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:69`
- MCPToolExecutor 的 `invoke` — 以无输入处理者委托 `invokeWithInputs`，按 `server_name:tool_name` 分发调用。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:355` `core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:362` `core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:369`
- MCPToolExecutor 的 `validateParameters` — 校验工具名格式与参数是否含 U+FFFD 替换字符。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:458`
- MCPToolExecutor 的 `accessSpec` — 声明写效应与无边界。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:499`
- `MCPLocalServer` — 配置、元数据与运行状态的本地存储。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:12`
- `MCPConfig` — 本地 MCP 配置文档。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:20`
- `ServerConfig` — 服务器部署字段。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:28`
- `PluginMetadata` — 插件展示元数据。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:75`
- `ServerStatus` — 服务器运行状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:85`
- `CachedToolInfo` — 缓存的工具元数据。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:101`
- MCPLocalServer 的 `addOrUpdateMCPServer` — 添加或替换命令型服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:216`
- MCPLocalServer 的 `addOrUpdateMCPServerConfig` — 添加或替换完整服务器配置。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:256`
- MCPLocalServer 的 `removeMCPServer` — 删除服务器及其本地文件。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:273`
- MCPLocalServer 的 `mergeConfigFromJson` — 从 JSON 导入服务器条目。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:298`
- MCPLocalServer 的 `mergeConfigFromJsonWithScope` — 按作用域导入服务器条目。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:769`
- MCPLocalServer 的 `isServerEnabled` — 判断服务器是否启用。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:479`
- MCPLocalServer 的 `setServerEnabled` — 启用或禁用服务器。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:488`
- MCPLocalServer 的 `hasValidToolCache` — 判断工具缓存是否有效。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:440`
- MCPLocalServer 的 `getConfigFilePath` — 返回配置文件路径。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:323`
- MCPLocalServer 的 `getConfigDirectory` — 返回插件目录。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:329`
- MCPLocalServer 的 `exportConfigAsJson` — 导出配置与状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:554`
- MCPLocalServer 的 `importConfigFromJson` — 导入配置与状态。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:566`
- `MCPRepository` — MCP 服务器的安装仓库。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:26`
- MCPRepository 的 `installMCPServerWithObject` — 从仓库 URL 安装。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:77`
- MCPRepository 的 `installMCPServerFromZip` — 从本地 zip 安装。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:98`
- `InstallResult` — 安装结果，`Success` 或 `Error`。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:36`
- `InstallProgress` — 安装进度事件。`core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs:45`
- `MCPBridgeClient` — 与一台 MCP 服务器通信的桥接客户端。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:30`

## 调用链

1. 配置写入：MCPLocalServer 的 `addOrUpdateMCPServer` 添加或替换命令型服务器条目。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:216`
2. 配置读取：`readMCPConfig` 只读 `extensionStore()` 中激活的 `mcp` 记录。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:708` `core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:710`
3. 配置写回时，`scope` 为 `space` 的记录只接受远程服务器（`url` 缺失或为空、或 `command` 非空时均被拒）。`core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:735`
4. 注册：MCPManager 的 `registerServer` 注册或替换服务器配置。`core/crates/tool/services/src/tools/mcp/MCPManager.rs:137`
5. 发现：MCPPackage 的 `loadFromServer` 连接服务器并取工具元数据。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:29`
6. 转换：MCPPackage 的 `toToolPackage` 把 MCP 工具转成 `ToolPackage`。`core/crates/tool/services/src/tools/mcp/MCPPackage.rs:73`
7. 激活：未激活的服务调用时返回错误，提示用 `use_package` 工具以包名激活。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:394`
8. 分发：MCPToolExecutor 的 `invoke` 委托 `invokeWithInputs` 把工具名按冒号切分，取服务器名与工具名。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:355` `core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:362`
9. 连接：通过 `getOrCreateClient` 获取桥接客户端。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:375`
10. 执行：调用 `callToolWithInputs` 执行远程工具，当前调用的输入处理者随调用传入（承接原 callToolWithArguments 调用点）。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:410`
11. 结果提取：成功时用 `extractContentFromResult` 提取结果内容。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:416`
12. 结果准备：提取出的内容经 `prepareTextResult` 处理（承接已删除的 truncateResult）；超限落盘失败时整调用返回失败，错误提示 MCP 调用已完成但完整结果未能保存、勿为取输出重复调用（以免重复产生副作用）。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:421`
13. 图片：图片内容经 `registerImageBytes` 注册进 `ImagePoolManager` 并返回媒体链接。`core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:267`

## 来源

- `core/crates/tool/services/src/tools/mcp/MCPManager.rs`
- `core/crates/tool/services/src/tools/mcp/MCPPackage.rs`
- `core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs`
- `core/crates/tool/services/src/tools/mcp/MCPToolParameter.rs`
- `core/crates/tool/services/src/tools/mcp/MCPServerConfig.rs`
- `core/crates/tool/services/src/tools/mcp/MCPTool.rs`
- `core/crates/tool/services/src/tools/mcp/mod.rs`
- `core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs`
- `core/crates/tool/services/src/tools/mcp_runtime/MCPRepository.rs`
- `core/crates/tool/services/src/tools/mcp_runtime/mod.rs`
