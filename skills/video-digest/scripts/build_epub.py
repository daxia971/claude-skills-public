# -*- coding: utf-8 -*-
"""
零依赖 EPUB 3 打包器(只用 Python 标准库,无需 pip install)。
把一组 markdown 文章打包成 EPUB 电子书,借鉴 youtube-to-ebook 项目的章节结构与排版。

用法:
    python build_epub.py --manifest manifest.json --out 输出.epub

manifest.json 格式:
{
  "title": "视频精华合集 2026-08-07",
  "author": "video-digest",
  "language": "zh-CN",
  "chapters": [
    {
      "title": "章节标题(通常用文章标题)",
      "channel": "频道/作者名",
      "url": "原视频链接",
      "md_file": "文章绝对路径.md"
    }
  ]
}
"""

import argparse
import html
import json
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

STYLE = """
body { font-family: Georgia, "Songti SC", "SimSun", serif; line-height: 1.8; padding: 1em; }
h1 { font-size: 1.5em; margin-top: 1em; border-bottom: 1px solid #ccc; padding-bottom: 0.3em; }
h2 { font-size: 1.3em; margin-top: 1em; }
h3 { font-size: 1.1em; }
.intro { background: #f5f5f5; padding: 1em; border-left: 3px solid #666; margin-bottom: 1.5em; font-size: 0.95em; }
.watch-link { margin-top: 1.5em; padding: 0.5em; background: #f0f0f0; display: block; word-break: break-all; }
blockquote { border-left: 3px solid #999; margin-left: 0; padding-left: 1em; color: #555; }
code { font-family: Consolas, monospace; background: #f0f0f0; padding: 0 0.2em; }
pre { background: #f0f0f0; padding: 0.8em; overflow-x: auto; }
"""


def inline_md(text):
    """行内 markdown → HTML(先转义,再按 代码/加粗/斜体/链接 顺序替换)。"""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', text)
    return text


def md_to_html(md):
    """轻量 markdown → HTML,覆盖标题/列表/引用/代码块/分割线/段落,够用即可。"""
    out, para, in_ul, in_ol, in_code = [], [], False, False, False

    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + inline_md(" ".join(para)) + "</p>")
            para = []

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for line in md.splitlines():
        stripped = line.strip()
        if in_code:
            if stripped.startswith("```"):
                out.append("</pre>")
                in_code = False
            else:
                out.append(html.escape(line))
            continue
        if stripped.startswith("```"):
            flush_para()
            close_lists()
            out.append("<pre>")
            in_code = True
            continue
        if not stripped:
            flush_para()
            close_lists()
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            flush_para()
            close_lists()
            level = len(m.group(1))
            out.append(f"<h{level}>{inline_md(m.group(2))}</h{level}>")
            continue
        if re.match(r"^(-{3,}|\*{3,})$", stripped):
            flush_para()
            close_lists()
            out.append("<hr/>")
            continue
        if stripped.startswith(">"):
            flush_para()
            close_lists()
            out.append("<blockquote><p>" + inline_md(stripped.lstrip("> ")) + "</p></blockquote>")
            continue
        m = re.match(r"^[-*+]\s+(.*)$", stripped)
        if m:
            flush_para()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append("<li>" + inline_md(m.group(1)) + "</li>")
            continue
        m = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if m:
            flush_para()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append("<li>" + inline_md(m.group(1)) + "</li>")
            continue
        para.append(stripped)

    if in_code:
        out.append("</pre>")
    flush_para()
    close_lists()
    return "\n".join(out)


def chapter_xhtml(ch, body_html):
    title = html.escape(ch["title"])
    intro = ""
    if ch.get("channel") or ch.get("url"):
        channel = html.escape(ch.get("channel", ""))
        intro = f'<div class="intro"><p><em>本文根据 <strong>{channel}</strong> 的视频「<strong>{title}</strong>」整理而成。</em></p></div>'
    link = ""
    if ch.get("url"):
        url = html.escape(ch["url"], quote=True)
        link = f'<p class="watch-link">原视频: <a href="{url}">{url}</a></p>'
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="zh-CN">
<head><title>{title}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
{intro}
{body_html}
{link}
</body>
</html>"""


def build(manifest_path, out_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    book_title = manifest.get("title", "视频精华合集")
    author = manifest.get("author", "video-digest")
    lang = manifest.get("language", "zh-CN")
    chapters = manifest["chapters"]
    if not chapters:
        sys.exit("manifest 里没有任何章节")

    book_id = "urn:uuid:" + str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    items, spine, nav_lis = [], [], []
    files = {}
    for i, ch in enumerate(chapters, 1):
        md = Path(ch["md_file"]).read_text(encoding="utf-8")
        name = f"chapter_{i}.xhtml"
        files[f"OEBPS/{name}"] = chapter_xhtml(ch, md_to_html(md))
        items.append(f'<item id="ch{i}" href="{name}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="ch{i}"/>')
        nav_lis.append(f'<li><a href="{name}">{html.escape(ch["title"])}</a></li>')

    nav = f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}">
<head><title>目录</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>目录</h1><ol>
{chr(10).join(nav_lis)}
</ol></nav>
</body>
</html>"""

    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{lang}">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{book_id}</dc:identifier>
<dc:title>{html.escape(book_title)}</dc:title>
<dc:language>{lang}</dc:language>
<dc:creator>{html.escape(author)}</dc:creator>
<meta property="dcterms:modified">{now}</meta>
</metadata>
<manifest>
<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="css" href="style.css" media-type="text/css"/>
{chr(10).join(items)}
</manifest>
<spine>
{chr(10).join(spine)}
</spine>
</package>"""

    container = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w") as z:
        # EPUB 规范: mimetype 必须是首个条目且不压缩
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", STYLE, zipfile.ZIP_DEFLATED)
        for path, content in files.items():
            z.writestr(path, content, zipfile.ZIP_DEFLATED)

    print(f"OK: {out_path} ({len(chapters)} 章, {out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="markdown 文章打包成 EPUB")
    ap.add_argument("--manifest", required=True, help="manifest.json 路径")
    ap.add_argument("--out", required=True, help="输出 .epub 路径")
    args = ap.parse_args()
    build(args.manifest, args.out)
