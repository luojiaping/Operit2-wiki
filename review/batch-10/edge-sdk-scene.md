---
title: Scene 服务与资源格式
module: edge
platforms: [all]
sources: 4
date: 2026-11-11
---

## 概述

- 原生 `edge.scene` 服务管四件事：有界索引资源、持久显示配置、条带绘制与本地触摸命中测试，没有 JS 运行时。`edge/sdk/scene/README.md:3`
- 在设备空间中的定位见 [[edge-architecture|Edge 在设备空间中的职责与边界]]。`edge/sdk/scene/README.md:3`
- 设备应用构造 `SceneService`，挂接带原子写入的 `RuntimeStorageHost`，路由原生调用，本地处理返回的触摸目标。`edge/sdk/scene/README.md:5`
- 线路与资产格式见 `plugins/docs/edge-scene.md`。`edge/sdk/scene/README.md:25`

## AI 速览

- `SERVICE_TARGET` — 服务目标，值为 "edge.scene"。`edge/sdk/scene/src/protocol.rs:2`
- `VERSION` — 协议版本 1。`edge/sdk/scene/src/protocol.rs:3`
- `ACTIONS` — 11 个动作：capabilities、config.read、config.apply、config.show、config.clear、state、pack.begin、pack.chunk、pack.commit、pack.abort、pack.remove。`edge/sdk/scene/src/protocol.rs:4`
- `MAX_REQUEST` — 请求上限 1024 字节。`edge/sdk/scene/src/protocol.rs:8`
- `MAX_REPLY` — 响应上限 4096 字节。`edge/sdk/scene/src/protocol.rs:9`
- `MAX_PACK` — 默认单包预算 4096 字节。`edge/sdk/scene/src/protocol.rs:10`
- `MAX_CACHE` — 默认缓存预算 8192 字节。`edge/sdk/scene/src/protocol.rs:11`
- `MAX_PACKS` — 最多 2 包。`edge/sdk/scene/src/protocol.rs:12`
- `MAX_ASSETS` — 每包最多 4 素材。`edge/sdk/scene/src/protocol.rs:13`
- `MAX_LAYERS` — 最多 4 图层。`edge/sdk/scene/src/protocol.rs:14`
- `MAX_CHUNK` — 上传块 256 字节。`edge/sdk/scene/src/protocol.rs:15`
- `SceneService` — 设备原生显示服务，含 state、storage、clock、width、height、reserved_top、touch、limits 八个字段。`edge/sdk/scene/src/lib.rs:162`
- SceneService 的 `new` — 构造服务，要求 width 大于 0 且 height 大于 reserved_top。`edge/sdk/scene/src/lib.rs:173`
- `with_storage` — 挂接存储并从快照恢复配置与资源。`edge/sdk/scene/src/lib.rs:195`
- `call` — 原生调用主入口，接收 edge.scene 调用并经 `dispatch` 分发。`edge/sdk/scene/src/lib.rs:473`
- `dispatch` — 按动作分发并校验参数与容量。`edge/sdk/scene/src/lib.rs:315`
- `persist` — 把配置与引用资源写成一次原子快照。`edge/sdk/scene/src/lib.rs:217`
- `system_exit` — 停止当前显示，不动保存的配置。`edge/sdk/scene/src/lib.rs:252`
- `touch` — 本地触摸命中测试。`edge/sdk/scene/src/lib.rs:257`
- `advance_target_frame` — 推进指定 `target` 的图层帧。`edge/sdk/scene/src/lib.rs:273`
- `paint_strip` — 按条带绘制一帧。`edge/sdk/scene/src/lib.rs:284`
- `render_state` — 返回 active 与 revision。`edge/sdk/scene/src/lib.rs:236`
- `summary` — 返回 active、revision、taps 的 JSON。`edge/sdk/scene/src/lib.rs:240`
- `visual_snapshot` — 本地编辑器镜像，含图层与各包经 `STANDARD` 编码的数据。`edge/sdk/scene/src/lib.rs:245`
- `SceneConfiguration` — 显示配置，含 enabled、background、layers 三个字段。`edge/sdk/scene/src/lib.rs:103`
- `Layer` — 单图层，含 asset、x、y、scale 字段。`edge/sdk/scene/src/lib.rs:36`
- 单图层另含 `anchor`、`frame`、`play`、`loop`、`target` 字段。`edge/sdk/scene/src/lib.rs:47`
- `Rect` — 显示区域，含 x、y、w、h 四个 u16 字段。`edge/sdk/scene/src/lib.rs:28`
- `StoredConfiguration` — 快照记录，含 v、config、packs 三个字段。`edge/sdk/scene/src/lib.rs:113`
- `CONFIG_PATH` — 快照文件路径 runtime/device/display_scene.json。`edge/sdk/scene/src/lib.rs:85`
- `parse_pack` — 校验 ESP1 包并解析出 ESI1 或 ESR1 素材。`edge/sdk/scene/src/lib.rs:493`
- `sample` — 按锚点与帧取图层像素。`edge/sdk/scene/src/lib.rs:613`
- `blend` — 用 `mix` 闭包混合各通道。`edge/sdk/scene/src/lib.rs:623`
- `ESP1` — 资源包格式，魔数 ESP1。`plugins/docs/edge-scene.md:69`
- `ESI1` — 索引色素材格式，魔数 ESI1。`plugins/docs/edge-scene.md:81`
- 主入口函数是 `call`：接收原生 edge.scene 调用，转 JSON 后由 `dispatch` 按动作分发。`edge/sdk/scene/src/lib.rs:473`
- 数据流向一句话：原生调用 → `call` 转 JSON → `dispatch` 按动作分发 → 返回含 v/ok 的回复。`edge/sdk/scene/src/lib.rs:473`

