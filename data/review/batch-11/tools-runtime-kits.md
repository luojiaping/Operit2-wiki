---
title: 各平台运行时工具包
module: tools
platforms: [android, ios, ohos, web]
sources: 5
date: 2026-11-11
---

## 概述

Android 运行时工具包为 Android 手机准备运行时二进制文件。`tools/runtime/android/README.md:3`
iOS 运行时工具包的活动终端后端是独立的 AArch64 Linux 运行时。`tools/runtime/ios/README.md:3`
OpenHarmony 的旧 QEMU-vroot 工具包已删除，tools/runtime/ohos/ 只剩 build_alpine_rootfs_linux.sh 转发垫片，转发到共享的 `build_rootfs_linux.sh` 构建 rootfs，产品构建走共享内嵌 Linux 运行时。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
Web 运行时工具包产出面向 Web 宿主的 32 位 Buildroot V86 运行时套件。`tools/runtime/web/README.md:3`
Android 运行时工具包的构建说明在 `BUILDING.md`。`tools/runtime/android/README.md:12`

## AI 速览

`BusyBox 1.38.0` — Android 运行时二进制之一。`tools/runtime/android/README.md:5`
`Termux PRoot v5.1.107.78` — Android 运行时二进制之一。`tools/runtime/android/README.md:6`
`talloc 2.4.3` — PRoot 的依赖库。`tools/runtime/android/README.md:7`
`build_android_tools_wsl.sh` — Android 构建脚本，把已跟踪补丁应用到上游 PRoot 的全新副本。`tools/runtime/android/BUILDING.md:27`
`arm64` — iOS 的 Rust 终端实现标识符。`tools/runtime/ios/README.md:13`
`ios/build_arm64_runtime.sh` — 构建 iOS 的 ARM64 静态库。`tools/runtime/ios/README.md:9`
`build.sh` — iOS 的 ARM64 构建脚本，负责 host、iOS device、iOS Simulator 与 XCFramework。`tools/runtime/linux/arm64/README.md:7`
`liboperit_linux_terminal.so` — OpenHarmony 产品打包的内嵌 Linux 终端库，旧 QEMU-vroot 可执行文件已删除。`tools/build_scripts/build_flutter_ohos.py:409`
`build_rootfs_linux.sh` — OpenHarmony 与 iOS 共用的 Linux rootfs 构建脚本（ohos/ios 两种 profile）。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
build_alpine_rootfs_linux.sh — OpenHarmony 的 Alpine rootfs 构建垫片，转发到共享的 `build_rootfs_linux.sh`。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
`build_v86_runtime_wsl.sh` — Web 的 V86 运行时构建脚本。`tools/runtime/web/README.md:15`
`publish_v86_runtime_r2.py` — Web 的 V86 运行时发布脚本。`tools/runtime/web/README.md:26`
`v86_runtime_smoke.mjs` — Web 的 V86 运行时冒烟测试。`tools/runtime/web/README.md:61`
Android 的构建入口是 `build_android_tools_wsl.sh`。`tools/runtime/android/BUILDING.md:27`
iOS 的 ARM64 构建入口是 `build.sh`。`tools/runtime/linux/arm64/README.md:7`
OpenHarmony 的构建入口是垫片 build_alpine_rootfs_linux.sh，转发到共享的 `build_rootfs_linux.sh`。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
Web 的构建入口是 `build_v86_runtime_wsl.sh`。`tools/runtime/web/README.md:15`
Android 产物去向是 `apps/flutter/app/android/app/src/main/jniLibs/<abi>/` 与 `apps/flutter/app/android/app/src/main/assets/android-runtime/<abi>/`。`tools/runtime/android/README.md:46`
iOS 产物去向是 `Runner/arm64-rootfs.tar.gz`，导入持久的 ARM64 根目录。`tools/runtime/ios/README.md:10`
OpenHarmony 构建把 `liboperit_linux_terminal.so` 复制到 entry/libs 下对应 ABI 目录。`tools/build_scripts/build_flutter_ohos.py:484`
OpenHarmony 生成的 rootfs 归档复制到 apps/flutter/app/ohos/entry/src/main/resources/rawfile/ohos-linux/。`tools/build_scripts/build_flutter_ohos.py:502`
Web 产物去向是 `apps/flutter/app/web/runtime/generated/v86/`，再发布到 R2。`tools/runtime/web/README.md:24`

