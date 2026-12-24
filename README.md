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
| **[`everyday-ai`](./skills/everyday-ai/)** | 日常 / 用好 AI | 十一句话，让 AI 先问清楚再动手，不替你编，先做一小份给你看。你改完，它把改动总结成三句话，你存着下次再发给它 | 整份贴进豆包、WorkBuddy 就能用，也能装进 Claude Code / Codex | [主页详情](https://rex.openduckframe.cn/#work/everyday-ai) · [使用说明](./skills/everyday-ai/README.md) |
| **[`ai-video`](./skills/ai-video/)** | 自媒体 / 做视频 | 把你的一件真事做成一条 AI 视频：它带你写稿，再找个没看过稿子的 AI 挑毛病，用你自己的声音配音，最后画好画面、配上字幕 | Claude Code / Codex，写稿那几步也能贴进聊天 AI | [主页介绍](https://rex.openduckframe.cn/#works/skills) · [使用说明](./skills/ai-video/README.md) |
| **[`voice-clone`](./skills/voice-clone/)** | 自媒体 / 配音 | 克隆你自己的声音：教你录一段好录音，用免费软件念几句，或者把整篇稿子一句一句配完，念错的重念，再给你一份字幕 | Claude Code / Codex | [主页介绍](https://rex.openduckframe.cn/#works/skills) · [使用说明](./skills/voice-clone/README.md) |
| **[`vfx`](./skills/vfx/)** | 自媒体 / 视效 | 照着 Rex 视频里的特效镜头，做一条你自己的。比如「钻进一个字」：镜头冲进屏幕上的字，穿过小灯、线路和芯片，再退出来，字换成你的 | Claude Code / Codex。Linux 上跑过，Windows 和 Mac 有别的路，看说明 | [主页介绍](https://rex.openduckframe.cn/#works/skills) · [使用说明](./skills/vfx/README.md) |
| **[`hermes-local-team`](./skills/hermes-local-team/)** | 本地 Agent / 多智能体 | 给自己电脑上跑的 AI 助手 Hermes 配一个小团队：一个带头分活，九个各管一摊。模型没换，60 道难题的综合得分从 71.7 提到 92.1 | Hermes / Codex / Claude Code / Astra | [主页详情](https://rex.openduckframe.cn/#work/hermes-local-team) · [实战长文](https://rex.openduckframe.cn/knowledge/ai/hermes-local-team.html) |
| **[`student-resume`](./skills/student-resume/)** | 求职 / 简历重构 | 把旧简历改成能直接投的：每个项目讲清你做了什么、结果怎样。没有的数据不编，缺的替你标出来。国内校招、技术岗、海外英文三种版式 | Claude Code / Codex / Cursor / WorkBuddy | [主页详情](https://rex.openduckframe.cn/#work/student-resume) |
| **[`boss-greeting`](./skills/boss-greeting/)** | 求职 / 打招呼 | 按你的简历和想投的岗位，写一条 BOSS 直聘打招呼消息，再配一句已读不回时的跟进 | Claude Code / Codex，也能整段贴进聊天 AI | [主页介绍](https://rex.openduckframe.cn/#works/skills) |
| **[`one-desk-each`](./skills/one-desk-each/)** | 写代码 / 多个 AI 一起干 | 一人一桌：你说几件小事，它给每件事单独备一份代码，各派一个 AI 去改，改完几个版本一起打开，你说收哪个就收哪个。不用装 Orca | Claude Code / Codex，Mac 和 Linux | [使用说明](./skills/one-desk-each/README.md) |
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
    │   ├── SKILL.md                   # 配音那几步用 voice-clone
    │   └── README.md
    ├── attention-router/              # 个人通知中心：什么时候该打断你
    │   ├── SKILL.md
    │   ├── README.md
    │   ├── agents/                    # Codex 里的显示名和默认提示
    │   ├── references/                # 接入、渠道、交接等说明
    │   └── scripts/                   # 收件箱与路由命令
    ├── boss-greeting/                 # BOSS 直聘打招呼消息
    ├── everyday-ai/                   # 普通人用好 AI 的十一句话
    ├── hermes-local-team/             # 本地多专家 Hermes 配置、报告模板、极限评测集与 4 步调优提示词
    │   ├── SKILL.md
    │   ├── README.md
    │   ├── config/                    # leader + 9 位原生专家 SOUL.md / AGENTS.md / 专属技能
    │   ├── templates/                 # 3 套确定性 HTML 可视化报告模板
    │   ├── benchmarks/                # 60 题核心极限集 + 40 题增量集 + 45 题常驻回归集 + 复测脚本
    │   └── docs/                      # 强模型 4 步调优提示词
    ├── one-desk-each/                 # 一人一桌：几个 AI 同时干几件小事，互不改坏
    │   ├── SKILL.md
    │   ├── README.md
    │   └── scripts/desk.py            # 摆桌子、核对、收下、收拾
    ├── student-resume/                # 校招与技术岗简历重构 Skill
    │   ├── SKILL.md
    │   ├── README.md
    │   ├── profiles.md                # PolicyFlow / Impact / Global 三套模板规范
    │   └── conversion.md              # STAR 与逐页视觉验收清单
    ├── vfx/                           # 视效：照着视频里的特效镜头做一条自己的
    │   ├── SKILL.md                   # 有哪几条、每条都一样的规矩
    │   ├── README.md
    │   └── recipes/                   # 一条片子一个文件夹
    │       └── dive-into-a-word/      # 钻进一个字：RECIPE.md 是做法，source/ 是源码
    └── voice-clone/                   # 克隆你自己的声音
        ├── SKILL.md
        ├── README.md
        ├── references/                # VoiceStudio 怎么点、整篇稿子怎么配
        └── scripts/dub.py             # 逐句配音、听写核对、拼整轨和字幕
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
