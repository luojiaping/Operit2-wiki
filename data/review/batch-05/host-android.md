---
title: Android Host
module: hosts
platforms: [android]
sources: [hosts/README.md, hosts/android/Cargo.toml, hosts/android/src/lib.rs, hosts/android/src/terminal.rs, hosts/android/src/runtime_common.rs, hosts/android/src/terminal_privilege.rs, hosts/android/src/managed_runtime.rs, hosts/common/managed_runtime_process.rs, hosts/android/src/filesystem.rs, hosts/android/src/document_filesystem.rs, hosts/android/src/local_inference.rs, hosts/android/src/secret_store.rs, hosts/android/src/service_discovery.rs, hosts/android/src/system_operation.rs, hosts/android/src/tts_playback.rs, hosts/android/src/tts_synthesis.rs, hosts/android/src/web_visit.rs, hosts/android/src/bluetooth.rs, core/crates/foundation/host-contract/src/TerminalText.rs]
date: 2026-11-11
---

## 概述

`hosts` 目录存放 `operit-host-api` trait 的具体实现，运行时代码通过 `HostManager` 消费这些实现（`hosts/README.md:3`）。
`hosts/android` 是 Android 原生 Host 实现目录（`hosts/README.md:13`）。
Android Host crate 名为 `operit-host-android-native`（`hosts/android/Cargo.toml:2`）。
`operit-host-android-native` 声明 `publish = false`，不对外发布（`hosts/android/Cargo.toml:6`）。
Host crate 不拥有 Access 配对、会话、签名与设备信任（`hosts/README.md:46`）。
Host crate 不拥有 `operit-link` 信封语义（`hosts/README.md:48`）。
Host crate 不拥有 Flutter UI 状态与 WebView 控件（`hosts/README.md:49`）。
`hosts/android/src/terminal.rs` 拥有 PTY 执行，Flutter 拥有 xterm 视图与附加逻辑（`hosts/README.md:143`）。

## AI 速览

- `AndroidTerminalHost` — Android PTY 终端 Host（`hosts/android/src/terminal.rs:83`）
- `AndroidFileSystemHost` — Android 文件系统 Host（`hosts/android/src/filesystem.rs:12`）
- `AndroidManagedRuntimeHost` — Android 托管运行时 Host（`hosts/android/src/managed_runtime.rs:17`）
- `AndroidSystemOperationHost` — Android 系统操作 Host（`hosts/android/src/system_operation.rs:21`）
- `AndroidLocalInferenceHost` — Android 本地推理 Host（`hosts/android/src/local_inference.rs:14`）
- `AndroidBluetoothHost` — Android 蓝牙 Host（`hosts/android/src/bluetooth.rs:25`）
- `AndroidTtsPlaybackHost` — Android TTS 播放 Host（`hosts/android/src/tts_playback.rs:17`）
- `AndroidTtsSynthesisHost` — Android TTS 合成 Host（`hosts/android/src/tts_synthesis.rs:11`）
- `AndroidWebVisitHost` — Android 网页访问 Host（`hosts/android/src/web_visit.rs:4`）
- `AndroidHostSecretStoreBridge` — 保存 `JavaVM` 与 host 引用的 JNI 桥接（`hosts/android/src/secret_store.rs:8`）
- `ShellPrivileges` — 只描述已批准的特权，不发起授权请求（`hosts/android/src/terminal_privilege.rs:5`）
- `ShellTransport` — 为一次系统 shell 会话选择一种传输（`hosts/android/src/terminal_privilege.rs:11`）
- `AndroidPtyProcess` — 区分本地子进程、Shizuku 远程进程与 Termux 进程（`hosts/android/src/terminal.rs:117`）
- 主入口函数之一是 `createRuntimeHostManager`，组装 Android 自有的运行时 `HostManager`（`hosts/android/src/lib.rs:89`）
- 另一主入口是 `createPrivilegedRuntimeHostManager`，组装不含应用自有 JNI 注册的特权 Android Host（`hosts/android/src/lib.rs:120`）
- `createBaseRuntimeHostManager` 组装应用与独立模块所有者共享的 Android 能力（`hosts/android/src/lib.rs:144`）
- 运行时代码经 `HostManager` 消费 Android Host 的能力实现（`hosts/README.md:3`）
- 需要 Java 侧能力的调用经 JNI 桥接发出，例如特权查询经 JNI 方法 `terminalPrivilegeOperation` 发给 Java 侧桥接对象（`hosts/android/src/terminal_privilege.rs:72`）

## 核心机制

### Host 组装：应用组合与特权组合

