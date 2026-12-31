---
title: 预览版与破坏性变更
module: intro
platforms: [all]
sources: [README.md, tools/release/RELEASE_SPEC.md, BUILDING.md, core/crates/foundation/util/src/GithubReleaseUtil.rs, apps/cli/src/cli/mod.rs]
date: 2026-11-11
---

# 预览版与破坏性变更

## 概述

Operit2 当前处于 `Preview Release` 阶段（`README.md:4`）。

预览阶段，底层结构（`underlying structure`）、数据格式（`data formats`）、插件契约（`plugin contracts`）与跨设备工作流（`cross-device workflows`）尚未冻结（`README.md:15`）。

本页回答大纲的四个问题：预览阶段哪些东西会发生 breaking 变更、版本号规则是什么、当前发布版本与发布身份是什么、用户如何判断自己用的版本是否受支持。版本号规则适用于全部平台；能力是否可用按平台区分，见 [[intro-overview|Operit2 是什么]]。

## AI 速览

- `2.0.0-preview.1` — 预览版版本号形式（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1831`）
- `v2.0.0-preview.1` — 对应的 Git tag（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1687`）
- `cliVersion` — CLI 暴露的 Cargo package version（`apps/cli/src/cli/mod.rs:1587`）
- `coreVersion` — App 从 operit_runtime 暴露的版本（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1047`）
- build number — Flutter 平台包元数据，App/full 构建成功后加 1（`BUILDING.md:462`）
- `OPERIT_ARM64_WASM` — 构建配置，默认 OFF（`tools/runtime/linux/arm64/build.sh:29`）
- GithubReleaseUtil.rs — 更新器的实现文件（`core/crates/foundation/util/src/GithubReleaseUtil.rs:22`）
- `build_release.py` — 构建发布脚本（`BUILDING.md:401`）
- `publish_dist.py` — 发布已 staged 文件的脚本（`BUILDING.md:572`）
- tools/build_scripts/release_artifacts.py — 共享的发布包命名实现（`tools/build_scripts/release_artifacts.py:64`）

检查命令：`operit2 cli update check`（`apps/cli/src/cli/mod.rs:1802`）。
无参数时自动用 `CARGO_PKG_VERSION` 作当前版本（`apps/cli/src/cli/mod.rs:310`）。

带参形式：`operit2 cli update check <current-version>`，显式参数名为 `current_version`，覆盖版本比较基准（`apps/cli/src/cli/mod.rs:338`）。

只检查不下载：`cli update check` 只检查是否有可用更新，不下载（`apps/cli/src/cli/mod.rs:1802`）。

数据流向：已装版本 → 派生更新通道 → 更新发现按通道选出更新版本 → 下载安装（`core/crates/foundation/util/src/GithubReleaseUtil.rs:788`）。

## 核心机制

### 预览阶段意味着什么

插件开发入口接口（Rust SDK、TypeScript 声明、`codegen`）仍在演进（`README.md:65`）。

运行时、Host 能力、权限、兼容版本与状态作用域声明将继续细化；跨设备可移植性仍是主要开发重点，插件及依赖须在目标平台验证（`README.md:67`）。

Server 是未来的部署形态与 Host 方向，当前仓库没有可直接发布的完整 Server 产品（`README.md:104`）。

仓库包含多平台 Host 适配路径，但能构建不等于跨设备互操作已验证（`README.md:106`）。

当前焦点是个人设备空间；数千节点调度未验证，企业组织治理不是产品目标；Rust 本身不保证无资源泄漏（`README.md:149`）。

标记为 target、plan 或 direction of evolution 的架构文档不代表所有平台已实现；以源码、命令帮助输出、构建结果与目标平台运行时结果为准（`README.md:246`）。

能力在各平台不完全相同：是否可执行取决于目标节点的 Host 描述、系统权限、已装服务与当前用户批准（`README.md:40`）。

### 版本号规则

版本格式兼容 SemVer：stable 为 `2.0.0`、preview 为 `2.0.0-preview.1`、rc 为 2.0.0-rc.1、dev 为 `2.0.0-dev.20260619`（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1836` `tools/release/RELEASE_SPEC.md:17`）。

Git tag 使用同一版本加前缀 `v`，例如 `v2.0.0-preview.1`（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1687`）。

Build metadata 允许存在且不改变更新顺序（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1819`）。

