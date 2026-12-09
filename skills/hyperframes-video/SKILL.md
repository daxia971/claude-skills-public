---
name: hyperframes-video
description: 用 hyperframes（HeyGen 开源 HTML→MP4 引擎）把文字/数据/观点做成带动画的短视频——写 HTML 当画布，渲染成确定性 MP4，适合数据图表视频、信息卡片动画、名人观点卡、视频号素材。当用户说"做动画视频""HTML出视频""用hyperframes做XX""把XX做成视频卡片""信息图转视频""做个视频号素材"时触发。不做口播配音成片（走 mpt-shortvideo）、不剪已有视频（走 video-use）、不做 GIF 动图（走 lanshu）、不做视频转文字（走 video-digest/solo-video-studio）。
---

# hyperframes-video：HTML 出片

## 环境事实（本机已验证，2026-09-10）

- 安装位置：`F:\AI\projects\hyperframes-test\`（**本地安装非全局**，npm 包 hyperframes，CLI 0.8.33）
- 渲染浏览器：本机 Chrome，跑任何 init/render 命令都带环境变量：
  `PUPPETEER_EXECUTABLE_PATH=C:\Users\<you>\AppData\Local\Google\Chrome\Application\chrome.exe`
- **必带** `HYPERFRAMES_SKIP_SKILLS=1`——阻止它往 `.claude\skills` 灌自带的 20 个技能（铁律，别污染技能目录）
- ffmpeg 8.1.1 在 PATH 里，无需处理
- 装新依赖一律 `--registry=https://registry.npmmirror.com --cache /d/Temp/npm-cache`
- 首个跑通样例：`demo\`（swiss-grid，10s 方形，渲染约 30s）；项目内 `demo\CLAUDE.md`、`demo\AGENTS.md` 是**composition 合约的本地权威参考**（data-* 时间轴属性、class="clip"、确定性规则），写 HTML 前先读它

## 工作流

1. **一个视频一个子项目**：`cd /f/AI/projects/hyperframes-test && HYPERFRAMES_SKIP_SKILLS=1 npx hyperframes init <项目名> --non-interactive --example blank --resolution <landscape|portrait|square>`
   （视频号/手机竖屏用 portrait，卡片类用 square）
2. **写 composition**：改 `<项目名>\compositions\` 下的 HTML。先读 demo\CLAUDE.md 学合约；动画要 seek-safe（可寻址、确定性），别用 Date.now/随机数
3. **自检**：`npm run check`（lint + 合约校验），报错修到过
4. **渲染**：`npm run render`，产物在 `<项目名>\renders\*.mp4`
5. **校验成片**：`ffprobe` 看时长 + `xxd -l 16` 确认 ftyp 头正常
6. **发给用户**（飞书）：mp4 必须走视频消息——先 `ffmpeg -y -i <mp4> -ss 2 -frames:v 1 cover.jpg` 抽封面，再
   `lark-cli im +messages-send --chat-id <chat> --video ./<mp4> --video-cover ./cover.jpg --as bot`
   ⚠️ `--file` 发 mp4 会报 230055；lark-cli 的本地路径参数只收 **cwd 相对路径**，先 cd 到 renders 目录

## 踩坑档案

- `--file` 发 mp4 → 230055 "file type mismatch"，必须 --video+--video-cover
- init 不带 `--non-interactive` 会卡在交互提示
- 忘带 HYPERFRAMES_SKIP_SKILLS=1 → init 会去 GitHub 拉技能清单（慢且可能写入技能目录）
- 本机 python 是空壳，别用 python 起临时服务器，预览用 `npm run dev`

## 内容来源联动

- 观点学堂某条观点 → 动画卡（数据在 `F:\test\每日观点学堂\index.html` 的 INSIGHTS）
- 公众号文章数据图 → 视频号素材（配合 skills-to-content / book-review-publish 产出）
- 口播稿分镜（oral-script 的"下方HTML要点"）→ 逐段动画，替代 PIL 渲帧管线（待验证，见 video-oral-html 记忆）

## 边界

只管"HTML→成片 MP4"。配音/TTS、字幕烧录、剪辑拼接不归它；需要配音的成片用 mpt-shortvideo 或先出无声片再交 video-use 合成。
