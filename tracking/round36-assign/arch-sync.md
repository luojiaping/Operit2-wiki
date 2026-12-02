# arch-sync（batch-01）

事实总数：137，初测坏项：3，盲区 A 3 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- arch-sync.md:117 `failed` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:996']
- arch-sync.md:117 `synchronizeConsistency` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:996']
- arch-sync.md:118 `pendingWork` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:911', 'core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1003']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #80 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:996 -> mapped 981 :: 一致性校正由失败操作清单驱动：本轮失败操作 ID 收集进 failed 映射，传入 synchronizeConsistency | terms: ['failed', 'synchronizeConsistency']
- #81 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:911 -> mapped 896 :: 交换中出现待处理操作或错误时，recordPendingWork 置对端 gate 的 pendingWork 为真 | terms: ['gate', 'pendingWork', 'recordPendingWork']
- #82 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1003 -> mapped 988 :: 整轮同步完成时对端 gate 的 pendingWork 清零 | terms: ['gate', 'pendingWork']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