## 核心机制

### Android：为 Android 手机准备运行时二进制

Android 运行时工具包准备 BusyBox 1.38.0。`tools/runtime/android/README.md:5`
Android 运行时工具包准备 Termux PRoot v5.1.107.78。`tools/runtime/android/README.md:6`
Android 运行时工具包准备 talloc 2.4.3，talloc 用于 PRoot。`tools/runtime/android/README.md:7`
Android 运行时工具包准备 Bash 5.3 源码归档。`tools/runtime/android/README.md:8`
Android 运行时工具包准备 Android NDK r29-beta4，用于 WSL 构建。`tools/runtime/android/README.md:9`
Android 运行时工具包准备 Alpine 3.23.8 minirootfs，内含 bash、python3、Node.js 24、npm、uv、pnpm 和 ca-certificates。`tools/runtime/android/README.md:10`
Android 打包的 rootfs 内含 `/etc/resolv.conf`，其中 `nameserver` 为 223.5.5.5。`tools/runtime/android/README.md:14`
Android 的 resolv.conf 配置让新安装的 PRoot 环境解析终端命令与 MCP 进程的域名。`tools/runtime/android/README.md:15`
Android 的 resolv.conf 配置随 rootfs 生成，不对已有环境应用迁移。`tools/runtime/android/README.md:16`
Android 的 PRoot 修改位于 `tools/runtime/android/sources/termux-proot-operit` 可编辑源码树。`tools/runtime/android/README.md:29`
Android 的 `build_android_tools_wsl.sh` 把已跟踪补丁用 Git 应用到上游 PRoot 的全新副本（每个 ABI 一份），常规构建不动可编辑源码树与补丁。`tools/runtime/android/BUILDING.md:27`
Android 的显式同步命令（`OPERIT_ANDROID_RUNTIME_SYNC_ONLY=1`）在可编辑源码树缺失时从补丁创建该树，需要 `patch`。`tools/runtime/android/BUILDING.md:77`
Android 的可编辑源码树已存在时，同步命令用本地修改覆盖已跟踪补丁，运行前须确认可编辑源码树是最新的。`tools/runtime/android/BUILDING.md:73`
Android 的 Gradle 与 APK 发布检查拒绝缺少宿主 `--operit-document-fs` 选项的 PRoot 二进制。`tools/runtime/android/README.md:35`
Android 构建中修改 PRoot 的方式是编辑可编辑源码树，然后运行同步命令、审阅补丁 diff，再运行 PRoot 构建。`tools/runtime/android/BUILDING.md:116`
Android 构建的中间文件写在 Fedora WSL 下的 `~/.cache/operit-android-runtime/build/assistance2`。`tools/runtime/android/README.md:40`
Android 编译出的 `liboperit_busybox.so`、`liboperit_proot.so`、`liboperit_loader.so` 复制到 `apps/flutter/app/android/app/src/main/jniLibs/<abi>/`。`tools/runtime/android/README.md:46`
Android 的 `rootfs.tar.gz.bin` 与 `rootfs.tar.gz.bin.sha256` 复制到 `apps/flutter/app/android/app/src/main/assets/android-runtime/<abi>/`。`tools/runtime/android/README.md:49`

### iOS：独立的 AArch64 Linux 运行时，不是 V86

