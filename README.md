# agent-wiki-bootstrap

**一句话：给一个 GitHub token，就能给任意 LLM agent（Claude / GPT / Gemini / 本地模型...）
自动搭建一个跨会话的持久记忆仓库。**

> One token, one command — bootstrap a persistent, git-backed memory wiki that
> any LLM agent can read and maintain across sessions.

---

> ⚠️ **这个仓库（`agent-wiki-bootstrap`）本身不包含任何记忆内容，它只是"造轮子的工具"。**
> 运行下面的脚本会**另外**创建一个新仓库（默认叫 `agent-wiki`），记忆才存在那个新仓库里。
> 如果你想把"已经积累了记忆的仓库"分享给别人/别的 agent，发的应该是那个 **`agent-wiki`** 仓库的地址，
> 而不是这个工具仓库的地址——把这个仓库地址发给 agent，对方只会拿到一个"能帮别人建记忆库的脚本"，
> 不会自动获得任何已有记忆。两者的区分见 [`docs/PROMPTS.md`](docs/PROMPTS.md)。

---

## 这是什么

AI agent 每次对话结束，记忆就清零了。这个工具解决的问题很简单：

把每次对话的原文和从中提炼出的知识，都存进一个 GitHub 仓库，用两层结构组织：

```
raw/     ← 原始对话记录，不可变，只增不改（证据层）
wiki/    ← 从 raw/ 提炼出的结构化知识：实体、概念、综合分析（提炼层）
```

仓库根目录会有一份 `AGENT.md`，任何 agent 只要先读这一份文件，就知道
该怎么读历史、怎么写新内容、怎么处理矛盾信息、怎么 commit。**协议本身
和仓库一起打包，不依赖某个特定平台或某个特定 agent 的系统提示词。**

这个模式参考了 Andrej Karpathy 在 2026 年提出的 "LLM Wiki" 思路（用持续
维护的结构化 wiki 替代每次从零检索的 RAG）。

## 为什么不是直接存聊天记录

单纯的聊天记录堆在一起，查东西还是要重新翻一遍。这个工具的核心价值在
`wiki/` 那一层——每次 agent 结束对话前，会把新知识去重、和已有内容交叉
引用、标注矛盾，跨会话累积出的是**结构化知识**，而不是原始文本的堆叠。

## 快速开始

```bash
python3 setup_agent_wiki.py --token ghp_你的GitHub_token
```

只需要一个 token，脚本会自动：

1. 用 token 查出你的 GitHub 用户名
2. 创建一个私有仓库（默认名 `agent-wiki`）
3. 生成骨架：`raw/`、`wiki/`、`SCHEMA.md`、`AGENT.md`、`README.md`
4. `git init` → 提交 → push

常用参数：

```bash
# 自定义仓库名 / 改成公开仓库
python3 setup_agent_wiki.py --token ghp_xxx --repo-name my-memory --public

# 用环境变量传 token，不留在 shell history 里（推荐）
export GITHUB_TOKEN=ghp_xxx
python3 setup_agent_wiki.py
```

**Token 权限要求：** 经典 PAT 需要 `repo` scope；fine-grained PAT 需要
Repository permissions → Contents（读写）+ Administration（读写，用于建仓库）。
建议用 fine-grained token 并只授权这一个仓库。

无任何第三方依赖，只要有 `python3` 和 `git` 就能跑。

## 目录结构（生成后）

```
agent-wiki/
├── AGENT.md              ← 任何 agent 先读这个
├── SCHEMA.md              ← 实体类型 / 标签约定
├── README.md
├── raw/
│   ├── conversations/     ← 每次对话原文，YYYY-MM-DD_主题.md
│   └── assets/
└── wiki/
    ├── index.md           ← 知识地图
    ├── log.md             ← 会话时间线
    ├── entities/
    ├── concepts/
    ├── sources/
    └── syntheses/
```

## 怎么让新的 agent 接着用（用的是生成出来的 `agent-wiki`，不是这个工具仓库）

用脚本建好 `agent-wiki` 之后，之后任何时候开新对话，把 **那个新仓库** 的地址
（连同一个有权限的 token）发给 agent 即可，agent 读完 `agent-wiki` 里的
`AGENT.md` 就知道全部规则了：

```
这是我的 agent 持久记忆仓库：https://github.com/<你的用户名>/agent-wiki
Token: ghp_xxxxxxxxxxxx

请先 clone 这个仓库（用 token 认证），读根目录的 AGENT.md，
按里面的协议工作：先读 wiki/index.md + wiki/log.md + SCHEMA.md 了解现状，
这次对话结束前把内容存进 raw/、提炼进 wiki/、更新 index 和 log，然后 commit push。
```

注意这里的地址是 `.../agent-wiki`（内容仓库），**不是** `.../agent-wiki-bootstrap`
（当前这个工具仓库）。分不清两者的区别时，先看下一节的对照表。

更多现成的启动词、以及"分发工具 vs 分发记忆"的完整对照见
[`docs/PROMPTS.md`](docs/PROMPTS.md)。

## 局限性 / 不适合的场景

- 不是数据库，不适合需要强一致性、多用户并发写入的场景
- 不适合存大量二进制文件（图片/视频/PDF）——GitHub 免费账号单文件硬限
  100MB，仓库推荐控制在 1GB 以内；确实需要就用 Git LFS 或外部对象存储
- 知识提炼的质量取决于执行 ingest 的那个 agent 是否认真follow `AGENT.md`
  的流程，工具本身不强制校验

## License

MIT，见 [`LICENSE`](LICENSE)。