## 核心机制

### 服务职责与协议

- 服务目标 `SERVICE_TARGET` 为 "edge.scene"，协议版本 `VERSION` 为 1。`edge/sdk/scene/src/protocol.rs:2`
- 11 个动作由 `ACTIONS` 列出：capabilities、config.read、config.apply、config.show、config.clear、state、pack.begin、pack.chunk、pack.commit、pack.abort、pack.remove。`edge/sdk/scene/src/protocol.rs:4`
- 默认容量：单包 `MAX_PACK` 4096 字节，缓存 `MAX_CACHE` 8192 字节，最多 `MAX_PACKS` 2 包，每包 `MAX_ASSETS` 4 素材，`MAX_LAYERS` 4 图层，`MAX_CHUNK` 256 字节上传块；产品可经 SceneLimits 选择预算，capabilities 按实际 limits 返回。`edge/sdk/scene/src/protocol.rs:12`
- 请求序列化后超过 `MAX_REQUEST`（1024 字节）时拒绝。`edge/sdk/scene/src/lib.rs:316`
- 回复序列化后超过 `MAX_REPLY`（4096 字节）时返回错误。`edge/sdk/scene/src/lib.rs:479`
- 请求参数 `v` 必须等于 `VERSION`，否则返回 `SCENE_VERSION`。`edge/sdk/scene/src/lib.rs:317`
- 按动作限定允许字段，多余字段返回 `invalid` 错误。`edge/sdk/scene/src/lib.rs:327`
- 未知动作返回 `invalid` 错误。`edge/sdk/scene/src/lib.rs:325`
- invalid() 返回的错误码为 `SCENE_ARGS`。`edge/sdk/scene/src/lib.rs:18`
- 经 `Tools.device(nodeId).Edge.execute` 调用 `edge.scene`，参数带 v:1，失败时抛错（文档说法）。`plugins/docs/edge-scene.md:10`
- `capabilities` 返回屏幕、区域、输入、格式、容量、缓存和持久化能力（文档说法）。`plugins/docs/edge-scene.md:20`
- `config.read` 返回 enabled、background、layers（文档说法）。`plugins/docs/edge-scene.md:21`
- `config.apply` 返回 configured、persistent、revision（文档说法）。`plugins/docs/edge-scene.md:22`
- `config.clear` 保存默认关闭配置并恢复系统 UI（文档说法）。`plugins/docs/edge-scene.md:24`
- `state` 返回本地 active、taps、revision 诊断状态（文档说法）。`plugins/docs/edge-scene.md:25`
- `capabilities` 返回屏幕尺寸与格式 RGB565_LE、本地输入、保留区、configuration.transient、动画 `maxFrames` 16、格式（含 `compressedAsset` ESR1、`paletteMax` 64）与按 SceneLimits 的容量上限。`edge/sdk/scene/src/lib.rs:331`
- `config.read` 返回当前 `SceneConfiguration`。`edge/sdk/scene/src/lib.rs:339`
- `state` 返回 active、taps、revision。`edge/sdk/scene/src/lib.rs:340`

