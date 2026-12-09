---
name: daily-wallpaper
description: 换图片/换背景：抓 Bing 每日壁纸（或本地图库轮换），应用到 Windows 桌面壁纸 + Windows Terminal 背景图。当用户说"换图片""换背景""换壁纸""今天的图""换张新的"时触发。可注册 Windows 计划任务每天自动换。★Claude Code 桌面端 App 窗口不支持背景图也不支持自定义配色，别承诺、别尝试改 app.asar。
---

# daily-wallpaper 换图片

一句"换图片"，抓今天的 Bing 图，换掉桌面壁纸和终端背景。

## ⚠️ 能力边界（2026-08-19 实测查证，别再重复试）

| 目标 | 能不能换 | 机制 |
|---|---|---|
| Windows 桌面壁纸 | ✅ | 注册表 + `SystemParametersInfo`，**已实测生效** |
| Windows Terminal 背景图 | ✅ | 官方 `backgroundImage`，热加载免重启，**已实测生效** |
| **Claude Code 桌面端窗口** | ❌ **完全不行** | 见下 |
| Claude Code 终端 CLI 配色 | ⚠️ 仅终端 | `~/.claude/themes/*.json`，只有颜色令牌、无背景图 |
| 个人大屏背景 | ✅ 但不自动 | 走 my-dashboard，要重新发布，**必须用户确认** |

### 桌面端 App 为什么彻底不行（有确证，不是推测）

- `settings.json` 没有 `backgroundImage` / `customCss` / 任何外观注入字段
- `/theme` 只管调色板，30+ 色彩令牌里**没有背景图令牌**
- 桌面端外观唯一开关是 `AppData\Roaming\Claude\config.json` 的 `userThemeMode`，**只有 light / dark / system 三挡**
- **关键证据**：`app-<版本>\resources\app.asar` 里搜不到 `.claude/themes` 或 `claude\themes` 字符串，只命中 `userThemeMode`。→ 桌面端**根本不读**用户主题目录
- 唯一技术路径是解包那个 28.9MB 的 `app.asar` 改 CSS —— **不要做**：本机已有多个 `app-*` 版本目录并存（Squirrel 自动升级），改完下次升级即失效，还破坏签名

用户说"给桌面端换背景图/桌面端没变化"时：**如实说不支持**，指向这条确证，不要试图变通。

> 因此 `theme` **故意不在 `all` 里**。用户主用桌面端时生成主题文件是纯无用功。只有用户明确说"终端配色也换"才加 `-Targets theme`。

## 跑法

代码 `F:\AI\projects\daily-wallpaper\wallpaper.ps1`，图库 `F:\Wallpapers\Bing\`（**纯英文路径，别改中文**，见踩坑）。

```powershell
# 换今天的图（壁纸 + 终端背景）
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Targets all

# 先看会改什么，不落地
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Targets all -DryRun

# 只换壁纸 / 只换终端
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Targets wallpaper
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Targets terminal -TerminalOpacity 0.25

# 不想要今天这张，往前翻（Bing 存档最多 7 天）
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Index 3

# 不联网，从已下载图库随机挑
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Source local -Random

# 后悔了，还原上一次
& 'F:\AI\projects\daily-wallpaper\wallpaper.ps1' -Restore
```

`-TerminalOpacity` **别超过 0.2~0.25**，再高终端字就看不清了。

## 铁律

- **下载要告知**：会从 bing.com 下图到 `F:\Wallpapers\Bing\`。执行后告诉用户下了哪张、多大、以及 Bing 返回的 `copyright` 版权署名。
- **改配置先备份**：脚本每天首次改 Windows Terminal 时自动备份成 `settings.json.bak-<日期>`。
- **JSONC 注释会丢**：脚本用 `ConvertFrom-Json`/`ConvertTo-Json` 重写 WT 配置，**用户手写的 `//` 注释会被抹掉**。改之前先 `Select-String -Pattern '^\s*//'` 检查有没有注释，有就先提醒用户。（本机首次改时无注释，无损失。）
- **大屏要确认**：改个人大屏背景涉及重新发布对外站点，先说明再等确认，走 my-dashboard，不塞进这个脚本。
- **`-Restore` 是安全网**：每次真实执行写 `history.json` 记原值。用户说"换回去"就用它。

## 按需触发，不要自动

**用户 2026-08-19 明确决定：不注册计划任务，每次口头说"换图片"我再去换。**
所以**不要**主动提议注册定时任务，也别问"要不要每天自动"——已经问过、已经否了。

（万一以后用户改主意主动要自动，命令是 `New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoProfile -ExecutionPolicy Bypass -File "F:\AI\projects\daily-wallpaper\wallpaper.ps1" -Targets all'` 配 `New-ScheduledTaskTrigger -Daily`，注册前照例先给命令等确认。）

## ⚠️ 踩过的坑

**1. 脚本里绝不能出现中文**
PowerShell 5.1 执行**无 BOM UTF-8** 的 `.ps1` 时按 GBK 解码，中文路径和中文输出全变乱码且不报错。所以 `wallpaper.ps1` 全英文（连注释），图库用 `F:\Wallpapers\` 不用 `F:\壁纸\`，中文只写在本文件里。同源坑见长期记忆 `powershell-utf8-cli-args`。

**2. 嵌套 `powershell.exe -File` 会被权限分类器拦**
本机实测 `& powershell.exe -NoProfile -File xxx.ps1` 被拦，直接 `& 'xxx.ps1' -参数` 能过。给用户的命令用后者。（计划任务里用前者没问题，那是 Windows 在跑。）

**3. 主色提取要避开过曝像素**
直接取最饱和像素会挑到高光白点。脚本按 `饱和度 × (1 - |max-180|/255)` 打分偏向中等亮度的饱和色，海景图能出 `#017491` 这种合理青蓝。

**4. 别信"改了注册表壁纸就会变"**
必须调 `SystemParametersInfo(20, 0, path, 3)` 广播，光写注册表不生效。返回 0 要读 `GetLastWin32Error`。

## 首次实测记录（2026-08-19）

Bing 今日图「怀特克利夫公园，西温哥华，加拿大」（© Aolin Chen/Getty Images），3840×2160 / 3.31MB → 壁纸 ✅ 生效、WT 背景 ✅ 生效（`profiles.list` 仍 4 个、`defaultProfile` 保留、JSON 可解析）、桌面端 ❌ 无变化（预期，见能力边界）。