iOS 的活动终端后端是位于 `hosts/common/operit-linux-runtime/backends/arm64` 的独立 AArch64 Linux 运行时。`tools/runtime/ios/README.md:3`
iOS 的 `arm64/`（符号链接至 ../linux/arm64）负责构建、固定的 Alpine 输入、已验证的归档导入、完整开发根目录生成、静态库与 XCFramework。`tools/runtime/ios/README.md:5`
iOS 生产环境的 CPU 与 Linux 兼容代码属于宿主运行时树。`tools/runtime/ios/README.md:7`
iOS 的 ARM64 运行时实现归 `hosts/common/operit-linux-runtime/backends/arm64/`，tools/runtime/linux/arm64/ 仅负责构建、下载、输入校验与可重建产物。`tools/runtime/linux/arm64/README.md:3`
iOS 的 ARM64 默认根目录固定为 Alpine 3.23.8 aarch64。`tools/runtime/linux/arm64/README.md:31`
iOS 的 Flutter Runner 通过 `ios/build_arm64_runtime.sh` 构建 ARM64 静态库。`tools/runtime/ios/README.md:9`
iOS 的 Flutter Runner 把 `Runner/arm64-rootfs.tar.gz` 导入持久的 ARM64 根目录。`tools/runtime/ios/README.md:10`
iOS 的原生桥接提供真实 PTY、流式输出、中断、窗口尺寸、共享宿主目录与 shell 会话。`tools/runtime/ios/README.md:11`
iOS 的 Rust 终端实现标识符是 `arm64`。`tools/runtime/ios/README.md:13`
iOS 运行时实现细节见 [[host-ios-linux-runtime|iOS 内嵌 ARM64 Linux 运行时（vendored）]]，活动后端是 `hosts/common/operit-linux-runtime/backends/arm64` 的独立 AArch64 Linux 运行时。`tools/runtime/ios/README.md:3`
Web 的 V86 运行时套件面向 Web 宿主，是 32 位 Buildroot 套件。`tools/runtime/web/README.md:3`
iOS 原先的 iSH x86 桥接、源码获取与构建脚本、补丁与 CI 构建已被移除。`tools/runtime/ios/README.md:15`
iOS 的 `ish/` 没有活动的构建目标。`tools/runtime/ios/README.md:16`
iOS 被忽略的缓存与既往用户数据予以保留。`tools/runtime/ios/README.md:16`
iOS 的新运行时对 iSH 及其 ARM64 分支没有源码依赖或链接依赖。`tools/runtime/ios/README.md:17`
tools/runtime/web/README.md 写 iOS 使用带 Alpine rootfs 的 iSH，而不是该 V86 套件。`tools/runtime/web/README.md:10`
该 iSH 说法与 iOS 工具包的现状描述不一致：iSH x86 桥接已被移除，新运行时对 iSH 没有源码依赖或链接依赖。`tools/runtime/ios/README.md:15`
iOS 在已启动的 ARM64 模拟器上运行 `python3 tools/tests/run_arm64_simulator_smoke.py`，演练生产安装器与桥接。`tools/runtime/ios/README.md:20`
iOS 更广泛的运行时命令与当前限制见 ARM64 工具指南与运行时状态文档。`tools/runtime/ios/README.md:22`

### OpenHarmony：共享内嵌 Linux 运行时（旧 QEMU-vroot 工具包已删除）