### 配置与原子快照

- `SceneConfiguration` 含 enabled、background、layers 三个字段。`edge/sdk/scene/src/lib.rs:103`
- `SceneConfiguration` 默认关闭、背景 0、空图层。`edge/sdk/scene/src/lib.rs:109`
- 快照文件路径 `CONFIG_PATH` 为 runtime/device/display_scene.json。`edge/sdk/scene/src/lib.rs:85`
- 快照字节上限由 SceneLimits 的 `stored_bytes` 按 ((cache_bytes + 2) / 3) * 4 + MAX_REQUEST + 1024 计算（饱和加法），承接原 MAX_STORED_BYTES。`edge/sdk/scene/src/lib.rs:96`
- 快照记录 `StoredConfiguration` 含 v、config、packs 三个字段。`edge/sdk/scene/src/lib.rs:113`
- `persist` 只保存配置图层引用的包，未被引用的包不进快照。`edge/sdk/scene/src/lib.rs:217`
- `persist` 经 `writeBytesAtomically` 写快照，失败返回 `SCENE_STORAGE`。`edge/sdk/scene/src/lib.rs:231`
- `persist` 在未挂接存储时直接返回成功，不做持久化。`edge/sdk/scene/src/lib.rs:218`
- `config.apply` 先 validate 再 persist，成功后才 apply 并返回 configured、persistent、revision。`edge/sdk/scene/src/lib.rs:341`
- `config.clear` 用默认配置走同一保存路径。`edge/sdk/scene/src/lib.rs:341`
- 显示配置和引用的原始资源作为单个快照原子保存（文档说法）。`plugins/docs/edge-scene.md:32`
- 保存失败不改变当前配置（文档说法）。`plugins/docs/edge-scene.md:32`
- 设备重启恢复配置及资源（文档说法）。`plugins/docs/edge-scene.md:32`
- 动画帧和点击计数属于本次设备运行（文档说法）。`plugins/docs/edge-scene.md:32`
- 配置包在保存完成后可以关闭或卸载（文档说法）。`plugins/docs/edge-scene.md:32`
- 系统退出只停止当前显示，保存配置仍保留（文档说法）。`plugins/docs/edge-scene.md:32`
- `config.clear` 清除保存配置（文档说法；实际是保存一份默认关闭配置，快照文件仍存在，'清除'指配置内容恢复默认而非删除文件）。`plugins/docs/edge-scene.md:32`
- 设备的可用持久化空间不足时保存失败返回 `SCENE_STORAGE`（文档说法）。`plugins/docs/edge-scene.md:38`
- 禁用宿主编辑器对设备运行没有影响（README 说法）。`edge/sdk/scene/README.md:9`
- `with_storage` 在快照文件存在时读回并校验版本等于 `VERSION` 且包数不超过 `MAX_PACKS`。`edge/sdk/scene/src/lib.rs:200`
- 恢复时对每包做 `STANDARD` 解码，单包超过 `limits.pack_bytes` 或总量超过 `limits.cache_bytes` 时拒绝，并用 `parse_pack` 解析。`edge/sdk/scene/src/lib.rs:206`
- 恢复后经 `validate` 校验配置并经 `apply` 应用。`edge/sdk/scene/src/lib.rs:211`
- 测试断言保存失败时返回 `SCENE_STORAGE` 且存储内容与当前配置不变。`edge/sdk/scene/src/lib.rs:791`

### 资源上传

