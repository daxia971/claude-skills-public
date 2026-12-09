# -*- coding: utf-8 -*-
"""
历史会话索引器：解析 Claude Code 的 JSONL 转录，写入本地 SQLite FTS5 库。
- 数据源(只读)：C:\\Users\\<you>\\.claude\\projects\\<project>\\*.jsonl
- 库文件(F盘)：<skill>\\chat_memory.db
- 增量：按消息 uuid 去重，重复运行只追加新消息，不重建。
用法：
  py index_chats.py                # 索引 f--test 项目
  py index_chats.py --project xxx  # 指定项目目录名
  py index_chats.py --all          # 索引 projects 下所有项目
"""
import sqlite3, json, os, glob, argparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(HERE, 'chat_memory.db')
PROJECTS_ROOT = os.path.join(os.path.expanduser('~'), '.claude', 'projects')
DEFAULT_PROJECT = 'f--test'

# 跳过的噪声块（IDE注入/系统提醒/本地命令/中断标记等，非真实对话）
NOISE_PREFIXES = (
    '<ide_opened_file>', '<ide_selection>', '<system-reminder>',
    '<local-command', '<command-name>', '<command-message>', '<command-args>',
    '[Request interrupted', 'Caveat:', '<command-stdout>',
)


def extract_texts(msg):
    out = []
    c = msg.get('content')
    if isinstance(c, str):
        if c.strip():
            out.append(c.strip())
    elif isinstance(c, list):
        for b in c:
            if isinstance(b, dict) and b.get('type') == 'text':
                t = (b.get('text') or '').strip()
                if t:
                    out.append(t)
    return out


def keep(t):
    s = t.lstrip()
    for p in NOISE_PREFIXES:
        if s.startswith(p):
            return False
    return True


def init_db(con):
    con.execute("CREATE TABLE IF NOT EXISTS seen(uuid TEXT PRIMARY KEY)")
    con.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS chat USING fts5("
        "text, session UNINDEXED, ts UNINDEXED, role UNINDEXED, uuid UNINDEXED,"
        " tokenize='trigram')"
    )


def index(project=None, all_projects=False):
    con = sqlite3.connect(DB)
    init_db(con)
    seen = set(r[0] for r in con.execute("SELECT uuid FROM seen"))
    if all_projects:
        files = glob.glob(os.path.join(PROJECTS_ROOT, '*', '*.jsonl'))
    else:
        proj = project or DEFAULT_PROJECT
        files = glob.glob(os.path.join(PROJECTS_ROOT, proj, '*.jsonl'))
    added = 0
    for fp in files:
        try:
            with open(fp, encoding='utf-8') as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        o = json.loads(line)
                    except Exception:
                        continue
                    if o.get('type') not in ('user', 'assistant'):
                        continue
                    m = o.get('message')
                    if not isinstance(m, dict):
                        continue
                    uuid = o.get('uuid')
                    if not uuid or uuid in seen:
                        continue
                    role = m.get('role') or o.get('type')
                    ts = o.get('timestamp') or ''
                    session = o.get('sessionId') or os.path.basename(fp)[:8]
                    texts = [t for t in extract_texts(m) if keep(t) and len(t) >= 2]
                    seen.add(uuid)
                    con.execute("INSERT OR IGNORE INTO seen(uuid) VALUES(?)", (uuid,))
                    if not texts:
                        continue
                    full = '\n'.join(texts)
                    con.execute(
                        "INSERT INTO chat(text,session,ts,role,uuid) VALUES(?,?,?,?,?)",
                        (full, session, ts, role, uuid))
                    added += 1
        except Exception as e:
            print('skip', fp, e)
    con.commit()
    total = con.execute("SELECT count(*) FROM chat").fetchone()[0]
    con.close()
    print('索引完成: 新增 %d 条, 库内合计 %d 条' % (added, total))
    print('DB =', DB)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true', help='索引所有项目')
    ap.add_argument('--project', default=None, help='指定项目目录名')
    a = ap.parse_args()
    index(project=a.project, all_projects=a.all)
