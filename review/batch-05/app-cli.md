---
title: 命令行应用 operit2
module: apps
platforms: [windows, linux, macos]
sources: [apps/cli/Cargo.toml, apps/cli/src/main.rs, apps/cli/src/lib.rs, apps/cli/src/bootstrap.rs, apps/cli/src/cli/mod.rs, apps/cli/src/cli/link.rs, apps/cli/src/cli/host_ops.rs, core/crates/command/core/src/link.rs, core/crates/command/core/src/link/network_control_ui.rs, apps/cli/src/cli/link/terminal.rs, apps/cli/src/cli/link/diagnostics.rs, apps/cli/src/cli/transfer.rs, apps/cli/src/cli/web.rs, apps/cli/src/gateway.rs, apps/cli/src/mdns.rs, apps/cli/src/rescue.rs, apps/cli/src/chat_runtime.rs, apps/cli/src/core_proxy.rs, apps/cli/src/tui/mod.rs]
date: 2026-11-11
---

## 概述

operit2 是 Operit2 的命令行应用，包名 `operit-cli`，版本是 2.0.0-rc.3（`apps/cli/Cargo.toml:3`）。
CLI 可执行文件名为 `operit2`（`apps/cli/Cargo.toml:13`）。
无参数启动 operit2 进入 TUI（`apps/cli/src/lib.rs:85`）。
operit2 rescue 把参数交给 `rescue` 的 `run`（`apps/cli/src/lib.rs:98`）。
operit2 cli 把参数交给 `cli` 的 `run_cli_root`（`apps/cli/src/lib.rs:103`）。
operit2 daemon 是已弃用别名，把参数交给 `gateway` 的 `run_deprecated`（`apps/cli/src/lib.rs:109`）。
operit2 tui 把参数交给 `tui` 的 `run_tui_command`（`apps/cli/src/lib.rs:112`）。
operit2 install 与 operit2 uninstall 把参数交给 `cli` 的 `run_cli_root`（`apps/cli/src/lib.rs:115`）。
CLI host 只在 Windows、Linux、macOS 上实现（`apps/cli/src/bootstrap.rs:48`）。
CLI 不是瘦客户端：无 owner 时启动进程内短命 Core；有 owner 时复用 owner 的 Core（`apps/cli/src/cli/mod.rs:157`）（`apps/cli/src/core_proxy.rs:192`）。
短命 CLI Core 在 owner 运行时关闭 Space 同步（`apps/cli/src/bootstrap.rs:205`）。

## AI 速览

- 核心符号：`local_cli_core` — 创建进程内本地 CLI Core（`apps/cli/src/core_proxy.rs:192`）。
- 核心符号：`create_cli_core_application` — 启动 CLI 的 CoreApplication（`apps/cli/src/bootstrap.rs:195`）。
- 核心符号：`run_cli_root_inner` — 按首个参数分发 CLI 命令（`apps/cli/src/cli/mod.rs:113`）。
- 核心符号：`run_link_command` — 分发 link 的子命令（`apps/cli/src/cli/link.rs:70`）。
- 核心符号：`OwnerGuard` 的 `acquire` — 为一个身份抢占排他 Core 所有权锁（`apps/cli/src/gateway.rs:154`）。
- 核心符号：`try_run_cli_command` — 有 owner 时把 CLI 命令路由给 owner（`apps/cli/src/gateway.rs:1461`）。
- 核心符号：`owner_link_command` — 有 owner 时把 link 管理命令发给 owner 执行（`apps/cli/src/gateway.rs:1383`）。
- 核心符号：`run_tui_command` — TUI 入口（`apps/cli/src/tui/mod.rs:93`）。
- 核心符号：`discover_devices` — 浏览 mDNS 服务发现设备（`apps/cli/src/mdns.rs:51`）。
- 主入口函数：main 按首个参数分发到 TUI、CLI、gateway、daemon、rescue、安装、ACP（`apps/cli/src/lib.rs:82`）。
- 数据流向：用户输入 → run_cli_root_inner 分发 → 有 owner 时走控制通道复用 owner 的 Core，无 owner 时启动短命进程内 Core → 本地路径：Core 命令经 `GeneratedCoreProxy`（`apps/cli/src/core_proxy.rs:197`）发往 Core，由 `run_core_command_and_print` 执行并打印结果（`apps/cli/src/cli/mod.rs:1269`）；owner 路径：命令经 `try_run_cli_command` 走 owner 的控制通道（`apps/cli/src/gateway.rs:1461`）。

