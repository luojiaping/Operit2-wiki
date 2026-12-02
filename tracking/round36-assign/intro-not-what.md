# intro-not-what（batch-01）

事实总数：63，初测坏项：5，盲区 A 4 / B 0 / C 0（C 不动），纯中文无反引号 5。

## 初测坏项（机械核验 ±5 窗口未命中）
- intro-not-what.md:15 `CoreNode` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:141']
- intro-not-what.md:44 `writeProvider` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2107']
- intro-not-what.md:96 `HostManager` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:258']
- intro-not-what.md:103 `CoreNode` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:141']
- intro-not-what.md:107 `Host` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:297']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #45 docs/core-node-space-binding-architecture.md:146 -> mapped 151 :: Binding 不表示业务数据位于目标节点 | terms: ['Binding']
- #55 docs/core-node-space-binding-architecture.md:472 -> mapped 477 :: 设备身份、配对 secret 和 Host 授权保持节点本地，Space 成员资格不授予其他节点直接读取本机文件或终端的能力 | terms: ['Host', 'Space', 'secret']
- #56 docs/core-node-space-binding-architecture.md:481 -> mapped 486 :: Binding 只决定 chat 的下一步执行节点 | terms: ['Binding', 'chat']
- #57 docs/core-node-space-binding-architecture.md:482 -> mapped 487 :: Binding 改变不移动数据 | terms: ['Binding']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #39 docs/core-node-space-binding-architecture.md:58 :: 服务监听方、连接发起方和请求执行方只是一次连接或调用中的角色，不形成主节点和从节点
- #42 docs/core-node-space-binding-architecture.md:93 :: 配对完成后不会自动加入设备空间
- #43 docs/core-node-space-binding-architecture.md:111 :: 退出设备空间只重写本机成员记录，保留完整业务数据和直接配对记录，并创建新的单设备空间
- #49 docs/core-node-space-binding-architecture.md:280 :: 实时传输不负责复制持久化业务数据
- #59 docs/core-node-space-binding-architecture.md:486 :: 两两配对仍是所有直接网络信任的基础