- `pack.begin` 在已有未完成上传时返回 `SCENE_BUSY`。`edge/sdk/scene/src/lib.rs:354`
- `pack.begin` 校验 packId 符合 id 规则。`edge/sdk/scene/src/lib.rs:356`
- 要求 `sha256` 为 64 位小写十六进制字符串。`edge/sdk/scene/src/lib.rs:362`
- 要求包大小在 5..=`limits.pack_bytes` 字节，否则返回 `SCENE_LIMIT`。`edge/sdk/scene/src/lib.rs:367`
- 拒绝已被应用配置引用的包（即使当前未启用显示），返回 `SCENE_IN_USE`。`edge/sdk/scene/src/lib.rs:370`
- 在已用加新包超过 `limits.cache_bytes` 或包数已满时返回 `SCENE_LIMIT`。`edge/sdk/scene/src/lib.rs:379`
- 上传句柄由 `Uuid::new_v4` 生成。`edge/sdk/scene/src/lib.rs:387`
- 返回上传句柄 `upload` 与 `chunkBytes` `MAX_CHUNK`。`edge/sdk/scene/src/lib.rs:395`
- `pack.chunk`、`pack.commit`、`pack.abort` 共用入口，先校验存在未完成上传且句柄匹配。`edge/sdk/scene/src/lib.rs:401`
- `pack.abort` 放弃未完成上传并返回空对象。`edge/sdk/scene/src/lib.rs:405`
- 要求 `data` 经 `STANDARD` 解码后为 1..256 字节，文本超过 344 字符时拒绝。`edge/sdk/scene/src/lib.rs:411`
- 要求 `offset` 等于已收字节数，否则返回 `SCENE_OFFSET`。`edge/sdk/scene/src/lib.rs:429`
- 对已收过的相同数据返回当前 `offset`，不重复写入。`edge/sdk/scene/src/lib.rs:421`
- 在已收长度不等于声明长度时返回 `SCENE_OFFSET`。`edge/sdk/scene/src/lib.rs:435`
- 比对 SHA-256，不符返回 `SCENE_HASH`。`edge/sdk/scene/src/lib.rs:440`
- 用 `parse_pack` 校验格式后把包发布进缓存。`edge/sdk/scene/src/lib.rs:446`
- 成功后把 `revision` 加一。`edge/sdk/scene/src/lib.rs:456`
- `pack.remove` 拒绝删除正被保存配置引用的包，返回 `SCENE_IN_USE`。`edge/sdk/scene/src/lib.rs:461`
- `pack.remove` 删除不存在的包时返回 `SCENE_RESOURCE`。`edge/sdk/scene/src/lib.rs:464`
- `pack.begin` 返回 upload、chunkBytes（文档说法）。`plugins/docs/edge-scene.md:26`
- `pack.chunk` 返回当前 offset，data 为标准 base64（文档说法）。`plugins/docs/edge-scene.md:27`
- `pack.commit` 校验长度、SHA-256 和格式后发布缓存资源（文档说法）。`plugins/docs/edge-scene.md:28`
- `pack.abort` 放弃未完成上传（文档说法）。`plugins/docs/edge-scene.md:29`
- `pack.remove` 删除未被保存配置引用的资源（文档说法）。`plugins/docs/edge-scene.md:30`
- 测试断言错误的 SHA-256 返回 `SCENE_HASH`。`edge/sdk/scene/src/lib.rs:804`

### 坐标、锚点、叠加与动画