## 核心机制

### 完整 CoreNode，而不是瘦客户端

`local_cli_core` 创建进程内本地 CLI Core（`apps/cli/src/core_proxy.rs:192`）。
`CliCore` 的 proxy 是包着 `CliCoreBackend` 的 `GeneratedCoreProxy`，本地分支包 `SharedLocalCore`（`apps/cli/src/core_proxy.rs:197`）。
`SharedLocalCore` 持有 `Arc<LocalCoreProxy>`（`apps/cli/src/core_proxy.rs:18`）。
`create_cli_host_manager` 构造 CLI 的 `HostManager`（`apps/cli/src/bootstrap.rs:51`）。
`create_cli_core_application` 启动 CLI 的 `CoreApplication`（`apps/cli/src/bootstrap.rs:195`）。
CLI 设备身份用 `LinkDeviceInfo` 的 `nativeCliOnHost` 构造（`apps/cli/src/bootstrap.rs:84`）。
短命 CLI Core 在 owner 运行时关闭 Space 同步（`apps/cli/src/bootstrap.rs:205`）。
带节点服务的 CLI Core 创建入口固定关闭 Space 同步（`apps/cli/src/bootstrap.rs:218`）。
run_cli_root_inner 在启动自有 Core 之前先调用 `try_run_cli_command`（`apps/cli/src/cli/mod.rs:157`）。
有 owner 时 CLI 命令经 `try_run_cli_command` 走 owner 的控制通道（`apps/cli/src/gateway.rs:1461`）。
`route_supported` 把交互与本地命令排除在 owner 路由之外（`apps/cli/src/gateway.rs:1495`）。
model codex-login 不走 owner 路由（`apps/cli/src/gateway.rs:1505`）。
`OPERIT_CLI_CONFIG_DIR` 环境变量覆盖 CLI 配置目录（`apps/cli/src/bootstrap.rs:665`）。
显式 CLI 配置下插件 SDK IPC 实例按身份隔离（`apps/cli/src/bootstrap.rs:106`）。

### 命令清单：33 个固有命令族加插件命令

`run_cli_root_inner` 按首个参数分发 CLI 命令（`apps/cli/src/cli/mod.rs:113`）。
`CLI_COMMANDS` 表定义固有 CLI 命令族（`apps/cli/src/cli/mod.rs:1628`）。
单元测试断言 `CLI_COMMANDS` 命令名唯一且均有描述（`apps/cli/src/cli/mod.rs:2148`）。
`read_cli_plugin_commands` 通过 plugin commands --json 读取插件命令目录（`apps/cli/src/cli/mod.rs:1680`）。
插件命令与固有 CLI 命令同名时报错（`apps/cli/src/cli/mod.rs:1691`）。
插件命令来自已启用插件的 Core 命令目录（`apps/cli/src/cli/mod.rs:1680`）。
`run_cli_root` 剥离 `--json` 后分发命令（`apps/cli/src/cli/mod.rs:98`）。
`cli_json_mode` 表示本次调用是否要求 JSON 输出（`apps/cli/src/cli/mod.rs:75`）。
`cli_usage_lines`（`apps/cli/src/cli/mod.rs:1698`）的用法文本列出 `--link <session>` 全局选项（`apps/cli/src/cli/mod.rs:1703`）。
除 chat shell 外，`chat` 子命令转发给 Core 命令（`apps/cli/src/cli/mod.rs:192`）。
`run_identity_command` 处理 identity 本地管理命令（`apps/cli/src/cli/mod.rs:216`）。
`identity` 子命令包含 `list`、`current`、`create`、`use`、`rename`（`apps/cli/src/cli/mod.rs:1782`）。
model codex-login 只接受 `browser` 或 `device` 两种方式（`apps/cli/src/cli/mod.rs:1304`）。
market auth login 走 GitHub OAuth 回调完成登录（`apps/cli/src/cli/mod.rs:1476`）。
`run_update_cli_command` 处理 update 的发现、下载与安装（`apps/cli/src/cli/mod.rs:289`）。
`cli_update_target` 用产品 `cli` 与当前系统、架构构造更新目标（`apps/cli/src/cli/host_ops.rs:29`）。
`install_current_cli` 从当前可执行文件安装 CLI（`apps/cli/src/cli/mod.rs:625`）。
install_cli_from_source 把同一二进制复制为 `operit` 与 `operit2` 两个命令（`apps/cli/src/cli/mod.rs:645`）。
非 Windows 的 CLI 安装目录是 ~/.local/bin（`apps/cli/src/cli/mod.rs:913`）。
Windows CLI 运行时库包含 `operit_local_llm.dll`（`apps/cli/src/cli/host_ops.rs:40`）。

