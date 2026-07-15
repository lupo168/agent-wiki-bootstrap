#!/usr/bin/env python3
"""
Agent Wiki Bootstrap
=====================
一句话：给一个 GitHub Personal Access Token，自动创建私有仓库 + 搭建
"raw 证据层 / wiki 提炼层"的持久记忆结构，任何 agent 之后只需要读 AGENT.md
就知道怎么用这个仓库。

用法：
    python3 setup_agent_wiki.py --token ghp_xxxxxxxxxxxx
    python3 setup_agent_wiki.py --token ghp_xxx --repo-name my-memory --public

也可以用环境变量传 token（更安全，不会留在 shell history 里）：
    export GITHUB_TOKEN=ghp_xxxxxxxxxxxx
    python3 setup_agent_wiki.py

Token 权限要求：经典 PAT 需要 "repo" scope；fine-grained PAT 需要
Repository permissions -> Contents: Read and write, Administration: Read and write
（用于创建仓库）。

除标准库外无任何依赖，任何装了 python3 + git 的环境都能直接跑。
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"


# ---------------------------------------------------------------- helpers --

def gh_request(method, path, token, data=None):
    req = urllib.request.Request(
        API + path,
        method=method,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "agent-wiki-setup",
        },
    )
    if data is not None:
        req.data = json.dumps(data).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def run(cmd):
    subprocess.run(cmd, shell=True, check=True)


def write(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def today():
    return datetime.date.today().isoformat()


# ------------------------------------------------------------- templates --

AGENT_MD = """# AGENT.md — 你只需要读这一份

**一句话：这个仓库是跨会话的持久记忆。开始前读 `wiki/index.md` + `wiki/log.md` \
+ `SCHEMA.md`；这次对话原文存进 `raw/`；提炼出的知识写进 `wiki/`；改完 commit + push。**

你是 Claude / GPT / Gemini / 本地模型都无所谓，规则一样。

## 会话开始时（先做这三步）
1. 读 `SCHEMA.md` — 本仓库的实体类型 / 标签约定
2. 读 `wiki/index.md` — 现有知识地图，看已经有哪些页面
3. 读 `wiki/log.md` 最后 20 条 — 最近发生了什么

## 会话结束时（做这五步）
1. **存原文** → `raw/conversations/YYYY-MM-DD_<主题slug>.md`
   只增不改，这是永久证据层，任何时候都不要回头编辑或删除它。

2. **提炼知识** → 更新 `wiki/` 对应文件：
   - `wiki/entities/` — 人、组织、产品、系统等具名事物
   - `wiki/concepts/` — 观点、方法论、框架、决策
   - `wiki/sources/` — 如果对话在处理一份外部资料，给它建一页摘要
   - `wiki/syntheses/` — 跨多个页面的综合分析、对比表

   建页门槛：至少 3 条独立事实才单独建页，否则并入已有页面或只在 log 里提一句。
   已有实体有新信息 → 更新对应文件的 `updated:` 日期。
   发现矛盾（新信息 vs 已有记录不一致）→ **不要静默覆盖**，标注：
   `> ⚠️ 冲突：[来源A] 说 X；[来源B] 说 Y。未解决。`

3. **更新索引** → 在 `wiki/index.md` 里加一行，指向新增/修改的页面

4. **写日志** → 在 `wiki/log.md` 追加一行：
   `## [YYYY-MM-DD] <一句话摘要> | touched: N pages`

5. **提交**：
   ```
   git add -A
   git commit -m "<这次会话做了什么，简短描述>"
   git push
   ```

## 每个 wiki 页面统一用这个 frontmatter
```yaml
---
title: "标题"
type: entity | concept | source | synthesis
tags: [tag1, tag2]      # 用 SCHEMA.md 里定义的标签，不要自己发明新的
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []              # 关联的 raw/ 文件路径
confidence: high | medium | low | unverified
---
```

## 规模建议
| 页面数量 | 策略 |
|---|---|
| < 50 | 直接看 index.md，不用管别的 |
| 50–200 | 按类别拆分 index.md 的小节 |
| 200+ | index.md 里加主题地图 |
| log.md 超过 500 条 | 归档为 `wiki/log-archive-YYYY.md`，新开一个 log.md |

## 不要做的事
- 不要改写或删除 `raw/` 里的内容（不可变证据层）
- 没有新证据时不要静默覆盖已有结论 —— 用冲突标注
- 不要把图片/视频/PDF 等二进制大文件直接塞进仓库，用 Git LFS 或存外部对象存储后放链接
"""

SCHEMA_MD = """# SCHEMA.md — 本仓库的知识组织约定

## 实体类型 (type)
| type | 用途 |
|---|---|
| entity | 具名的人 / 组织 / 产品 / 系统 / 项目 |
| concept | 抽象的想法、方法论、框架、决策 |
| source | 某个外部资料/文档的摘要页 |
| synthesis | 跨多个页面的综合分析、对比表 |

## 标签体系 (tags)
> 新标签先加进这张表再使用，避免标签越加越乱。首次使用前留空即可，
> 由第一个 ingest 的 agent 根据实际内容起步。

| tag | 含义 |
|---|---|
| _(暂无，等待第一次 ingest 时补充)_ | |

## 命名约定
- wiki 文件名：小写 + 短横线，例如 `product-catalog-model.md`
- raw 对话文件名：`YYYY-MM-DD_<主题slug>.md`