`createRuntimeHostManager` 组装 Android 自有的运行时 `HostManager`（`hosts/android/src/lib.rs:89`）。
`createRuntimeHostManager` 以 `AndroidRuntimeStorageHost` 作 Host 密钥库（`hosts/android/src/lib.rs:89` `hosts/android/src/lib.rs:96`）。
运行时组合以 `NativeLocalInferenceHost::withSpeech` 包装 `AndroidLocalInferenceHost` 注册本地推理 Host（`hosts/android/src/lib.rs:108`）。
运行时组合以 `acquireMulticastLease` 作 `ServiceDiscovery` 的网络租约来源（`hosts/android/src/lib.rs:112`）。
运行时组合注册 `AndroidPluginSdkIpcHost`（`hosts/android/src/lib.rs:115`）。
`createPrivilegedRuntimeHostManager` 组装不含应用自有 JNI 注册的特权 Android Host（`hosts/android/src/lib.rs:120`）。
特权组合以 NativeFileSecretStore(secretRoot) 作 Host 密钥库（`hosts/android/src/lib.rs:134`）。
特权组合使用 `NativeHostRuntimeEventSchedulerHost` 作运行时事件调度 Host（`hosts/android/src/lib.rs:138`）。
`createBaseRuntimeHostManager` 组装应用与独立模块所有者共享的 Android 能力（`hosts/android/src/lib.rs:144`）。
基础组合以 `AndroidFileSystemHost`、`AndroidHttpHost` 与 `AndroidManagedRuntimeHost` 装配 `HostManager`（`hosts/android/src/lib.rs:164`）。
基础组合注册 `NativeHttpServerHost`、`NativeTcpHost` 与 `NativeSerialPortHost`（`hosts/android/src/lib.rs:172`）。
基础组合注册 `AndroidHostJavaScriptRuntimeHost` 与 `AndroidHostRuntimeTaskSchedulerHost`（`hosts/android/src/lib.rs:177`）。
归档暂存 Host 使用 `archiveRuntimeRoot`，因为 Android 共享存储以 ENOSYS 拒绝 flock，模块运行时根目录是私有的（`hosts/android/src/lib.rs:159`）。
`createBaseRuntimeHostManager` 的 `webVisitHost` 由调用方传入（`hosts/android/src/lib.rs:148`）。
Android Host crate 依赖 `operit-host-api`（`hosts/android/Cargo.toml:12`）。
Android Host crate 依赖 `operit-host-local-inference`（本地推理共享实现）（`hosts/android/Cargo.toml:9`）。
Android Host crate 依赖 `operit-host-native-common`，并启用 terminal-rootfs、tcp、serial、fs、http、scheduler、storage 特性（`hosts/android/Cargo.toml:13`）。
`jni` 0.21 只在 `target_os` 为 android 时作为依赖引入（`hosts/android/Cargo.toml:23`）。

### 终端：两种实现

