---
title: 版本与发布
module: dev
platforms: [all]
sources: 5
date: 2026-11-11
---

## 概述

tools/release/RELEASE_SPEC.md 是 Operit2 分支与发布规范，规定 CLI 与 runtime 使用相同的 SemVer 且不含构建元数据。`tools/release/RELEASE_SPEC.md:24`
本页回答版本号命名规则、当前发布身份与发布流程由哪些 workflow 负责，发布脚本侧的细节见 [[tools-release|发布流程]]。
Operit2 使用与 SemVer 兼容的版本。`tools/release/RELEASE_SPEC.md:24`

## AI 速览

- tools/release/RELEASE_SPEC.md — 分支与发布规范，规定发布身份、版本与 prerelease 标志规则。`tools/release/RELEASE_SPEC.md:24`
- tools/release/build_release.py — 构建发布资产的主入口。`BUILDING.md:401`
- `publish_dist.py` — 上传已暂存于 `tools/release/dist` 的文件。`BUILDING.md:572`
- `download_action_artifacts.py` — 从成功的 run 收集发布资产进 `tools/release/dist`。`BUILDING.md:450`
- tools/build_scripts/release_artifacts.py — 共享的发布包命名实现。`tools/build_scripts/release_artifacts.py:64`
- core/crates/foundation/util/src/GithubReleaseUtil.rs — 更新器实现。`core/crates/foundation/util/src/GithubReleaseUtil.rs:22`
- `cliVersion` — CLI 以其 Cargo 包版本作为该值。`apps/cli/src/cli/mod.rs:1587`
- `coreVersion` — App 从 operit_runtime 暴露该值。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1004`
- 主入口 build_release.py，`--scope` 由 `ReleaseScope` 枚举定义取值。`tools/release/build_release.py:1310`
- `ReleaseScope` 的取值为 `cli`、`app`、`full`、`none`。`tools/release/build_release.py:114`
- 数据流向：Cargo 与 pubspec 版本 → `build_release.py` 校验与构建 → `tools/release/dist` 暂存资产 → publish_dist.py 上传到 GitHub Release → 更新器按通道与精确文件名发现更新。`BUILDING.md:426`

## 核心机制

### 版本号命名规则

Operit2 的 stable 版本形式为 `2.0.0`。`tools/release/RELEASE_SPEC.md:17`
Operit2 的 preview 版本形式为 `2.0.0-preview.1`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1831`
Operit2 的 rc 版本形式为 `2.0.0-rc.1`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1833`
Operit2 的 dev 版本形式为 `2.0.0-dev.20260619`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1836`
Git tag 使用同一版本号并加前导 `v`，例如 `v2.0.0-preview.1`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1687`
构建元数据被允许且不改变更新顺序，例如 `2.0.0+20260619.shaabcdef`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1819`
不得把构建元数据用作发布计数器，公开预览构建使用 prerelease 标识符。`tools/release/build_release.py:418`
版本顺序为 `2.0.0-dev.20260619` < `2.0.0-preview.1` < `2.0.0-preview.2` < 2.0.0-rc.1 < `2.0.0`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1836` `tools/release/RELEASE_SPEC.md:17`
相同 major、minor、patch 的 stable 版本比 prerelease 版本更新。`core/crates/foundation/util/src/GithubReleaseUtil.rs:742`
预览版 tag 形式为 `v2.0.0-preview.1`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1687`
正式版 tag 形式为 `v2.0.0`。`core/crates/foundation/util/src/GithubReleaseUtil.rs:1344`

### 更新通道与 GitHub Release

