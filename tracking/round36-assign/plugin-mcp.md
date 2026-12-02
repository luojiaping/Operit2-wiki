# plugin-mcp（batch-06）

事实总数：164，初测坏项：8，盲区 A 22 / B 1 / C 3（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- plugin-mcp.md:47 `mcpServers` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:292']
- plugin-mcp.md:52 `deleteFile` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:279']
- plugin-mcp.md:53 `disabled` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:470']
- plugin-mcp.md:53 `true` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:470']
- plugin-mcp.md:82 `command` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:727']
- plugin-mcp.md:82 `command` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:727']
- plugin-mcp.md:82 `Local MCP can only belong to this device:` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:727']
- plugin-mcp.md:179 `command` not within ±5 of any ref ['core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:727']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #101 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:153 -> mapped 157 :: reloadConfigurations 从运行存储重载服务器与插件配置 | terms: ['reloadConfigurations']
- #102 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:210 -> mapped 214 :: addOrUpdateMCPServer 添加或替换命令型 MCP 服务器条目 | terms: ['addOrUpdateMCPServer']
- #103 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:210 -> mapped 214 :: addOrUpdateMCPServer 在命令为空时返回错误 | terms: ['addOrUpdateMCPServer']
- #105 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:267 -> mapped 271 :: removeMCPServer 删除服务器配置、元数据与运行状态 | terms: ['removeMCPServer']
- #110 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:317 -> mapped 321 :: getConfigFilePath 返回 MCP 配置文件的绝对路径 | terms: ['getConfigFilePath']
- #111 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:323 -> mapped 327 :: getConfigDirectory 返回本地 MCP 插件运行文件目录 | terms: ['getConfigDirectory']
- #112 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:329 -> mapped 333 :: getMCPServer 按 id 返回单个 MCP 服务器配置 | terms: ['getMCPServer']
- #114 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:349 -> mapped 353 :: addOrUpdatePluginMetadata 添加或替换已安装 MCP 插件的展示元数据 | terms: ['addOrUpdatePluginMetadata']
- #115 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:401 -> mapped 405 :: recordStartSuccess、recordStartFailure 与 recordStop 分别记录服务器的启动成功、启动失败与停止，更新运行状态、缓存工具与起止时间戳 | terms: ['recordStartFailure', 'recordStartSuccess', 'recordStop']
- #117 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:401 -> mapped 405 :: recordStartSuccess 存储某服务器最新发现的工具 | terms: ['recordStartSuccess']
- #118 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:422 -> mapped 426 :: getCachedTools 返回某服务器缓存的工具元数据 | terms: ['getCachedTools']
- #121 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:458 -> mapped 462 :: getServerStatus 返回单个服务器的运行状态 | terms: ['getServerStatus']
- #122 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:464 -> mapped 468 :: getAllServerStatus 返回全部服务器的运行状态 | terms: ['getAllServerStatus']
- #123 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:470 -> mapped 474 :: isServerEnabled 按 ServerConfig 的 disabled 取反，未配置的服务器返回 true | terms: ['ServerConfig', 'disabled', 'isServerEnabled', 'true']
- #125 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:492 -> mapped 496 :: getPluginRuntimeDirectory 返回已安装 MCP 插件的运行目录 | terms: ['getPluginRuntimeDirectory']
- #126 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:501 -> mapped 505 :: preparePluginRuntimeDirectory 创建插件工作目录 | terms: ['preparePluginRuntimeDirectory']
- #131 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:618 -> mapped 622 :: command 为空且 url 缺失时判定配置无效 | terms: ['command']
- #133 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:685 -> mapped 689 :: 补全的默认元数据以服务器 id 生成显示名，author 为 Unknown、version 为 1.0.0 | terms: ['1.0.0', 'Unknown', 'author', 'version']
- #134 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:698 -> mapped 702 :: readMCPConfig 只读取 ExtensionStore 中激活的 mcp 记录 | terms: ['ExtensionStore', 'readMCPConfig']
- #135 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:727 -> mapped 731 :: scope 为 space 的记录写回时，url 缺失或为空、或 command 非空时均被拒，同时声明 url 与 command 也会被拒 | terms: ['command', 'scope', 'space']
- #137 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:773 -> mapped 777 :: 已存在的服务器 id 重复导入时返回 MCP already exists 错误 | terms: ['already', 'exists']
- #139 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:785 -> mapped 789 :: scope 为 space 时命令型本地服务器导入被拒绝，报错 Local MCP can only belong to this device: {id} | terms: ['Local', 'belong', 'device', 'only', 'scope', 'space', 'this']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #3 core/crates/tool/services/src/tools/mcp/MCPManager.rs:38 -> mapped None :: 共享状态的 context 在每次获取实例时被更新 | terms: ['context']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #14 core/crates/tool/services/src/tools/mcp/MCPManager.rs:84 :: 连接失败时，失败详情写入 connectionFailureReasons 并移除缓存客户端
- #64 core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:237 :: decodeValidatedImage 只接受 PNG、JPEG、GIF、WebP 四种图片格式
- #100 core/crates/tool/services/src/tools/mcp_runtime/MCPLocalServer.rs:131 :: MCPLocalServer 的 new 创建时确保 MCP 插件目录并加载全部配置

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