- `rect` 使用屏幕绝对逻辑坐标，原点左上，x 向右、y 向下，宽高为像素数（文档说法）。`plugins/docs/edge-scene.md:42`
- `rect` 必须完整位于屏幕内，y>=24 且宽高非零（文档说法）。`plugins/docs/edge-scene.md:43`
- 每层 x、y 是区域局部坐标、有符号 16 位整数，可部分位于区域外，显示时裁剪（文档说法）。`plugins/docs/edge-scene.md:44`
- `anchor` 默认 tl，center 为中心锚点，bc 为底边中心锚点（文档说法）。`plugins/docs/edge-scene.md:45`
- `anchor` 换算：tl 左上为 (x,y)，center 左上为 (x-floor(W/2),y-floor(H/2))，bc 左上为 (x-floor(W/2),y-H)（文档说法）。`plugins/docs/edge-scene.md:47`
- `scale` 默认 1，最近邻整数缩放，asset 为 packId:assetId（文档说法）。`plugins/docs/edge-scene.md:50`
- `background` 是 0–65535 的 RGB565 整数，默认黑色，填满显示区域（文档说法）。`plugins/docs/edge-scene.md:51`
- 图片背景放在 layers 首层，后续宠物、道具按数组顺序从后到前叠加（文档说法）。`plugins/docs/edge-scene.md:52`
- alpha 为 straight alpha，0 完全透明、255 不透明（文档说法）。`plugins/docs/edge-scene.md:53`
- 各 RGB565 通道按 floor((foreground*alpha + background*(255-alpha) + 127)/255) 混合（文档说法）。`plugins/docs/edge-scene.md:54`
- `frame` 默认 0 且须为素材内有效帧，`play` 默认 false，`loop` 默认 true（文档说法）。`plugins/docs/edge-scene.md:55`
- 播放从 `frame` 开始，按素材 `frameMs` 推进，循环时取模，不循环时停在最后一帧（文档说法）。`plugins/docs/edge-scene.md:56`
- 每次 `config.apply` 或 `config.show` 都按新配置重新开始当前动画（文档说法）。`plugins/docs/edge-scene.md:57`
- 绘制条带在整帧开始冻结时间戳，避免同一帧不同条带使用不同动画帧（文档说法）。`plugins/docs/edge-scene.md:58`
- 本地动画不依赖 Core 每帧 RPC（文档说法）。`plugins/docs/edge-scene.md:59`
- 图层变更不一定等到正在绘制的帧结束才生效（文档说法）。`plugins/docs/edge-scene.md:59`
- `validate` 要求 scale 在 1..=8、anchor 为 tl、center、bc 之一、frame 小于素材帧数、target 符合 id 规则。`edge/sdk/scene/src/lib.rs:142`
- `apply` 把 active 置为 config.enabled，并同步 layers、background、config 与 started。`edge/sdk/scene/src/lib.rs:149`
- `taps` 清零，`revision` 加一。`edge/sdk/scene/src/lib.rs:155`
- `origin` 按 anchor 计算图层左上角：center 减半宽高的一半，bc 减半宽、高全减，默认取 x、y。`edge/sdk/scene/src/lib.rs:582`
- `frame` 在播放时按 `elapsed` 除以 `a.ms` 推进帧，循环取模，不循环停在最后一帧。`edge/sdk/scene/src/lib.rs:591`
- `sample` 经 `decode_row` 取行后按最近邻查调色板：坐标除以 `scale`。`edge/sdk/scene/src/lib.rs:613`、`edge/sdk/scene/src/lib.rs:620`
- `blend` 用 `mix` 闭包按 (f*a + b*(255-a) + 127)/255 混合各通道。`edge/sdk/scene/src/lib.rs:623`

### 二进制素材格式

- 包里没有 ZIP、外部图片解码器、路径、脚本、下载 URL 或可执行代码（文档说法）。`plugins/docs/edge-scene.md:63`
- 包里只存索引色素材，多字节整数均小端，禁止尾随垃圾／截断（文档说法）。`plugins/docs/edge-scene.md:64`
- `ESP1` 包以魔数 ESP1 开头，assetCount 为 1..4（文档说法）。`plugins/docs/edge-scene.md:69`
- `ESP1` 包每素材含 idLength 1..24、ASCII assetId、u16 LE assetLength 与精确长度的 ESI1 或设备声明支持的 ESR1 素材（文档说法）。`plugins/docs/edge-scene.md:72`
- `ESP1` 包内 assetId 不能重名（文档说法）。`plugins/docs/edge-scene.md:73`
- `ESI1` 素材以魔数 ESI1 开头，宽高 1..96、帧数 1..16、调色板数 1..16、frameMs 50..2000（文档说法）。`plugins/docs/edge-scene.md:81`
- `ESI1` 调色板每项为 u16 LE RGB565 颜色加 u8 straight alpha，像素为 frameCount*width*height 个 u8 调色板索引（文档说法）。`plugins/docs/edge-scene.md:86`
- 每帧按行存放，先上后下、先左后右，每个索引必须小于 paletteCount（文档说法）。`plugins/docs/edge-scene.md:93`
- 所有帧共用同一调色板、尺寸和帧间隔（文档说法）。`plugins/docs/edge-scene.md:94`
- SHA-256 覆盖整个 `ESP1` 包，包括头与 ID（文档说法）。`plugins/docs/edge-scene.md:94`
- 要求包以 `ESP1` 魔数开头。`edge/sdk/scene/src/lib.rs:502`
- 要求素材数在 1..=`MAX_ASSETS`。`edge/sdk/scene/src/lib.rs:505`
- 要求包内素材 ID 符合 `id` 规则且不重名。`edge/sdk/scene/src/lib.rs:514`
- 要求素材以 `ESI1` 或 `ESR1` 魔数开头且长度至少 10 字节。`edge/sdk/scene/src/lib.rs:521`
- 要求素材宽高在 1..96、帧数在 1..16、调色板数 `ESI1` 在 1..16 而 `ESR1` 在 1..64、帧间隔 `ms` 在 50..2000。`edge/sdk/scene/src/lib.rs:521`、`edge/sdk/scene/src/lib.rs:528`
- ESI1 要求素材长度精确等于头加调色板加像素数且每个像素索引小于调色板总数 `p`；ESR1 要求行偏移表与每行运行段恰好覆盖宽度且索引小于 `p`。`edge/sdk/scene/src/lib.rs:542`
- 在解析结束位置不等于包长时拒绝尾随垃圾。`edge/sdk/scene/src/lib.rs:577`

