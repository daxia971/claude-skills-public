#!/usr/bin/env python3
"""
禅道提单脚本
用法见 SKILL.md。配置存储于 ~/.zentao-config.json，Token 缓存于 ~/.zentao-token.json
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    print("ERROR: 缺少依赖，请运行: pip install requests")
    sys.exit(1)

CONFIG_PATH = Path.home() / ".zentao-config.json"
TOKEN_PATH  = Path.home() / ".zentao-token.json"


# ─────────────────────────────────────────
# 配置 & Token
# ─────────────────────────────────────────

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def save_config(url: str, account: str, password: str) -> None:
    CONFIG_PATH.write_text(
        json.dumps({"url": url.rstrip("/"), "account": account, "password": password},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_token() -> str | None:
    if not TOKEN_PATH.exists():
        return None
    data = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
    if data.get("expires_at", 0) < time.time():
        return None
    return data.get("token")


def save_token(token: str) -> None:
    TOKEN_PATH.write_text(
        json.dumps({"token": token, "expires_at": time.time() + 3600 * 8},
                   ensure_ascii=False),
        encoding="utf-8",
    )


def get_token(cfg: dict) -> str:
    cached = load_token()
    if cached:
        return cached
    return login(cfg)


def login(cfg: dict) -> str:
    url = f"{cfg['url']}/api.php/v1/tokens"
    resp = requests.post(url, json={"account": cfg["account"], "password": cfg["password"]}, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    token = data.get("token") or data.get("data", {}).get("token")
    if not token:
        print(f"ERROR: 登录失败，返回：{data}")
        sys.exit(1)
    save_token(token)
    return token


def api_get(cfg: dict, path: str, params: dict = None) -> dict:
    token = get_token(cfg)
    headers = {"Token": token, "Content-Type": "application/json"}
    resp = requests.get(f"{cfg['url']}/api.php/v1{path}", headers=headers,
                        params=params, timeout=15)
    if resp.status_code == 401:
        # Token 失效，重新登录
        TOKEN_PATH.unlink(missing_ok=True)
        token = login(cfg)
        headers["Token"] = token
        resp = requests.get(f"{cfg['url']}/api.php/v1{path}", headers=headers,
                            params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def api_put(cfg: dict, path: str, data: dict) -> dict:
    token = get_token(cfg)
    headers = {"Token": token, "Content-Type": "application/json; charset=utf-8"}
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    resp = requests.put(f"{cfg['url']}/api.php/v1{path}", headers=headers,
                        data=body, timeout=30)
    if resp.status_code == 401:
        TOKEN_PATH.unlink(missing_ok=True)
        headers["Token"] = login(cfg)
        resp = requests.put(f"{cfg['url']}/api.php/v1{path}", headers=headers,
                            data=body, timeout=30)
    resp.raise_for_status()
    return resp.json() if resp.text.strip().startswith("{") else {}


def api_post(cfg: dict, path: str, data: dict) -> dict:
    token = get_token(cfg)
    headers = {"Token": token, "Content-Type": "application/json"}
    resp = requests.post(f"{cfg['url']}/api.php/v1{path}", headers=headers,
                         json=data, timeout=15)
    if resp.status_code == 401:
        TOKEN_PATH.unlink(missing_ok=True)
        token = login(cfg)
        headers["Token"] = token
        resp = requests.post(f"{cfg['url']}/api.php/v1{path}", headers=headers,
                             json=data, timeout=15)
    resp.raise_for_status()
    return resp.json()


# ─────────────────────────────────────────
# 功能函数
# ─────────────────────────────────────────

def cmd_check_config() -> None:
    cfg = load_config()
    if cfg.get("url") and cfg.get("account") and cfg.get("password"):
        print("CONFIG_OK")
    else:
        print("CONFIG_MISSING")


def cmd_setup(url: str, account: str, password: str) -> None:
    save_config(url, account, password)
    # 验证连接
    cfg = load_config()
    try:
        login(cfg)
        print("SETUP_OK: 配置保存成功，登录验证通过")
    except Exception as e:
        print(f"SETUP_ERROR: 配置已保存，但登录失败：{e}")


def cmd_list_projects() -> None:
    cfg = load_config()
    try:
        data = api_get(cfg, "/projects", {"limit": 100})
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    projects = data.get("projects") or data.get("data") or []
    if not projects:
        print("ERROR: 未找到项目，请检查权限")
        sys.exit(1)
    for p in projects:
        pid = p.get("id")
        name = p.get("name") or p.get("title", "")
        print(f"{pid}:{name}")


def cmd_list_members(project_id: int) -> None:
    cfg = load_config()
    try:
        # 先尝试通过项目获取团队成员
        data = api_get(cfg, f"/projects/{project_id}/team")
    except Exception:
        # 回退：获取所有用户
        try:
            data = api_get(cfg, "/users", {"limit": 200})
        except Exception as e:
            print(f"ERROR: {e}")
            sys.exit(1)

    members = (data.get("members") or data.get("users")
               or data.get("data") or [])
    if not members:
        print("ERROR: 未找到成员")
        sys.exit(1)
    for m in members:
        account  = m.get("account") or m.get("id", "")
        realname = m.get("realname") or m.get("name") or account
        print(f"{account}:{realname}")


def cmd_upload_image(image_path: str) -> None:
    cfg = load_config()
    path = Path(image_path)
    if not path.exists():
        print(f"ERROR: 文件不存在：{image_path}")
        sys.exit(1)

    token = get_token(cfg)
    headers = {"Token": token}
    with open(path, "rb") as f:
        files = {"imgFile": (path.name, f, "image/png")}
        resp = requests.post(f"{cfg['url']}/api.php/v1/files",
                             headers=headers, files=files, timeout=30)
    if resp.status_code == 401:
        TOKEN_PATH.unlink(missing_ok=True)
        token = login(cfg)
        headers["Token"] = token
        with open(path, "rb") as f:
            files = {"imgFile": (path.name, f, "image/png")}
            resp = requests.post(f"{cfg['url']}/api.php/v1/files",
                                 headers=headers, files=files, timeout=30)
    try:
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"UPLOAD_FAILED: {e}")
        sys.exit(1)

    file_id = (data.get("id") or data.get("data", {}).get("id")
               or (data.get("files") or [{}])[0].get("id"))
    if not file_id:
        print(f"UPLOAD_FAILED: 返回数据中未找到文件ID，返回：{data}")
        sys.exit(1)
    print(f"FILE_ID:{file_id}")


def cmd_submit(project_id: int, title: str, steps: str,
               severity: int, pri: int, assigned_to: str,
               file_ids: str = "", product_id: int = 0,
               bug_type: str = "codeerror") -> None:
    cfg = load_config()

    # 产品 ID 优先用显式传入的；否则从项目反查（禅道 Bug 必须关联产品）
    if not product_id:
        try:
            proj_data = api_get(cfg, f"/projects/{project_id}")
            products = (proj_data.get("products") or
                        proj_data.get("data", {}).get("products") or [])
            product_id = products[0] if products else 0
        except Exception:
            product_id = 0
    # 仍拿不到就报错，别提交一个 product=0 的废单
    if not product_id:
        print("ERROR: 未能确定产品 ID。请用 --product-id 显式指定"
              "（禅道 bug 列表 URL 里的 productID=xx）")
        sys.exit(1)

    payload: dict = {
        "product":    product_id,
        "project":    project_id,
        "title":      title,
        "steps":      steps or "",
        "severity":   severity,
        "pri":        pri,
        "assignedTo": assigned_to,
        "type":       bug_type,
    }

    if file_ids:
        ids = [i.strip() for i in file_ids.split(",") if i.strip()]
        if ids:
            payload["files"] = ids

    try:
        result = api_post(cfg, "/bugs", payload)
    except requests.HTTPError as e:
        print(f"ERROR: 提单失败 HTTP {e.response.status_code}：{e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    bug_id = (result.get("id") or result.get("data", {}).get("id")
              or result.get("bug", {}).get("id"))
    if not bug_id:
        print(f"ERROR: 提单失败，返回：{result}")
        sys.exit(1)

    bug_url = f"{cfg['url']}/bug-view-{bug_id}.html"
    print(f"BUG_URL:{bug_url}")
    print(f"BUG_ID:{bug_id}")


def cmd_update(bug_id: int, title: str = "", steps: str = "",
               severity: int = 0, pri: int = 0, assigned_to: str = "") -> None:
    """更新已存在的 Bug（只提交非空字段）。steps 支持 HTML，<img> 会被保留渲染。"""
    cfg = load_config()
    fields: dict = {}
    if title:
        fields["title"] = title
    if steps:
        fields["steps"] = steps
    if severity:
        fields["severity"] = severity
    if pri:
        fields["pri"] = pri
    if assigned_to:
        fields["assignedTo"] = assigned_to
    if not fields:
        print("ERROR: 没有要更新的字段")
        sys.exit(1)
    try:
        api_put(cfg, f"/bugs/{bug_id}", fields)
    except requests.HTTPError as e:
        print(f"ERROR: 更新失败 HTTP {e.response.status_code}：{e.response.text}")
        sys.exit(1)
    # 回读校验
    got = api_get(cfg, f"/bugs/{bug_id}")
    print(f"UPDATE_OK:{bug_id}")
    print(f"TITLE:{got.get('title', '')}")
    print(f"IMG_IN_STEPS:{'<img' in (got.get('steps') or '')}")
    print(f"BUG_URL:{cfg['url']}/bug-view-{bug_id}.html")


# ─────────────────────────────────────────
# 入口
# ─────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="禅道提单脚本")
    parser.add_argument("--check-config",   action="store_true")
    parser.add_argument("--setup",          action="store_true")
    parser.add_argument("--list-projects",  action="store_true")
    parser.add_argument("--list-members",   action="store_true")
    parser.add_argument("--upload-image",   action="store_true")
    parser.add_argument("--submit",         action="store_true")
    parser.add_argument("--update",         action="store_true")
    parser.add_argument("--bug-id",         type=int, default=0)

    # setup
    parser.add_argument("--url",        default="")
    parser.add_argument("--account",    default="")
    parser.add_argument("--password",   default="")

    # list-members / submit
    parser.add_argument("--project-id", type=int, default=0)
    parser.add_argument("--product-id", type=int, default=0)

    # upload-image
    parser.add_argument("--image-path", default="")

    # submit
    parser.add_argument("--title",       default="")
    parser.add_argument("--steps",       default="")
    # 长正文 / 含引号的 HTML 用文件传，避免 PowerShell 剥引号和命令行长度限制
    parser.add_argument("--steps-file",  default="")
    parser.add_argument("--title-file",  default="")
    parser.add_argument("--severity",    type=int, default=3)
    parser.add_argument("--pri",         type=int, default=3)
    parser.add_argument("--assigned-to", default="")
    parser.add_argument("--file-ids",    default="")
    # 禅道 bug 类型：codeerror/designdefect/config/install/security/performance/standard/others 等
    parser.add_argument("--type",        dest="bug_type", default="codeerror")

    args = parser.parse_args()

    # 文件传参优先（UTF-8），避免 shell 转义问题
    if args.steps_file:
        args.steps = Path(args.steps_file).read_text(encoding="utf-8")
    if args.title_file:
        args.title = Path(args.title_file).read_text(encoding="utf-8").strip()

    if args.check_config:
        cmd_check_config()
    elif args.setup:
        cmd_setup(args.url, args.account, args.password)
    elif args.list_projects:
        cmd_list_projects()
    elif args.list_members:
        cmd_list_members(args.project_id)
    elif args.upload_image:
        cmd_upload_image(args.image_path)
    elif args.update:
        cmd_update(
            bug_id      = args.bug_id,
            title       = args.title,
            steps       = args.steps,
            severity    = args.severity if args.severity != 3 else 0,
            pri         = args.pri if args.pri != 3 else 0,
            assigned_to = args.assigned_to,
        )
    elif args.submit:
        cmd_submit(
            project_id  = args.project_id,
            title       = args.title,
            steps       = args.steps,
            severity    = args.severity,
            pri         = args.pri,
            assigned_to = args.assigned_to,
            file_ids    = args.file_ids,
            product_id  = args.product_id,
            bug_type    = args.bug_type,
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