`terminalInfo` 把 `PROOT_TERMINAL` 列为默认终端、`PRIMARY_TERMINAL_TYPE` 列为默认终端类型（`hosts/android/src/terminal.rs:502`、`hosts/android/src/terminal.rs:519`）。
`ANDROID_SYSTEM_TERMINAL` 与 shell 列为可用终端类型（`hosts/android/src/terminal.rs:530`）。
Android Host 只接受 `PROOT_TERMINAL` 与 bash、`CHROOT_TERMINAL` 与 bash、`TERMUX_TERMINAL` 与 bash、`ANDROID_SYSTEM_TERMINAL` 与 shell 四组实现与类型配对（`hosts/android/src/terminal.rs:1319`）。
`normalizeAndroidTerminalType` 只接受 bash 与 shell 两种终端类型（`hosts/android/src/terminal.rs:1305`）。
bash 会话的初始工作目录是 /root（`hosts/android/src/terminal.rs:1346`），Termux 终端除外，其初始工作目录为 Termux HOME；`CHROOT_TERMINAL` 除外，其初始工作目录为 `androidChrootHome()`。
shell 会话的初始工作目录在 Shizuku 传输下为 /sdcard，其他传输取自 `OPERIT_ANDROID_INTERNAL_ROOT`（`hosts/android/src/terminal.rs:1347`）。
bash 会话经 `buildAndroidProotPtyCommand` 以 `--login` `-i` 启动（`hosts/android/src/terminal.rs:1694`）。
bash 会话设置 `PROOT_LOADER`、TERM 为 xterm-256color、LANG 为 C.UTF-8（`hosts/android/src/runtime_common.rs:95`）。
shell 会话执行 `exec /system/bin/sh -i`（`hosts/android/src/terminal.rs:1765`）。
Root 传输的系统 shell 脚本先校验 id -u 为 0，否则 exit 126（`hosts/android/src/terminal.rs:1822`）。
交互式 shell 会话的启动输入内嵌 `system_shell_init.sh` 的内容（`hosts/android/src/terminal.rs:1874`）。
PTY 提示标记前缀是 `\x1b]133;OperitPrompt=`（`hosts/android/src/terminal.rs:32`）。
`androidPtyPromptCommand` 在每次提示时输出 base64 编码的 $PWD 与退出码（`hosts/android/src/terminal.rs:1883`）。
PTY 输出缓冲上限 `PTY_OUTPUT_LIMIT` 为 16 MiB（`hosts/android/src/terminal.rs:31`）。
PTY 输出缓冲超过 `PTY_OUTPUT_LIMIT` 时从队首丢弃旧字节（`hosts/android/src/terminal.rs:890`）。
新建 PTY 会话时 `waitForTerminalPrompt` 等待初始提示最长 10000 毫秒（`hosts/android/src/terminal.rs:1102`）。
PTY 命令执行以 `findLastAndroidPtyPromptMarker` 检出提示标记确认命令完成（`hosts/android/src/terminal.rs:895`）。
会话已有命令在运行时，再次执行返回 Terminal session already has a command in progress 错误（`hosts/android/src/terminal.rs:847`）。
超时命令取消时先向 PTY 写 `b"\x03"`，再以 3000 毫秒为限等提示标记确认 shell 就绪（`hosts/android/src/terminal.rs:937`、`hosts/common/operit-host-native-scheduler/src/terminal_command.rs:51`）。
`finish` 在命令结果为错误或超时中断失败时关闭并移除会话，并原样返回命令结果（`hosts/android/src/terminal.rs:964`）。
隐藏命令固定使用 `PRIMARY_TERMINAL_TYPE`（bash），空 `executorKey` 记为 default（`hosts/android/src/terminal.rs:708`）。
同名会话仍存在时直接复用，返回结果的 `isNewSession` 为 false（`hosts/android/src/terminal.rs:643`）。
`createOrGetSession` 在默认 `PRIMARY_TERMINAL_TYPE` 上创建或复用会话（`hosts/android/src/terminal.rs:619`）。
会话列表只包含未退出的交互式会话，条目 `sessionKind` 为 pty（`hosts/android/src/terminal.rs:610`）。
会话屏幕输出的 rows 取自内容行数，cols 取自最长行的字符数（`hosts/android/src/terminal.rs:788`）。
PTY 读取器收到 `\x1b[6n` 光标位置查询时回写当前行列（`core/crates/foundation/host-contract/src/TerminalText.rs:93`）。
PTY 读取器先经 `stripPtyDeviceStatusReports` 得命令块，再经 `stripPtyPromptMarkers` 得可见块（`hosts/android/src/terminal.rs:1147`）。
bash 工作目录用 `TerminalWorkingDirectory` 的 `resolveLinuxGuestDirectory` 解析（`hosts/android/src/terminal.rs:484`）。
shell 工作目录解析直接经 `resolveHostDirectory` 返回宿主目录，不再检测或拒绝 Shizuku 无法直接访问的应用私有目录（`hosts/android/src/terminal.rs:495`）。
Shizuku 传输下工作目录经 `isAndroidPrivateDirectory` 判定为应用私有目录（兼容 /data/data 与 /data/user/0 两种主用户挂载名）时生成 `operit-workspace-` 前缀的 workspace 挂载 endpoint（`hosts/android/src/terminal.rs:1752`），经 proot 的 `--operit-document-fs` 挂载后显式 cd 进入原应用私有目录（`hosts/android/src/terminal.rs:1807`），不再映射为 /sdcard 或拒绝。
`android_documents` 资源的工作目录经 `mountTerminalDirectory` 操作挂载到调用方 VFS 地址 `mountPoint`，返回该 VFS 地址而不暴露提供方原生目录（`hosts/android/src/terminal.rs:59`）。
非 `android_documents` 后端的终端文件系统后端被拒绝（`hosts/android/src/terminal.rs:56`）。
本地 PTY 子进程在 Android 上以 `forkpty` 创建（`hosts/android/src/terminal.rs:2381`）。
非 Android 目标上返回 Android PTY is only available on Android target 错误（`hosts/android/src/terminal.rs:2351`）。
lib.rs 导出 `androidPrivilegedPtyOperation`（`hosts/android/src/lib.rs:47`）。
`androidPrivilegedPtyOperation` 为特权 Binder 服务提供 PTY 原语，不调用应用运行时（`hosts/android/src/terminal.rs:2671`）。
特权 PTY 支持 start 操作（`hosts/android/src/terminal.rs:2682`）。
特权 PTY 的 poll 操作调用 `tryReapChild` 非阻塞回收并返回 exitCode（`hosts/android/src/terminal.rs:2704`）。
特权 PTY 的 close 操作调用 `terminateAndroidLocalPty` 终止本地进程（`hosts/android/src/terminal.rs:2707`）。
特权 PTY 调整窗口时调用 `setPtyWindowSize`（`hosts/android/src/terminal.rs:2715`）。
特权 PTY 启动以 `forkPtyExecve` 创建进程并由 `superviseAndroidPty` 监督，响应含 pid、fd 与 exitFd（`hosts/android/src/terminal.rs:2696` `hosts/android/src/terminal.rs:2689`）。

### 终端特权：Root、Shizuku、App 的边界

