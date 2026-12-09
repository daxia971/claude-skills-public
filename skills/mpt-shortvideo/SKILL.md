---
name: mpt-shortvideo
description: 用本地 MoneyPrinterTurbo 把一段中文文稿（或一个主题）出成带配音+字幕的竖屏短视频成片。当用户说"出条短视频""用 MoneyPrinterTurbo 出视频""继续出视频""把这段稿子做成视频""脚本变视频"时触发。只管从文稿到 mp4 成片；视频链接→精华/电子书走 solo-video-studio，两者方向相反不要混。
---

# mpt-shortvideo 文稿出短视频

一段中文文稿进去，一条 1080×1920 带配音带字幕的 mp4 出来。用本地 MoneyPrinterTurbo（第三方开源工具，不是自建代码）。

## 环境（已装好，不用重复问）

| 项 | 值 |
|---|---|
| 工具目录 | `F:\AI\tools\MoneyPrinterTurbo` |
| uv | `F:\AI\hermes-data\bin\uv.exe`（Python 3.11.15，`.venv` 已 sync） |
| ffmpeg / ffprobe | 已在 PATH |
| 素材源 | pexels（api key 已在 `config.toml`） |
| 成片位置 | `storage\tasks\<task-id>\final-1.mp4` |

`config.toml` 里 key 都配好了，**不要把 key 抄进任何笔记或对话**。

## 两条铁律（不遵守就出废片）

### 1. 中文文稿必须显式 UTF-8 读

PowerShell 5.1 的 `Get-Content -Raw` 不带 `-Encoding` 时按 GBK 解码，无 BOM 的 UTF-8 中文文件会**静默**读成乱码：

```
$s = (Get-Content -Raw -Encoding UTF8 '.\storage\script_xxx.txt').Trim()
```

同时设 `$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'`，否则 Python 往控制台打中文会 `'gbk' codec can't encode character`，**让明明成功的任务退出码变成 1**。

> 判据：默认读和 UTF8 读的 `.Length` 不一样就是乱了（实测同一文件 440 vs 320 字符）。

### 2. 转场用 `none`，别用 `fade-in`

`--video-transition-mode fade-in` 会让**每个切片开头**都从纯黑淡入约 1 秒。4 秒切片 × 15 个 = 57 秒里 15 次黑闪，四分之一时间在爬亮度。硬切才是这类短视频的正常做法。

## 跑法

### 第 1 步：确认文稿

文稿存成 UTF-8 的 .txt 放 `storage\`（比如 `storage\script_xxx.txt`）。已有文稿就直接用，别重新生成。

### 第 2 步：跑 CLI（后台任务，5~8 分钟）

**关键词自己填，不要让它调 LLM**——`config.toml` 里 `deepseek_model_name = "deepseek-v4-flash"` 这个模型名**未经验证**，terms 阶段调 LLM 可能直接失败。文稿现成时整条管线本来就不需要 LLM。

```
$env:UV_CACHE_DIR='F:\AI\uv-cache'; $env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'; Set-Location 'F:\AI\tools\MoneyPrinterTurbo'; $s=(Get-Content -Raw -Encoding UTF8 '.\storage\script_xxx.txt').Trim(); & F:\AI\hermes-data\bin\uv.exe run python cli.py --video-script $s --video-terms 'artificial intelligence,programming code,data center' --video-language zh-CN --video-source pexels --video-aspect 9:16 --video-count 1 --video-clip-duration 4 --video-transition-mode none --voice-name zh-CN-XiaoxiaoNeural-Female --subtitle-enabled --font-name MicrosoftYaHeiBold.ttc --font-size 56 --subtitle-position bottom --bgm-type random --bgm-volume 0.15 --n-threads 4
```

- 关键词用**英文**（pexels 是英文库），按文稿主题给 4~6 个
- 字体必须 `MicrosoftYaHeiBold.ttc` 或 `STHeitiMedium.ttc`，否则中文出豆腐块
- 管线顺序：script → terms → audio(edge-tts) → subtitle → materials(pexels) → video。想只看某一段用 `--stop-at <阶段>`
- 素材有缓存（`storage\cache_videos`），第二次跑同样关键词会快很多

### 第 3 步：验收（必做，不能只看退出码）

退出码 0 不等于片子能用。三样都要查：

1. **文字对不对**：日志里搜 `video script:`，核对中文原文完整、无乱码
2. **字幕在不在**：日志里要有 `subtitle file created`。出现 `sub_items len: 0` 就是字幕**静默丢了**（通常是文稿乱码导致 edge 对不上文字），成片会没字幕
3. **画面不是黑的**：抽帧看，**采样点要避开切片边界的整数秒**，否则会误判成全黑

```
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 <final-1.mp4>
ffmpeg -v error -ss 15 -i <final-1.mp4> -frames:v 1 -y frame.png
```

抽出的 png 只有几十 KB 就是黑帧，正常画面 300KB~1.4MB。

### 第 4 步：汇报

给用户：成片绝对路径、时长、分辨率、大小，以及本次用的配音/字幕/转场参数。多个 task 目录和 `cache_videos` 会占几百兆，**清理前先问用户**。

## 常见失误与对策

| 症状 | 真实原因 | 对策 |
|---|---|---|
| 配音念的是乱码、字幕整个没了 | 文稿被 GBK 读成乱码，全程无 error | 加 `-Encoding UTF8` 重跑 |
| 退出码 1 但日志有 `finished, generated 1 videos` | 只是最后打印 JSON 撞 GBK 控制台 | 设 `PYTHONUTF8=1`；片子其实已生成 |
| 抽帧全黑以为渲染失败 | 采样点正好落在 fade 转场 | 换非整数秒采样；转场改 `none` |
| 中文字幕是方块 | 字体没指定或指定了拉丁字体 | `--font-name MicrosoftYaHeiBold.ttc` |
| terms 阶段报错 | `deepseek-v4-flash` 模型名可能不存在 | 用 `--video-terms` 手填英文关键词 |
