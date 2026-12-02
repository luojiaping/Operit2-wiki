# core-overview（batch-02）

事实总数：102，初测坏项：3，盲区 A 1 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- core-overview.md:29 `ToolRuntimeSupport` not within ±5 of any ref ['core/crates/tool/services/src/runtime_support.rs:378']
- core-overview.md:105 `ToolRuntimeSupport` not within ±5 of any ref ['core/crates/tool/services/src/runtime_support.rs:378', 'core/crates/tool/services/src/runtime_support.rs:378']
- core-overview.md:173 `ToolRuntimeSupport` not within ±5 of any ref ['core/crates/tool/services/src/runtime_support.rs:378']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #65 core/crates/tool/services/src/runtime_support.rs:378 -> mapped 367 :: ToolRuntimeSupport trait 定义在 core/crates/tool/services/src/runtime_support.rs:378。 | terms: ['ToolRuntimeSupport', 'core', 'crates', 'runtime_support.rs', 'services', 'tool', 'trait']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