更新器通道由当前已安装版本推导：stable 版本走 stable channel，prerelease 版本走 preview channel。`core/crates/foundation/util/src/GithubReleaseUtil.rs:788`
stable channel 只接受 stable GitHub release。`core/crates/foundation/util/src/GithubReleaseUtil.rs:802`
preview channel 接受 prerelease 和 stable GitHub release。`core/crates/foundation/util/src/GithubReleaseUtil.rs:802`
发布 tag 与 GitHub prerelease 标志必须一致：preview 与 rc tag 对应 true，stable tag 对应 false。`tools/release/RELEASE_SPEC.md:25`
Draft release 被更新器忽略。`core/crates/foundation/util/src/GithubReleaseUtil.rs:864`
发布脚本从 tag 版本推导 GitHub prerelease 标志，prerelease tag 发布为 GitHub prerelease，stable tag 发布为 stable GitHub release。`tools/release/gh_publish.py:57`

### 包资产与 MSI（Windows）

全部发布包在扩展名之前紧跟完整发布版本（含 prerelease 标识符），命名模板为 `operit2-<product>-<platform>-<architecture>-<release-version>.<extension>`。`tools/build_scripts/release_artifacts.py:64`
共享命名实现是 tools/build_scripts/release_artifacts.py。`tools/build_scripts/release_artifacts.py:64`
Windows App 构建从 Flutter 发布目录产出中文 MSI 安装器，Windows App 不再以便携 ZIP 作为发布包。`tools/release/build_release.py:1013`
MSI 为当前用户安装到 %LOCALAPPDATA%\Programs\Operit2，创建桌面与开始菜单快捷方式，并在 Windows 设置中以显式卸载项注册（原生 MSI 条目经 `ARPSYSTEMCOMPONENT` 隐藏，`NoModify` 与 `NoRepair` 均为 1，修改与修复禁用，卸载走完整 UI 的 `msiexec.exe` `/x` `/qf`）。`tools/release/windows-installer/Package.wxs:55` `tools/release/windows-installer/Package.wxs:23` `tools/release/windows-installer/Package.wxs:76`
MSI 的三段版本号编码为 major.minor.(patch * 1000 + revision)。`tools/build_scripts/build_windows_msi.py:50`
MSI 的 revision 取值：dev 为 1–199，preview 为 201–399，rc 为 401–599，stable 为 999。`tools/build_scripts/build_windows_msi.py:49`
MSI 计数器超过 199、不支持的 prerelease 标识符与 MSI 字段溢出都会显式失败。`tools/build_scripts/build_windows_msi.py:39`
发布文件名中的版本与 Git tag 一致，但去掉前导 `v`。`tools/release/RELEASE_SPEC.md:23`
更新器按每个 release 自身的 tag 与请求的 product、platform、architecture 构建精确文件名。`core/crates/foundation/util/src/GithubReleaseUtil.rs:535`

### 版本来源