`ShellPrivileges` 只描述已批准的特权，不发起授权请求（`hosts/android/src/terminal_privilege.rs:5`）。
`ShellPrivileges` 含 `root_su_arguments` 与 `shizuku_authorized` 两个字段（`hosts/android/src/terminal_privilege.rs:8`）。
`ShellPrivileges` 的 `select` 按 Root、Shizuku、App 顺序选择传输（`hosts/android/src/terminal_privilege.rs:24`）。
Root 的 su 参数为空或首项为空时 `select` 返回 Android Root terminal has no su executable 错误（`hosts/android/src/terminal_privilege.rs:25`）。
无 Root 参数且 Shizuku 未授权时选择 `ShellTransport::App`（`hosts/android/src/terminal_privilege.rs:29`）。
进程 euid 为 0 时 `privileges` 直接返回 `root_su_arguments` 为空、`shizuku_authorized` 为 false 的 `ShellPrivileges`（`hosts/android/src/terminal_privilege.rs:51`）。
模块已拥有 Root 进程时不需要应用 JVM 或 su 子进程（`hosts/android/src/terminal_privilege.rs:48`）。
特权查询经 JNI 方法 `terminalPrivilegeOperation` 发给 Java 侧桥接对象（`hosts/android/src/terminal_privilege.rs:72`）。
非 Android 目标上特权调用返回 Android terminal privileges require Android 错误（`hosts/android/src/terminal_privilege.rs:102`）。
Shizuku PTY 以 operation start 请求创建，请求含 `workspace` 的 `endpoint` 与 `path`（私有目录挂载时非空），响应给出 pid、readFd、writeFd 与 exitFd（`hosts/android/src/terminal.rs:1955`）。
Shizuku 进程退出码经 start 响应的 exitFd 通道记录，`pollPtyExitCode` 只读缓存（`hosts/android/src/terminal.rs:232`）。
本地 PTY 进程退出由 `superviseAndroidPty` 以 `waitChild` 内核事件观察并经退出通道记录，`pollPtyExitCode` 只读缓存（`hosts/android/src/terminal.rs:1993` `hosts/android/src/terminal.rs:2007` `hosts/android/src/terminal.rs:232`）。
终止本地 PTY 进程时经 `signalAndroidSessionTree` 向整个会话树（proot 被追踪 guest 与进程组、tracer 最后）发 `SIGKILL`（Root 传输经 su 执行 /system/bin/kill -KILL），再经 `reapAndroidSession` 在 Host 调度器上以 `waitChild` 内核事件回收（`hosts/android/src/terminal.rs:2156`、`hosts/android/src/terminal.rs:2144`、`hosts/android/src/terminal.rs:2224`）。
终止 Shizuku 会话经 `closeAndroidPtyProcess` 以 `terminal_privilege` 的 `call` 发 operation close（`hosts/android/src/terminal.rs:2197`）。
调整 Shizuku 会话窗口大小经 `terminal_privilege` 的 `call` 发 operation resize（`hosts/android/src/terminal.rs:2238`）。

### 托管运行时

`AndroidManagedRuntimeHost` 的 `runtimeWorkspaceDir` 位于 `OPERIT_ANDROID_INTERNAL_ROOT` 下的 managed_runtime（`hosts/android/src/managed_runtime.rs:41`）（`hosts/android/src/managed_runtime.rs:17`）。
`resolveRuntimeExecutable` 在 `executablePath` 非空时使用该路径，否则按程序取默认值（`hosts/android/src/managed_runtime.rs:49`）。
默认可执行文件为 Node 的 /usr/bin/node、Python 的 /usr/bin/python3、Uv 的 /usr/bin/uv、Pnpm 的 /usr/bin/pnpm（`hosts/android/src/managed_runtime.rs:57`）。
`ManagedRuntimeProgram::Command` 按名字原样作可执行文件（`hosts/android/src/managed_runtime.rs:61`）。
解析出的可执行文件经 `validateRootfsExecutable` 校验（`hosts/android/src/managed_runtime.rs:64`）。
托管运行时进程经 `buildAndroidProotCommand` 构建并移除 `PROOT_NO_SECCOMP` 环境变量（`hosts/android/src/managed_runtime.rs:75`）。
托管运行时 stderr 缓冲超过 400 行时丢弃最旧行（`hosts/common/managed_runtime_process.rs:57`）。
两个管道读取任务经 `scheduleNativeServiceTasks` 以 managed-runtime-pipes 调度，调度失败时杀死子进程并返回错误（`hosts/common/managed_runtime_process.rs:65`）。
一次性运行时命令移除 `PROOT_NO_SECCOMP` 环境变量后执行并返回 `RuntimeCommandOutput`（`hosts/android/src/managed_runtime.rs:93`）。
`readStdoutLine` 用 `recv_timeout` 等待一行，超时或断开时返回 None（`hosts/common/managed_runtime_process.rs:125`）。
`kill` 在 `try_wait` 显示进程仍在运行时调用 `child.kill`（`hosts/common/managed_runtime_process.rs:153`）。
`writeLine` 与 `writeLines` 经 `writeFrames` 拼成一帧写入 stdin（`hosts/common/managed_runtime_process.rs:119`）。

### 文件系统：原生路径与文档资源

