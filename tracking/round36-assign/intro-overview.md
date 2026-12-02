# intro-overview（batch-01）

事实总数：75，初测坏项：2，盲区 A 1 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- intro-overview.md:145 `withStorage` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:193']
- intro-overview.md:150 `ProviderProfile` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #71 core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108 -> mapped 2101 :: ModelConfigManager 把完整 ProviderProfile 作为同步偏好值写入 provider_<id>。 | terms: ['ModelConfigManager', 'ProviderProfile', 'provider_']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
