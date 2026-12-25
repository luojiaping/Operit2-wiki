---
title: VFS 挂载与文件访问边界
module: sync
platforms: [all]
sources: [4]
date: 2026-11-11
---

## 概述

- 业务文件操作走 `VisualFileSystem`，不直接拿调用方路径调 `FileSystemHost`。`core/crates/plugin/javascript-bridge/src/javascript/JsToolManager.rs:1278`
- `VisualFileSystem` 持有 `host: Arc<dyn FileSystemHost>`、`mapper: PathMapper` 与 `protectInternalWrites: bool`，把宿主文件接口表现为规范化虚拟文件系统路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:14`
- 基线里 `FileSystemHost` 与 `VisualFileSystem` 并存：`FileSystemHost` 仍是公开提供者契约，因为平台 crate 实现它；`VisualFileSystem` 是包在它外面的 VFS 层。`core/crates/plugin/javascript-bridge/src/javascript/JsToolManager.rs:1278`
- `/app` 与 `/operitapp` 同时挂到应用数据及工作区后端，`/mnt` 与 `/virtual` 同时挂到平台文件系统及授权资源后端，两组入口访问同一份数据。`core/crates/foundation/vfs/src/PathMapper.rs:1129`
- 本页讲挂载与访问边界；文件选择器返回的临时文件不参与同步，同步策略见 [[sync-workspace-files|工作区文件同步与 .operit/sync.json]]。`core/crates/runtime/application/src/services/FileSelectionService.rs:13`

## AI 速览

- `VisualFileSystem` — 业务代码的文件入口，把 VFS 路径映射后委托给 `FileSystemHost`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:13`
- `PathMapper` — 规范化 VFS 路径并映射到宿主可见存储根。`core/crates/foundation/vfs/src/PathMapper.rs:72`
- `FileSystemHost` — 公开提供者契约，由平台 crate 实现。`hosts/ohos/src/filesystem.rs:66`
- `ResolvedVfsPath` — 公开 VFS 路径到宿主定位符的解析结果，含 `vfsPath` 与 `physicalPath`。`core/crates/foundation/vfs/src/PathMapper.rs:48`
- `VFS_ROOTS` — 六个 VFS 根入口及其隐藏标志。`core/crates/foundation/vfs/src/PathMapper.rs:27`
- 主入口函数：VisualFileSystem 的 `fromStorage`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:108`
- 文件输入解析入口：`PathMapper` 的 `resolveFileResourcePath`。`core/crates/foundation/vfs/src/FileReference.rs:122`
- 数据流向一句话：调用方 VFS 路径经 resolvePath 映射为物理路径后交给 FileSystemHost 执行，搜索与元数据结果由 `mapPhysicalChildToVfs` 映回 VFS 路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:443`

## 核心机制

