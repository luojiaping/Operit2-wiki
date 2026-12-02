# theme-sync（batch-08）

事实总数：56，初测坏项：37，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- theme-sync.facts.json#48 `USER_PREFERENCES_PATH` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51
- theme-sync.facts.json#48 `withMigration(5, Self::migration)` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51
- theme-sync.facts.json#49 `migrateLegacyThemePreferences` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:107
- theme-sync.facts.json#49 `THEME_CONFIG_PREFIX` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:107
- theme-sync.facts.json#50 `ThemeConfig` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:114
- theme-sync.facts.json#50 `migrateLegacyThemeSnapshot` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:114
- theme-sync.facts.json#50 `validateConfig` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:114
- theme-sync.facts.json#51 `chat_style` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123
- theme-sync.facts.json#51 `user_chat_style` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123
- theme-sync.facts.json#51 `ai_chat_style` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123
- theme-sync.facts.json#52 `chatStyle` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:139
- theme-sync.facts.json#52 `userChatStyle` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:139
- theme-sync.facts.json#52 `aiChatStyle` not within ±5 of core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:139
- theme-sync.md:22 `withMigration` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:104 `USER_PREFERENCES_PATH` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:104 `withMigration(5, Self::migration)` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:105 `migratePreferences` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:75', 'core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:107']
- theme-sync.md:105 `migrateLegacyThemePreferences` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:75', 'core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:107']
- theme-sync.md:105 `THEME_CONFIG_PREFIX` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:75', 'core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:107']
- theme-sync.md:106 `ThemeConfig` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:114']
- theme-sync.md:106 `migrateLegacyThemeSnapshot` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:114']
- theme-sync.md:106 `validateConfig` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:114']
- theme-sync.md:107 `chat_style` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123']
- theme-sync.md:107 `user_chat_style` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123']
- theme-sync.md:107 `ai_chat_style` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123']
- theme-sync.md:108 `chatStyle` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:139']
- theme-sync.md:108 `userChatStyle` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:139']
- theme-sync.md:108 `aiChatStyle` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:139']
- theme-sync.md:110 `USER_PREFERENCES_PATH` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:110 `withMigration(5, Self::migration)` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:111 `withMigration` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/PreferenceSpaceMerge.rs:196', 'core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs:471', 'core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:142 `withMigration` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:143 `USER_PREFERENCES_PATH` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:51']
- theme-sync.md:144 `migratePreferences` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:75']
- theme-sync.md:147 `chat_style` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123']
- theme-sync.md:148 `user_chat_style` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123']
- theme-sync.md:149 `ai_chat_style` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:123']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
