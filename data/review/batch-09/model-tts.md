---
title: TTS 供应商目录
module: model
platforms: [all]
sources: 11
date: 2026-11-11
---

## 概述

- TTS 供应商目录是 Rust Core 内的一张静态表，集中保存每个 TTS 供应商的默认 endpoint、默认模型、默认音频格式、请求模板、鉴权头、响应管道与在线音色查询定义。`TtsCatalog`（core/crates/foundation/model/src/TtsCatalog.rs:10）
- TTS 设置界面读取的供应商目录来自 Rust 的 `TtsCatalog`，条目含供应商、请求模板、鉴权头、音频格式、响应管道和音色列表操作。(core/crates/runtime/application/src/data/preferences/TtsConfigManager.rs:118)
- 新增目录项会出现在 Flutter 的“新建 TTS 供应商”选项中。(apps/flutter/app/lib/ui/features/settings/tts/TtsProviderWorkspace.dart:1451)
- 本页展开的七家为通义千问、Cartesia、Speechify、Inworld、Hume Octave、Rime 与 ElevenLabs，七家均在代码目录中，ElevenLabs 行与通义千问等行同列于同一张目录表。(core/crates/foundation/model/src/TtsCatalog.rs:23)
- ElevenLabs 使用 `eleven_multilingual_v2`，提供预置音色和在线音色查询。(core/crates/foundation/model/src/TtsCatalog.rs:23)
- 代码目录共 25 行供应商行，本页展开的七家之外另有其他供应商行。(core/crates/foundation/model/src/TtsCatalog.rs:12)
- SYSTEM_TTS、HTTP_TTS、LOCAL_MODEL 三行没有默认 endpoint 与默认模型。(core/crates/foundation/model/src/TtsCatalog.rs:13)
- 模型侧的通用目录见 [[model-catalog|模型目录与模型识别]]。

## AI 速览

- TtsCatalog 的 `providers` — 解析全部目录行并返回供应商条目列表。(core/crates/foundation/model/src/TtsCatalog.rs:56)
- TtsCatalog 的 `provider` — 按类型 ID 忽略大小写取单个供应商条目，找不到返回错误。(core/crates/foundation/model/src/TtsCatalog.rs:49)
- TtsCatalog 的 `voicesForProvider` — 返回指定供应商的预置音色列表。(core/crates/foundation/model/src/TtsCatalog.rs:61)
- `TTS_CATALOG_PROVIDER_ROWS` — 供应商目录常量，共 25 行。(core/crates/foundation/model/src/TtsCatalog.rs:12)
- `TTS_CATALOG_VOICE_ROWS` — 预置音色表常量，位于 collects/TtsCatalog.rs。(core/crates/foundation/model/collects/TtsCatalog.rs:1)
- VoiceServiceFactory 的 `createVoiceService` — 按供应商类型创建语音服务。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:13)
- `HttpVoiceProvider` — 非系统、非本地模型供应商的语音服务实现，由工厂创建。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:30)
- 数据流向：`TtsCatalog` 提供供应商条目，工厂按类型创建服务。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:30)
- 合成请求和音色查询通过 Host HTTP 接口（`defaultHttpHost` 的 `executeHttpRequest`）执行。(core/crates/provider/services/src/tts/HttpVoiceProvider.rs:554)

## 核心机制

### 目录格式

- 供应商目录行以 `|` 分隔为 11 个字段，字段不足返回错误。(core/crates/foundation/model/src/TtsCatalog.rs:92)
- 供应商操作行以 `^` 分隔为 12 个字段，只接受 `list_voices` 操作类型。(core/crates/foundation/model/src/TtsCatalog.rs:137)
- `list_voices` 操作的 handlerId 固定为 `http_json`。(core/crates/foundation/model/src/TtsCatalog.rs:141)(core/crates/foundation/model/src/TtsCatalog.rs:148)
- 预置音色行以 `|` 分隔为 5 个字段。(core/crates/foundation/model/src/TtsCatalog.rs:195)
- 音色行模型非空时用行内模型，否则用传入的 `providerModel` 参数。(core/crates/foundation/model/src/TtsCatalog.rs:208)

### 七家供应商