### link：配对、空间与网络控制

`run_link_command` 分发 link 的子命令（`apps/cli/src/cli/link.rs:70`）。
除 listen、session、qr、pair 外，`run_link_command` 先查 owner 是否在运行，有 owner 时经控制通道复用 owner 的 Core（`apps/cli/src/cli/link.rs:75`）。
run_link_command 把 `session` 交给 `run_link_session`（`apps/cli/src/cli/link.rs:79`）。
`link` 包含 `stream-probe` 与 `edge-call` 子命令（`apps/cli/src/cli/link.rs:46`）。
`print_link_usage` 列出 link 的全部子命令用法（`apps/cli/src/cli/link.rs:233`）。
link pair 配对时在接收设备上读六位确认码（`apps/cli/src/cli/link/terminal.rs:123`）。
连接二维码有效期为 5 分钟（`apps/cli/src/cli/link/terminal.rs:295`）。
link listen 接受 `http`、`ws`、`tcp`、`serial`、`bluetooth` 五种传输（`core/crates/command/core/src/link/listener.rs:104`）。
link discover 默认超时 2000 毫秒（`core/crates/command/core/src/link/pairing.rs:157`）。
link discover 通过 `discoverPeers` 发现对端（`core/crates/command/core/src/link/pairing.rs:163`）。
`link doctor` 默认只读，`--repair` 才隔离损坏的日记行（`core/crates/command/core/src/link/doctor.rs:12`）。
`space::run`（原 run_link_space_command）处理设备空间的查看、成员管理与本地设备改名（`link space device-name <name>`，新子命令未立新事实）（`core/crates/command/core/src/link.rs:84`）。
link space join 在只有一个已配对设备时不需要参数（`apps/cli/tests/network_control_session.py:152`）。
`control::run`（原 run_link_control_command）处理空间网络控制策略命令（`core/crates/command/core/src/link.rs:85`）。
`network_capabilities` 把 `all`、`audit`、`relay`、`storage`、`execute`、`view` 等短名映射为协议能力（`core/crates/command/core/src/link/network_control_ui.rs:153`）。
`network_device_label` 用设备名、用户名、平台、型号拼接设备标签（`core/crates/command/core/src/link/network_control_ui.rs:10`）。
`execute_link_stream_probe_command`（原 run_link_stream_probe_command）用路由探测验证 StateFlow 与嵌入流（`apps/cli/src/cli/link/diagnostics.rs:80`）。
`execute_link_edge_call_command`（原 run_link_edge_call_command）向指定设备发起 edge 调用（`apps/cli/src/cli/link/diagnostics.rs:19`）。

### gateway：无头 Core owner 与控制通道

