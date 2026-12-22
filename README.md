# Rex Skills

> Rex 公开维护的 **AI Agent Skills 开源合集**——把真实工作流里验证过的规则、架构、模板和评测集沉淀成可直接复用的 Skill，支持 **Claude Code、Codex、Cursor、Hermes、WorkBuddy** 等主流 Agent 工具。
>
> 个人主页与在线介绍：[rex.openduckframe.cn](https://rex.openduckframe.cn/)

## 一条命令安装

```bash
npx skills add Jun-Rex/rex-skills -g
```

粘进终端，用方向键和空格挑要装的 Skill，再选你在用的工具。装好后新开一个对话就能用。`-g` 是装到你的用户目录，在哪个文件夹打开都能用。电脑上要有 [Node.js](https://nodejs.org/) 22.20 以上。

只装其中一个，在后面加上名字：

```bash
npx skills add Jun-Rex/rex-skills -g --skill student-resume
```

---

## 已收录 Skills 目录

| Skill | 方向 | 一句话说明 | 适用工具 | 在线二级页 / 文档 |
|---|---|---|---|---|
| **[`ai-video`](./skills/ai-video/)** | 自媒体 / 做视频 | 先问你要一件真事，再带着你写稿、让另一个 AI 装路人挑毛病、用你自己的声音配音、听写核对、做画面和字幕，也能让你的照片开口说话 | Claude Code / Codex，写稿那几步也能贴进聊天 AI | [使用说明](./skills/ai-video/README.md) |
| **[`hermes-local-team`](./skills/hermes-local-team/)** | 本地 Agent / 多智能体 | 不改 Hermes 源码，用 `leader + 9 位原生专家` 配置、3 套确定性 HTML 报告模板和 60+40+45 极限评测集，把本地 Qwen4-35B 实测从 **71.7 提升到 92.1 分（+20.4）** | Hermes / Codex / Claude Code / Astra | [主页详情](https://rex.openduckframe.cn/#work/hermes-local-team) · [实战长文](https://rex.openduckframe.cn/knowledge/ai/hermes-local-team.html) |
| **[`student-resume`](./skills/student-resume/)** | 求职 / 简历重构 | 按 STAR 四段（背景/任务/方案/收益）重构旧简历，精准加粗关键动作与结果，严禁虚构数据，内置国内校招（PolicyFlow）、强工程极简（Impact）、海外英文（Global）三套模板 | Claude Code / Codex / Cursor / WorkBuddy | [主页详情](https://rex.openduckframe.cn/#work/student-resume) |
| **[`boss-greeting`](./skills/boss-greeting/)** | 求职 / 打招呼 | 按你的简历和想投的岗位，写一条 BOSS 直聘打招呼消息，再配一句已读不回时的跟进 | Claude Code / Codex，也能整段贴进聊天 AI | [主页介绍](https://rex.openduckframe.cn/#works/skills) |
| **[`attention-router`](./skills/attention-router/)** | 通知 / 效率 | 合并 Codex、Claude Code 和后台任务的提醒，重复的合并、解决的撤回，只在需要你做决定时打扰你 | Codex / Claude Code | [主页介绍](https://rex.openduckframe.cn/#works/skills) · [完整项目](https://github.com/Jun-Rex/attention-router) |

*(本仓库会持续更新，后续对外公开的个人工作流、开发与创作类 Skill 都会统一收录在 `skills/` 目录下。)*

---

## 仓库结构

```text
rex-skills/
├── README.md                          # 总目录与使用指南
├── LICENSE                            # MIT License
├── scripts/check.py                   # 合并前自动跑：目录、名称、说明是否齐全
└── skills/
    ├── ai-video/                      # 拿一件真事，做一条 AI 视频
    │   ├── SKILL.md
    │   ├── README.md
    │   ├── references/voice.md        # 录六种语气、装配音模型、怎么跑
    │   └── scripts/dub.py             # 逐句配音、听写核对、拼整轨和字幕
    ├── attention-router/              # 个人通知中心：什么时候该打断你
    │   ├── SKILL.md
    │   ├── README.md
    │   ├── agents/                    # Codex 里的显示名和默认提示
    │   ├── references/                # 接入、渠道、交接等说明
    │   └── scripts/                   # 收件箱与路由命令
    ├── boss-greeting/                 # BOSS 直聘打招呼消息
    ├── hermes-local-team/             # 本地多专家 Hermes 配置、报告模板、极限评测集与 4 步调优提示词
    │   ├── SKILL.md
    │   ├── README.md
    │   ├── config/                    # leader + 9 位原生专家 SOUL.md / AGENTS.md / 专属技能
    │   ├── templates/                 # 3 套确定性 HTML 可视化报告模板
    │   ├── benchmarks/                # 60 题核心极限集 + 40 题增量集 + 45 题常驻回归集 + 复测脚本
    │   └── docs/                      # 强模型 4 步调优提示词
    └── student-resume/                # 校招与技术岗简历重构 Skill
        ├── SKILL.md
        ├── README.md
        ├── profiles.md                # PolicyFlow / Impact / Global 三套模板规范
        └── conversion.md              # STAR 与逐页视觉验收清单
```

---

## 没有 Node.js 时

把仓库下载下来，再把需要的 Skill 文件夹复制到你在用的工具目录：

```bash
git clone https://github.com/Jun-Rex/rex-skills.git
```

| Agent 工具 | 默认技能目录 | 示例命令（以 `student-resume` 为例） |
|---|---|---|
| **Claude Code** | `~/.claude/skills/` | `cp -R rex-skills/skills/student-resume ~/.claude/skills/` |
| **Codex** | `~/.codex/skills/` | `cp -R rex-skills/skills/student-resume ~/.codex/skills/` |
| **Hermes** | `~/.hermes/skills/` | `cp -R rex-skills/skills/hermes-local-team ~/.hermes/skills/` |
| **其他兼容 Agent** | `~/.agents/skills/` | `cp -R rex-skills/skills/<skill-name> ~/.agents/skills/` |

> 如果要完整部署 `hermes-local-team` 的 10 个原生角色配置（`leader` + 9 位专家）与报告模板，请参考 [`skills/hermes-local-team/README.md`](./skills/hermes-local-team/README.md) 中的安装命令。

### 让 Agent 帮你装

也可以把本仓库链接或具体 Skill 目录发给正在使用的 Agent，例如：

```text
请阅读 https://github.com/Jun-Rex/rex-skills 中 skills/student-resume 的内容，帮我安装到本机技能目录，并用它按国内校招版（PolicyFlow）重构我提供的简历。
```

---

## 隐私与开源约定

1. **严格脱敏**：本仓库所有 Skill、配置、模板与测试集均已去除私人路径、账号、凭据、真实学员/客户信息。
2. **零侵入**：所有配置仅作用于用户层目录，不修改宿主工具源码，不影响官方版本升级。
3. **欢迎交流与反馈**：遇到问题或有更好的改进思路，欢迎提 Issue / PR，或前往 [Rex 个人主页](https://rex.openduckframe.cn/) 查看配套文章与演示。

---

## License

[MIT](LICENSE)