- QWEN_TTS 通义千问：默认模型 `qwen3-tts-flash`，默认音频格式 wav，鉴权头 Authorization: Bearer {apiKey}。(core/crates/foundation/model/src/TtsCatalog.rs:31)
- QWEN_TTS 默认响应管道为 parse_json → pick $.output.audio.url → http_get，请求模板不含 `{speed}`。(core/crates/foundation/model/src/TtsCatalog.rs:31)
- QWEN_TTS 没有 `list_voices` 操作，其供应商行第 11 字段为空。(core/crates/foundation/model/src/TtsCatalog.rs:31)
- QWEN_TTS 预置音色为 Cherry、Serena、Ethan、Chelsie，共 4 行。(core/crates/foundation/model/collects/TtsCatalog.rs:131)
- CARTESIA_TTS：默认模型 `sonic-3.6`，默认音频格式 mp3，鉴权头 Authorization: Bearer {apiKey}，另有固定头 Cartesia-Version: 2026-08-14。(core/crates/foundation/model/src/TtsCatalog.rs:32)
- CARTESIA_TTS 请求模板在 generation_config.speed 写入 `{speed}`，默认响应管道为空数组。(core/crates/foundation/model/src/TtsCatalog.rs:32)
- CARTESIA_TTS 在线音色查询为 GET `/voices?limit=100`，每页取 100 条。(core/crates/foundation/model/src/TtsCatalog.rs:32)
- CARTESIA_TTS 预置音色仅 Skylar 一行。(core/crates/foundation/model/collects/TtsCatalog.rs:135)
- SPEECHIFY_TTS：默认模型 `simba-3.0`，默认音频格式 mp3，鉴权头 Authorization: Bearer {apiKey}。(core/crates/foundation/model/src/TtsCatalog.rs:33)
- SPEECHIFY_TTS 默认响应管道为 parse_json → pick $.audio_data → base64_decode，请求模板不含 `{speed}`。(core/crates/foundation/model/src/TtsCatalog.rs:33)
- SPEECHIFY_TTS 在线音色查询为 GET `/v1/voices?limit=200`，每页取 200 条。(core/crates/foundation/model/src/TtsCatalog.rs:33)
- SPEECHIFY_TTS 在预置音色表中零行。(core/crates/foundation/model/collects/TtsCatalog.rs:1)
- Speechify 无预置音色行，音色来源为在线音色列表。(core/crates/foundation/model/src/TtsCatalog.rs:33)
- INWORLD_TTS：默认模型 `inworld-tts-2`，默认音频格式 mp3，鉴权头 Authorization: Basic {apiKey}。(core/crates/foundation/model/src/TtsCatalog.rs:34)
- INWORLD_TTS 默认响应管道为 parse_json → pick $.audioContent → base64_decode，请求模板在 audioConfig.speakingRate 写入 `{speed}`。(core/crates/foundation/model/src/TtsCatalog.rs:34)
- INWORLD_TTS 在线音色查询为 GET `/voices/v1/voices?pageSize=2000`，每页取 2000 条。(core/crates/foundation/model/src/TtsCatalog.rs:34)
- INWORLD_TTS 预置音色为 Ashley、Dennis、Alex，共 3 行。(core/crates/foundation/model/collects/TtsCatalog.rs:136)
- HUME_TTS：默认模型 `2`，默认音频格式 mp3，鉴权头 X-Hume-Api-Key: {apiKey}。(core/crates/foundation/model/src/TtsCatalog.rs:35)
- HUME_TTS 请求模板在 utterances 的 voice.provider 写入 `HUME_AI`，并在 `speed` 写入 `{speed}`；默认响应管道为空数组。(core/crates/foundation/model/src/TtsCatalog.rs:35)
- HUME_TTS 在线音色查询为 GET `/v0/tts/voices?provider=HUME_AI&page_size=100`，每页取 100 条。(core/crates/foundation/model/src/TtsCatalog.rs:35)
- HUME_TTS 在预置音色表中零行。(core/crates/foundation/model/collects/TtsCatalog.rs:1)
- Hume 无预置音色行，音色来源为在线共享音色列表，查询固定 `provider=HUME_AI`。(core/crates/foundation/model/src/TtsCatalog.rs:35)
- RIME_TTS：默认模型 `coda`，默认音频格式 mp3，鉴权头 Authorization: Bearer {apiKey}，另有固定头 Accept: audio/mpeg。(core/crates/foundation/model/src/TtsCatalog.rs:36)
- RIME_TTS 请求模板不含 `{speed}`，默认响应管道为空数组，没有 `list_voices` 操作。(core/crates/foundation/model/src/TtsCatalog.rs:36)
- RIME_TTS 预置音色为 astra（模型 coda）与 cove（模型 mistv3），共 2 行。(core/crates/foundation/model/collects/TtsCatalog.rs:139)
- ELEVENLABS_TTS：默认模型 `eleven_multilingual_v2`，默认音频格式 `mp3_44100_128`，鉴权头 xi-api-key: {apiKey}。(core/crates/foundation/model/src/TtsCatalog.rs:23)
- ELEVENLABS_TTS 请求模板在 voice_settings.speed 写入 `{speed}`，默认响应管道为空数组。(core/crates/foundation/model/src/TtsCatalog.rs:23)
- ELEVENLABS_TTS 在线音色查询为 GET `/v2/voices?page_size=100`，每页取 100 条。(core/crates/foundation/model/src/TtsCatalog.rs:23)
- ELEVENLABS_TTS 预置音色为 Rachel、Bella、Antoni、Elli、Josh、Arnold、Adam、Sam，共 8 行。(core/crates/foundation/model/collects/TtsCatalog.rs:50)