## Confidence 定义
- **high** — 多个来源一致确认
- **medium** — 单一来源，但来源可靠
- **low** — 推测 / 未证实
- **unverified** — 待确认

---
> 这个文件由人和 agent 共同维护 —— 发现约定不够用时直接在这里补充，
> 不要各自发明一套互不兼容的规则。
"""

INDEX_MD = """# 知识索引

> 整个 wiki 的地图。每次 agent 新增/修改页面，都要在这里加一行。

## Entities
_(暂无)_

## Concepts
_(暂无)_

## Sources
_(暂无)_

## Syntheses
_(暂无)_
"""

LOG_MD_TEMPLATE = """# 会话日志

> 只增不改，按时间倒序或正序均可，保持一致即可。

## [{date}] init | 仓库初始化，骨架搭建完成
"""

README_MD_TEMPLATE = """# {repo}

这是 {user} 的 Agent 持久记忆仓库，遵循 raw 证据层 + wiki 提炼层的模式。

**任何 agent（Claude / GPT / Gemini / 本地模型...）开始工作前，请先读 [`AGENT.md`](./AGENT.md) —— 一份文件说清楚全部规则。**

## 结构
```
raw/            原始对话记录，不可变
  conversations/
  assets/
wiki/           从 raw/ 提炼出的结构化知识
  entities/
  concepts/
  sources/
  syntheses/
  index.md      知识地图
  log.md        会话时间线
SCHEMA.md       本仓库的组织约定
AGENT.md        agent 操作手册（先读这个）
```
"""

GITIGNORE = """*.log
.DS_Store
node_modules/
__pycache__/
*.pyc
"""


# ------------------------------------------------------------------ main --

def main():
    ap = argparse.ArgumentParser(description="一键搭建 Agent 持久记忆的 GitHub 仓库")
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"),
                     help="GitHub Personal Access Token（需要 repo 权限）。"
                          "也可用环境变量 GITHUB_TOKEN 传入，更安全。")
    ap.add_argument("--repo-name", default="agent-wiki", help="仓库名，默认 agent-wiki")
    ap.add_argument("--public", action="store_true", help="默认创建私有仓库，加这个参数改为公开")
    ap.add_argument("--dir", default=None, help="本地目录，默认为 ./<repo-name>")
    args = ap.parse_args()

    if not args.token:
        sys.exit("❌ 没有拿到 token。用 --token 传入，或先 export GITHUB_TOKEN=xxx")

    token = args.token

    print("→ 用 token 查询 GitHub 用户名 ...")
    try:
        user = gh_request("GET", "/user", token)
    except urllib.error.HTTPError as e:
        sys.exit(f"❌ token 无效或权限不足（HTTP {e.code}）。检查 token 是否有 repo 权限。")
    username = user["login"]
    print(f"  用户: {username}")

    print(f"→ 创建仓库 {args.repo_name} ...")
    clone_url = None
    try:
        repo = gh_request("POST", "/user/repos", token, {
            "name": args.repo_name,
            "private": not args.public,
            "description": "Agent persistent memory wiki (raw conversations + curated knowledge)",
            "auto_init": False,
        })
        clone_url = repo["clone_url"]
        print(f"  已创建: {repo['html_url']}  (private={not args.public})")
    except urllib.error.HTTPError as e:
        if e.code == 422:
            print("  仓库名已存在，直接使用现有仓库（不会覆盖已有内容）")
            clone_url = f"https://github.com/{username}/{args.repo_name}.git"
        else:
            sys.exit(f"❌ 创建仓库失败（HTTP {e.code}）: {e.read().decode()}")

    local_dir = args.dir or args.repo_name
    os.makedirs(local_dir, exist_ok=True)
    os.chdir(local_dir)

    print("→ 搭建骨架目录 ...")
    for d in ["raw/conversations", "raw/assets", "wiki/entities",
              "wiki/concepts", "wiki/sources", "wiki/syntheses"]:
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, ".gitkeep"), "w").close()

    write("AGENT.md", AGENT_MD)
    write("SCHEMA.md", SCHEMA_MD)
    write("wiki/index.md", INDEX_MD)
    write("wiki/log.md", LOG_MD_TEMPLATE.format(date=today()))
    write("README.md", README_MD_TEMPLATE.format(repo=args.repo_name, user=username))
    write(".gitignore", GITIGNORE)

    print("→ git init & 首次提交 & push ...")
    if not os.path.isdir(".git"):
        run("git init -b main")
    run("git add -A")
    run('git -c user.email="agent-wiki@local" -c user.name="agent-wiki-setup" '
        'commit -m "init: agent wiki skeleton" --allow-empty')

    push_url = clone_url.replace("https://", f"https://{username}:{token}@")
    # 如果 origin 已存在就更新，不存在就新增
    existing = subprocess.run("git remote", shell=True, capture_output=True, text=True).stdout
    if "origin" in existing.split():
        run(f"git remote set-url origin {push_url}")
    else:
        run(f"git remote add origin {push_url}")
    run("git push -u origin main")

    print(f"\n✅ 完成。仓库地址: https://github.com/{username}/{args.repo_name}")
    print("以后任何 agent，第一步读 AGENT.md，就知道该怎么用这个仓库了。")


if __name__ == "__main__":
    main()