`AndroidFileSystemHost` 内部包装 `PosixFileSystemHost`（`hosts/android/src/filesystem.rs:14`）。
`AndroidFileSystemHost` 的 `envLabel` 返回 android（`hosts/android/src/filesystem.rs:37`）。
Root 进程的环境描述把 privilege 标为 `AndroidRoot`、isolation 标为 None（`hosts/android/src/filesystem.rs:46`）。
Root 进程的 `android.fileManagement`、`android.root`、`android.shizuku`、`android.batteryOptimization` 四项入职要求标记为已满足（`hosts/android/src/filesystem.rs:49`）。
`validatePath` 要求路径参数非空（`hosts/android/src/filesystem.rs:59`）。
非资源路径不是绝对路径时返回 Path must be an absolute Android path 错误（`hosts/android/src/filesystem.rs:68`）。
`listFiles` 对资源路径调用 `document_filesystem` 的 `call`，对非资源路径调用 inner 的 `listFiles`（`hosts/android/src/filesystem.rs:74`）。
文档写入时内容以 base64 编码传输（`hosts/android/src/filesystem.rs:116`）。
文档字节响应经 `decodeBytes` 做 base64 解码（`hosts/android/src/filesystem.rs:252`）。
`appendFileBytes` 对资源路径经文档调用写文件，内容 base64 编码、`append` 为 true（`hosts/android/src/filesystem.rs:131`）。
`appendFileBytes` 对非资源路径直接调用 inner 的 `appendFileBytes`（`hosts/android/src/filesystem.rs:137`）。
`openFile` 先校验路径，无 presentation 回调时走文档调用（`hosts/android/src/filesystem.rs:224`）。
`shareFile` 先校验路径，有 presentation 回调时转交给回调（`hosts/android/src/filesystem.rs:239`）。
文档文件系统调用经 JNI `fileSystemResourceOperation` 发给 Java 侧已拥有的运行时 Host（`hosts/android/src/document_filesystem.rs:22`）。
响应 ok 不为 true 或缺少 value 时 `decode_response` 返回错误（`hosts/android/src/document_filesystem.rs:43`）。
非 Android 目标上文档文件系统调用返回 Android document filesystem is unavailable on this platform 错误（`hosts/android/src/document_filesystem.rs:38`）。

### 密钥、发现与本地推理

`AndroidHostSecretStoreBridge` 以 `OnceLock` 加 Mutex 保存全局唯一的 `JavaVM` 与 `GlobalRef`（`hosts/android/src/secret_store.rs:13`）。
`setAndroidHostSecretStoreBridge` 注册 `JavaVM` 与 host 引用（`hosts/android/src/secret_store.rs:39`）。
桥接未注册时 `androidHostSecretStoreBridge` 返回 Android host secret store bridge is not registered 错误（`hosts/android/src/secret_store.rs:63`）。
`clearAndroidHostSecretStoreBridge` 清空桥接并清除运行时事件调度接收端（`hosts/android/src/secret_store.rs:48`）。
`readSecret` 经 Java 的 `readHostSecret` 读取密钥字节（`hosts/android/src/secret_store.rs:105`）。
`readHostSecret` 返回 null 时读取结果为 None（`hosts/android/src/secret_store.rs:112`）。
密钥写入经 Java 的 `writeHostSecret` 方法（`hosts/android/src/secret_store.rs:141`）。
密钥删除经 Java 的 `deleteHostSecret` 方法（`hosts/android/src/secret_store.rs:159`）。
`systemLanguageCode` 经 Java 的 `systemLanguageCode` 方法读取系统语言代码（`hosts/android/src/secret_store.rs:80`）。
`replaceHostRuntimeEventSchedules` 以 JSON 把 `AlarmManager` 调度交给应用 Host 对账（`hosts/android/src/secret_store.rs:168`）。
`acquireMulticastLease` 在共享守护进程建 socket 前获取 Wi-Fi 组播访问（`hosts/android/src/service_discovery.rs:14`）。
组播租约获取调用 Java 的 `acquireDiscoveryMulticastLock`，得到 `WifiManager` `MulticastLock`（`hosts/android/src/service_discovery.rs:21`）。
`MulticastLock` 为空时租约的锁为 None，对应 Ethernet-only Android Host（`hosts/android/src/service_discovery.rs:27`）。
组播租约释放时调用同一把锁的 release（`hosts/android/src/service_discovery.rs:58`）。
组播锁释放失败时以 `tryLogHostConsole` 记录 `ServiceDiscovery` 错误（`hosts/android/src/service_discovery.rs:64`）。
`transcribeLocalSpeech` 与 `synthesizeLocalSpeech` 经 Android Sherpa ONNX Host 处理（`hosts/android/src/local_inference.rs:28`）。
`callLocalInferenceHost` 按 `methodName` 调用方法（`hosts/android/src/local_inference.rs:42`）。
本地推理经 `call_method` 按 `methodName` 调用桥接方法（`hosts/android/src/local_inference.rs:68`）。
本地推理请求以 `serde_json` 序列化（`hosts/android/src/local_inference.rs:51`）。

### 系统操作：已接通与未接通