`gateway` 子命令包含 `run`、`start`、`restart`、`status`、`stop`（`apps/cli/src/gateway.rs:1778`）。
`OwnerGuard` 的 `acquire` 为一个身份抢占排他 Core 所有权锁（`apps/cli/src/gateway.rs:154`）。
OwnerGuard 的 `mark_ready` 把 owner 状态发布为 `ready`（`apps/cli/src/gateway.rs:233`）。
`ControlServer` 的 `bind` 在宿主控制端点上监听（`apps/cli/src/gateway.rs:770`）。
控制通道拒绝关闭 TUI 拥有的身份（`apps/cli/src/gateway.rs:1245`）。
控制通道读超时为 3600 秒（`hosts/common/operit-host-native-common/src/GatewayControlClient.rs:15`）。
单条控制请求上限 16 MiB（`apps/cli/src/gateway.rs:46`）。
`GATEWAY_READY_TIMEOUT` 是 60 秒（`apps/cli/src/gateway.rs:51`）。
gateway start 用 `GATEWAY_READY_TIMEOUT` 限时等待就绪（`apps/cli/src/gateway.rs:2122`）。

### mdns 发现

mDNS 服务类型是 `_operit._tcp.local.`（`apps/cli/src/mdns.rs:7`）。
`MdnsRegistration` 的 `register` 注册 mDNS 服务（`apps/cli/src/mdns.rs:16`）。
`discover_devices` 浏览 mDNS 服务发现设备（`apps/cli/src/mdns.rs:51`）。
mDNS 发现要求服务带 `deviceId` 属性（`apps/cli/src/mdns.rs:84`）。
mDNS 发现只保留 IPv4 地址（`apps/cli/src/mdns.rs:72`）。
mDNS 地址排序把私网地址排在最前（`apps/cli/src/mdns.rs:150`）。
link discover 通过 `discoverPeers` 发现对端（`core/crates/command/core/src/link/pairing.rs:163`）。

### rescue：离线数据抢救，不启动 Core

`rescue` 入口不启动 Core、不打开 SQLite（`apps/cli/src/rescue.rs:1`）。
`rescue` 子命令包含 `describe`、`export`、`inspect`、`import`、`resume`（`apps/cli/src/rescue.rs:85`）。
rescue import 替换在线数据时要求 `--confirm`（`apps/cli/src/rescue.rs:150`）。
rescue resume 要求 `--confirm`（`apps/cli/src/rescue.rs:157`）。
`rescue` 默认运行时根取自 `NativeRuntimeStorageHost` 的默认根（`apps/cli/src/bootstrap.rs:801`）。

### 聊天 shell 与 TUI

聊天 shell 经 `CliCore` 代理运行（`apps/cli/src/chat_runtime.rs:43`）。
shell 启动参数包含 `--chat`、`--resume`、`--source`、`--input`、`--update-current-version`（`apps/cli/src/chat_runtime.rs:357`）。
交互 shell 支持 `/help`、`/exit`、`/switch`、`/resume` 等命令（`apps/cli/src/chat_runtime.rs:764`）。
交互 shell 支持 `/attach`、`/send` 等命令（`apps/cli/src/chat_runtime.rs:770`）。
shell 发送消息复用 chat send Core 命令并取回执（`apps/cli/src/chat_runtime.rs:788`）。
`run_tui_command` 是 TUI 入口（`apps/cli/src/tui/mod.rs:93`）。
TUI 启动时先确保 gateway 已启动，再以客户端接入 gateway 的 Core（`apps/cli/src/tui/mod.rs:119`）。
TUI 不再绑定控制服务器，改为接入 gateway 的控制通道（`apps/cli/src/tui/mod.rs:120`）。
`tui` 启动参数包含 `--link-listen`、`--no-listen`、`--link-join`、`--chat`、`--resume`（`apps/cli/src/tui/mod.rs:235`）。
gateway 启动时按显式或保存的监听配置启动入站监听（`apps/cli/src/gateway.rs:2044`）。
gateway 启动时加入 --link-join 指定的已配对节点空间（`apps/cli/src/gateway.rs:2011`）。
工具审批请求等待 60 秒（`apps/cli/src/gateway.rs:1892`）。
TUI 渲染依赖 `ratatui` 0.28（`apps/cli/Cargo.toml:49`）。
终端控制依赖 `crossterm` 0.28（`apps/cli/Cargo.toml:25`）。
TUI 包含 `diff` 子模块（`apps/cli/src/tui/mod.rs:10`）。
TUI 包含 `render`、`theme`、`transcript` 等子模块（`apps/cli/src/tui/mod.rs:39`）。
TUI 与 Flutter UI 的能力边界：Flutter 应用见 [[app-flutter|Flutter 应用（主客户端）]]，本页不复述 Flutter 侧能力。

