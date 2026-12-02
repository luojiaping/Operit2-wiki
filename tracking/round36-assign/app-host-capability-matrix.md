# app-host-capability-matrix（batch-05）

事实总数：344，初测坏项：24，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- app-host-capability-matrix.facts.json#71 `ArchiveStagingHost` not within ±5 of hosts/android/src/lib.rs:167
- app-host-capability-matrix.facts.json#141 `HostJavaScriptRuntimeHost` not within ±5 of hosts/android/src/lib.rs:169
- app-host-capability-matrix.facts.json#155 `HostRuntimeEventSchedulerHost` not within ±5 of hosts/android/src/lib.rs:98
- app-host-capability-matrix.facts.json#162 `HostRuntimeTaskSchedulerHost` not within ±5 of hosts/android/src/lib.rs:170
- app-host-capability-matrix.facts.json#169 `HostSecretStore` not within ±5 of hosts/android/src/lib.rs:96
- app-host-capability-matrix.facts.json#183 `HttpServerHost` not within ±5 of hosts/android/src/lib.rs:164
- app-host-capability-matrix.facts.json#190 `LocalInferenceHost` not within ±5 of hosts/android/src/lib.rs:97
- app-host-capability-matrix.facts.json#204 `PluginSdkIpcHost` not within ±5 of hosts/android/src/lib.rs:104
- app-host-capability-matrix.facts.json#218 `runtimeSqliteHost` not within ±5 of hosts/android/src/lib.rs:161
- app-host-capability-matrix.facts.json#232 `RuntimeStorageWriteHost` not within ±5 of hosts/android/src/lib.rs:168
- app-host-capability-matrix.facts.json#239 `SerialPortHost` not within ±5 of hosts/android/src/lib.rs:166
- app-host-capability-matrix.facts.json#246 `ServiceDiscoveryHost` not within ±5 of hosts/android/src/lib.rs:99
- app-host-capability-matrix.facts.json#253 `SystemOperationHost` not within ±5 of hosts/android/src/lib.rs:138
- app-host-capability-matrix.facts.json#260 `TcpHost` not within ±5 of hosts/android/src/lib.rs:165
- app-host-capability-matrix.facts.json#302 `WebSocketHost` not within ±5 of hosts/android/src/lib.rs:163
- app-host-capability-matrix.facts.json#309 `WebVisitHost` not within ±5 of hosts/android/src/lib.rs:137
- app-host-capability-matrix.facts.json#333 `NativeFileSecretStore` not within ±5 of hosts/android/src/lib.rs:123
- app-host-capability-matrix.facts.json#334 `AndroidRuntimeStorageHost` not within ±5 of hosts/android/src/lib.rs:85
- app-host-capability-matrix.facts.json#334 `secrets` not within ±5 of hosts/android/src/lib.rs:85
- app-host-capability-matrix.md:51 `createRuntimeHostManager` not within ±5 of any ref ['hosts/android/src/lib.rs:78']
- app-host-capability-matrix.md:193 `createRuntimeHostManager` not within ±5 of any ref ['hosts/android/src/lib.rs:78']
- app-host-capability-matrix.md:194 `createPrivilegedRuntimeHostManager` not within ±5 of any ref ['hosts/android/src/lib.rs:109']
- app-host-capability-matrix.md:195 `createBaseRuntimeHostManager` not within ±5 of any ref ['hosts/android/src/lib.rs:133']
- app-host-capability-matrix.md:205 `createRuntimeHostManager` not within ±5 of any ref ['hosts/android/src/lib.rs:78']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