- `app`、`mnt`、`sdcard`、`data` 为隐藏入口，不出现在根目录列表结果中，直接指定路径仍可访问，列出其子目录也不受影响。`core/crates/foundation/vfs/src/VisualFileSystem.rs:936`
- VFS 根目录展示 `ROOT_OPERITAPP`（/operitapp），存在可用平台挂载时再展示 `ROOT_VIRTUAL`（/virtual）。`core/crates/foundation/vfs/src/PathMapper.rs:410`
- `VFS_ROOTS` 中 `ROOT_APP`、`ROOT_MNT`、`ROOT_SDCARD`、`ROOT_DATA` 的 `hidden` 为 `true`，`ROOT_OPERITAPP` 与 `ROOT_VIRTUAL` 的 `hidden` 为 `false`。`core/crates/foundation/vfs/src/PathMapper.rs:27`
- VFS 根目录 `/` 的条目只含 `hidden` 为 false 的 `VFS_ROOTS`，`ROOT_VIRTUAL` 仅在存在平台挂载时出现。`core/crates/foundation/vfs/src/PathMapper.rs:406`
- /app 与 /operitapp 的虚拟条目为 data、workspaces、outputs。`core/crates/foundation/vfs/src/PathMapper.rs:413`
- /mnt 与 /virtual 的条目来自 `mntMountEntries`，即已挂载的平台入口。`core/crates/foundation/vfs/src/PathMapper.rs:415`
- `mntMountEntries` 只列出已挂载的平台入口：Windows 盘符、Android、当前 host 的 POSIX 挂载名。`core/crates/foundation/vfs/src/PathMapper.rs:810`
- VFS 直接解析两组根入口，不在插件、工具参数、返回值或持久化记录中把一个根名替换成另一个。`core/crates/foundation/vfs/src/MountRegistry.rs:44`
- 文件结果保留调用者使用的 VFS 根目录。`core/crates/foundation/vfs/src/VisualFileSystem.rs:925`
- 应用新生成的地址使用 /operitapp 与 `/virtual`，已有 `/mnt` 拼写的地址继续有效（读取时归一为 /virtual）。`apps/flutter/thirdparty/operit_folder_access/lib/operit_folder_access.dart:35`
- 根入口映射仅存在于应用内，不移动物理文件，也不修改终端中的实际挂载点。`core/crates/foundation/vfs/src/MountRegistry.rs:44`
- 测试断言经 `/app` 写入的文件可经 `/operitapp` 读出同一内容。`core/crates/foundation/vfs/src/VisualFileSystem.rs:914`
- 测试断言 `fileInfo` 回显调用者使用的 VFS 根路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:925`
- 测试断言根目录列表含 `operitapp`，不含 `app`、`mnt`、`sdcard`、`data`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:936`
- 用 HostManager 的 `vfs` 取得所属运行时的 `VisualFileSystem`（内部经 `fromStorage` 组装），或向服务构造器注入必需的 `VisualFileSystem`；原 fromContext 构造入口已不存在。`core/crates/foundation/host-api/src/HostManager.rs:201`
- VFS 使用所属运行时的存储根与已注册挂载。`core/crates/foundation/vfs/src/VisualFileSystem.rs:108`
- 不得把 mapper 设为可选，也不得在 VFS 初始化失败时回退到原生 I/O。`core/crates/foundation/host-api/src/HostManager.rs:201`
- `fromStorage` 缺少 `RuntimeStorageHost` 时返回错误。`core/crates/foundation/vfs/src/VisualFileSystem.rs:110`
- `fromStorage` 要求 `runtimeRootDir` 与 `workspaceRootDir` 均可用。`core/crates/foundation/vfs/src/VisualFileSystem.rs:111`
- `PathMapper` 的 `new` 要求传入 `RuntimeStorageHost`。`core/crates/foundation/vfs/src/PathMapper.rs:99`
- 省略 Host 构造 `PathMapper` 是编译错误。`core/crates/foundation/vfs/src/PathMapper.rs:89`
- PathMapper 的 `builtinOnly` 明确排除持久挂载，只做内置路径映射，需要已注册挂载的运行时消费者必须用带 Host 的 `new`。`core/crates/foundation/vfs/src/PathMapper.rs:114`
- 上传、网页结果、归档导入与包校验不得把调用方提供的路径直接交给 `FileSystemHost`。`hosts/ohos/src/filesystem.rs:66`
- 提供者 trait 保持公开供平台实现，应用代码须用 VFS，除非其源模块被显式 admitted。`core/crates/tool/services/build_support/native_filesystem.rs:2`
- 仓库在 `operit-tools` 构建期间强制执行模块级原生访问边界。`core/crates/runtime/application/README.md:18`
- 原生文件系统边界检查解析生产 Rust 源码，拒绝 admitted 模块之外对 `FileSystemHost` 的引用或经 fileSystemHost 的访问。`core/crates/tool/services/build_support/native_filesystem.rs:207`
- 测试夹具与字符串不授予生产访问权。`core/crates/tool/services/build_support/native_filesystem.rs:286`
- 该边界检查覆盖 Core 生产源码与业务模块，hosts/ 中的平台提供者实现保留其原生角色。`tools/tests/vfs_dependency_boundary.test.mjs:45`
- 原生访问保留给映射后 VFS 分发、宿主组装、已安装包/技能/MCP 存储、原生流式/暂存，以及原生录制、截图或语音 API 返回的文件。`core/crates/tool/services/build_support/native_filesystem.rs:8`
- 被 admitted 并不意味着直接读任意调用方路径是恰当的。`core/crates/tool/services/build_support/native_filesystem.rs:8`
- 新的原生使用者需要明确的模块条目与理由，业务服务应依赖 VFS。`core/crates/tool/services/build_support/native_filesystem.rs:8`
- 需要原生归档的包加载器收到经 VFS 解析的路径。`core/crates/foundation/vfs/src/PathMapper.rs:63`
- 资源挂载的根对注册表不透明，由注册它的文件系统 Host 在访问时校验提供者、授权与原生权限。`core/crates/foundation/vfs/src/MountRegistry.rs:38`
- 边界检查在 operit-tools 构建期间由 build 脚本执行，仓库级依赖边界另有 tools/tests 下的 vfs_dependency_boundary 测试。`core/crates/tool/services/build.rs:5`
- PathMapper 的 `resolve` 先查注册挂载，`mountRelativePath` 命中时按挂载解析。`core/crates/foundation/vfs/src/PathMapper.rs:442`
- `native` 后端挂载把 `mount.root` 与相对路径拼接为物理路径。`core/crates/foundation/vfs/src/PathMapper.rs:449`
- 非 `native` 后端挂载把挂载编码为 `FileSystemResource` 定位符。`core/crates/foundation/vfs/src/PathMapper.rs:452`
- /app 或 /operitapp 下的 data 解析到 `runtimeStoreRoot`。`core/crates/foundation/vfs/src/PathMapper.rs:469`
- /app 或 /operitapp 下的 `outputs` 解析到 `runtimeStoreRoot` 下的 `data/chat_outputs`。`core/crates/foundation/vfs/src/PathMapper.rs:474`
- /app 或 /operitapp 下的 workspaces 解析到 `workspaceCollectionRoot`。`core/crates/foundation/vfs/src/PathMapper.rs:478`
- PathMapper 的 `workspaceCollectionPath` 返回 `VFS_WORKSPACE_ROOT` 常量（即 /operitapp/workspaces）。`core/crates/foundation/vfs/src/PathMapper.rs:143`
- VFS 根 `/` 与裸挂载根是虚拟目录，resolve 返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:443`
- 未知 VFS 根返回 `Unknown VFS root` 错误。`core/crates/foundation/vfs/src/PathMapper.rs:534`
- VFS 路径必须以 `/` 开头，否则返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:573`
- VFS 路径段 `.` 与 `..` 被拒绝。`core/crates/foundation/vfs/src/PathMapper.rs:631`
- `physicalPath` 保留旧名，资源后端目标是不透明定位符，需要真实操作系统路径时调用 `nativePath` 或 `terminalDirectory`。`core/crates/foundation/vfs/src/PathMapper.rs:41`
- ResolvedVfsPath 的 `nativePath` 对文档/资源挂载返回错误，对原生后端返回 `physicalPath`。`core/crates/foundation/vfs/src/PathMapper.rs:63`
- `ResolvedVfsPath` 的 `terminalDirectory` 经终端宿主 `mountWorkingDirectory` 把资源后端目录挂载进其文件系统。`core/crates/foundation/vfs/src/PathMapper.rs:55`
- `resolveFileResourcePath` 保留 VFS 定位符，相对路径按当前文件目录解析，原生绝对兼容路径映射进已挂载的 VFS。`core/crates/foundation/vfs/src/PathMapper.rs:307`
- 工具调用的 `directory` 取自 `ToolExecutionManager` 的 `currentToolRuntimeContext` 与 `context` 的 `fileDirectory`。`core/crates/tool/services/src/files/FileToolRouting.rs:48`
- 无文件目录的相对路径仍是明确错误。`core/crates/foundation/vfs/src/PathMapper.rs:288`
- `/` VFS 目录对目录操作仍有效。`core/crates/foundation/vfs/src/PathMapper.rs:866`
- PathMapper 的 `resolveFileToolPath` 在相对路径且无当前文件目录时返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:288`
- 相对路径的 `..` 越出 VFS 根时返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:296`
- 原生兼容路径在任何宿主访问前先进入已挂载的 VFS。`core/crates/foundation/vfs/src/PathMapper.rs:306`
- resolveFileResourcePath 对 VFS 根路径调用 `canonicalizeVfsPath`，对其他绝对路径调用 `normalizeAbsoluteHostWorkspacePath`。`core/crates/foundation/vfs/src/PathMapper.rs:316`
- PathMapper 的 `canonicalizeVfsPath` 把 /sdcard 与 /storage/emulated/0 开头的旧共享存储别名转为身份拥有的插件存储路径（Android）。`core/crates/foundation/vfs/src/PathMapper.rs:178`
- Windows 盘符经 `normalizeDriveLetter` 规范化，未挂载的盘符返回错误（Windows）。`core/crates/foundation/vfs/src/PathMapper.rs:483`
- `normalizeDriveLetter` 要求单个 ASCII 字母盘符并转为小写。`core/crates/foundation/vfs/src/PathMapper.rs:790`
- Windows 上 `windowsDriveExists` 检查 `盘符:/` 是否存在（Windows）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:93`
- 非 Windows 上 `windowsDriveExists` 恒为假。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:93`
- `mntMountEntries` 在 `windowsDriveEntries` 非空时列出 Windows 盘符入口（Windows）。`core/crates/foundation/vfs/src/PathMapper.rs:814`
- `/virtual/android/sdcard` 解析到 `/sdcard`，未挂载时返回错误（Android）。`core/crates/foundation/vfs/src/PathMapper.rs:503`
- `/virtual/android/root` 解析到 `/`，未挂载时返回错误（Android）。`core/crates/foundation/vfs/src/PathMapper.rs:510`
- `/virtual/linux` 是 Linux host 在 `POSIX_ROOTS` 中声明的挂载根，当前 host 为 Linux 时解析到 `/`，声明不符时报错（Linux）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:21`
- `/virtual/macos` 是 macOS host 在 `POSIX_ROOTS` 中声明的挂载根，当前 host 为 macOS 时解析到 `/`，声明不符时报错（macOS）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:22`
- `/data` 解析到 `/data`，未挂载时返回错误（Android）。`core/crates/foundation/vfs/src/PathMapper.rs:526`
- Android 上 `androidPathExists` 检查该路径是否存在（Android）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:98`
- 非 Android 上 `androidPathExists` 恒为假。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:98`
- Linux host 在 `POSIX_ROOTS` 中声明的 POSIX 挂载名为 `linux`（Linux）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:21`
- 非 Linux host 在 `POSIX_ROOTS` 中声明的挂载名不为 `linux`（Linux）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:21`
- macOS host 在 `POSIX_ROOTS` 中声明的 POSIX 挂载名为 `macos`（macOS）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:22`
- 非 macOS host 在 `POSIX_ROOTS` 中声明的挂载名不为 `macos`（macOS）。`core/crates/foundation/host-contract/src/HostFileSystemRoots.rs:22`
- Windows 盘符路径 D:/... 映射为 /virtual/windows/d/...（Windows）。`core/crates/foundation/vfs/src/PathMapper.rs:707`
- 非 VFS 的绝对宿主路径经 `nativePosixMount` 按当前 host 声明映射：macOS 进 /virtual/macos，Android 进 /virtual/android/root，其余 POSIX host 进各自的平台根，Windows 与浏览器返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:733`
- `mapPhysicalChildToVfs` 对资源搜索结果校验 `backend` 与 `root` 与基路径一致，否则返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:548`
- 宿主返回的原生子路径不在解析基路径之下时返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:562`
- Compose DSL 文件选择器返回的 `path` 与 `uri` 是同一个规范 VFS 路径，可直接交给统一文件接口使用。`apps/flutter/app/lib/core/host/ComposeDslFilePickerService.dart:334`
- 原生物理路径、文档提供者 URI 与浏览器对象 URL 由 host 内部持有。`apps/flutter/app/lib/core/host/ComposeDslFilePickerStorage.dart:34`
- 选中的文件经 Flutter `XFile` 分块读取、经运行时写入宿主写入私有暂存文件，字节数验证通过并提交后才返回 /operitapp/data/temp/clean_on_exit/file_picker/{id}/{name}。`apps/flutter/app/lib/core/host/ComposeDslFilePickerService.dart:297`
- 选中的文件保留原始名称，存入容量受管的临时文件缓存（runtime/temp/clean_on_exit），不再退出即清：保留到下次启动时按文件缓存预算（默认 512 MiB）淘汰最旧文件，不参与同步。`core/crates/foundation/vfs/src/FileCache.rs:150`
- 读取或存储失败会终止选择请求并清理本次产生的文件。`apps/flutter/app/lib/core/host/ComposeDslFilePickerService.dart:42`
- `maxContentBytes` 只控制可选的内联 Base64 内容，未请求内联内容时同样返回可读取的 VFS 文件。`apps/flutter/app/lib/core/host/ComposeDslFilePickerService.dart:256`
- 选中的目录保留平台适配器提供的授权后端，通过挂载目录注册为 /virtual/{namespace}/{kind}/{id}。`apps/flutter/app/lib/core/host/ComposeDslFilePickerStorage.dart:53`
- Rust host 出口把选中的目录注册为挂载并返回其 VFS 挂载根，注册时校验命名空间与后端根。`core/crates/runtime/application/src/services/FileSelectionService.rs:102`
- 聊天工作区中使用「选择本机文件夹」时，Android 打开系统 SAF 文档树选择器（Android）。`apps/flutter/thirdparty/operit_folder_access/lib/operit_folder_access.dart:411`
- Android 文档树挂载形如 /virtual/android/documents/{mount-id}/，其下文件如 /virtual/android/documents/{mount-id}/src/main.py（Android）。`core/crates/foundation/vfs/src/MountRegistry.rs:277`
- 不把 `content://` URI 强行转换为物理路径，也不依赖提供者的 authority 或文档 ID 格式（Android）。`apps/flutter/app/android/app/src/androidTest/kotlin/app/operit/OperitOpenFileProviderTest.kt:151`
- 挂载记录按当前运行时身份保存在 `config/vfs_mounts.json` 中，重启后仍需提供者存在且授权有效（Android）。`core/crates/foundation/vfs/src/MountRegistry.rs:65`
- 授权撤销、只读树及提供者错误会作为文件操作错误返回（Android）。`apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidDocumentFileSystem.kt:399`
- Android 文档树支持列目录、元数据、文本/二进制读写、创建目录、删除、复制/移动、查找、内容搜索及 ZIP 压缩/解压（Android）。`apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidDocumentFileSystem.kt:217`
- Android 文档树的实际写入能力取决于提供者权限（Android）。`apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidDocumentFileSystem.kt:399`
- Android 文档树的移动通过复制后删除完成，不保证原子性，删除挂载根目录被禁止（Android）。`apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidDocumentFileSystem.kt:223`
- `/virtual/android/root/` 映射到 `/`，`/virtual/android/root/data/` 映射到 `/data/`（Android）。`core/crates/foundation/vfs/src/PathMapper.rs:1200`
- `/virtual/android/root` 是路径映射，不是提权或内核挂载（Android）。`hosts/android/src/terminal.rs:2840`
- 经 `/virtual/android/root` 的访问仍受 Android 的 UID、SELinux 与已有权限限制（Android）。`hosts/android/src/terminal.rs:2840`
- 访问 Termux 私有目录应使用其授权的 SAF 文档树，不能靠 `/virtual/android/root` 绕过权限（Android）。`hosts/android/src/terminal.rs:2840`
- 终端在执行设备校验工作区归属后，将本机 VFS 地址及后端定位符交给选定终端的 `mountWorkingDirectory` Host 契约；Android document 挂载保留 /virtual/android/documents/{mount-id} 及 /mnt 别名，所有提供者统一通过 SAF 操作桥接，不解析 URI、卷 ID 或原生目录。`hosts/android/src/terminal.rs:435`
- 每次目录及路径操作均重新校验 SAF 授权，只读授权、撤销授权与提供者错误直接返回；OCR 等要求原生文件路径的调用仍会拒绝文档资源定位符。`core/crates/foundation/vfs/src/PathMapper.rs:63`
- 测试经 `storageLocationPath` 把临时目录解析为当前 host 挂载根下的 VFS 路径，写入后断言 `fileInfo` 回显同一路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:1039`
- 通用挂载目录记录 `namespace`、`backend`、`root`、`name` 与稳定 ID。`core/crates/foundation/vfs/src/MountRegistry.rs:18`
- 原生目录使用 `native` 后端，平台文档资源使用专属后端。`core/crates/foundation/vfs/src/MountRegistry.rs:287`
- 新增非原生后端还需要实现对应宿主文件操作，注册名称本身不会产生访问能力。`core/crates/foundation/vfs/src/MountRegistry.rs:38`
- `storage mounts list` 列出挂载。`core/crates/command/core/src/commands/storage.rs:50`
- storage mounts 的 `add` 子命令以 namespace、backend、root、name 四个参数添加挂载，如 /virtual/local/folders native /absolute/project Project 添加原生目录挂载。`core/crates/command/core/src/commands/storage.rs:43`
- storage mounts 的 `remove` 子命令以挂载的 VFS 路径移除挂载，如 /virtual/local/folders/{mount-id}。`core/crates/command/core/src/commands/storage.rs:47`
- 桌面工作区文件夹选择也通过该注册接口建立原生目录挂载，保留既有 macOS 安全作用域选择流程。`apps/flutter/thirdparty/operit_folder_access/lib/operit_folder_access.dart:211`
- Android 启动/设置中的应用存储根目录仍要求原生路径，不使用 SAF 工作区选择器（Android）。`apps/flutter/thirdparty/operit_folder_access/lib/operit_folder_access.dart:306`
- 回归覆盖无宿主目录的内存文件提供者等场景；完整 APK、Root chroot、Termux 提供者及跨重启授权恢复仍需应用级设备验证。`core/crates/foundation/vfs/src/MountRegistry.rs:154`

## 关键符号

- `VisualFileSystem` — 业务代码的文件入口，把 VFS 路径映射后委托给 `FileSystemHost`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:13`
- VisualFileSystem 的 `fromStorage` — 用宿主文件系统与 `RuntimeStorageHost` 构造 VFS。`core/crates/foundation/vfs/src/VisualFileSystem.rs:108`
- VisualFileSystem 的 `new` — 用宿主文件系统与 `PathMapper` 构造 VFS 包装。`core/crates/foundation/vfs/src/VisualFileSystem.rs:133`
- VisualFileSystem 的 `resolvePath` — 经 `mapper.resolve` 把虚拟路径解析为映射宿主路径与 VFS 元数据。`core/crates/foundation/vfs/src/VisualFileSystem.rs:216`
- VisualFileSystem 的 `runtimePath` — 经 `PathMapper` 的 `runtimeDataPath` 返回声明运行时存储条目的 VFS 地址。`core/crates/foundation/vfs/src/VisualFileSystem.rs:222`
- VisualFileSystem 的 `downloadFile` — 先把 VFS 目标路径转为文件能力并经 `resolveWritePath` 校验，再用 `downloadToFile` 下载请求。`core/crates/foundation/vfs/src/VisualFileSystem.rs:233`
- VisualFileSystem 的 `listFiles` — 在 mapper 提供虚拟目录条目时返回这些条目，否则经 `openDirectory` 解析（本地工作区直属根按需建目录）后委托宿主 `listFiles`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:269` `core/crates/foundation/vfs/src/VisualFileSystem.rs:285`
- VisualFileSystem 的 `readFile` — 解析路径后读宿主 `physicalPath` 的文本。`core/crates/foundation/vfs/src/VisualFileSystem.rs:295`
- VisualFileSystem 的 `readFileWithLimit` — 解析路径后按 `maxBytes` 上限读宿主文本。`core/crates/foundation/vfs/src/VisualFileSystem.rs:304`
- VisualFileSystem 的 `readFileBytes` — 解析路径后读宿主 `physicalPath` 的原始字节。`core/crates/foundation/vfs/src/VisualFileSystem.rs:313`
- VisualFileSystem 的 `writeFile` — 经 `resolveWritePath` 解析路径后写文本，`append` 控制追加。`core/crates/foundation/vfs/src/VisualFileSystem.rs:335`
- VisualFileSystem 的 `writeFileBytes` — 经 `resolveWritePath` 解析路径后写原始字节。`core/crates/foundation/vfs/src/VisualFileSystem.rs:345`
- VisualFileSystem 的 `deleteFile` — 经 `resolveWritePath` 解析路径后删除映射的宿主文件或目录，`recursive` 控制递归。`core/crates/foundation/vfs/src/VisualFileSystem.rs:364`
- VisualFileSystem 的 `fileExists` — 对虚拟目录直接返回存在、目录、大小 0，其余路径解析后委托宿主 `fileExists`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:374`
- VisualFileSystem 的 `moveFile` — 先经 `validateTransfer` 校验（拒绝自身或自身子目录转移），再经 `resolveWritePath` 解析源与目标路径委托宿主 `moveFile`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:396`
- VisualFileSystem 的 `copyFile` — 先经 `validateTransfer` 校验（拒绝自身或自身子目录转移），再解析源路径、经 `resolveWritePath` 解析目标路径委托宿主 `copyFile`，`recursive` 控制递归。`core/crates/foundation/vfs/src/VisualFileSystem.rs:408`
- VisualFileSystem 的 `makeDirectory` — 经 `resolveWritePath` 解析路径后委托宿主 `makeDirectory`，`createParents` 控制建父目录。`core/crates/foundation/vfs/src/VisualFileSystem.rs:424`
- VisualFileSystem 的 `findFiles` — 把请求路径解析为物理路径后调用宿主 `findFiles`，结果经 mapPhysicalChildToVfs 映回 VFS 路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:433`
- VisualFileSystem 的 `fileInfo` — 对虚拟目录返回 `virtualDirectoryInfo` 生成的元数据，否则把宿主元数据的 `path` 改写为解析出的 vfsPath。`core/crates/foundation/vfs/src/VisualFileSystem.rs:450`
- VisualFileSystem 的 `grepCode` — 把请求路径解析为物理路径后调用宿主 `grepCode`，每个匹配文件路径经 mapPhysicalChildToVfs 改写为 VFS 路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:466`
- VisualFileSystem 的 `zipFiles` — 解析源路径、经 `resolveWritePath` 解析目标路径后委托宿主 `zipFiles`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:491`
- VisualFileSystem 的 `unzipFiles` — 解析源路径、经 `resolveWritePath` 解析目标路径后委托宿主 `unzipFiles`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:502`
- VisualFileSystem 的 `openFile` — 解析路径后用平台文件打开器打开映射的宿主文件。`core/crates/foundation/vfs/src/VisualFileSystem.rs:513`
- VisualFileSystem 的 `shareFile` — 解析路径后经宿主分享映射的文件，`title` 为分享标题。`core/crates/foundation/vfs/src/VisualFileSystem.rs:522`
- `hostErrorMessage` — 把 `HostError` 转为桥接侧消息字符串，取 `error.message`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:546`
- `virtualDirectoryInfo` — 生成合成虚拟目录元数据：存在、类型 `directory`、大小 0、权限 `rwx`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:554`
- `PathMapper` — 规范化 VFS 路径并映射到宿主可见存储根。`core/crates/foundation/vfs/src/PathMapper.rs:72`
- PathMapper 的 `workspaceCollectionPath` — 返回 `VFS_WORKSPACE_ROOT` 常量（即 /operitapp/workspaces）。`core/crates/foundation/vfs/src/PathMapper.rs:143`
- PathMapper 的 `workspacePath` — 在工作区集合根下为工作区 id 构建 VFS 路径。`core/crates/foundation/vfs/src/PathMapper.rs:150`
- PathMapper 的 `normalizeVfsPath` — 规范化绝对 VFS 路径。`core/crates/foundation/vfs/src/PathMapper.rs:160`
- PathMapper 的 `runtimeDataPath` — 要求存储路径以 `runtime/` 开头，并把它接在 `VFS_RUNTIME_ROOT` 常量（即 /operitapp/data）之下。`core/crates/foundation/vfs/src/PathMapper.rs:166`
- PathMapper 的 `canonicalizeVfsPath` — 把 /sdcard 与 /storage/emulated/0 开头的旧共享存储别名转为身份拥有的插件存储路径。`core/crates/foundation/vfs/src/PathMapper.rs:178`
- PathMapper 的 `normalizeWorkspaceBindingPath` — 接受绝对 VFS 路径或绝对宿主路径。`core/crates/foundation/vfs/src/PathMapper.rs:193`
- PathMapper 的 `resolveFileToolPath` — 在相对路径且无当前文件目录时返回错误。`core/crates/foundation/vfs/src/PathMapper.rs:288`
- PathMapper 的 `resolveFileResourcePath` — 接受 VFS 路径、原生绝对路径与相对于文件目录的路径。`core/crates/foundation/vfs/src/PathMapper.rs:308`
- PathMapper 的 `joinVfsPath` — 连接规范化 VFS 基路径与相对路径。`core/crates/foundation/vfs/src/PathMapper.rs:334`
- PathMapper 的 `relativePath` — 在首段把 `ROOT_APP` 与 `ROOT_OPERITAPP`、ROOT_MNT 与 ROOT_VIRTUAL 视为同一挂载身份。`core/crates/foundation/vfs/src/PathMapper.rs:353`
- PathMapper 的 `relativeFileToolPath` — 按同一挂载身份比较根别名，表达当前文件目录的稳定 VFS 定位符。`core/crates/foundation/vfs/src/PathMapper.rs:383`
- PathMapper 的 `virtualDirectoryEntries` — 返回不由宿主目录支撑的 VFS 目录的合成条目。`core/crates/foundation/vfs/src/PathMapper.rs:397`
- PathMapper 的 `resolve` — 把规范化 VFS 路径解析为宿主物理路径或资源定位符。`core/crates/foundation/vfs/src/PathMapper.rs:442`
- PathMapper 的 `mapPhysicalChildToVfs` — 把宿主搜索/列举结果映回解析基路径下的 VFS 树。`core/crates/foundation/vfs/src/PathMapper.rs:544`
- `ResolvedVfsPath` — 公开 VFS 路径到宿主定位符的解析结果，含 `vfsPath` 与 `physicalPath`。`core/crates/foundation/vfs/src/PathMapper.rs:48`
- ResolvedVfsPath 的 `nativePath` — 对文档/资源挂载返回错误，对原生后端返回 `physicalPath`。`core/crates/foundation/vfs/src/PathMapper.rs:63`
- `ResolvedVfsPath` 的 `terminalDirectory` — 经终端宿主 `mountWorkingDirectory` 把资源后端目录挂载进其文件系统。`core/crates/foundation/vfs/src/PathMapper.rs:55`
- `FileSystemHost` — 公开提供者契约，由平台 crate 实现。`hosts/ohos/src/filesystem.rs:66`

## 调用链

1. 构造 VFS：VisualFileSystem 的 `fromStorage` 用宿主文件系统与 `RuntimeStorageHost` 构造 VFS。`core/crates/foundation/vfs/src/VisualFileSystem.rs:108`
2. 解析文件输入：用 `PathMapper` 的 `resolveFileResourcePath` 解析文件输入。`core/crates/foundation/vfs/src/FileReference.rs:122`
3. 工具调用的 `directory` 取自 `ToolExecutionManager` 的 `currentToolRuntimeContext` 与 `context` 的 `fileDirectory`。`core/crates/tool/services/src/files/FileToolRouting.rs:48`
4. 解析 VFS 路径：VisualFileSystem 的 `resolvePath` 经 `mapper.resolve` 把虚拟路径解析为映射宿主路径与 VFS 元数据。`core/crates/foundation/vfs/src/VisualFileSystem.rs:216`
5. 注册挂载优先：PathMapper 的 `resolve` 先查注册挂载，`mountRelativePath` 命中时按挂载解析。`core/crates/foundation/vfs/src/PathMapper.rs:442`
6. 执行文件操作：VisualFileSystem 的 `readFile` 解析路径后读宿主 `physicalPath` 的文本。`core/crates/foundation/vfs/src/VisualFileSystem.rs:295`
7. 结果回映：搜索结果经 `mapPhysicalChildToVfs` 映回 VFS 路径。`core/crates/foundation/vfs/src/VisualFileSystem.rs:443`
8. 元数据回映：VisualFileSystem 的 `fileInfo` 把宿主返回元数据的 `path` 改写为解析出的 `vfsPath`。`core/crates/foundation/vfs/src/VisualFileSystem.rs:459`
9. Host 文件选择：选中的文件经 Flutter `XFile` 分块读取、经运行时写入宿主写入私有暂存文件，字节数验证通过并提交后才返回 /operitapp/data/temp/clean_on_exit/file_picker/{id}/{name}。`apps/flutter/app/lib/core/host/ComposeDslFilePickerService.dart:297`
10. 目录选择：选中的目录保留平台适配器提供的授权后端，通过挂载目录注册为 /virtual/{namespace}/{kind}/{id}。`apps/flutter/app/lib/core/host/ComposeDslFilePickerStorage.dart:53`
11. Android 文档树：聊天工作区中使用「选择本机文件夹」时，Android 打开系统 SAF 文档树选择器。`apps/flutter/thirdparty/operit_folder_access/lib/operit_folder_access.dart:411`
12. Android 文档树挂载形如 /virtual/android/documents/{mount-id}/，其下文件如 /virtual/android/documents/{mount-id}/src/main.py。`core/crates/foundation/vfs/src/MountRegistry.rs:277`
13. 通用挂载：storage mounts 的 `add` 子命令以 namespace、backend、root、name 四个参数添加挂载，如 /virtual/local/folders native /absolute/project Project 添加原生目录挂载。`core/crates/command/core/src/commands/storage.rs:43`

## 来源

- `core/crates/foundation/vfs/src/VisualFileSystem.rs`（1056 行）
- `core/crates/foundation/vfs/src/PathMapper.rs`（1459 行）
- `core/crates/foundation/vfs/src/MountRegistry.rs`（330 行）
- `core/crates/foundation/host-api/src/HostManager.rs`（711 行）
- `core/crates/tool/services/build_support/native_filesystem.rs`（322 行）
- `core/crates/tool/services/build.rs`（20 行）
- `tools/tests/vfs_dependency_boundary.test.mjs`（85 行）
- `core/crates/runtime/application/src/services/FileSelectionService.rs`（175 行）
- `core/crates/command/core/src/commands/storage.rs`（248 行）
- `apps/flutter/app/lib/core/host/ComposeDslFilePickerService.dart`（364 行）
- `apps/flutter/app/lib/core/host/ComposeDslFilePickerStorage.dart`（62 行）
- `apps/flutter/thirdparty/operit_folder_access/lib/operit_folder_access.dart`（429 行）
- `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidDocumentFileSystem.kt`（652 行）
- `hosts/android/src/terminal.rs`（3186 行）