### 导入导出与 web 入口

export memory 导出记忆（`apps/cli/src/cli/transfer.rs:24`）。
export chat 导出聊天记录 JSON（`apps/cli/src/cli/transfer.rs:40`）。
export snapshot 导出快照（`apps/cli/src/cli/transfer.rs:110`）。
`import` 支持 `operit1-snapshot` 迁移一代快照（`apps/cli/src/cli/transfer.rs:169`）。
`backup` 子命令包含 `create`、`restore`、`repair-owner`、`inspect`、`inspect-operit1-snapshot`（`apps/cli/src/cli/transfer.rs:183`）（`apps/cli/src/cli/transfer.rs:203`）（`apps/cli/src/cli/transfer.rs:226`）。
快照导入按 64 KiB 分块上传（`apps/cli/src/cli/transfer.rs:12`）。
`stageArchiveUpload` 以流式分块暂存待导入的归档（`apps/cli/src/cli/transfer.rs:444`）。
`web` 入口指向 `https://web.operit.app/`（`apps/cli/src/cli/web.rs:3`）。
`web` 子命令只接受 `open`（`apps/cli/src/cli/web.rs:6`）。

### 测试验收口径

空间压力测试启动六个真实 CLI 进程（`apps/cli/tests/space-stress.md:3`）。
网络控制会话测试以 link session 启动真实 CLI 进程（`apps/cli/tests/network_control_session.py:40`）。
mcp_http_streaming.rs 包含流式响应与超时测试 `streamed_responses_and_deadlines`（`apps/cli/tests/mcp_http_streaming.rs:22`）。

## 关键符号

- `operit2` — CLI 可执行文件名（`apps/cli/Cargo.toml:13`）。
- `local_cli_core` — 创建进程内本地 CLI Core（`apps/cli/src/core_proxy.rs:192`）。
- `SharedLocalCore` — 持有 `Arc<LocalCoreProxy>` 的共享本地 Core 包装（`apps/cli/src/core_proxy.rs:18`）。
- `create_cli_core_application` — 启动 CLI 的 CoreApplication（`apps/cli/src/bootstrap.rs:195`）。
- `create_cli_host_manager` — 构造 CLI 的 HostManager（`apps/cli/src/bootstrap.rs:51`）。
- `run_cli_root_inner` — 按首个参数分发 CLI 命令（`apps/cli/src/cli/mod.rs:113`）。
- `CLI_COMMANDS` — 固有 CLI 命令族表，33 个（`apps/cli/src/cli/mod.rs:1628`）。
- `read_cli_plugin_commands` — 通过 plugin commands --json 读取插件命令目录（`apps/cli/src/cli/mod.rs:1680`）。
- `run_link_command` — 分发 link 的子命令（`apps/cli/src/cli/link.rs:70`）。
- `owner_link_command` — 有 owner 时把 link 管理命令发给 owner 执行（`apps/cli/src/gateway.rs:1383`）。
- `run_link_owner` — 统一持有 listen、session、qr 的身份并绑定控制服务器（`apps/cli/src/cli/link.rs:119`）。
- `run_link_session` — 运行交互式 link 会话（`apps/cli/src/cli/link.rs:206`）。
- `space::run`（原 run_link_space_command）— 处理设备空间的查看、成员管理与本地设备改名（`link space device-name <name>`）（`core/crates/command/core/src/link.rs:84`）。
- `control::run`（原 run_link_control_command）— 处理空间网络控制策略命令（`core/crates/command/core/src/link.rs:85`）。
- `doctor::run`（原 run_link_doctor_command）— 运行共享空间诊断，默认只读（`core/crates/command/core/src/link.rs:86`）。
- `execute_link_stream_probe_command`（原 run_link_stream_probe_command）— 用路由探测验证 StateFlow 与嵌入流（`apps/cli/src/cli/link/diagnostics.rs:80`）。
- `execute_link_edge_call_command`（原 run_link_edge_call_command）— 向指定设备发起 edge 调用（`apps/cli/src/cli/link/diagnostics.rs:19`）。
- `OwnerGuard` 的 `acquire` — 为一个身份抢占排他 Core 所有权锁（`apps/cli/src/gateway.rs:154`）。
- `ControlServer` 的 `bind` — 在宿主控制端点上监听（`apps/cli/src/gateway.rs:770`）。
- `try_run_cli_command` — 有 owner 时把 CLI 命令路由给 owner（`apps/cli/src/gateway.rs:1461`）。
- `MdnsRegistration` 的 `register` — 注册 mDNS 服务（`apps/cli/src/mdns.rs:16`）。
- `discover_devices` — 浏览 mDNS 服务发现设备（`apps/cli/src/mdns.rs:51`）。
- `run_tui_command` — TUI 入口（`apps/cli/src/tui/mod.rs:93`）。
- `parse_shell_args` — 解析 shell 启动参数（`apps/cli/src/chat_runtime.rs:356`）。
- `stageArchiveUpload` — 以流式分块暂存待导入的归档（`apps/cli/src/cli/transfer.rs:444`）。
- `WEB_APP_URL` — web 入口地址 `https://web.operit.app/`（`apps/cli/src/cli/web.rs:3`）。