系统操作 Host 的 `new` 接受 `settingReader`、`settingWriter` 与 `packageOperation` 三个所有者回调（`hosts/android/src/system_operation.rs:28`）。
`forPrivilegedRuntime` 以显式启动时语言构造独立 Host（`hosts/android/src/system_operation.rs:40`）。
应用更新目标按架构选 APK：aarch64 取 arm64-v8a，arm 取 armeabi-v7a，安装时机为 Immediate（`hosts/android/src/system_operation.rs:102`）。
`getSystemLanguageCode` 优先返回构造时给定的 language，否则调用 `androidHostSystemLanguageCode`（`hosts/android/src/system_operation.rs:115`）。
`sendNotification` 返回错误，要求 Android UI host bridge（`hosts/android/src/system_operation.rs:126`）。
`getNotifications` 返回错误，要求 Android notification host bridge（`hosts/android/src/system_operation.rs:191`）。
`getDeviceLocation` 返回错误，要求 Android location host bridge（`hosts/android/src/system_operation.rs:206`）。
`getDeviceInfo` 返回错误，要求 Android device info host bridge（`hosts/android/src/system_operation.rs:219`）。
`captureScreenshot` 返回错误，要求 Android screen capture host bridge（`hosts/android/src/system_operation.rs:234`）。
`captureScreenshotTo` 经 VFS 能力写截图字节并删除原生暂存文件（`hosts/android/src/system_operation.rs:225`）。
`recognizeText` 返回错误，要求 Android OCR host bridge（`hosts/android/src/system_operation.rs:239`）。
`installApp` 要求 Immediate 时机，再以 install_app 请求包操作（`hosts/android/src/system_operation.rs:152`）。
`startApp` 转交给 `startAppWithActivity` 且 activity 为 None（`hosts/android/src/system_operation.rs:171`）。
`listInstalledApps` 以 list_installed_apps 请求包操作（`hosts/android/src/system_operation.rs:165`）。
`uninstallApp` 以 uninstall_app 请求包操作（`hosts/android/src/system_operation.rs:158`）。
`stopApp` 以 stop_app 请求包操作（`hosts/android/src/system_operation.rs:186`）。
应用使用时长查询以 get_app_usage_time 请求包操作（`hosts/android/src/system_operation.rs:200`）。

### 语音、网页访问与蓝牙

`AndroidTtsPlaybackHost` 由所有者应用的控制器驱动（`hosts/android/src/tts_playback.rs:22`）。
`supportsSystemSpeech` 返回 true（`hosts/android/src/tts_playback.rs:44`）。
`playAudio` 以 play 命令发送音频路径（`hosts/android/src/tts_playback.rs:49`）。
`speakText` 以 speak 命令发送语音请求（`hosts/android/src/tts_playback.rs:54`）。
`pauseSpeech` 以 pause 命令暂停当前语音会话（`hosts/android/src/tts_playback.rs:59`）。
`resumeSpeech` 以 resume 命令恢复当前语音会话（`hosts/android/src/tts_playback.rs:64`）。
`stopSpeech` 以 stop 命令停止当前语音会话（`hosts/android/src/tts_playback.rs:69`）。
`speechState` 以 state 命令查询当前语音会话状态（`hosts/android/src/tts_playback.rs:74`）。
`synthesizeSpeech` 把请求转交给所有者提供的合成器回调（`hosts/android/src/tts_synthesis.rs:29`）。
`synthesizeSpeechBytes` 合成音频后读回字节并删除原生临时文件（`hosts/android/src/tts_synthesis.rs:22`）。
`AndroidWebVisitHost` 的 `visitWeb` 把请求编码为 JSON，经 JNI 的 `webVisitOperation` 交给 Java 侧应用 Host 执行并解码响应（`hosts/android/src/web_visit.rs:14`、`hosts/android/src/web_visit.rs:43`）。
`execute` 把命令与参数交给 controller 回调并解码响应（`hosts/android/src/bluetooth.rs:26`）。
`supportsClassicListening` 返回 true（`hosts/android/src/bluetooth.rs:46`）。
`requestBluetoothPermission` 以 request_permission 命令请求蓝牙权限（`hosts/android/src/bluetooth.rs:48`）。
`bluetoothState` 以 state 命令查询蓝牙状态（`hosts/android/src/bluetooth.rs:52`）。
`requestEnableBluetooth` 以 request_enable 命令请求启用蓝牙（`hosts/android/src/bluetooth.rs:56`）。
`listBluetoothBondedDevices` 以 bonded_devices 命令列出已配对设备（`hosts/android/src/bluetooth.rs:60`）。
`scanBluetoothDevices` 以 scan 命令扫描蓝牙设备（`hosts/android/src/bluetooth.rs:64`）。
`bluetoothConnect` 以 classic_connect 命令连接经典蓝牙（`hosts/android/src/bluetooth.rs:71`）。
`bluetoothListen` 以 classic_listen 命令监听经典蓝牙（`hosts/android/src/bluetooth.rs:78`）。
`bluetoothAccept` 以 classic_accept 命令接受经典蓝牙连接（`hosts/android/src/bluetooth.rs:85`）。
`bluetoothSend` 以 classic_send 命令发送经典蓝牙数据（`hosts/android/src/bluetooth.rs:95`）。
`bluetoothRead` 以 classic_read 命令读取经典蓝牙数据（`hosts/android/src/bluetooth.rs:107`）。
`bluetoothSendAndRead` 发送后读取经典蓝牙数据（`hosts/android/src/bluetooth.rs:111`）。
`bluetoothClose` 以 close 命令关闭蓝牙会话（`hosts/android/src/bluetooth.rs:129`）。
`bluetoothBleConnect` 以 ble_connect 命令连接 BLE 设备（`hosts/android/src/bluetooth.rs:133`）。
`bluetoothBleDiscoverServices` 以 ble_discover_services 命令发现 BLE 服务（`hosts/android/src/bluetooth.rs:143`）。
`bluetoothBleReadCharacteristic` 以 ble_read_characteristic 命令读取 BLE 特征值（`hosts/android/src/bluetooth.rs:154`）。
`bluetoothBleWriteCharacteristic` 以 ble_write_characteristic 命令写入 BLE 特征值（`hosts/android/src/bluetooth.rs:161`）。
`bluetoothBleWriteAndReadCharacteristic` 以 ble_write_and_read_characteristic 命令写入并读取 BLE 特征值（`hosts/android/src/bluetooth.rs:173`）。
`bluetoothBleSubscribeCharacteristic` 以 ble_subscribe_characteristic 命令订阅 BLE 特征值（`hosts/android/src/bluetooth.rs:183`）。
`bluetoothBleReadNotifications` 以 ble_read_notifications 命令读取 BLE 通知（`hosts/android/src/bluetooth.rs:191`）。