发布版本的来源是 `apps/cli/Cargo.toml` 与 `core/crates/runtime/application/Cargo.toml` 的 package.version，两个值必须相同。`tools/build_scripts/release_artifacts.py:10` `tools/release/build_release.py:382`
两个 Cargo 版本值不得包含构建元数据，CLI 以其 Cargo 包版本作为 cliVersion，App 从 operit_runtime 暴露 `coreVersion`。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1004`
Flutter 平台元数据与 Operit2 发布版本分离，`apps/flutter/app/pubspec.yaml` 的版本形式为 `major.minor.patch+buildNumber`。`tools/release/build_release.py:457`
当前发布版本 `2.0.0-rc.3` 对应的 Flutter 平台版本为 `2.0.0+79`。`apps/flutter/app/pubspec.yaml:19` `apps/cli/Cargo.toml:3`
Flutter 的 `major.minor.patch` 必须与 Operit2 发布版本一致，build number 只是 Android、Windows、Linux 与 macOS 构建的平台包元数据。`tools/release/build_release.py:465`
App 与 full 运行先用当前 Flutter build number 构建，全部所选 App 资产成功后再把 apps/flutter/app/pubspec.yaml 的 build number 加 1；CLI-only 运行不改变 Flutter build number。`BUILDING.md:462`
Android 的 `module.prop` 使用共享的完整发布版本，并以同一 Flutter build number 作为 `versionCode`；两种 Android 形态都成功后，App/full 发布才把 build number 加 1。`apps/android-module/README.md:46`

### 更新发现

更新发现从最近 30 个 release 开始惰性加载 release 页面。`core/crates/foundation/util/src/GithubReleaseUtil.rs:17`
更新发现跳过没有精确 platform 与 architecture 包或超出已安装版本通道的 release，某页含兼容包时选取该页最高 SemVer 并停止请求更旧页面。`core/crates/foundation/util/src/GithubReleaseUtil.rs:857`
选中的版本仅在比已安装版本新时才提供，更新发现不降级已安装应用。`core/crates/foundation/util/src/GithubReleaseUtil.rs:219`

### 发布脚本与校验规则

构建发布脚本是 tools/release/build_release.py。`BUILDING.md:401`
GitHub 发布凭证存放在 `tools/release/secrets/github.env`，该目录被 git 忽略。`BUILDING.md:113`
`build_release.py` 只构建发布资产，`publish_dist.py` 上传已暂存于 `tools/release/dist` 的文件。`BUILDING.md:572`
构建发布脚本的 `--scope` 取值由 `ReleaseScope` 枚举定义。`tools/release/build_release.py:1310`
`ReleaseScope` 的取值为 `cli`、`app`、`full`、`none`。`tools/release/build_release.py:114`
`ReleaseScope.NONE` 对应 `ReleaseProduct.NONE`，不构建任何产品。`tools/release/build_release.py:1299`
`download_action_artifacts.py` 在把发布资产复制进 `tools/release/dist` 之前，验证每个请求的 run 都以 `success` 结论完成。`BUILDING.md:523`
默认发布仓库是 `AAswordman/Operit2`。`tools/release/gh_publish.py:15`
构建与发布脚本必须拒绝 CLI 与 runtime 发布版本不一致的情况。`tools/release/build_release.py:443`
构建与发布脚本必须拒绝包含构建元数据的 Cargo 与 runtime 发布版本。`tools/release/build_release.py:418`
构建与发布脚本必须从发布版本推导 GitHub prerelease 标志。`tools/release/gh_publish.py:57`
构建与发布脚本必须在 App/full 资产构建成功后把 Flutter build number 加 1。`BUILDING.md:462`
构建与发布脚本必须拒绝改动已公开的 release，允许重试其匹配的 draft。`tools/release/gh_publish.py:58`

### 云端构建 workflow

云端发布构建可组合，全部可用的平台 workflow 都是手动 `workflow_dispatch` 入口。`BUILDING.md:482`
macOS 与 iOS 的 workflow 还能通过 `workflow_call` 由 Apple Release Build 复用。`.github/workflows/ios-flutter-build.yml:5`
Apple Release Build 覆盖 macOS App、macOS CLI 与未签名的 iOS App。`BUILDING.md:487`
macOS Flutter Build 覆盖 macOS App 和/或 CLI。`BUILDING.md:488`
iOS Flutter Build 覆盖未签名的 iOS App。`BUILDING.md:489`
Windows Release Build 覆盖 Windows App 和/或 CLI。`BUILDING.md:490`
Linux Release Build 覆盖 Linux App 和/或 CLI。`BUILDING.md:491`
Android Flutter Build 覆盖已签名的 Android APK 与 module 安装器 ZIP。`.github/workflows/android-flutter-build.yml:180`
Android Flutter Build 要求仓库 secret `ANDROID_RELEASE_KEYSTORE_BASE64`、`ANDROID_RELEASE_STORE_PASSWORD`、`ANDROID_RELEASE_KEY_ALIAS`、`ANDROID_RELEASE_KEY_PASSWORD`。`.github/workflows/android-flutter-build.yml:140`
Android keystore secret 必须经过 Base64 编码。`BUILDING.md:504`
OpenHarmony 仍是本地构建，因为仓库没有其 SDK 与命令行工具的可复现分发地址。`BUILDING.md:507`
在外部工具链来源与签名 secret 配置好之前，不得把 OpenHarmony 视为可用的云端构建。`BUILDING.md:507`

### 当前发布身份

仓库已删除 docs/release-notes/ 下的 release notes 文件，当前发布版本为 `2.0.0-rc.3`。`apps/cli/Cargo.toml:3`
候选版顺序为 `2.0.0-preview.53` < `2.0.0-rc.1` < `2.0.0-rc.2` < `2.0.0-rc.3` < `2.0.0`。`tools/release/RELEASE_SPEC.md:17` `apps/cli/Cargo.toml:3`
当前 CLI 与 runtime 发布版本均为 `2.0.0-rc.3`。`apps/cli/Cargo.toml:3`
同一版本的所有平台产物必须来自同一源码提交，以完整提交 SHA 核对构建来源。`tools/release/RELEASE_SPEC.md:23`
Preview、RC 和 dev 用户共用预览更新渠道，也能收到正式版。`tools/release/RELEASE_SPEC.md:19`
完整包发布到 Operit2 仓库，增量清单与补丁只发布到 Operit2-nightly 仓库。`tools/release/RELEASE_SPEC.md:25`
主仓库标签为 `v` 加完整版本，公开后不改标签、不替换包。`tools/release/RELEASE_SPEC.md:23`
发布时以完整提交 SHA 作为来源修订写入发布说明。`tools/release/gh_publish.py:60`
Apple ARM64 Linux 终端默认关闭 Wasm 后端，执行入口跳过 Wasm 且不编译或链接 WebKit 执行后端。`hosts/common/operit-linux-runtime/backends/arm64/tools/wasm_region/README.md:7`
构建配置 `OPERIT_ARM64_WASM` 默认 `OFF`；开发者用 `-DOPERIT_ARM64_WASM=ON` 开启 Wasm 后端，iOS/macOS 打包脚本支持同名环境变量，默认包保持关闭。`hosts/common/operit-linux-runtime/backends/arm64/tools/wasm_region/README.md:9`
macOS ARM64 终端运行时打包脚本以 `OPERIT_ARM64_LTO=ON` 构建。`apps/flutter/app/macos/build_arm64_runtime.sh:33`
Wasm 关闭是 `OPERIT_ARM64_WASM` 的默认构建配置。`hosts/common/operit-linux-runtime/backends/arm64/CMakeLists.txt:40`
Wasm 开启构建用 `-DOPERIT_ARM64_WASM=ON`，iOS/macOS 打包脚本可用同名环境变量开启。`hosts/common/operit-linux-runtime/backends/arm64/tools/wasm_region/README.md:9`
Wasm 关闭时不编译或链接 WebKit 执行后端。`hosts/common/operit-linux-runtime/backends/arm64/tools/wasm_region/README.md:7`
ARM64 运行时 LTO 构建选项 `OPERIT_ARM64_LTO` 默认开启。`hosts/common/operit-linux-runtime/backends/arm64/CMakeLists.txt:73`
公开版本由不可移动的源码标签确定，新功能合入 main 不会改变已发布版本。`tools/release/RELEASE_SPEC.md:3`

## 关键符号

- tools/release/RELEASE_SPEC.md — 分支与发布规范，规定发布身份、版本与 prerelease 标志规则。`tools/release/RELEASE_SPEC.md:24`
- tools/release/build_release.py — 构建发布资产。`BUILDING.md:401`
- `publish_dist.py` — 上传已暂存于 `tools/release/dist` 的文件。`BUILDING.md:572`
- `download_action_artifacts.py` — 从成功的 run 收集发布资产进 `tools/release/dist`。`BUILDING.md:450`
- tools/build_scripts/release_artifacts.py — 共享的发布包命名实现。`tools/build_scripts/release_artifacts.py:64`
- core/crates/foundation/util/src/GithubReleaseUtil.rs — 更新器实现。`core/crates/foundation/util/src/GithubReleaseUtil.rs:22`
- `cliVersion` — CLI 以其 Cargo 包版本作为该值。`apps/cli/src/cli/mod.rs:1587`
- `coreVersion` — App 从 operit_runtime 暴露该值。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1004`
- `OPERIT_ARM64_WASM` — 新增构建配置，默认 `OFF`。`tools/runtime/linux/arm64/build.sh:29`
- `module.prop` — 使用共享的完整发布版本，并以同一 Flutter build number 作为 `versionCode`。`apps/android-module/README.md:46`
- build number — Flutter 平台包元数据，App/full 成功后加 1。`BUILDING.md:462`
- `tools/release/secrets/github.env` — GitHub 发布凭证存放位置。`BUILDING.md:113`

