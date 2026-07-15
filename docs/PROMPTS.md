# 启动词 / Starter Prompts

两种场景，直接复制粘贴给任何 agent 即可，不需要额外解释背景。

---

## 场景 A：第一次搭建（仓库还不存在）

把 `setup_agent_wiki.py` 作为附件上传给 agent，然后发送：

```
帮我用附件里的 setup_agent_wiki.py 脚本，创建一个持久记忆仓库。
我的 GitHub token 是：ghp_xxxxxxxxxxxx
直接运行脚本，仓库名用默认的 agent-wiki 就行，创建好之后告诉我仓库地址。
```

任何有代码执行能力的 agent 拿到这句话 + 附件，就能自己跑起来。

---

## 场景 B：仓库已建好，接着用（每次开新对话）

```
这是我的 agent 持久记忆仓库：https://github.com/<你的用户名>/agent-wiki
Token: ghp_xxxxxxxxxxxx

请先 clone 这个仓库（用 token 认证），读根目录的 AGENT.md，
按里面的协议工作：先读 wiki/index.md + wiki/log.md + SCHEMA.md 了解现状，
这次对话结束前把内容存进 raw/、提炼进 wiki/、更新 index 和 log，然后 commit push。
```

agent 读完仓库自带的 `AGENT.md` 就完全知道该干什么——协议跟着仓库走，
不需要你每次重新描述规则。

---

## 安全提醒

Token 明文贴在对话里，会被该平台的对话记录保存下来。建议：

- 用 **fine-grained token**，只授权这一个仓库，不要给整个账号的 `repo` 权限
- 定期去 GitHub → Settings → Developer settings 里 revoke 旧 token、换新的
- 如果 agent 支持终端环境变量（如 Claude Code、本地脚本），优先
  `export GITHUB_TOKEN=xxx`，不要把 token 写进对话正文