### 本地输入与集成

- 有 target 的图层按从前到后进行命中测试，透明像素不响应（文档说法）。`plugins/docs/edge-scene.md:109`
- `SceneService.touch` 返回本地 target，系统退出拥有本地优先级（文档说法）。`plugins/docs/edge-scene.md:109`
- 设备应用使用 `SceneService::new(width, height, reserved_top, touch).with_storage(storage)`，把原生 `edge.scene` Call 接到 `SceneService.call`，把显示条带接到 `paint_strip`（文档说法）。`plugins/docs/edge-scene.md:111`
- 当前 ESP32 和模拟器使用 320×240 屏幕与 24 像素系统栏（文档说法）。`plugins/docs/edge-scene.md:111`
- 其他设备可以采用自己的显示协议（文档说法）。`plugins/docs/edge-scene.md:111`
- `com.operit.edge_pixel_pet` 提供 inspect、apply_configuration、clear_configuration，用于配置这个原生服务（文档说法）。`plugins/docs/edge-scene.md:113`
- `touch` 在未启用触摸时返回 None。`edge/sdk/scene/src/lib.rs:258`
- `touch` 只在场景激活且坐标落在 rect 内才做命中测试。`edge/sdk/scene/src/lib.rs:262`
- 命中测试按 `layers` 从前到后进行，`alpha` 为 0 的像素不响应。`edge/sdk/scene/src/lib.rs:264`
- 命中目标时 `taps` 加一。`edge/sdk/scene/src/lib.rs:270`
- `advance_target_frame` 在未激活时直接返回。`edge/sdk/scene/src/lib.rs:275`
- 把指定 `target` 的图层 `frame` 加一对帧数取模，并把 `play` 置 false。`edge/sdk/scene/src/lib.rs:279`
- `paint_strip` 在未激活或缓冲区长度不符时直接返回。`edge/sdk/scene/src/lib.rs:286`
- `paint_strip` 先以 `background` 填满条带行，再按图层顺序经 `blend` 叠加。`edge/sdk/scene/src/lib.rs:284`、`edge/sdk/scene/src/lib.rs:311`
- 像素以 `to_le_bytes` 小端写入缓冲区。`edge/sdk/scene/src/lib.rs:293`
- `system_exit` 把 active 置 false 并把 revision 加一。`edge/sdk/scene/src/lib.rs:252`
- 测试断言恢复后 touch(4,6) 返回 pet。`edge/sdk/scene/src/lib.rs:776`
- 测试断言 system_exit 后 active 为 false 且 revision 加一。`edge/sdk/scene/src/lib.rs:779`

## 关键符号