OpenHarmony 的旧 QEMU-vroot 工具包已删除，tools/runtime/ohos/ 只剩 build_alpine_rootfs_linux.sh 转发垫片，转发到共享的 `build_rootfs_linux.sh` 构建 rootfs，产品构建走共享内嵌 Linux 运行时。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
OpenHarmony 旧工具包的 QEMU-vroot 可执行文件 qemu-harmonix-aarch64 已随工具包删除，产品打包的是 `liboperit_linux_terminal.so` 等内嵌 Linux 终端库。`tools/build_scripts/build_flutter_ohos.py:409`
OpenHarmony 旧工具包的 HNP 包已删除，终端打包改用小型 Alpine rootfs，选定的 Linux 运行时与带校验和的 rootfs 打包到 `resources/rawfile/ohos-linux/`。`tools/build_scripts/README.md:202`
OpenHarmony 的 Alpine rootfs 由共享 Linux 工具按 ohos profile 构建完整归档，不再产出离线 APK 仓库；垫片输出仍写到 rawfile/ohos-vroot/ 下的 `alpine-minirootfs-3.23.8-aarch64.tar.gz`。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:12` `tools/runtime/alpine-rootfs.json:7`
OpenHarmony 的 rootfs（ohos profile）预装 bash、python3、nodejs（Node.js 24）、npm、uv、pnpm、证书、Poppler、Tesseract 与字体，在构建 rootfs 时装进完整归档，不再由终端属主在设备上 apk 安装；curl、Git、SSH 等构建工具不在默认包内，需要时在 guest 内用 apk 安装。`tools/runtime/linux/build_rootfs_linux.sh:65`
OpenHarmony 已安装 rootfs 只核对来源校验和，不一致时报错并保留用户数据，不做软件包升级替换。`hosts/ohos/src/terminal.rs:79`
OpenHarmony 构建把校验过的 rootfs 归档复制为 rawfile 下的 `rootfs.tar.gz` 并写出其 SHA-256 校验和文件。`tools/build_scripts/build_flutter_ohos.py:503`
OpenHarmony 的 rootfs 解压在首次使用终端时一次性发生，先解到暂存临时目录再整体改名为安装目录，不再有设备端软件包安装。`hosts/ohos/src/terminal.rs:87`
OpenHarmony guest DNS 经 `OPERIT_LINUX_RESOLVER` 指向宿主 asset 目录的 resolv.conf。`hosts/ohos/src/terminal.rs:599`
OpenHarmony 的 OCR 与 PDF 预览经同一内嵌 Linux 终端环境执行。`hosts/ohos/src/documents.rs:23`
OpenHarmony 构建把 `liboperit_linux_terminal.so` 复制到 entry/libs 下对应 ABI 目录。`tools/build_scripts/build_flutter_ohos.py:484`
OpenHarmony 生成的 rootfs 归档复制到 apps/flutter/app/ohos/entry/src/main/resources/rawfile/ohos-linux/。`tools/build_scripts/build_flutter_ohos.py:502`
OpenHarmony 的 rawfile/ohos-vroot/ 与 rawfile/ohos-linux/ 都是构建输出目录，被 Git 忽略。`.gitignore:181`
OpenHarmony 的 rootfs 在 Linux 上以 root 身份构建，非 root 或非 Linux 时构建脚本直接报错退出。`tools/runtime/linux/build_rootfs_linux.sh:7`
OpenHarmony 构建的 SDK 目录由 `ohos_sdk_dir()` 从工程 local.properties 的 hwsdk.dir 读取，不再向 HNP 构建脚本传 OHOS_SDK_HOME。`tools/build_scripts/build_flutter_ohos.py:1084`
OpenHarmony 的 build_alpine_rootfs_linux.sh 转发到的共享构建器要求以 root 身份在 Linux 上运行。`tools/runtime/linux/build_rootfs_linux.sh:7`
OpenHarmony 的 ohos profile rootfs 固定 tessdata_fast 提交 `65727574dfcd264acbb0c3e07860e4e9e9b22185` 的五种 OCR 模型（eng、chi_sim、chi_tra、jpn、kor），逐个校验 SHA-256 后装入 usr/share/tessdata。`tools/runtime/linux/build_rootfs_linux.sh:91`
OpenHarmony 的 tessdata_fast 模型随附 LICENSE，构建时校验其 SHA-256 后装入 usr/share/licenses/tessdata-fast/。`tools/runtime/linux/build_rootfs_linux.sh:108`
OpenHarmony 的 rootfs 构建器要求 root 身份，归档以 numeric-owner、属主 0 打包，使归档属主与可执行模式正确。`tools/runtime/linux/build_rootfs_linux.sh:125`
OpenHarmony 的 ARM64 集成检查脚本已改名为 tools/runtime/linux/test_ohos_rootfs.sh，以 root 身份运行并要求安装 `qemu-user`。`tools/runtime/linux/test_ohos_rootfs.sh:9`
OpenHarmony 的集成检查覆盖 rootfs 校验和、python3/node/uv/pnpm 版本、Tesseract 五种语言、PDF 页序与缩放、实际 OCR 输出、CJK 字体匹配与证书文件。`tools/runtime/linux/test_ohos_rootfs.sh:82`
OpenHarmony 的集成检查用 guest 的实际 PDF 脚本渲染两页文档并 OCR 其结果，断言页序、页面尺寸与 OCR 文本。`tools/runtime/linux/test_ohos_rootfs.sh:42`

### Web：32 位 Buildroot V86 运行时套件

Web 运行时构建器产出面向 Web 宿主的 32 位 Buildroot V86 运行时套件。`tools/runtime/web/README.md:3`
Web 的 V86 内核提供 BusyBox 命令，压缩的 initramfs 提供 `node` 与 `python3` 及其运行时库。`tools/runtime/web/README.md:4`
Web 的 V86 客体内 Node 的固定离线软件包是 `lodash`、`dayjs`、`zod` 与 `uuid`。`tools/runtime/web/README.md:6`
Web 的 V86 客体内 Python 的固定离线软件包是 `requests`、`rich`、`click`、`packaging` 与 `python-dateutil`，外加其纯 Python 依赖。`tools/runtime/web/README.md:7`
Web 的 V86 客人有意不提供 `npm`、`npx`、`pip` 与 `pip3`。`tools/runtime/web/README.md:8`
Web 的 V86 串行代理在启动请求的解释器进程前传输工作区内容。`tools/runtime/web/README.md:9`
Web 的 V86 运行时通过 Fedora WSL 用 `build_v86_runtime_wsl.sh` 构建。`tools/runtime/web/README.md:15`
Web 的 V86 构建要求 Fedora 镜像安装原生 i686 工具链与 ELF 依赖解析器，含 gcc、glibc-devel.i686、patchelf、cpio 与 unzip。`tools/runtime/web/README.md:21`
Web 的 V86 构建命令把内核、压缩的 initramfs 与哈希清单写入 `apps/flutter/app/web/runtime/generated/v86/`。`tools/runtime/web/README.md:24`
Web 的 V86 运行时经验证后通过 `publish_v86_runtime_r2.py` 发布到 Web 宿主消费的不可变 R2 位置。`tools/runtime/web/README.md:26`
Web 的 V86 发布要求 `CLOUDFLARE_API_TOKEN` 对 `operit-model-assets` 有写权限。`tools/runtime/web/README.md:32`
Web 的浏览器通过 `https://models.operit.app` 读取带版本的发布，不可变响应缓存使已发布运行时 URL 不变时不再传输另一份镜像。`tools/runtime/web/README.md:34`
Web 的 V86 发布在 Fedora WSL 中使用 `assistance_web` 保存的 token，且不在 shell 命令中暴露该 token。`tools/runtime/web/README.md:37`
Web 的 V86 构建器把已验证的 Buildroot 内核、Alpine Node rootfs、Python 源码与已编译的 i686 Python 安装保存在 `~/.cache/operit-v86-runtime/buildroot-suite/`。`tools/runtime/web/README.md:44`
Web 的 V86 重复构建复用已保存的产物，不再下载或重新编译运行时。`tools/runtime/web/README.md:46`
Web 的 V86 构建在设置 `OPERIT_RUNTIME_REFRESH=1` 后有意刷新套件源码。`tools/runtime/web/README.md:51`
Web 的 V86 套件中 Node 及其 musl 依赖来自共享的 Alpine 3.23.8 x86 rootfs。`tools/runtime/web/README.md:56`
Web 的 V86 套件中 Node ELF 使用私有 RPATH，而不是全局 `LD_LIBRARY_PATH`。`tools/runtime/web/README.md:57`
Web 的 V86 构建器在打包前检查已安装的 Node 主版本，不回退到旧的 Node 20 镜像。`tools/runtime/web/README.md:58`
Web 的 V86 构建完成后在发布前运行 `node tools/runtime/web/v86_runtime_smoke.mjs`。`tools/runtime/web/README.md:61`
Web 的 V86 冒烟测试覆盖 Node 24、一次真实的 `node:sqlite` 查询、派生另一个 Node 进程，以及派生 glibc Python 运行时。`tools/runtime/web/README.md:62`
Web 已发布的运行时在新镜像构建、测试与发布完成前不变化。`tools/runtime/web/README.md:63`