## 调用链

1. 构建与发布脚本读取 `apps/cli/Cargo.toml` 与 `core/crates/runtime/application/Cargo.toml` 的 package.version，要求两个值相同且不含构建元数据。`tools/build_scripts/release_artifacts.py:10` `tools/release/build_release.py:382`
2. build_release.py 的 `--scope` 取值由 `ReleaseScope` 枚举定义。`tools/release/build_release.py:1310`
   `ReleaseScope` 的取值为 `cli`、`app`、`full`、`none`。`tools/release/build_release.py:114`
3. `build_release.py` 只构建发布资产。`BUILDING.md:401`
4. 云端 run 的资产由 `download_action_artifacts.py` 在每个请求的 run 都以 `success` 结论完成后收集进 `tools/release/dist`。`BUILDING.md:523`
5. ESP32 本地构建把板级 ZIP 包写入 `tools/release/dist/operit2-firmware-esp32-2432s028-<release-version>.zip`，包内含完整 4 MiB 初始刷机镜像、拆分刷机镜像、`partitions.csv` 与带已验证偏移量和 SHA-256 摘要的 manifest。`tools/build_scripts/build_esp32.py:18`
6. App/full 资产全部成功后，Flutter build number 加 1；CLI-only 运行不改变 build number。`BUILDING.md:462`
7. `publish_dist.py` 上传 `tools/release/dist` 中已暂存的文件。`BUILDING.md:572`
8. 上传前检查已有 GitHub release 的 prerelease 标志。`tools/release/gh_publish.py:57`
9. 更新器 GithubReleaseUtil.rs 按更新器通道选择 release，并按精确的 product、platform、architecture 与完整发布 tag 版本匹配资产。`core/crates/foundation/util/src/GithubReleaseUtil.rs:857`
10. 更新器拒绝 GitHub prerelease 标志不一致的情况。`core/crates/foundation/util/src/GithubReleaseUtil.rs:810`
11. 更新发现从最近 30 个 release 开始惰性加载页面，仅当选中的版本比已安装版本新时才提供，不降级已安装应用。`core/crates/foundation/util/src/GithubReleaseUtil.rs:17`
12. 更新测试用 `cli update check 0.0.0-preview.0` 在不下载的情况下检查是否有 release 可用。`BUILDING.md:386`
13. 更新测试用 cli update run 0.0.0-preview.0 走完整 CLI 更新路径，当前目标匹配时包含安装覆盖。`apps/cli/src/cli/mod.rs:321`

## 来源

- `tools/release/RELEASE_SPEC.md`（25 行）：分支与发布规范、候选版顺序与发布身份规则。`tools/release/RELEASE_SPEC.md:24`
- `BUILDING.md`（1014 行）：发布脚本、云端 workflow 分工、收集与发布命令。`BUILDING.md:482`
- `tools/build_scripts/release_artifacts.py`（141 行）：共享发布版本读取与包资产命名实现。`tools/build_scripts/release_artifacts.py:45`
- `core/crates/foundation/util/src/GithubReleaseUtil.rs`（1847 行）：更新通道、更新发现与资产匹配实现。`core/crates/foundation/util/src/GithubReleaseUtil.rs:788`
- `tools/release/gh_publish.py`（113 行）：不可变发布、prerelease 标志推导与草稿重试规则。`tools/release/gh_publish.py:58`
- App/CLI 发布版本不控制 Core 或 Edge 的配对、路由或同步，协议兼容由 `PeerProtocol` 的整数协议版本控制，本页未展开。`core/crates/node/runtime/src/PeerProtocol.rs:1`
