# 普通人用好 AI

十一句话，写东西、改文章、解难题都用得上。让 AI 先问清楚再动手，不替你编，先做一小份给你看。

要它整理电脑里的文件、定时盯通知，得用 WorkBuddy、Claude Code 这类能动手的 AI。普通聊天对话碰不到你的文件，也不会到点自己跑。

## 不用装，复制就能用

打开[我的主页](https://rex.openduckframe.cn/#work/everyday-ai)，点「复制全文」，贴进豆包、Kimi、WorkBuddy 的对话，接着说你要做什么。也可以打开 [SKILL.md](./SKILL.md) 自己复制。

换一个新对话，要再贴一次。你用的 AI 要是能存固定要求，存进去就不用每次贴。

## 装进 Claude Code、Codex

```bash
npx skills add Jun-Rex/rex-skills -g --skill everyday-ai
```

电脑上要有 [Node.js](https://nodejs.org/) 22.20 以上。装好后新开一个对话，说「用 everyday-ai 帮我写这周的周报」。

## 注意

- 它会先问你几个问题。答得越具体，写出来越像你要的。
- 它写了【待填】的地方，是你没说过的事，自己补上，别空着交。
- 你改完以后，把改好的那一版发回给它，它才总结得出你改了哪里。总结的三句话你存着，下次一起发给它。
- 身份证、客户资料别往里贴。它会提醒你，可贴进去的已经发出去了。
