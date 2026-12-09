---
name: playwright-cli
description: 本机 Playwright 工具链的使用与排障手册——全局 playwright CLI（codegen 录制、screenshot/pdf、trace viewer、show-report、install）与 Playwright MCP（mcp__playwright__* 实时驱动浏览器）怎么选、怎么用，以及国内网络下载浏览器必须走的镜像和 install 会误删其他版本浏览器的坑。当用户说"录一段 Playwright"、"playwright codegen"、"看 trace"、"装/修浏览器"、"playwright 下载失败"、"UI 自动化用哪个"时使用。
---

# playwright-cli

本机已装两套 Playwright，用途不同，别混。

## 一、本机现状（2026-07-31 实测）

| 项 | 值 |
|---|---|
| 全局 CLI | `playwright` 1.62.1，`D:\nodejs\node_global\playwright.ps1` |
| MCP | `npx @playwright/mcp@latest`（claude mcp list 里名为 `playwright`），工具前缀 `mcp__playwright__*` |
| Node 侧浏览器 | `C:\Users\<you>\AppData\Local\ms-playwright\`（chromium-1234 / 1217，1373MB，历史遗留在 C 盘） |
| **Python 侧** | **F 盘 venv**：`F:\tools\playwright-py`，playwright 1.61.0 + pytest-playwright 0.8.0 |
| Python 侧浏览器 | `F:\tools\ms-playwright\`（chromium-1228，688MB） |
| pip 缓存 | `F:\tools\pip-cache` |

## 二、CLI 还是 MCP？

- **MCP**（默认选它）：探索式点点点、临时验证一个页面、边看边判断、UI 缺陷取证截图。Claude 直接实时操控浏览器，不需要先写脚本。配套技能：`req-to-uitest-zentao`。
- **CLI**：需要**留下可回归的脚本**时用——`codegen` 录制、跑 spec、看 trace、批量截图/转 PDF。配套技能：`ui-test-gen`（codegen → pytest-playwright 重构）。

## 三、常用命令

```bash
playwright codegen --target python-pytest --output tests/ui/_recorded_login.py https://example.com
```

```bash
playwright screenshot --browser chromium --full-page https://example.com out.png
```

```bash
playwright show-trace trace.zip
```

其他：`playwright open <url>`（带 inspector 打开）、`playwright pdf <url> out.pdf`、`playwright show-report`（HTML 报告）。
`--target` 可选 `python-pytest` / `python` / `javascript` / `java` / `csharp`。

## 四、坑（都是踩过的）

### 1. 下载浏览器必须走镜像

`cdn.playwright.dev` 在本机网络下**稳定卡在 0% 后 server closed connection**。必须先设镜像：

```bash
$env:PLAYWRIGHT_DOWNLOAD_HOST = "https://cdn.npmmirror.com/binaries/playwright"; playwright install chromium
```

镜像只有**正式版**构建。`@playwright/mcp@latest` 依赖的是 `1.62.0-alpha-*` 这类预发布 core，它要的 chromium 修订号（如 v1232）镜像上是 404 —— 所以**不要**替 MCP 跑 install，见下条。

### 2. `playwright install` 会删掉别人的浏览器

它按**自己那份** `browsers.json` 判定"unused"，把不在列表里的修订号目录直接删除。实测全局 CLI 跑一次 install，把 MCP 在用的 `chromium-1228` 连带 headless_shell 一起删了。

规避：
- 装 npm 包时先 `$env:PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = "1"`，浏览器单独显式装。
- 动完浏览器缓存后，**必须实测 MCP 还能起浏览器**：调一次 `mcp__playwright__browser_navigate` 到 `about:blank`，能返回 snapshot 才算没坏。
- MCP 自带的 core 版本查这里：`D:\nodejs\node_cache\_npx\<hash>\node_modules\playwright-core\package.json`。
- 万一 MCP 的修订号镜像下不到：把已有的近邻版本目录复制一份改名（同一 Chrome 大版本一般能跑），或给 MCP 加 `--executable-path` 指向已装的 chrome.exe。别硬刷官方 CDN。

### 3. npm 装包本身也会 ECONNRESET

registry 是官方 `https://registry.npmjs.org/`，偶发 `ECONNRESET`。加重试即可，一般第二次就过：

```bash
npm install -g playwright --fetch-retries=5 --fetch-retry-maxtimeout=120000
```

### 4. PowerShell 5.1 注意

- `playwright xxx --help` 退出码非 0，不代表命令坏了。
- 别用 `&&` 串命令，用 `;` 或 `if ($?) { }`。

## 五、跑 Python（pytest-playwright）用例

**不要用系统 Python**，用 F 盘那个 venv（系统 Python 里故意没装 playwright，保持干净）：

```bash
F:\tools\playwright-py\Scripts\python.exe -m pytest tests/ui -q --browser chromium
```

要带界面看过程加 `--headed`，失败留 trace 加 `--tracing retain-on-failure`。

这个 venv 里放了 `Lib\site-packages\sitecustomize.py`，Python 启动时自动把
`PLAYWRIGHT_BROWSERS_PATH` 设成 `F:\tools\ms-playwright`，所以**不用手动设环境变量、也绝不会往 C 盘写浏览器**。改动或重建 venv 时记得把这个文件带上。

装新包统一走清华源 + F 盘 pip 缓存：

```bash
$env:PIP_CACHE_DIR = "F:\tools\pip-cache"; F:\tools\playwright-py\Scripts\python.exe -m pip install <包> -i https://pypi.tuna.tsinghua.edu.cn/simple
```

注意：Node 侧（1.62.1）和 Python 侧（1.61.0）版本不同，**要的 chromium 修订号也不同**（1234 vs 1228），两边各自一份缓存是正常的，别试图合并。

## 六、规则

- 装/删浏览器、装全局包属于装软件类动作，**先说明再动手**。
- 新东西一律装 D/F 盘。C 盘只剩 20GB 出头，而历史遗留的 Node 侧缓存已占 1373MB。
- 想把 C 盘那 1373MB 也挪到 F：`Move-Item` 到 `F:\tools\ms-playwright-node` 后在原路径建目录联接（`New-Item -ItemType Junction`），这样 MCP 和 CLI 无需改配置、无需重下。**这属于动现有环境，先跟用户确认再做。**
- 拿不准 CLI 版本或缓存内容，直接查盘，不要凭记忆。
