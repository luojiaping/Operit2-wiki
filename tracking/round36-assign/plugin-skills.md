# plugin-skills（batch-06）

事实总数：84，初测坏项：0，盲区 A 0 / B 0 / C 2（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #42 core/crates/tool/services/src/tools/skill/SkillManager.rs:528 :: importSkillArchiveBytes 在导入完成后删除临时目录
- #74 core/crates/tool/services/src/tools/skill_runtime/SkillRepository.rs:274 :: importSkillFromDirectInput 写入失败时删除已创建的 Skill 目录

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
