# Hermes Local Team

> 不换模型、不改 Hermes 源码，只通过架构重构、原生专家分工、精简常驻人设与确定性校验，把本地 **Qwen4-35B-A3B** 在 60 道极限测试题上的综合得分从 **71.7 提升到 92.1（+20.4 分）**。

本仓库整理并脱敏了完整的 **leader + 9 位 Hermes 原生专家** 配置、专属实务技能、3 套确定性 HTML 报告模板、**60 题核心极限测试集 + 40 题增量测试集 + 45 题常驻判断回归测试**，以及可直接复用的强模型调优提示词。

- 配套实战长文：[Rex 个人主页](https://rex.openduckframe.cn/knowledge/ai/hermes-local-team.html)

---

## 一、优化前后实测对比

**测试环境**：同一台 Mac、同一个本地模型 `Qwen4-35B-A3B (oQ6e + DFlash2)`、同一套 60 道极限测试题，零源码修改。

### 1. 整体能力对比

| 测试指标 | 初始 | 优化后 | 变化 |
|---|---:|---:|---:|
| **综合评分** | **71.7** | **92.1** | **↑20.4** |
| 精确交付能力 | 35.0 | 86.3 | ↑51.3 |
| 工具决策能力 | 96.3 | 100.0 | ↑3.7 |
| 开放判断能力 | 83.8 | 90.0 | ↑6.2 |
| 完全正确率 | 60.0% | 81.7% | ↑21.7 个百分点 |
| 满分题数 | 36/60 | 49/60 | ↑13 |
| 总得分 | 172/240 | 221/240 | ↑49 |
| 总失分 | 68 | 19 | **减少 72.1%** |

### 2. 十大原生智能体对比（9 涨 1 平 0 退步）

每个岗位独立测试 6 道题，统一折算为百分制：

| 智能体 | 初始评分 | 优化后评分 | 提升分值 |
|---|---:|---:|---:|
| 知识库工程师 (`knowledge-expert`) | 66.7 | **100.0** | +33.3 |
| 科研方法审稿人 (`science-expert`) | 66.7 | **100.0** | +33.3 |
| 教培与文档编辑 (`document-expert`) | 54.2 | **87.5** | +33.3 |
| 视觉与交互设计师 (`design-expert`) | 50.0 | **79.2** | +29.2 |
| 视频剪辑师 (`video-expert`) | 66.7 | **95.8** | +29.2 |
| 总协调 (`leader`) | 58.3 | **75.0** | +16.7 |
| 内容主笔 (`marketing-expert`) | 79.2 | **95.8** | +16.7 |
| 数据分析师 (`data-expert`) | 83.3 | **91.7** | +8.3 |
| 调研分析师 (`research-expert`) | 95.8 | **100.0** | +4.2 |
| 软件工程师 (`coding-expert`) | 95.8 | **95.8** | 0.0 |
| **综合平均** | **71.7** | **92.1** | **+20.4** |

---

## 二、核心设计原则（踩坑总结）

1. **只留原生自进化专家，停用静态外部角色卡**：原先 283 张外部角色卡无法随任务自进化，全部停用，只保留 Hermes 原生的 `leader` + 9 个领域专家，确保每个岗位都能通过原生技能与独立会话持续沉淀经验。
2. **精简常驻人设，不靠堆 Prompt 提智商**：实测中盲目堆砌通用规则导致输入 Token 翻倍，分数反而从 71.7 掉到 67.1。最终只把“判断边界与核心原则”留在 `SOUL.md`，把操作细则下沉到各岗位的按需技能中。
3. **能用确定性程序校验的，绝不靠本地模型硬算**：金额换算、跨时区日期边界、帧率时长、格式校验、HTML 报告排版全部交给固定脚本和模板，本地模型只负责理解与填充结构化数据。
4. **对齐并发与槽位上限**：将分派上限控制在 `leader + 最多 3 个并行专家`，避免多会话同时抢占本地推理槽位导致失败。
5. **零源码修改**：所有改动严格限制在用户层配置（`~/.hermes/`），不影响 Hermes 后续版本升级。

---

## 三、仓库目录结构

```text
hermes-local-team/
├── config/
│   ├── config.example.yaml          # 模型、上下文与并发配置示例（已脱敏）
│   ├── leader/
│   │   ├── SOUL.md                  # leader 常驻人设与验收规则
│   │   └── skills/team/             # 团队分派、续聊与交接规范
│   └── profiles/                    # 9 个原生专家配置（SOUL.md / AGENTS.md / profile.yaml / 专属技能）
│       ├── coding-expert/           # 软件工程师
│       ├── data-expert/             # 数据分析师
│       ├── design-expert/           # 视觉与交互设计师
│       ├── document-expert/         # 教培与文档编辑
│       ├── knowledge-expert/        # 知识库工程师
│       ├── marketing-expert/        # 内容主笔
│       ├── research-expert/         # 调研分析师（100 分最终版）
│       ├── science-expert/          # 科研方法审稿人
│       └── video-expert/            # 视频剪辑师
├── templates/
│   └── html-visual-report/          # 3 套确定性 HTML 报告模板（film / research / brief）与渲染脚本
├── benchmarks/
│   ├── core-60/                     # 60 道核心极限测试集 + 40 道新增题 + 复测运行脚本
│   ├── standards/                   # 45 道独立于业务技能的常驻判断回归测试
│   └── results/                     # 脱敏实测明细（CSV / 测试摘要 PDF）
└── docs/
    └── optimization-prompts.md      # 用强模型调教本地 Hermes 的 4 步核心提示词
```

---

## 四、快速使用

### 1. 安装配置到本机 Hermes（不改源码）

先把整个 Skill 装进你的 AI 工具，配置、模板和测试集会一起下载。电脑上要有 [Node.js](https://nodejs.org/) 22.20 以上。

```bash
npx skills add Jun-Rex/rex-skills -g --skill hermes-local-team
```

再到装好的 `hermes-local-team` 文件夹里，把配置复制给 Hermes：

> 建议先备份现有的 `~/.hermes/` 目录。

```bash
# 复制 leader 人设与团队技能
cp config/leader/SOUL.md ~/.hermes/SOUL.md
cp -R config/leader/skills/team ~/.hermes/skills/

# 复制 9 个原生专家配置
mkdir -p ~/.hermes/profiles
cp -R config/profiles/* ~/.hermes/profiles/

# 复制 HTML 可视化报告模板技能
cp -R templates/html-visual-report ~/.hermes/skills/
```

对照 `config/config.example.yaml` 调整你本机的本地模型地址、上下文长度与并发限制，然后重启 Hermes 网关即可。

### 2. 复现评测或测试你自己的模型

详见 [`benchmarks/README.md`](benchmarks/README.md)。

### 3. 用强模型帮你按需定制

如果你希望根据自己的业务场景，让强模型（Astra / Codex / Claude 等）帮你做一轮专属体检、重构和极限盲测，可以直接复制 [`docs/optimization-prompts.md`](docs/optimization-prompts.md) 中的 4 步核心提示词。

---

## License

[MIT](LICENSE)
