# Attention Router 个人通知中心

同时跑着好几个任务，哪件事值得现在打断你？这个 Skill 让 Codex、Claude Code 和后台任务把要你处理的事交到同一个收件箱：重复的合并，解决了的撤回，能等的攒到固定时间一起说，再等就来不及的才单独提醒。

- 在线介绍：[rex.openduckframe.cn](https://rex.openduckframe.cn/#works/skills)
- 离线演示、后台常驻安装和测试：[Jun-Rex/attention-router](https://github.com/Jun-Rex/attention-router)

## 安装

```bash
npx skills add Jun-Rex/rex-skills -g --skill attention-router
```

电脑上要有 [Node.js](https://nodejs.org/) 22.20 以上。运行时要 Python 3.9 以上。装好后新开一个对话，对 Agent 说：

```text
用 attention-router 接入夜间渲染。成功就别打扰我，超时先查进度，只有我需要选版本时才提醒。
```

文档里提到的 `install.py` 在上面的完整项目里，要让它在后台常驻时才用得到。

本目录和完整项目里的 `skills/attention-router` 内容一致，改动先提交到那边。