### 与模块应用的关系

`createBaseRuntimeHostManager` 组装应用与独立模块所有者共享的 Android 能力（`hosts/android/src/lib.rs:144`）。
特权组合以 NativeFileSecretStore(secretRoot) 作 Host 密钥库（`hosts/android/src/lib.rs:134`）。
模块已拥有 Root 进程时不需要应用 JVM 或 su 子进程（`hosts/android/src/terminal_privilege.rs:48`）。
Android Host 的能力由应用与独立模块所有者共享，模块应用侧的打包与启动见 [[app-android-module|Android 模块应用]]（`hosts/android/src/lib.rs:144`）。

## 关键符号

- `createRuntimeHostManager` — 组装 Android 自有的运行时 `HostManager`（`hosts/android/src/lib.rs:89`）
- `createPrivilegedRuntimeHostManager` — 组装不含应用自有 JNI 注册的特权 Android Host（`hosts/android/src/lib.rs:120`）
- `createBaseRuntimeHostManager` — 组装应用与独立模块所有者共享的 Android 能力（`hosts/android/src/lib.rs:144`）
- `AndroidTerminalHost` — Android PTY 终端 Host（`hosts/android/src/terminal.rs:83`）
- `AndroidFileSystemHost` — Android 文件系统 Host（`hosts/android/src/filesystem.rs:12`）
- `AndroidManagedRuntimeHost` — Android 托管运行时 Host（`hosts/android/src/managed_runtime.rs:17`）
- `AndroidSystemOperationHost` — Android 系统操作 Host（`hosts/android/src/system_operation.rs:21`）
- `AndroidLocalInferenceHost` — Android 本地推理 Host（`hosts/android/src/local_inference.rs:14`）
- `AndroidBluetoothHost` — Android 蓝牙 Host（`hosts/android/src/bluetooth.rs:25`）
- `AndroidTtsPlaybackHost` — Android TTS 播放 Host（`hosts/android/src/tts_playback.rs:17`）
- `AndroidTtsSynthesisHost` — Android TTS 合成 Host（`hosts/android/src/tts_synthesis.rs:11`）
- `AndroidWebVisitHost` — Android 网页访问 Host（`hosts/android/src/web_visit.rs:4`）
- `AndroidHostSecretStoreBridge` — 保存 `JavaVM` 与 host 引用的 JNI 桥接（`hosts/android/src/secret_store.rs:8`）
- `ShellPrivileges` — 只描述已批准的特权，不发起授权请求（`hosts/android/src/terminal_privilege.rs:5`）
- `ShellTransport` — 为一次系统 shell 会话选择一种传输（`hosts/android/src/terminal_privilege.rs:11`）
- `AndroidPtyProcess` — 区分本地子进程、Shizuku 远程进程与 Termux 进程（`hosts/android/src/terminal.rs:117`）
- `terminalInfo` — 把 `PROOT_TERMINAL` 列为默认终端、`PRIMARY_TERMINAL_TYPE` 列为默认终端类型（`hosts/android/src/terminal.rs:502`、`hosts/android/src/terminal.rs:519`）
- `androidPrivilegedPtyOperation` — 为特权 Binder 服务提供 PTY 原语，不调用应用运行时（`hosts/android/src/terminal.rs:2671`）
- `setAndroidHostSecretStoreBridge` — 注册 `JavaVM` 与 host 引用（`hosts/android/src/secret_store.rs:39`）
- `clearAndroidHostSecretStoreBridge` — 清空桥接并清除运行时事件调度接收端（`hosts/android/src/secret_store.rs:48`）
- `acquireMulticastLease` — 在共享守护进程建 socket 前获取 Wi-Fi 组播访问（`hosts/android/src/service_discovery.rs:14`）
- `AndroidPtyProcess` 的 Shizuku 进程退出码经 start 响应的 exitFd 通道记录（`hosts/android/src/terminal.rs:1955` `hosts/android/src/terminal.rs:1964`）

