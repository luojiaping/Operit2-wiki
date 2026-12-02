# model-catalog（batch-09）

事实总数：74，初测坏项：9，盲区 A 2 / B 0 / C 2（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- model-catalog.md:8 `OPENAI_CODEX` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:788']
- model-catalog.md:9 `ModelSpecResolver::new` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:778', 'core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:788']
- model-catalog.md:42 `RUNTIME_MODELS_DEV_CACHE_DIR_PATH` not within ±5 of any ref ['core/crates/runtime/application/src/services/ModelCatalogService.rs:327']
- model-catalog.md:59 `needsDownload` not within ±5 of any ref ['core/crates/runtime/application/src/services/ModelCatalogService.rs:185']
- model-catalog.md:78 `download` not within ±5 of any ref ['core/crates/runtime/application/src/services/ModelCatalogService.rs:237']
- model-catalog.md:80 `download` not within ±5 of any ref ['core/crates/runtime/application/src/services/ModelCatalogService.rs:237']
- model-catalog.md:143 `cachePath` not within ±5 of any ref ['core/crates/runtime/application/src/services/ModelCatalogService.rs:327']
- model-catalog.md:143 `RUNTIME_MODELS_DEV_CACHE_DIR_PATH` not within ±5 of any ref ['core/crates/runtime/application/src/services/ModelCatalogService.rs:327']
- model-catalog.md:160 `ModelSpecResolver::new` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:778', 'core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:788']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #64 core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:788 -> mapped 781 :: OPENAI_CODEX 跳过服务商列表抓取 | terms: ['OPENAI_CODEX']
- #74 core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:778 -> mapped 771 :: 服务商列表抓取前不再显式调用 requireCatalog 与 refreshCatalogIfStale，目录要求由 ModelSpecResolver::new 在构造时完成 | terms: ['ModelSpecResolver', 'refreshCatalogIfStale', 'requireCatalog']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #23 core/crates/runtime/application/src/services/ModelCatalogService.rs:241 :: download 的连接超时为 15 秒，读取超时为 60 秒
- #24 core/crates/runtime/application/src/services/ModelCatalogService.rs:237 :: download 在 HTTP 状态码不在 200-299 时返回带状态码的错误

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
