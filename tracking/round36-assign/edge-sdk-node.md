# edge-sdk-node（batch-10）

事实总数：80，初测坏项：27，盲区 A 6 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- edge-sdk-node.md:38 `spaceChannelScope` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:228']
- edge-sdk-node.md:38 `Ok(None)` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:228']
- edge-sdk-node.md:39 `nodeLocalControlProjection` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:87']
- edge-sdk-node.md:39 `true` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:87']
- edge-sdk-node.md:39 `NodeSpaceService` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:87']
- edge-sdk-node.md:76 `NODE_SPACE_TARGET` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:105']
- edge-sdk-node.md:76 `NODE_SPACE_APPROVAL_TARGET` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:105']
- edge-sdk-node.md:76 `NODE_SPACE_CONTROL_TARGET` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:105']
- edge-sdk-node.md:79 `spaceId` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:128']
- edge-sdk-node.md:79 `spaceId` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:128']
- edge-sdk-node.md:79 `SPACE_ID_MISMATCH` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:128']
- edge-sdk-node.md:80 `EDGE_SPACE_UNAVAILABLE` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:119']
- edge-sdk-node.md:81 `prepareRoutedCall` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:161']
- edge-sdk-node.md:81 `NODE_SPACE_TARGET` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:161']
- edge-sdk-node.md:81 `snapshot` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:161']
- edge-sdk-node.md:82 `prepareEncodedCall` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:82 `exchange` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:82 `exchangeBounded` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:82 `requestJoin` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:82 `cancelJoin` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:82 `joinStatus` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:82 `observeSpaceSnapshot` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:89 `exchangeBounded` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:89 `prepareEncodedCall` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:179']
- edge-sdk-node.md:133 `routedCall` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:95']
- edge-sdk-node.md:133 `check` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:95']
- edge-sdk-node.md:136 `acceptPeerSpaceCall` not within ±5 of any ref ['edge/sdk/node/src/PeerRouter.rs:142']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #65 edge/sdk/node/src/PeerRouter.rs:128 -> mapped 175 :: 准入与控制目标的请求 spaceId 必须等于当前 Space 的 spaceId，否则返回 SPACE_ID_MISMATCH | terms: ['SPACE_ID_MISMATCH', 'Space', 'spaceId']
- #67 edge/sdk/node/src/PeerRouter.rs:161 -> mapped 208 :: prepareRoutedCall 只处理 NODE_SPACE_TARGET 的 snapshot 方法 | terms: ['NODE_SPACE_TARGET', 'prepareRoutedCall', 'snapshot']
- #68 edge/sdk/node/src/PeerRouter.rs:179 -> mapped 226 :: prepareEncodedCall 只处理控制通道的 exchange 与 exchangeBounded、申请侧的 requestJoin、cancelJoin 与 joinStatus，以及 observeSpaceSnapshot | terms: ['cancelJoin', 'exchange', 'exchangeBounded', 'joinStatus', 'observeSpaceSnapshot', 'prepareEncodedCall', 'requestJoin']
- #69 edge/sdk/node/src/PeerRouter.rs:204 -> mapped 251 :: routedWatchSnapshot 先执行 check 再分发 | terms: ['check', 'routedWatchSnapshot']
- #71 edge/sdk/node/src/PeerRouter.rs:220 -> mapped 267 :: routedOpenPush 先执行 check 再分发 | terms: ['check', 'routedOpenPush']
- #78 edge/sdk/node/src/PeerRouter.rs:95 -> mapped 128 :: routedCall 先执行 check 再分发 | terms: ['check', 'routedCall']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