## 调用链

### 终端命令执行

1. 命令写入 PTY 后等待提示标记，收到提示标记即确认完成（`hosts/android/src/terminal.rs:896`）。
2. 会话已有命令在运行时，再次执行返回 Terminal session already has a command in progress 错误（`hosts/android/src/terminal.rs:847`）。
3. 超时命令取消时先向 PTY 写 `b"\x03"`，再以 3000 毫秒为限等提示标记确认 shell 就绪（`hosts/android/src/terminal.rs:937`、`hosts/common/operit-host-native-scheduler/src/terminal_command.rs:51`）。
4. `finish` 在命令结果为错误或超时中断失败时关闭并移除会话，并原样返回命令结果（`hosts/android/src/terminal.rs:964`）。

### 特权传输选择

1. 进程 euid 为 0 时 `privileges` 直接返回 `root_su_arguments` 为空、`shizuku_authorized` 为 false 的 `ShellPrivileges`（`hosts/android/src/terminal_privilege.rs:51`）。
2. 否则特权查询经 JNI 方法 `terminalPrivilegeOperation` 发给 Java 侧桥接对象（`hosts/android/src/terminal_privilege.rs:72`）。
3. `ShellPrivileges` 的 `select` 按 Root、Shizuku、App 顺序选择传输（`hosts/android/src/terminal_privilege.rs:24`）。
4. 无 Root 参数且 Shizuku 未授权时选择 `ShellTransport::App`（`hosts/android/src/terminal_privilege.rs:29`）。
5. Shizuku PTY 以 operation start 请求创建，请求含 `workspace` 的 `endpoint` 与 `path`（私有目录挂载时非空），响应给出 pid、readFd、writeFd 与 exitFd（`hosts/android/src/terminal.rs:1955`）。

### 文档资源读写

1. `listFiles` 对资源路径调用 `document_filesystem` 的 `call`，对非资源路径调用 inner 的 `listFiles`（`hosts/android/src/filesystem.rs:74`）。
2. 文档文件系统调用经 JNI `fileSystemResourceOperation` 发给 Java 侧已拥有的运行时 Host（`hosts/android/src/document_filesystem.rs:22`）。
3. 文档写入时内容以 base64 编码传输（`hosts/android/src/filesystem.rs:116`）。
4. 文档字节响应经 `decodeBytes` 做 base64 解码（`hosts/android/src/filesystem.rs:252`）。
5. 响应 ok 不为 true 或缺少 value 时 `decode_response` 返回错误（`hosts/android/src/document_filesystem.rs:43`）。

### 托管运行时执行

1. `resolveRuntimeExecutable` 在 `executablePath` 非空时使用该路径，否则按程序取默认值（`hosts/android/src/managed_runtime.rs:49`）。
2. 解析出的可执行文件经 `validateRootfsExecutable` 校验（`hosts/android/src/managed_runtime.rs:64`）。
3. 托管运行时进程经 `buildAndroidProotCommand` 构建并移除 `PROOT_NO_SECCOMP` 环境变量（`hosts/android/src/managed_runtime.rs:75`）。
4. 两个管道读取任务经 `scheduleNativeServiceTasks` 以 managed-runtime-pipes 调度（`hosts/common/managed_runtime_process.rs:65`）。
5. `readStdoutLine` 用 `recv_timeout` 等待一行，超时或断开时返回 None（`hosts/common/managed_runtime_process.rs:125`）。

### Host 组装

1. `createRuntimeHostManager` 组装 Android 自有的运行时 `HostManager`（`hosts/android/src/lib.rs:89`）。
2. `createPrivilegedRuntimeHostManager` 组装不含应用自有 JNI 注册的特权 Android Host（`hosts/android/src/lib.rs:120`）。
3. `createBaseRuntimeHostManager` 组装应用与独立模块所有者共享的 Android 能力（`hosts/android/src/lib.rs:144`）。

## 来源

- `hosts/README.md`
- `hosts/android/Cargo.toml`
- `hosts/android/src/lib.rs`
- `hosts/android/src/terminal.rs`
- `hosts/android/src/runtime_common.rs`
- `hosts/android/src/terminal_privilege.rs`
- `hosts/android/src/managed_runtime.rs`
- `hosts/common/managed_runtime_process.rs`
- `hosts/android/src/filesystem.rs`
- `hosts/android/src/document_filesystem.rs`
- `hosts/android/src/local_inference.rs`
- `hosts/android/src/secret_store.rs`
- `hosts/android/src/service_discovery.rs`
- `hosts/android/src/system_operation.rs`
- `hosts/android/src/tts_playback.rs`
- `hosts/android/src/tts_synthesis.rs`
- `hosts/android/src/web_visit.rs`
- `hosts/android/src/bluetooth.rs`
- `core/crates/foundation/host-contract/src/TerminalText.rs`