不得把 build metadata 用作发布计数器；公开 preview 构建用 prerelease 标识（`tools/release/build_release.py:418`）。

版本排序为 `2.0.0-dev.20260619` < `2.0.0-preview.1` < `2.0.0-preview.2` < `2.0.0-rc.1` < `2.0.0`；同 major.minor.patch 下 stable 新于 prerelease（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1836` `tools/release/RELEASE_SPEC.md:17`）。

更新通道由当前已装版本派生：stable 版本走 stable channel，prerelease 版本走 preview channel（`core/crates/foundation/util/src/GithubReleaseUtil.rs:788`）。

stable channel 只接受 stable GitHub releases；preview channel 接受 prerelease 与 stable GitHub releases（`core/crates/foundation/util/src/GithubReleaseUtil.rs:802`）。

Release tag 与 GitHub `prerelease` 标志必须一致：preview 与 rc 对应 `true`，stable 对应 `false`（`tools/release/RELEASE_SPEC.md:25`）。

`draft` releases 被更新器忽略（`core/crates/foundation/util/src/GithubReleaseUtil.rs:864`）。

预览版 tag 形式为 `v2.0.0-preview.1`（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1687`）。

正式版 tag 形式为 `v2.0.0`（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1344`）。

发布包文件名格式为 `operit2-<product>-<platform>-<architecture>-<release-version>.<extension>`（`tools/build_scripts/release_artifacts.py:64`）。

发布包附带经认证的 `.update.json` 清单与可选的 `.patch.gz` 增量传输资产（`tools/release/gh_publish.py:48`）。

### 版本来源

发布版本来源是 `apps/cli/Cargo.toml` 与 `core/crates/runtime/application/Cargo.toml` 的 package.version，两值必须相同且不得含 build metadata（`tools/build_scripts/release_artifacts.py:10`）。

CLI 用该值作 `cliVersion`，App 从 operit_runtime 暴露 `coreVersion`（`apps/cli/src/cli/mod.rs:1587`）。

Flutter 平台版本与发布版本分离：`apps/flutter/app/pubspec.yaml` 的 `version` 为 `major.minor.patch+buildNumber`（`tools/release/build_release.py:457`）。

Flutter 的 `major.minor.patch` 必须与 Operit2 发布版本一致；build number 只是 Android、Windows、Linux 与 macOS 构建的平台包元数据（`tools/release/build_release.py:465`）。

App 与 full 构建成功后 build number 加 1；CLI-only 构建不改 build number（`BUILDING.md:462`）。

### 更新发现与更新器

更新发现从最近 30 个 releases 懒加载；只在当前页无兼容包时加载更老页面（`core/crates/foundation/util/src/GithubReleaseUtil.rs:17`）。

选中的版本只在新于已装版本时才提供；更新发现不降级已装应用（`core/crates/foundation/util/src/GithubReleaseUtil.rs:219`）。

更新器实现在 core/crates/foundation/util/src/GithubReleaseUtil.rs（`core/crates/foundation/util/src/GithubReleaseUtil.rs:22`）。

App/CLI 发布版本不控制 Core 或 Edge 的配对、路由与同步（`core/crates/node/runtime/src/PeerProtocol.rs:1`）。

### 发布流程

构建发布脚本是 tools/release/build_release.py（`BUILDING.md:401`）。

`publish_dist.py` 只上传已 staged 在 `tools/release/dist` 的文件，不重新构建（`BUILDING.md:572`）。

### 当前发布身份

仓库已删除 docs/release-notes/ 下的 release notes 文件，当前发布版本为 `2.0.0-rc.6`（`apps/cli/Cargo.toml:3`）。

当前 CLI 与 runtime 发布版本均为 `2.0.0-rc.6`，Flutter 平台版本为 `2.0.0+85`（`apps/flutter/app/pubspec.yaml:19`）。`apps/cli/Cargo.toml:3`

Preview、RC 和 dev 用户共用预览更新渠道，也能收到正式版（`tools/release/RELEASE_SPEC.md:19`）。

发布说明写入完整提交 SHA 作为来源修订（`tools/release/gh_publish.py:60`）。

候选版顺序为 `2.0.0-preview.53 < 2.0.0-rc.1 < 2.0.0-rc.2 < 2.0.0`（`tools/release/RELEASE_SPEC.md:17`）。

构建配置 `OPERIT_ARM64_WASM`，默认 `OFF`（`tools/runtime/linux/arm64/build.sh:29`）。

Wasm 关闭是 `OPERIT_ARM64_WASM` 的默认构建配置（`hosts/common/operit-linux-runtime/backends/arm64/CMakeLists.txt:40`）。

公开版本由不可移动的源码标签确定，新功能合入 main 不会改变已发布版本（`tools/release/RELEASE_SPEC.md:3`）。

同一版本的所有平台产物必须来自同一源码提交，公开后不改标签、不替换包（`tools/release/RELEASE_SPEC.md:23`）。

### 用户如何判断版本是否受支持

RELEASE_SPEC.md 没有写明版本的支持期限；它定义了分支、候选版与发布身份规则，通道由更新器按已装版本派生（`tools/release/RELEASE_SPEC.md:19`）。

用户可核对的三件事：当前已装版本派生的通道（`core/crates/foundation/util/src/GithubReleaseUtil.rs:788`）；更新发现只提供新于已装版本的包、不降级（`core/crates/foundation/util/src/GithubReleaseUtil.rs:219`）；App/CLI 发布版本不控制 Core 或 Edge 的配对、路由与同步，协议兼容由 PeerProtocol 的整数协议版本控制（`core/crates/node/runtime/src/PeerProtocol.rs:1`）。

## 关键符号

- `2.0.0-preview.1` — 预览版版本号形式（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1831`）
- `v2.0.0-preview.1` — 对应的 Git tag（`core/crates/foundation/util/src/GithubReleaseUtil.rs:1687`）
- `cliVersion` — CLI 暴露的 Cargo package version（`apps/cli/src/cli/mod.rs:1587`）
- `coreVersion` — App 从 operit_runtime 暴露的版本（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1047`）
- `buildNumber` — Flutter 平台包元数据（`tools/release/build_release.py:457`）
- `OPERIT_ARM64_WASM` — 构建配置，默认 OFF（`tools/runtime/linux/arm64/build.sh:29`）
- GithubReleaseUtil.rs — 更新器的实现文件（`core/crates/foundation/util/src/GithubReleaseUtil.rs:22`）
- `build_release.py` — 构建发布脚本（`BUILDING.md:401`）
- `publish_dist.py` — 发布已 staged 文件的脚本（`BUILDING.md:572`）
- tools/build_scripts/release_artifacts.py — 共享的发布包命名实现（`tools/build_scripts/release_artifacts.py:64`）

## 调用链

1. 读取已装版本：CLI 取 Cargo 包版本作 `cliVersion`；App 取 operit_runtime 暴露的 `coreVersion`（`apps/cli/src/cli/mod.rs:1587`）。
2. 派生更新通道：stable 版本走 stable channel，prerelease 版本走 preview channel（`core/crates/foundation/util/src/GithubReleaseUtil.rs:788`）。
3. 更新发现：从最近 30 个 releases 懒加载，按通道筛选，只在当前页无兼容包时加载更老页面（`core/crates/foundation/util/src/GithubReleaseUtil.rs:17`）。
4. 选出更新版本：同页内选最高的、与产品、平台、架构与完整 tag 版本精确匹配的包；只在新于已装版本时才提供，不降级（`core/crates/foundation/util/src/GithubReleaseUtil.rs:219`；精确匹配规则见 `core/crates/foundation/util/src/GithubReleaseUtil.rs:857`）。
5. 检查可用更新：`cli update check` 只检查不下载（`apps/cli/src/cli/mod.rs:1802`）。
6. 下载匹配资产：`cli update download` 下载匹配资产并显示进度而不安装（`apps/cli/src/cli/mod.rs:1805`）。
7. 走完整更新路径：`cli update run` 含当前目标匹配时的安装覆盖（`apps/cli/src/cli/mod.rs:1804`）。

发布侧调用链：tools/release/build_release.py 按 `--scope` 构建发布资产（`tools/release/build_release.py:1310`）；资产 staged 到 `tools/release/dist` 后，`publish_dist.py` 上传，不重新构建（`BUILDING.md:572`）。
发布使用当前已认证的 `gh` 会话（`tools/release/gh_publish.py:20`）。

## 来源

- `README.md`（266 行）
- `tools/release/RELEASE_SPEC.md`（25 行）
- `BUILDING.md`（1014 行）
- `core/crates/foundation/util/src/GithubReleaseUtil.rs`（1847 行）
- `apps/cli/src/cli/mod.rs`（2195 行）
