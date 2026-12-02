# core-proxy（batch-03）

事实总数：140，初测坏项：31，盲区 A 11 / B 2 / C 1（C 不动），纯中文无反引号 3。

## 初测坏项（机械核验 ±5 窗口未命中）
- core-proxy.md:73 `// GENERATED CODE - DO NOT MODIFY BY HAND` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:2087']
- core-proxy.md:80 `fromJson` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:657']
- core-proxy.md:81 `toJson` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:693']
- core-proxy.md:82 `fromMessagePack` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:732']
- core-proxy.md:83 `FormatException` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:762']
- core-proxy.md:87 `ArgumentError` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:816']
- core-proxy.md:88 `fromMessagePack` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:820']
- core-proxy.md:88 `fromJson` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:820']
- core-proxy.md:117 `dart_type` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1516']
- core-proxy.md:117 `CoreBuffer` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1516']
- core-proxy.md:117 `operit_link::CoreBuffer` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1516']
- core-proxy.md:117 `Uint8List` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1516']
- core-proxy.md:118 `dart_type` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1519']
- core-proxy.md:119 `dart_type` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:119 `Vec` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:119 `HashSet` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:119 `List` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:119 `HashMap` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:119 `BTreeMap` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:119 `Map` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1533']
- core-proxy.md:120 `void` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:120 `bool` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:120 `bool` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:120 `int` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:120 `f32` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:120 `f64` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:120 `double` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1549']
- core-proxy.md:121 `serde_json::Value` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1555']
- core-proxy.md:122 `Object?` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1580']
- core-proxy.md:123 `UnsupportedError` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1743']
- core-proxy.md:192 `dart_type` not within ±5 of any ref ['core/crates/proxy/dart-codegen/src/lib.rs:1515']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #98 core/crates/proxy/dart-codegen/src/lib.rs:657 -> mapped 672 :: 结构体模型提供 fromJson 工厂。 | terms: ['fromJson']
- #99 core/crates/proxy/dart-codegen/src/lib.rs:693 -> mapped 708 :: 结构体模型提供 toJson。 | terms: ['toJson']
- #103 core/crates/proxy/dart-codegen/src/lib.rs:816 -> mapped 781 :: 未知枚举值抛 ArgumentError。 | terms: ['ArgumentError']
- #104 core/crates/proxy/dart-codegen/src/lib.rs:820 -> mapped 785 :: 纯单元枚举的 fromMessagePack 委托给 fromJson。 | terms: ['fromJson', 'fromMessagePack']
- #133 core/crates/proxy/dart-codegen/src/lib.rs:1516 -> mapped 1481 :: dart_type 把 Vec<u8>、CoreBuffer 与 operit_link::CoreBuffer 映射为 Uint8List。 | terms: ['CoreBuffer', 'Uint8List', 'dart_type', 'operit_link']
- #134 core/crates/proxy/dart-codegen/src/lib.rs:1519 -> mapped 1484 :: dart_type 把 Option<T> 映射为 T?。 | terms: ['Option', 'dart_type']
- #135 core/crates/proxy/dart-codegen/src/lib.rs:1533 -> mapped 1498 :: dart_type 把 Vec 与 HashSet 映射为 List，把 HashMap 与 BTreeMap 映射为 Map。 | terms: ['BTreeMap', 'HashMap', 'HashSet', 'List', 'dart_type']
- #136 core/crates/proxy/dart-codegen/src/lib.rs:1549 -> mapped 1514 :: dart_type 把 () 映射为 void、bool 映射为 bool、Rust 整数映射为 int、f32/f64 映射为 double。 | terms: ['Rust', 'bool', 'dart_type', 'double', 'void']
- #138 core/crates/proxy/dart-codegen/src/lib.rs:1580 -> mapped 1545 :: 未知类型映射为 Object?。 | terms: ['Object']
- #139 core/crates/proxy/dart-codegen/src/lib.rs:1743 -> mapped 1707 :: 内嵌 Core 流在编码端只读，编码时抛 UnsupportedError。 | terms: ['Core', 'UnsupportedError']
- #140 core/crates/proxy/dart-codegen/src/lib.rs:2087 -> mapped 2051 :: 生成的 Dart 文件以 // GENERATED CODE - DO NOT MODIFY BY HAND 开头。 | terms: ['CODE', 'Dart', 'GENERATED', 'HAND', 'MODIFY']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #100 core/crates/proxy/dart-codegen/src/lib.rs:732 -> mapped None :: 结构体模型提供 fromMessagePack 工厂做直接 MessagePack 解码。 | terms: ['MessagePack', 'fromMessagePack']
- #101 core/crates/proxy/dart-codegen/src/lib.rs:762 -> mapped None :: 解码时缺失且无 serde 默认值的字段抛 FormatException。 | terms: ['FormatException', 'serde']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #113 core/crates/proxy/dart-codegen/src/lib.rs:299 :: 每个 schema 命名空间生成一个 Dart 类。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #105 core/crates/proxy/dart-codegen/src/lib.rs:890 :: 带标签枚举的生成类持有 tag 字段，记录当前变体。
- #106 core/crates/proxy/dart-codegen/src/lib.rs:866 :: 无字段变体生成无参工厂。
- #107 core/crates/proxy/dart-codegen/src/lib.rs:883 :: 带字段变体生成要求传入字段的工厂。
