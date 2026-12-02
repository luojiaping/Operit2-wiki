# host-common（batch-05）

事实总数：202，初测坏项：36，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- host-common.facts.json#10 `PosixFileSystemHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:29
- host-common.facts.json#10 `NativeFileAppendHandle` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:29
- host-common.facts.json#11 `NativeHttpHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:31
- host-common.facts.json#11 `NativeHttpServerHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:31
- host-common.facts.json#12 `NativeHostJavaScriptRuntimeHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:35
- host-common.facts.json#13 `NativeHostRuntimeEventSchedulerHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:37
- host-common.facts.json#14 `NativeArchiveStagingHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:39
- host-common.facts.json#15 `NativeFileSecretStore` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:41
- host-common.facts.json#15 `NativeRuntimeStorageHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:41
- host-common.facts.json#16 `NativePtyShellCommand` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:43
- host-common.facts.json#16 `NativePtyTerminalHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:43
- host-common.facts.json#17 `TerminalManagedRuntimeLaunch` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:47
- host-common.facts.json#17 `TerminalManagedRuntimeProcess` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:47
- host-common.facts.json#18 `NativeTcpHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:61
- host-common.facts.json#19 `NativeSerialPortHost` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:26
- host-common.facts.json#20 `SerialPort` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:21
- host-common.facts.json#21 `ServiceDiscovery` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:50
- host-common.facts.json#22 `Tcp` not within ±5 of hosts/common/operit-host-native-common/src/lib.rs:56
- host-common.md:44 `PosixFileSystemHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:29']
- host-common.md:44 `NativeFileAppendHandle` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:29']
- host-common.md:45 `NativeHttpHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:31']
- host-common.md:45 `NativeHttpServerHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:31']
- host-common.md:46 `NativeHostJavaScriptRuntimeHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:35']
- host-common.md:47 `NativeHostRuntimeEventSchedulerHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:37']
- host-common.md:48 `NativeArchiveStagingHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:39']
- host-common.md:49 `NativeFileSecretStore` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:41']
- host-common.md:49 `NativeRuntimeStorageHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:41']
- host-common.md:50 `NativePtyShellCommand` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:43']
- host-common.md:50 `NativePtyTerminalHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:43']
- host-common.md:51 `TerminalManagedRuntimeLaunch` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:47']
- host-common.md:51 `TerminalManagedRuntimeProcess` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:47']
- host-common.md:52 `NativeTcpHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:61']
- host-common.md:53 `NativeSerialPortHost` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:26']
- host-common.md:57 `SerialPort` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:21']
- host-common.md:58 `ServiceDiscovery` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:50']
- host-common.md:59 `Tcp` not within ±5 of any ref ['hosts/common/operit-host-native-common/src/lib.rs:56']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
