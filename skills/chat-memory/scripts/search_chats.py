# -*- coding: utf-8 -*-
"""
历史会话检索：在本地 FTS5 库中按关键词跨会话检索，返回最相关片段。
用法：
  py search_chats.py "日期筛选 不生效"
  py search_chats.py "禅道 提单" -n 10
  py search_chats.py "无鉴权" --role user     # 只看用户说的
"""
import sqlite3, os, argparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(HERE, 'chat_memory.db')


def make_snip(text, query, width=90):
    low = text.lower()
    pos = -1
    for term in [query] + query.split():
        pos = low.find(term.lower())
        if pos >= 0:
            break
    if pos < 0:
        return text[:220].replace('\n', ' ')
    s = max(0, pos - width)
    e = min(len(text), pos + len(query) + width)
    return ('…' if s > 0 else '') + text[s:e].replace('\n', ' ') + ('…' if e < len(text) else '')


def search(query, limit=8, role=None):
    if not os.path.exists(DB):
        print('库不存在，请先运行: py index_chats.py')
        return
    con = sqlite3.connect(DB)
    rows = []
    # 主检索：FTS5 trigram（>=3字符），按相关度 rank
    if len(query.replace(' ', '')) >= 3:
        try:
            q = '"' + query.replace('"', '') + '"'
            sql = "SELECT session, ts, role, text FROM chat WHERE chat MATCH ?"
            params = [q]
            if role:
                sql += " AND role = ?"
                params.append(role)
            sql += " ORDER BY rank LIMIT ?"
            params.append(limit)
            rows = con.execute(sql, params).fetchall()
        except Exception:
            rows = []
    # 兜底：LIKE 子串（短词或 FTS 无结果时）
    if not rows:
        sql = "SELECT session, ts, role, text FROM chat WHERE text LIKE ?"
        params = ['%' + query + '%']
        if role:
            sql += " AND role = ?"
            params.append(role)
        sql += " ORDER BY ts DESC LIMIT ?"
        params.append(limit)
        rows = con.execute(sql, params).fetchall()
    con.close()
    if not rows:
        print('未找到与「%s」相关的历史记录' % query)
        return
    print('命中 %d 条（关键词: %s）:\n' % (len(rows), query))
    for i, (session, ts, role, text) in enumerate(rows, 1):
        rr = '用户' if role == 'user' else '助手'
        print('[%d] %s  %s  (会话 %s)' % (i, ts[:19], rr, (session or '')[:8]))
        print('    ' + make_snip(text, query))
        print()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('query', help='检索关键词')
    ap.add_argument('-n', '--limit', type=int, default=8)
    ap.add_argument('--role', choices=['user', 'assistant'], default=None)
    a = ap.parse_args()
    search(a.query, a.limit, a.role)
