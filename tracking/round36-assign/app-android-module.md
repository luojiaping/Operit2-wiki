# app-android-module（batch-05）

事实总数：106，初测坏项：3，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 3。

## 初测坏项（机械核验 ±5 窗口未命中）
- app-android-module.md:77 `deployment-manifest.json` not within ±5 of any ref ['apps/android-module/build.py:139']
- app-android-module.md:181 `deployment-manifest.json` not within ±5 of any ref ['apps/android-module/build.py:139']
- app-android-module.md:198 `deployment-manifest.json` not within ±5 of any ref ['apps/android-module/build.py:139']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #35 apps/android-module/build.py:81 :: 模块应用构建产物是目录，不接受 ZIP 输出
- #36 apps/android-module/build.py:83 :: 输出目录已存在时构建器拒绝构建
- #37 apps/android-module/build.py:98 :: APK 缺少模块标记时构建器拒绝该 APK