## 调用链

1. 用户执行 operit2 cli 命令，`run_cli_root` 剥离 `--json` 后分发命令（`apps/cli/src/cli/mod.rs:98`）。
2. run_cli_root_inner 在启动自有 Core 之前先调用 `try_run_cli_command`（`apps/cli/src/cli/mod.rs:157`）。
3. 有 owner 时 CLI 命令经 `try_run_cli_command` 走 owner 的控制通道（`apps/cli/src/gateway.rs:1461`）。
4. 无 owner 时 `local_cli_core` 创建进程内本地 CLI Core（`apps/cli/src/core_proxy.rs:192`）。
5. `CliCore` 的 proxy 是包着 `CliCoreBackend` 的 `GeneratedCoreProxy`（本地分支包 `SharedLocalCore`），命令经它发往 Core（`apps/cli/src/core_proxy.rs:197`）。
6. link pair 配对时在接收设备上读六位确认码（`apps/cli/src/cli/link/terminal.rs:123`），完成配对后再用 `link space join` 申请加入空间（`apps/cli/src/cli/link/terminal.rs:189`）。
7. gateway start 拉起分离的 owner 进程（`apps/cli/src/gateway.rs:2172`），gateway start 用 `GATEWAY_READY_TIMEOUT` 限时等待就绪（`apps/cli/src/gateway.rs:2122`）。
8. rescue import 替换在线数据时要求 `--confirm`，全程不启动 Core（`apps/cli/src/rescue.rs:150`）。

## 来源

- apps/cli/Cargo.toml
- apps/cli/src/main.rs
- apps/cli/src/lib.rs
- apps/cli/src/bootstrap.rs
- apps/cli/src/cli/mod.rs
- apps/cli/src/cli/link.rs
- apps/cli/src/cli/host_ops.rs
- core/crates/command/core/src/link.rs
- core/crates/command/core/src/link/network_control_ui.rs
- core/crates/command/core/src/link/pairing.rs
- core/crates/command/core/src/link/listener.rs
- core/crates/command/core/src/link/doctor.rs
- apps/cli/src/cli/link/terminal.rs
- apps/cli/src/cli/link/diagnostics.rs
- apps/cli/src/cli/transfer.rs
- apps/cli/src/cli/web.rs
- apps/cli/src/gateway.rs
- apps/cli/src/mdns.rs
- apps/cli/src/rescue.rs
- apps/cli/src/chat_runtime.rs
- apps/cli/src/core_proxy.rs
- apps/cli/src/tui/mod.rs
- apps/cli/tests/space-stress.md
- apps/cli/tests/network_control_session.py
- apps/cli/tests/mcp_http_streaming.rs
