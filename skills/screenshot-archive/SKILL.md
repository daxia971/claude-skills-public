---
name: screenshot-archive
description: 约束截图落点——所有 UI 自动化 / 抓图类操作产生的图片,一律归档到固定位置 F:\test\ui-screenshots\ 下按日期(可选项目名)分子目录,禁止散落到 F:\test 顶层或其它随意位置。当要跑 UI 自动化截图、Playwright 抓图、桌面截屏、或要保存/整理生成的图片时触发;也用于把已经散落的图片清扫归档。
---

# screenshot-archive 截图归档约定

一句话铁律:**任何生成的图片都不许散放,统一进 `F:\test\ui-screenshots\`。**

## 固定落点(唯一)

```
F:\test\ui-screenshots\
  └── YYYY-MM-DD\            # 按生成日期分
        └── <项目名>\        # 可选;有明确项目/系统时再建,如 <产品线>、<系统A>
              *.png
```

- 根目录**永远**是 `F:\test\ui-screenshots\`,不要换别处。
- 日期子目录用当天日期(`YYYY-MM-DD`)。
- 有明确所属项目/系统就再套一层项目名;临时零散图不套,直接放日期目录。

## 禁止(以前踩过的坑)

- ❌ 把 `*.png` 直接写到 `F:\test\` 顶层(2026-09-22 清过一次,106 张散图)
- ❌ 写到当前工作目录、桌面、scratchpad 当长期存放
- ❌ 每次换一个随便起的文件夹

## 怎么用

### 1. 跑截图前:先拿到当天归档目录

```powershell
# 无项目:
$dir = & "F:\test\.claude\skills\screenshot-archive\scripts\archive.ps1" -Path
# 带项目名:
$dir = & "F:\test\.claude\skills\screenshot-archive\scripts\archive.ps1" -Path -Project <产品线>
```

脚本会创建好目录并返回完整路径。之后所有截图都存到 `$dir\` 下,文件名自己起有意义的(如 `01-登录页.png`)。

### 2. Playwright MCP 抓图

- `browser_take_screenshot` 的 `filename` 传上面拿到的**绝对路径**下的文件名,例如
  `F:\test\ui-screenshots\2026-09-22\<产品线>\01-board.png`。
- MCP 若仍按默认落到某项目下的 `.playwright-mcp\`,收尾时用下面的清扫命令归拢。

### 3. 收尾/发现散图:一键清扫

把 `F:\test` 顶层散落的 `*.png`(以及可选 `.playwright-mcp\`)按修改日期归档进 `ui-screenshots\`:

```powershell
& "F:\test\.claude\skills\screenshot-archive\scripts\archive.ps1" -Sweep
# 连 .playwright-mcp 里的也一起收:
& "F:\test\.claude\skills\screenshot-archive\scripts\archive.ps1" -Sweep -IncludePlaywrightMcp
```

清扫只移动**图片**(png/jpg/jpeg/webp/gif),不碰 json/txt/js/yml 等配置或数据文件。

## 说明

- 移动是可逆操作,但仍只动图片;拿不准的文件不动、先问用户。
- 本约定对"以后每次 UI 自动化"长期生效,见记忆 [[screenshot-archive-convention]]。
