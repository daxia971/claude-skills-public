# Video Digest — 命令参考

约定:`YTDLP="F:\tools\yt-dlp\yt-dlp.exe"`,缓存 `CACHE="F:\tools\yt-dlp\_cache"`。
在 Bash 工具里用正斜杠调用:`/f/tools/yt-dlp/yt-dlp.exe`。首次用先 `mkdir -p /f/tools/yt-dlp/_cache`。

## 抓字幕(首选,不下视频)

```bash
YTDLP=/f/tools/yt-dlp/yt-dlp.exe
CACHE=/f/tools/yt-dlp/_cache
"$YTDLP" --write-subs --write-auto-subs --sub-langs "zh.*,en.*" \
  --skip-download --sub-format "vtt/srt/best" \
  -o "$CACHE/%(id)s.%(ext)s" "URL"
```

- 生成的字幕文件在 `$CACHE`,形如 `<id>.zh.vtt` 或 `<id>.en.vtt`。
- 转纯文本:`node scripts/subs2text.js "$CACHE/<id>.zh.vtt"`(优先中文,没有就用英文)。
- 想先看有没有字幕:加 `--list-subs`(只列不下)。
- 只要没生成任何 .vtt/.srt,就说明无字幕 → 走抽音轨。

## 抽音轨(无字幕时)

```bash
"$YTDLP" -x --audio-format mp3 --audio-quality 5 \
  -o "$CACHE/%(id)s.%(ext)s" "URL"
```

得到 `$CACHE/<id>.mp3` → 交 lark-minutes 转写。

## 本地视频抽音轨(ffmpeg)

```bash
ffmpeg -y -i "输入.mp4" -vn -ac 1 -ar 16000 -b:a 64k "F:/tools/yt-dlp/_cache/local_audio.mp3"
```

- `-vn` 去视频,`-ac 1` 单声道,`-ar 16000` 16k 采样,`-b:a 64k` 压小。转写足够,上传更快。
- lark-minutes 也能直接吃 mp4,但先抽音频文件更小更快。

## 列频道最近视频(关注名单模式)

```bash
"$YTDLP" --flat-playlist --playlist-end 3 -J "https://www.youtube.com/@HANDLE/videos"
```

- 输出 JSON,取 `entries[].id`、`entries[].title`、`entries[].url`。
- 只要最近 7 天的可加 `--dateafter now-7days`(需非 flat 才有日期,或用 entries 顺序取最新 N 条)。
- 用 `config/seen.json` 里的 id 列表过滤掉已总结过的。

## lark-minutes 转写

调用 **lark-minutes** 技能,把 `$CACHE` 里的 mp3/mp4 作为本地音视频文件转成逐字稿,拿回文本后按 SKILL.md 的输出格式提炼。不要用本地 whisper/ffmpeg 硬转写。

## 各平台注意

- **YouTube**:字幕(含自动字幕)覆盖率高,基本走"抓字幕"即可,最省。
- **B站(bilibili/b23.tv)**:yt-dlp 支持;部分视频有 CC 字幕,没有就抽音轨转写。
- **抖音(douyin/v.douyin)**:反爬强,`--write-subs` 常无;可尝试抽音轨,失败就提示用户下载无水印 mp4 给我,别反复重试。
- **微信视频号**:无公开可抓链接,必须用户给 mp4(录屏/保存)。

## 杂志风长文写法(成书模式,提示词精髓来自 youtube-to-ebook/write_articles.py)

把逐字稿改写成中文长文时遵守:

- **用视频标题和简介纠错**:自动字幕常拼错人名/公司名/术语,标题和简介里通常有正确写法;抓字幕时可顺手 `--print "%(description)s"` 拿简介。
- **独立成文**:假设读者没看过视频、零上下文,文章是视频的**替代品**而非补充;禁用"在这个视频里""视频中提到"这类措辞。
- **另起标题**:开头给一个吸引人的标题,不要照抄视频标题。
- **面向聪明的外行**:出现术语或圈内梗就地解释一句。
- **保留干货**:反直觉观点、有记忆点的故事、惊人的数据优先;关键金句以引用形式保留(清理口头禅和转写错误)。
- **长度自定**:按原视频长度和信息密度判断,目标是"一篇让人读得爽的长文",不硬凑字数。

## EPUB 打包(零依赖)

```bash
python scripts/build_epub.py --manifest <目录>/manifest.json --out <目录>/书名.epub
```

- 纯 Python 标准库实现,不需要 pip install;manifest.json 格式见脚本头部注释。
- 每篇文章一章,自动生成目录、章节头(频道+视频标题)和文末原视频链接。
- 校验要点:生成后 zip 首条目须为未压缩的 `mimetype`(脚本已保证)。

## 清理

转写完,`$CACHE` 里的大文件(mp3/mp4/vtt)可删,只保留输出目录的 .md。
