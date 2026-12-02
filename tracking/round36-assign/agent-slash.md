# agent-slash（batch-04）

事实总数：90，初测坏项：27，盲区 A 11 / B 0 / C 0（C 不动），纯中文无反引号 1。

## 初测坏项（机械核验 ±5 窗口未命中）
- agent-slash.md:6 `handle_shell_command_with_core` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:517']
- agent-slash.md:18 `handle_shell_command_with_core` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:517']
- agent-slash.md:19 `split_shell_command_line` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:643']
- agent-slash.md:27 `split_shell_command_line` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:522']
- agent-slash.md:27 `handle_shell_command_with_core` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:522']
- agent-slash.md:64 `split_shell_command_line` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:643']
- agent-slash.md:68 `print_shell_usage` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:690']
- agent-slash.md:70 `/attach` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:595']
- agent-slash.md:72 `/new` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:538']
- agent-slash.md:73 `/switch` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:552']
- agent-slash.md:73 `switchChat` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:552']
- agent-slash.md:74 `send_chat_message_with_core_result` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:722']
- agent-slash.md:75 `--chat` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:726']
- agent-slash.md:75 `--attachment` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:726']
- agent-slash.md:76 `--reply-to` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:730']
- agent-slash.md:80 `max_by` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:569']
- agent-slash.md:81 `displayOrder` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:579']
- agent-slash.md:83 `switchChat` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:586']
- agent-slash.md:113 `handle_shell_command_with_core` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:517']
- agent-slash.md:114 `split_shell_command_line` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:643']
- agent-slash.md:118 `send_chat_message_with_core_result` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:722']
- agent-slash.md:119 `print_shell_usage` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:690']
- agent-slash.md:132 `handle_shell_command_with_core` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:522']
- agent-slash.md:132 `split_shell_command_line` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:522']
- agent-slash.md:133 `max_by` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:569']
- agent-slash.md:134 `switchChat` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:586']
- agent-slash.md:135 `send_chat_message_with_core_result` not within ±5 of any ref ['apps/cli/src/chat_runtime.rs:722']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #43 apps/cli/src/chat_runtime.rs:522 -> mapped 508 :: handle_shell_command_with_core 用 split_shell_command_line 切分输入后按首词 match 分发 | terms: ['handle_shell_command_with_core', 'match', 'split_shell_command_line']
- #44 apps/cli/src/chat_runtime.rs:529 -> mapped 515 :: /help 打印 print_shell_usage 列出的命令表 | terms: ['help', 'print_shell_usage']
- #45 apps/cli/src/chat_runtime.rs:532 -> mapped 518 :: /exit 与 /quit 退出交互循环 | terms: ['exit', 'quit']
- #50 apps/cli/src/chat_runtime.rs:579 -> mapped 565 :: /resume 的 updatedAt 相同时用 displayOrder 做二次比较 | terms: ['displayOrder', 'resume', 'updatedAt']
- #52 apps/cli/src/chat_runtime.rs:586 -> mapped 572 :: /resume 有目标时调 switchChat 切换并打印 Chat: {id} | terms: ['Chat', 'resume', 'switchChat']
- #53 apps/cli/src/chat_runtime.rs:591 -> mapped 577 :: /show 打印当前聊天的完整历史 | terms: ['show']
- #56 apps/cli/src/chat_runtime.rs:612 -> mapped 598 :: /clear-attachments 清空附件队列 | terms: ['attachments', 'clear']
- #58 apps/cli/src/chat_runtime.rs:637 -> mapped 623 :: 未知 shell 命令返回错误 unknown shell command: /{command} | terms: ['command', 'shell', 'unknown']
- #60 apps/cli/src/chat_runtime.rs:643 -> mapped 629 :: split_shell_command_line 处理单引号、双引号与反斜杠转义 | terms: ['split_shell_command_line']
- #61 apps/cli/src/chat_runtime.rs:678 -> mapped 664 :: 引号未闭合时 split_shell_command_line 返回错误 unterminated quote | terms: ['quote', 'split_shell_command_line', 'unterminated']
- #62 apps/cli/src/chat_runtime.rs:690 -> mapped 676 :: print_shell_usage 打印 12 行命令，不含 current | terms: ['current', 'print_shell_usage']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #59 apps/cli/src/chat_runtime.rs:431 :: 普通消息发送成功后清空附件队列，失败时只打印错误、队列保留
