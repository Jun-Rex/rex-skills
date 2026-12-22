# Student Resume 简历重构 Skill

把流水账旧简历按 **STAR 四段（背景 / 任务 / 方案 / 收益）** 重构、精准加粗关键动作与结果、严禁虚构数据，支持国内校招（`PolicyFlow`）、强工程极简（`Impact`）、海外英文（`Global`）三套模板与逐页视觉验收。

- 在线介绍与下载页：[rex.openduckframe.cn/#work/student-resume](https://rex.openduckframe.cn/#work/student-resume)

## 包含文件

- [`SKILL.md`](./SKILL.md)：核心规则、三套模板选择逻辑与防虚构红线
- [`profiles.md`](./profiles.md)：PolicyFlow / Impact / Global 三套模板样式与版面规范
- [`conversion.md`](./conversion.md)：STAR 改写与逐页视觉验收清单

## 快速使用

```bash
npx skills add Jun-Rex/rex-skills -g --skill student-resume
```

电脑上要有 [Node.js](https://nodejs.org/) 22.20 以上。没有的话，把本目录复制到你的 Agent 技能目录，比如 `~/.claude/skills/student-resume/`。装好后新开一个对话，附上旧简历与补充项目说明，输入：

```text
使用 student-resume 技能，按国内校招版（PolicyFlow）重构这份简历，严格一页并标出待核实项。
```
