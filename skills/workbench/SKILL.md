---
name: workbench
description: 启动本地「工作台」(workbench) 并给出访问地址。当用户说「工作台」「打开工作台」「启动工作台」「开一下工作台」时触发。工作台是本地 Python 网站(127.0.0.1:7788)，含概览/技能/禅道/需求/测试/自动化/日报/内容八个标签，用来发起工作+看质量。先探测是否已在跑，已跑就直接给地址，没跑才后台拉起。用户 2026-09-11 明确：说「启动工作台」就直接启，不用二次确认。
---

# 工作台启动器

用户说「工作台」时，帮他把本地工作台跑起来并给地址。**不重复启动**——先探测端口，已在跑就直接给地址。

- 源码目录：`F:\AI\projects\workbench`
- 固定地址：`http://127.0.0.1:7788`（只监听回环，纯 Python 标准库、零依赖）

## 步骤

### 1. 先探测是否已经在跑
```powershell
(Test-NetConnection -ComputerName 127.0.0.1 -Port 7788 -WarningAction SilentlyContinue).TcpTestSucceeded
```
返回 `True` → 已在运行，**跳到第 3 步**直接给地址，不要再启动。

### 2. 没在跑就后台拉起（detached，独立于当前会话，不会随本轮结束被回收）
```powershell
Start-Process -FilePath py -ArgumentList 'server.py' -WorkingDirectory 'F:\AI\projects\workbench' -WindowStyle Minimized
```
然后轮询等它起来（最多约 10 秒）：
```powershell
1..10 | ForEach-Object { Start-Sleep -Milliseconds 800; if ((Test-NetConnection 127.0.0.1 -Port 7788 -WarningAction SilentlyContinue).TcpTestSucceeded) { 'UP'; break } }
```
探到 `UP` 即成功。

### 3. 给用户地址
把地址**原样**用代码块发给用户（别 Markdown 链接化）：
```
http://127.0.0.1:7788
```
一句话说明：已启动/已在运行，八个标签是
概览 / 技能 / 禅道 / 需求 / 测试 / 自动化 / 日报 / 内容。

## 注意

- **首选桌面端 Claude 里用**。若在 lark-channel bridge 里跑，后台进程可能随本轮结束被回收——那种情况下让用户在电脑上直接双击 `F:\AI\projects\workbench\启动工作台.bat`。
- **别用 `Start-Process` 去拉那个 `.bat`**（2026-09-11 实测失败）：bat 末尾有 `pause`，非交互环境下直接退出，端口起不来。要后台拉就按第 2 步直接起 `py server.py`。
- 端口被占（`--port` 可改）时换 **7801**，**别用 8899**——8899 被个人大屏的本地预览占着。换端口后把新地址给用户。

### ⚠️ 「启动无风险」仍然成立，但工作台本身已经不是只读工具了

2026-09-11 新增的「自动化」标签**能真跑 pytest 并连公司测试环境**，「重建基线」还会覆盖 git 里的判据文件（有三道确认拦着）。所以：

- **启动**这个动作依然无风险，不用二次确认
- 但别再对用户说「这是本地只读展示工具」——**说错了**

### ⚠️ 改完代码必须重启，而且「看到新标签页」不能作为生效依据

`server.py` 的静态文件（`index.html` / `app.js`）**每次请求现读磁盘**，路由表却是**进程启动时注册**的。后果：改完不重启，新标签页照常出现在界面上，**点进去 404**。

2026-09-11 实测：进程停在 09-05，`curl /api/autorun` 返回 404，但首页 HTML 里已经有「自动化」标签。

**验是否真生效要 curl 一个新接口，别看标签页。**
