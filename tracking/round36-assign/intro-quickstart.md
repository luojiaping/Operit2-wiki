# intro-quickstart（batch-01）

事实总数：88，初测坏项：5，盲区 A 3 / B 0 / C 2（C 不动），纯中文无反引号 1。

## 初测坏项（机械核验 ±5 窗口未命中）
- intro-quickstart.md:32 `SpaceJoinStatus` not within ±5 of any ref ['core/crates/node/runtime/src/NodeSpaceService.rs:307']
- intro-quickstart.md:146 `preferenceStore` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:196']
- intro-quickstart.md:149 `writeProvider` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108']
- intro-quickstart.md:149 `ProviderProfile` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108']
- intro-quickstart.md:169 `SpaceJoinStatus` not within ±5 of any ref ['core/crates/node/runtime/src/NodeSpaceService.rs:307']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #66 core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:196 -> mapped 189 :: ModelConfigManager 的模型配置 store 由 preferenceStore 创建 | terms: ['ModelConfigManager', 'preferenceStore', 'store']
- #68 core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108 -> mapped 2101 :: writeProvider 把整个 ProviderProfile 以 provider_<id> 为键写入同步偏好 | terms: ['ProviderProfile', 'provider_', 'writeProvider']
- #82 core/crates/node/runtime/src/NodeSpaceService.rs:307 -> mapped 313 :: SpaceJoinStatus 包括 Pending、Approving、Approved、Rejected、Cancelled、Expired、Joined | terms: ['Approved', 'Approving', 'Cancelled', 'Expired', 'Joined', 'Pending', 'Rejected', 'SpaceJoinStatus']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #71 core/crates/persistence/store/src/PreferencesDataStore.rs:2947 :: newSpaceWithResolvedPath 构建一个同步偏好 store
- #88 apps/flutter/app/lib/l10n/generated/app_localizations_zh.dart:5081 :: Flutter 扫码确认提示写明确认后直接连接并提交加入，无需输入配对码

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #81 core/crates/node/runtime/src/NodeSpaceService.rs:304 :: 加入审批与配对、同步成员关系是分开的步骤