### 速度参数与音频管道

- Cartesia、Inworld、Hume 和 ElevenLabs 的模板包含服务端速度参数，通义千问、Speechify 和 Rime 的预设不声明此参数。(core/crates/provider/services/src/tts/HttpVoiceProviderTests.rs:82)
- Cartesia、Hume、Rime、ElevenLabs 直接返回音频字节。(core/crates/provider/services/src/tts/HttpVoiceProviderTests.rs:221)

### 使用约束与目录未声明事项

- 通义千问默认连接北京地域，选择其他地域时 API Key 与 endpoint 必须对应。(core/crates/foundation/model/src/TtsCatalog.rs:31)
- QWEN_TTS 供应商行只有一个 endpoint，没有地域字段。(core/crates/foundation/model/src/TtsCatalog.rs:31)
- Speechify 的 `simba-3.0` 支持英语、德语、西班牙语、法语、意大利语和葡萄牙语。(core/crates/foundation/model/src/TtsCatalog.rs:33)
- 在线音色查询只发出一次请求、只读取一页，需要列表之外的音色时直接填写控制台中的 ID。(core/crates/provider/services/src/tts/TtsVoiceListFetcher.rs:27)
- 通义千问下载音频的 `http_get` 步骤不携带百炼鉴权头，其 headers 为空。(core/crates/provider/services/src/tts/HttpVoiceProviderTests.rs:268)

### 目录之外的行

- KOKORO_TTS 默认模型为 kokoro，默认音频格式为 mp3，默认 endpoint 为 http://localhost:8880/v1/audio/speech。(core/crates/foundation/model/src/TtsCatalog.rs:37)
- 目录另有 OpenAI 兼容、MiniMax 等行，本页不展开。(core/crates/foundation/model/src/TtsCatalog.rs:12)

## 关键符号

- `TtsCatalog` — 无字段结构体，供应商目录的唯一入口。(core/crates/foundation/model/src/TtsCatalog.rs:10)
- TtsCatalog 的 `providers` — 解析全部目录行并返回供应商条目列表。(core/crates/foundation/model/src/TtsCatalog.rs:56)
- TtsCatalog 的 `provider` — 按类型 ID 忽略大小写取单个供应商条目。(core/crates/foundation/model/src/TtsCatalog.rs:49)
- TtsCatalog 的 `voicesForProvider` — 返回指定供应商的预置音色列表。(core/crates/foundation/model/src/TtsCatalog.rs:61)
- `TtsProviderCatalogEntry` — 单个供应商条目的解析结果。(core/crates/foundation/model/src/TtsConfig.rs:84)
- `parseProviderRow` — 把一行目录文本解析为供应商条目，字段不足 11 个时返回错误。(core/crates/foundation/model/src/TtsCatalog.rs:90)
- `parseOperation` — 把操作文本解析为供应商操作定义，只接受 `list_voices`。(core/crates/foundation/model/src/TtsCatalog.rs:135)(core/crates/foundation/model/src/TtsCatalog.rs:141)
- `parseVoiceRow` — 把一行预置音色文本解析为音色行，字段不足 5 个时返回错误。(core/crates/foundation/model/src/TtsCatalog.rs:193)
- `catalogModel` — 音色行模型非空时用行内模型，否则用传入的 `providerModel` 参数。(core/crates/foundation/model/src/TtsCatalog.rs:208)
- VoiceServiceFactory 的 `createVoiceService` — 按供应商类型创建语音服务。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:13)
- `HttpVoiceProvider` — 非系统、非本地模型供应商的语音服务实现。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:30)
- `SystemVoiceProvider` — SYSTEM_TTS 的语音服务实现。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:23)

## 调用链

