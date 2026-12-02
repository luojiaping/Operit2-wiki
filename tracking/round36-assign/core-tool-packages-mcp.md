# core-tool-packages-mcp（batch-02）

事实总数：126，初测坏项：0，盲区 A 1 / B 1 / C 11（C 不动），纯中文无反引号 7。

## 初测坏项（机械核验 ±5 窗口未命中）

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #58 core/crates/tool/services/src/tools/mcp/MCPManager.rs:104 -> mapped 103 :: registerServer 注册或替换配置，同时清除失败原因与缓存客户端。 | terms: ['registerServer']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #49 core/crates/tool/services/src/tools/mcp/MCPManager.rs:38 -> mapped None :: getInstance 每次调用都用传入的 HostManager 更新共享状态的 context。 | terms: ['HostManager', 'context', 'getInstance']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #10 core/crates/tool/services/src/tools/skill/SkillManager.rs:79 :: SkillManager 在 device 与 space 两个位置扫描技能。
- #15 core/crates/tool/services/src/tools/skill/SkillManager.rs:83 :: space 位置磁盘上有目录但不在记录中的技能会被跳过。
- #29 core/crates/tool/services/src/tools/skill/SkillManager.rs:472 :: 提示词包含技能目录的目录树与 SKILL.md 全文。
- #36 core/crates/tool/services/src/tools/skill/SkillManager.rs:892 :: 导入时先找搜索根下的直接 SKILL.md，找不到则递归查找整个子树。
- #38 core/crates/tool/services/src/tools/skill/SkillManager.rs:629 :: 导入的技能名优先取 SKILL.md 元数据的 name。
- #41 core/crates/tool/services/src/tools/skill/SkillManager.rs:724 :: 解析技能元数据时先读开头的 --- frontmatter 块。
- #44 core/crates/tool/services/src/tools/skill/SkillManager.rs:360 :: 写入打包技能前，先把旧技能目录移入 previous 备份，再把准备好的新目录移入原位。
- #53 core/crates/tool/services/src/tools/mcp/MCPManager.rs:69 :: getLastConnectionFailureReason 返回某服务器最近一次连接失败的原因。
- #66 core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:282 :: 调用前从工具定义的 inputSchema.properties 取参数声明。
- #85 core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:320 :: 参数值含 U+FFFD 替换字符时视为参数完整性违规。
- #86 core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:448 :: 含 U+FFFD 的参数调用在到达 MCP 服务器前被阻止并报错。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #32 core/crates/tool/services/src/tools/skill/SkillManager.rs:528 :: 导入完成后删除临时目录。
- #33 core/crates/tool/services/src/tools/skill/SkillManager.rs:550 :: 导入时压缩包内只有一个子目录，则以它为搜索根。
- #34 core/crates/tool/services/src/tools/skill/SkillManager.rs:555 :: 导入时可指定压缩包内的子目录作为搜索起点。
- #45 core/crates/tool/services/src/tools/skill/SkillManager.rs:807 :: 目录树文本按目录在前、文件在后排序，同类按名称不区分大小写排序。
- #56 core/crates/tool/services/src/tools/mcp/MCPManager.rs:94 :: 连接失败时记录失败原因并从缓存移除客户端。
- #63 core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:350 :: 实际工具名取冒号后全部段落拼接。
- #77 core/crates/tool/services/src/tools/mcp/MCPToolExecutor.rs:174 :: 图片数据解码失败时返回占位说明，不产生死链接。