- `SERVICE_TARGET`：服务目标 "edge.scene"。`edge/sdk/scene/src/protocol.rs:2`
- `VERSION`：协议版本 1。`edge/sdk/scene/src/protocol.rs:3`
- `ACTIONS`：11 个动作的常量数组。`edge/sdk/scene/src/protocol.rs:4`
- `MAX_REQUEST`：请求上限 1024 字节。`edge/sdk/scene/src/protocol.rs:8`
- `MAX_REPLY`：响应上限 4096 字节。`edge/sdk/scene/src/protocol.rs:9`
- `MAX_PACK`：默认单包预算 4096 字节。`edge/sdk/scene/src/protocol.rs:10`
- `MAX_CACHE`：默认缓存预算 8192 字节。`edge/sdk/scene/src/protocol.rs:11`
- `MAX_PACKS`：最多 2 包。`edge/sdk/scene/src/protocol.rs:12`
- `MAX_ASSETS`：每包最多 4 素材。`edge/sdk/scene/src/protocol.rs:13`
- `MAX_LAYERS`：最多 4 图层。`edge/sdk/scene/src/protocol.rs:14`
- `MAX_CHUNK`：上传块 256 字节。`edge/sdk/scene/src/protocol.rs:15`
- `Rect`：显示区域，x、y、w、h 四个 u16 字段。`edge/sdk/scene/src/lib.rs:28`
- `Layer`：单图层，含 asset、x、y、scale 字段。`edge/sdk/scene/src/lib.rs:36`
- 单图层另含 `anchor`、`frame`、`play`、`loop`、`target` 字段。`edge/sdk/scene/src/lib.rs:47`
- `SceneConfiguration`：显示配置，含 enabled、background、layers 三个字段。`edge/sdk/scene/src/lib.rs:103`
- `StoredConfiguration`：快照记录，含 v、config、packs 三个字段。`edge/sdk/scene/src/lib.rs:113`
- `CONFIG_PATH`：快照文件路径 runtime/device/display_scene.json。`edge/sdk/scene/src/lib.rs:85`
- SceneLimits 的 `stored_bytes`：按 `cache_bytes` 计算快照字节上限，承接原 MAX_STORED_BYTES。`edge/sdk/scene/src/lib.rs:96`
- `SceneService`：设备原生显示服务。`edge/sdk/scene/src/lib.rs:164`
- SceneService 的 `new`：构造服务，要求 width 大于 0 且 height 大于 reserved_top。`edge/sdk/scene/src/lib.rs:173`
- `with_storage`：挂接存储并从快照恢复配置与资源。`edge/sdk/scene/src/lib.rs:195`
- `persist`：把配置与引用资源写成一次原子快照。`edge/sdk/scene/src/lib.rs:217`
- `validate`：校验图层数、scale、anchor、frame 与 target。`edge/sdk/scene/src/lib.rs:138`
- `render_state`：返回 active 与 revision。`edge/sdk/scene/src/lib.rs:236`
- `summary`：返回 active、revision、taps 的 JSON。`edge/sdk/scene/src/lib.rs:240`
- `visual_snapshot`：本地编辑器镜像。`edge/sdk/scene/src/lib.rs:245`
- `system_exit`：停止当前显示，不动保存的配置。`edge/sdk/scene/src/lib.rs:252`
- `touch`：本地触摸命中测试。`edge/sdk/scene/src/lib.rs:257`
- `advance_target_frame`：推进指定 `target` 的图层帧。`edge/sdk/scene/src/lib.rs:273`
- `paint_strip`：按条带绘制一帧。`edge/sdk/scene/src/lib.rs:284`
- `tick`：返回 `now()` 的毫秒值（截断为 `u32`），供 paint_strip 的 `tick` 参数使用。`edge/sdk/scene/src/lib.rs:314`
- `dispatch`：按动作分发并校验参数与容量。`edge/sdk/scene/src/lib.rs:315`
- `call`：原生调用主入口。`edge/sdk/scene/src/lib.rs:473`
- `parse_pack`：校验 ESP1 包并解析出 ESI1 或 ESR1 素材。`edge/sdk/scene/src/lib.rs:493`
- `sample`：按锚点与帧取图层像素。`edge/sdk/scene/src/lib.rs:613`
- `blend`：按 straight alpha 混合 RGB565 各通道。`edge/sdk/scene/src/lib.rs:623`
- `ESP1`：资源包格式。`plugins/docs/edge-scene.md:69`
- `ESI1`：索引色素材格式。`plugins/docs/edge-scene.md:81`
- `com.operit.edge_pixel_pet`：配置该原生服务的包，提供 inspect、apply_configuration、clear_configuration（文档说法）。`plugins/docs/edge-scene.md:113`

## 调用链

