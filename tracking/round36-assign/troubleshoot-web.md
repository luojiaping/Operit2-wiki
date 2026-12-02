# troubleshoot-web（batch-11）

事实总数：78，初测坏项：2，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 8。

## 初测坏项（机械核验 ±5 窗口未命中）
- troubleshoot-web.md:144 `FlutterHostAdapters` not within ±5 of any ref ['docs/browser-session-lifecycle.md:13']
- troubleshoot-web.md:145 `FlutterHostAdapters` not within ±5 of any ref ['docs/browser-session-lifecycle.md:25']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #56 docs/browser-session-lifecycle.md:3 :: 浏览器执行属于运行时宿主，会话是否存在不由工作区是否打开决定。
- #62 docs/browser-session-lifecycle.md:34 :: 创建浏览器会话时，宿主打开标签的操作直接返回该标签的会话 ID，运行时按这个 ID 返回对应会话。
- #63 docs/browser-session-lifecycle.md:34 :: 并发创建与宿主尚未挂载时排队的创建各自保留返回值与错误。
- #64 docs/browser-session-lifecycle.md:34 :: 请求归属不得通过全局新增会话列表或当前活动标签推断，否则两个访问会绑定到同一会话，并在其中一个完成清理时影响另一个。
- #69 docs/browser-session-lifecycle.md:42 :: 锚点只表达展示权，不表达会话存活权，显式关闭会话才销毁浏览器，多个展示锚点使用最后注册的存活锚点，释放后可回到先前锚点。
- #70 docs/browser-session-lifecycle.md:43 :: TTS 与运行时浮层位于浏览器宿主之上，避免全局浏览器展示覆盖应用浮层。
- #73 docs/browser-session-lifecycle.md:63 :: 用户明确关闭访问标签才取消该请求，正常完成、失败与取消都会关闭临时会话，创建请求迟到时也会关闭已经失去任务所有者的会话。
- #75 docs/browser-session-lifecycle.md:65 :: 脚本等待同时观察任务完成，取消时释放本地超时，事件订阅取消与会话关闭同时发起，避免互相等待。