### 构建说明在哪个 BUILDING.md

Android 的构建说明在 `BUILDING.md`。`tools/runtime/android/README.md:12`
iOS 的构建命令与当前限制见 `arm64/README.md`（ARM64 工具指南）与运行时状态文档。`tools/runtime/ios/README.md:22`
OpenHarmony 没有单独的构建说明文档，rootfs 构建入口是垫片 build_alpine_rootfs_linux.sh，转发到共享的 `build_rootfs_linux.sh`。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
Web 的构建步骤写在 tools/runtime/web/README.md，构建命令为 `build_v86_runtime_wsl.sh`。`tools/runtime/web/README.md:15`
iOS、OpenHarmony、Web 三个目录下不存在 BUILDING.md，核验方法见 ## 来源。

## 关键符号

`BusyBox 1.38.0` — Android 运行时二进制之一。`tools/runtime/android/README.md:5`
`Termux PRoot v5.1.107.78` — Android 运行时二进制之一。`tools/runtime/android/README.md:6`
`talloc 2.4.3` — PRoot 的依赖库。`tools/runtime/android/README.md:7`
`Android NDK r29-beta4` — Android 的 WSL 构建工具链。`tools/runtime/android/README.md:9`
`BUILDING.md` — Android 运行时工具包的构建说明。`tools/runtime/android/README.md:12`
`build_android_tools_wsl.sh` — Android 构建脚本，把已跟踪补丁应用到上游 PRoot 的全新副本。`tools/runtime/android/BUILDING.md:27`
`patches/termux-proot-operit-android.patch` — Android 的 PRoot 补丁。`tools/runtime/android/README.md:32`
`liboperit_busybox.so` — Android 编译出的 BusyBox 动态库。`tools/runtime/android/README.md:46`
`liboperit_proot.so` — Android 编译出的 PRoot 动态库。`tools/runtime/android/README.md:46`
`liboperit_loader.so` — Android 编译出的加载器动态库。`tools/runtime/android/README.md:46`
`rootfs.tar.gz.bin` — Android 打包的 rootfs 产物。`tools/runtime/android/README.md:49`
`arm64` — iOS 的 Rust 终端实现标识符。`tools/runtime/ios/README.md:13`
`ios/build_arm64_runtime.sh` — 构建 iOS 的 ARM64 静态库。`tools/runtime/ios/README.md:9`
`Runner/arm64-rootfs.tar.gz` — iOS 导入持久 ARM64 根目录的归档。`tools/runtime/ios/README.md:10`
`run_arm64_simulator_smoke.py` — iOS 的 ARM64 模拟器冒烟测试。`tools/runtime/ios/README.md:20`
`build.sh` — iOS 的 ARM64 构建脚本。`tools/runtime/linux/arm64/README.md:7`
`liboperit_linux_terminal.so` — OpenHarmony 产品打包的内嵌 Linux 终端库，旧 QEMU-vroot 可执行文件已删除。`tools/build_scripts/build_flutter_ohos.py:409`
`build_rootfs_linux.sh` — OpenHarmony 与 iOS 共用的 Linux rootfs 构建脚本（ohos/ios 两种 profile）。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
build_alpine_rootfs_linux.sh — OpenHarmony 的 Alpine rootfs 构建垫片，转发到共享的 `build_rootfs_linux.sh`。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
test_ohos_rootfs.sh — OpenHarmony 的 ARM64 rootfs 集成检查脚本，要求 root 与 `qemu-user`。`tools/runtime/linux/test_ohos_rootfs.sh:9`
`ohos_sdk_dir()` — 从工程 local.properties 的 hwsdk.dir 读取 OpenHarmony SDK 目录。`tools/build_scripts/build_flutter_ohos.py:1084`
`build_v86_runtime_wsl.sh` — Web 的 V86 运行时构建脚本。`tools/runtime/web/README.md:15`
`publish_v86_runtime_r2.py` — Web 的 V86 运行时发布脚本。`tools/runtime/web/README.md:26`
`publish_v86_runtime_r2_fedora.sh` — Web 的 V86 运行时 Fedora 发布脚本。`tools/runtime/web/README.md:41`
`v86_runtime_smoke.mjs` — Web 的 V86 运行时冒烟测试。`tools/runtime/web/README.md:61`
`CLOUDFLARE_API_TOKEN` — Web 的 V86 发布所需的写权限 token。`tools/runtime/web/README.md:32`
`operit-model-assets` — Web 的 V86 发布目标 R2 存储桶。`tools/runtime/web/README.md:32`
`OPERIT_RUNTIME_REFRESH` — 置 1 时有意刷新 Web 的 V86 套件源码。`tools/runtime/web/README.md:51`

