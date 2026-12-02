# app-cli（batch-05）

事实总数：113，初测坏项：37，盲区 A 10 / B 0 / C 1（C 不动），纯中文无反引号 5。

## 初测坏项（机械核验 ±5 窗口未命中）
- app-cli.md:23 `OwnerGuard` not within ±5 of any ref ['apps/cli/src/gateway.rs:153']
- app-cli.md:23 `acquire` not within ±5 of any ref ['apps/cli/src/gateway.rs:153']
- app-cli.md:24 `try_run_cli_command` not within ±5 of any ref ['apps/cli/src/gateway.rs:1373']
- app-cli.md:25 `owner_link_command` not within ±5 of any ref ['apps/cli/src/gateway.rs:1295']
- app-cli.md:29 `try_run_cli_command` not within ±5 of any ref ['apps/cli/src/core_proxy.rs:103', 'apps/cli/src/cli/mod.rs:1269', 'apps/cli/src/gateway.rs:1373']
- app-cli.md:40 `LinkDeviceInfo` not within ±5 of any ref ['apps/cli/src/bootstrap.rs:98']
- app-cli.md:40 `nativeCliOnHost` not within ±5 of any ref ['apps/cli/src/bootstrap.rs:98']
- app-cli.md:44 `try_run_cli_command` not within ±5 of any ref ['apps/cli/src/gateway.rs:1373']
- app-cli.md:45 `route_supported` not within ±5 of any ref ['apps/cli/src/gateway.rs:1407']
- app-cli.md:47 `OPERIT_CLI_CONFIG_DIR` not within ±5 of any ref ['apps/cli/src/bootstrap.rs:752']
- app-cli.md:96 `gateway` not within ±5 of any ref ['apps/cli/src/gateway.rs:1662']
- app-cli.md:96 `run` not within ±5 of any ref ['apps/cli/src/gateway.rs:1662']
- app-cli.md:96 `restart` not within ±5 of any ref ['apps/cli/src/gateway.rs:1662']
- app-cli.md:96 `stop` not within ±5 of any ref ['apps/cli/src/gateway.rs:1662']
- app-cli.md:97 `OwnerGuard` not within ±5 of any ref ['apps/cli/src/gateway.rs:153']
- app-cli.md:97 `acquire` not within ±5 of any ref ['apps/cli/src/gateway.rs:153']
- app-cli.md:98 `mark_ready` not within ±5 of any ref ['apps/cli/src/gateway.rs:232']
- app-cli.md:98 `ready` not within ±5 of any ref ['apps/cli/src/gateway.rs:232']
- app-cli.md:99 `ControlServer` not within ±5 of any ref ['apps/cli/src/gateway.rs:701']
- app-cli.md:99 `bind` not within ±5 of any ref ['apps/cli/src/gateway.rs:701']
- app-cli.md:104 `GATEWAY_READY_TIMEOUT` not within ±5 of any ref ['apps/cli/src/gateway.rs:2022']
- app-cli.md:122 `rescue` not within ±5 of any ref ['apps/cli/src/bootstrap.rs:880']
- app-cli.md:122 `NativeRuntimeStorageHost` not within ±5 of any ref ['apps/cli/src/bootstrap.rs:880']
- app-cli.md:128 `/help` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:694']
- app-cli.md:128 `/exit` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:694']
- app-cli.md:128 `/switch` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:694']
- app-cli.md:128 `/resume` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:694']
- app-cli.md:129 `/attach` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:700']
- app-cli.md:129 `/send` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:700']
- app-cli.md:173 `owner_link_command` not within ±5 of any ref ['apps/cli/src/gateway.rs:1295']
- app-cli.md:181 `OwnerGuard` not within ±5 of any ref ['apps/cli/src/gateway.rs:153']
- app-cli.md:181 `acquire` not within ±5 of any ref ['apps/cli/src/gateway.rs:153']
- app-cli.md:182 `ControlServer` not within ±5 of any ref ['apps/cli/src/gateway.rs:701']
- app-cli.md:182 `bind` not within ±5 of any ref ['apps/cli/src/gateway.rs:701']
- app-cli.md:183 `try_run_cli_command` not within ±5 of any ref ['apps/cli/src/gateway.rs:1373']
- app-cli.md:195 `try_run_cli_command` not within ±5 of any ref ['apps/cli/src/gateway.rs:1373']
- app-cli.md:199 `GATEWAY_READY_TIMEOUT` not within ±5 of any ref ['apps/cli/src/gateway.rs:2072', 'apps/cli/src/gateway.rs:2022']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #16 apps/cli/src/bootstrap.rs:312 -> mapped 255 :: 带节点服务的 CLI Core 创建入口固定关闭 Space 同步 | terms: ['Core', 'Space']
- #19 apps/cli/src/bootstrap.rs:98 -> mapped 84 :: CLI 设备身份用 LinkDeviceInfo::nativeCliOnHost 构造 | terms: ['LinkDeviceInfo', 'nativeCliOnHost']
- #20 apps/cli/src/bootstrap.rs:752 -> mapped 695 :: OPERIT_CLI_CONFIG_DIR 环境变量覆盖 CLI 配置目录 | terms: ['OPERIT_CLI_CONFIG_DIR']
- #22 apps/cli/src/bootstrap.rs:880 -> mapped 823 :: rescue 默认运行时根取自 NativeRuntimeStorageHost 的默认根 | terms: ['NativeRuntimeStorageHost', 'rescue']
- #29 apps/cli/src/gateway.rs:1417 -> mapped 1482 :: model codex-login 不走 owner 路由 | terms: ['codex', 'login', 'model', 'owner']
- #66 apps/cli/src/gateway.rs:153 -> mapped 194 :: OwnerGuard::acquire 为一个身份抢占排他 Core 所有权锁 | terms: ['Core', 'OwnerGuard', 'acquire']
- #67 apps/cli/src/gateway.rs:232 -> mapped 273 :: OwnerGuard::mark_ready 把 owner 状态发布为 ready | terms: ['OwnerGuard', 'mark_ready', 'owner', 'ready']
- #68 apps/cli/src/gateway.rs:701 -> mapped 763 :: ControlServer::bind 在宿主控制端点上监听 | terms: ['ControlServer', 'bind']
- #73 apps/cli/src/gateway.rs:2022 -> mapped 2095 :: gateway start 用 GATEWAY_READY_TIMEOUT 限时等待就绪 | terms: ['GATEWAY_READY_TIMEOUT', 'gateway', 'start']
- #86 apps/cli/src/chat_runtime.rs:694 -> mapped 680 :: 交互 shell 支持 /help、/exit、/switch、/resume 等命令 | terms: ['exit', 'help', 'resume', 'shell', 'switch']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #93 apps/cli/src/gateway.rs:1945 :: gateway 启动时按显式或保存的监听配置启动入站监听

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #21 apps/cli/src/bootstrap.rs:120 :: 显式 CLI 配置下插件 SDK IPC 实例按身份隔离
- #69 apps/cli/src/gateway.rs:1172 :: 控制通道拒绝关闭 TUI 拥有的身份
- #70 hosts/common/operit-host-native-common/src/GatewayControlClient.rs:15 :: 控制通道读超时为 3600 秒
- #71 apps/cli/src/gateway.rs:45 :: 单条控制请求上限 16 MiB
- #95 apps/cli/src/gateway.rs:1795 :: 工具审批请求等待 60 秒