1. 设备应用用 SceneService 的 `new`(width, height, reserved_top, touch) 构造服务。`edge/sdk/scene/src/lib.rs:173`
2. `with_storage` 挂接 `RuntimeStorageHost`，快照文件存在时读回并校验版本与包数，恢复配置与资源。`edge/sdk/scene/src/lib.rs:195`
3. `call` 把 CoreValue 转 JSON 后经 `dispatch` 按动作分发。`edge/sdk/scene/src/lib.rs:473`
4. `capabilities` 返回屏幕、格式、容量与缓存能力。`edge/sdk/scene/src/lib.rs:331`
5. `config.read` 返回当前 `SceneConfiguration`。`edge/sdk/scene/src/lib.rs:339`
6. pack.begin 返回上传句柄 `upload` 与 `chunkBytes` `MAX_CHUNK`。`edge/sdk/scene/src/lib.rs:395`
7. pack.chunk 要求 `offset` 等于已收字节数，分块上传数据。`edge/sdk/scene/src/lib.rs:429`
8. 比对 SHA-256，不符返回 `SCENE_HASH`。`edge/sdk/scene/src/lib.rs:440`
9. 用 `parse_pack` 校验格式后把包发布进缓存。`edge/sdk/scene/src/lib.rs:446`
10. `config.apply` 先 validate 再 persist，成功后才 apply 并返回 configured、persistent、revision。`edge/sdk/scene/src/lib.rs:346`
11. `paint_strip` 先以 `background` 填满条带行，再按图层顺序经 `blend` 叠加。`edge/sdk/scene/src/lib.rs:284`、`edge/sdk/scene/src/lib.rs:311`
12. 像素以 `to_le_bytes` 小端写入缓冲区。`edge/sdk/scene/src/lib.rs:293`
13. 命中测试按 `layers` 从前到后进行，`alpha` 为 0 的像素不响应。`edge/sdk/scene/src/lib.rs:264`
14. 命中目标时 `taps` 加一。`edge/sdk/scene/src/lib.rs:270`
15. 把指定 `target` 的图层 `frame` 加一对帧数取模，并把 `play` 置 false。`edge/sdk/scene/src/lib.rs:279`
16. `system_exit` 把 active 置 false 并把 revision 加一。`edge/sdk/scene/src/lib.rs:252`
17. `config.clear` 用默认配置走同一保存路径。`edge/sdk/scene/src/lib.rs:342`
18. 设备重启后 `with_storage` 再次读回快照，恢复配置与资源。`edge/sdk/scene/src/lib.rs:195`

## 来源

- `edge/sdk/scene/README.md`
- `edge/sdk/scene/src/lib.rs`
- `edge/sdk/scene/src/protocol.rs`
- `plugins/docs/edge-scene.md`
- 四份 seed 文件现为 README 29 行、lib.rs 813 行、protocol.rs 15 行、文档 113 行。
- 单元测试命令为 `cargo test --manifest-path edge/sdk/scene/Cargo.toml --lib`。`edge/sdk/scene/README.md:28`
- 否定性结论核验方法（2026-11-12，基线 364d1d594）：对四份 seed 文件执行 `grep -rni "http"`，零命中，四份 seed 文件中无 HTTP 引用、无下载地址；文档称包里没有下载 URL。`plugins/docs/edge-scene.md:63`
- `com.operit.edge_pixel_pet` 只出现在文档中：对两份代码文件与 README 执行 `grep -rn "com.operit.edge_pixel_pet"` 零命中，仅文档命中。`plugins/docs/edge-scene.md:113`
- 本页 4 份 seed 文件已全部读完，无未读文件。
- 文档提到的调用示例只按文档说法写入，未在代码 seed 中验证。`plugins/docs/edge-scene.md:10`
- `com.operit.edge_pixel_pet` 只按文档说法写入，未在代码 seed 中验证。`plugins/docs/edge-scene.md:113`
- 320×240 屏幕与 24 像素系统栏的表述只针对当前 ESP32 和模拟器，其他设备可以采用自己的显示协议；服务本身为设备侧原生 Rust 实现，不区分 Host，故 platforms 标 [all]。`plugins/docs/edge-scene.md:111`
- 正文中标（文档说法）的断言只来自文档或 README，本页代码 seed 未验证对应实现；标（README 说法）的断言只来自 README。`edge/sdk/scene/README.md:9`