1. TTS 设置界面读取的供应商目录来自 Rust 的 `TtsCatalog`，条目含供应商、请求模板、鉴权头、音频格式、响应管道和音色列表操作。(core/crates/runtime/application/src/data/preferences/TtsConfigManager.rs:118)
2. TtsCatalog 的 `providers` 解析全部目录行并返回供应商条目列表。(core/crates/foundation/model/src/TtsCatalog.rs:56)
3. TtsCatalog 的 `provider` 按类型 ID 忽略大小写取单个供应商条目。(core/crates/foundation/model/src/TtsCatalog.rs:49)
4. VoiceServiceFactory 的 `createVoiceService` 按供应商类型分发。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:13)
5. SYSTEM_TTS 从上下文取 `TtsSynthesisHost`，缺失时返回错误。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:22)
6. 取到的 `TtsSynthesisHost` 用于创建 `SystemVoiceProvider`。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:23)
7. LOCAL_MODEL 返回错误，要求由 runtime local model service 创建。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:25)
8. 其余供应商类型先经 TtsCatalog 的 `provider` 校验，再创建 `HttpVoiceProvider`。(core/crates/provider/services/src/tts/VoiceServiceFactory.rs:29)
9. 合成请求和音色查询通过 Host HTTP 接口（`defaultHttpHost` 的 `executeHttpRequest`）执行。(core/crates/provider/services/src/tts/HttpVoiceProvider.rs:554)
10. 在线音色查询走 `list_voices` 操作，handlerId 固定为 `http_json`。(core/crates/foundation/model/src/TtsCatalog.rs:141)(core/crates/foundation/model/src/TtsCatalog.rs:148)

## 来源

- `core/crates/foundation/model/src/TtsCatalog.rs`（215 行）：供应商目录常量 `TTS_CATALOG_PROVIDER_ROWS` 与解析函数，七家供应商的默认模型、音频格式、请求模板、鉴权头、响应管道与 `list_voices` 定义均出自此文件。
- `core/crates/foundation/model/collects/TtsCatalog.rs`（168 行）：预置音色表常量 `TTS_CATALOG_VOICE_ROWS`，由 `TtsCatalog.rs` 第 1–2 行以 `#[path]` 引入；七家供应商的预置音色行数与音色名均出自此文件。
- `core/crates/foundation/model/src/TtsConfig.rs`（184 行）：供应商条目 `TtsProviderCatalogEntry` 的字段定义（请求模板、鉴权头、响应管道、操作列表）。
- `core/crates/provider/services/src/tts/VoiceServiceFactory.rs`（34 行）：按供应商类型创建语音服务的工厂，SYSTEM_TTS、LOCAL_MODEL 与其余类型的分发逻辑均出自此文件。
- `core/crates/provider/services/src/tts/HttpVoiceProvider.rs`（685 行）：HTTP 合成请求经 `defaultHttpHost` 执行，响应管道（含 `http_get` 下载步骤只带步骤自身 headers）在此实现。
- `core/crates/provider/services/src/tts/TtsVoiceListFetcher.rs`（354 行）：在线音色查询只发出一次 `list_voices` 请求并解析返回列表，不做分页续查。
- `core/crates/provider/services/src/tts/HttpVoiceProviderTests.rs`（269 行）：生产模板的速度路径、二进制音频直返与通义千问下载步骤 headers 为空的测试证据。
- `core/crates/provider/services/src/tts/TtsVoiceListFetcherTests.rs`（135 行）：在线音色查询的 JSON 路径、配置模型保留、查询路由与鉴权测试。
- `core/crates/runtime/application/src/data/preferences/TtsConfigManager.rs`（950 行）：`getProviderCatalogEntries` 返回 `TtsCatalog::providers()`，是设置界面目录的来源。
- `apps/flutter/app/lib/ui/features/settings/tts/TtsSettingsPanel.dart`（384 行）：TTS 设置面板加载供应商目录条目并打开新建供应商工作区。
- `apps/flutter/app/lib/ui/features/settings/tts/TtsProviderWorkspace.dart`（1647 行）：新建 TTS 供应商工作区遍历全部目录条目生成供应商选项。
- 否定性结论核验方法：第57轮于基线 7fbfa2b 对 `core/crates/foundation/model/collects/TtsCatalog.rs` 执行 `grep SPEECHIFY_TTS` 与 `grep HUME_TTS`，两者均为零命中，SPEECHIFY_TTS 与 HUME_TTS 在预置音色表中无行；“25 行供应商行”为数 `TtsCatalog.rs` 第 13–37 行的目录行所得。
- 第57轮复核记录（基线 7fbfa2b）：上游已删除 TTS 供应商说明文档，本页原锚该文档的事实与正文引用已全部迁移到新树源码与测试行（目录表、Flutter 新建供应商 UI、Host HTTP 执行、音色查询单页、下载不带鉴权头、速度参数与音频字节直返均逐项对新树核对），原文档转述措辞改为直接陈述；事实条数不变（72 条），全部保持批准。供应商行数按新树实测由 22 行更正为 25 行，目录行与解析函数锚点同步对齐新树真实行号。