## 调用链

Android：`build_android_tools_wsl.sh` 把已跟踪补丁应用到上游 PRoot 的全新副本后编译，同步可编辑树是显式命令。`tools/runtime/android/BUILDING.md:27`
Android：编译产物复制到 `apps/flutter/app/android/app/src/main/jniLibs/<abi>/`，rootfs 产物复制到 `apps/flutter/app/android/app/src/main/assets/android-runtime/<abi>/`。`tools/runtime/android/README.md:46`
Android：新安装的 PRoot 环境用 rootfs 内含的 resolv.conf 解析终端命令与 MCP 进程的域名。`tools/runtime/android/README.md:15`
iOS：`build.sh` 构建 host、iOS device、iOS Simulator 与 XCFramework。`tools/runtime/linux/arm64/README.md:7`
iOS：Flutter Runner 通过 `ios/build_arm64_runtime.sh` 构建 ARM64 静态库，并把 `Runner/arm64-rootfs.tar.gz` 导入持久的 ARM64 根目录。`tools/runtime/ios/README.md:9`
iOS：原生桥接提供真实 PTY、流式输出、中断、窗口尺寸、共享宿主目录与 shell 会话。`tools/runtime/ios/README.md:11`
iOS：在已启动的 ARM64 模拟器上运行 `python3 tools/tests/run_arm64_simulator_smoke.py`，演练生产安装器与桥接。`tools/runtime/ios/README.md:20`
OpenHarmony：垫片 build_alpine_rootfs_linux.sh 以 root 身份转发到共享的 `build_rootfs_linux.sh` 构建 rootfs。`tools/runtime/ohos/build_alpine_rootfs_linux.sh:14`
OpenHarmony：构建把 `liboperit_linux_terminal.so` 复制到 entry/libs 下对应 ABI 目录。`tools/build_scripts/build_flutter_ohos.py:484`
OpenHarmony：生成的 rootfs 归档复制到 apps/flutter/app/ohos/entry/src/main/resources/rawfile/ohos-linux/。`tools/build_scripts/build_flutter_ohos.py:502`
OpenHarmony：rootfs 解压在首次使用终端时一次性发生，先解到暂存临时目录再整体改名为安装目录，不再有设备端软件包安装。`hosts/ohos/src/terminal.rs:87`
OpenHarmony：OCR 与 PDF 预览经同一内嵌 Linux 终端环境执行。`hosts/ohos/src/documents.rs:23`
Web：`build_v86_runtime_wsl.sh` 在 Fedora WSL 构建。`tools/runtime/web/README.md:15`
Web：构建产物（内核、压缩的 initramfs 与哈希清单）写入 `apps/flutter/app/web/runtime/generated/v86/`。`tools/runtime/web/README.md:24`
Web：构建完成后运行 `node tools/runtime/web/v86_runtime_smoke.mjs`，再发布。`tools/runtime/web/README.md:61`
Web：`publish_v86_runtime_r2.py` 把已验证的发布推到 Web 宿主消费的不可变 R2 位置。`tools/runtime/web/README.md:26`
Web：浏览器通过 `https://models.operit.app` 读取带版本的发布。`tools/runtime/web/README.md:34`
Web：串行代理在启动请求的解释器进程前传输工作区内容。`tools/runtime/web/README.md:9`

## 来源

- `tools/runtime/android/README.md`
- `tools/runtime/ios/README.md`
- `tools/runtime/linux/arm64/README.md`
- `tools/runtime/android/BUILDING.md`
- `tools/runtime/ohos/build_alpine_rootfs_linux.sh`
- `tools/runtime/linux/build_rootfs_linux.sh`
- `tools/runtime/linux/test_ohos_rootfs.sh`
- `tools/build_scripts/README.md`
- `tools/build_scripts/build_flutter_ohos.py`
- `hosts/ohos/src/terminal.rs`
- `hosts/ohos/src/documents.rs`
- `tools/runtime/web/README.md`
- 源码基线：AAswordman/Operit2 @ `364d1d594`（2026-11-11）。
- 否定性结论核验方法：2026-11-12 对基线 `364d1d594` 的本地 checkout 执行 `ls tools/runtime/android/BUILDING.md tools/runtime/ios/BUILDING.md tools/runtime/ohos/BUILDING.md tools/runtime/web/BUILDING.md`，仅 `tools/runtime/android/BUILDING.md` 存在，其余三个目录下无 BUILDING.md。
