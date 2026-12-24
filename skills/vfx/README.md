# 照着我的视频，做一条你自己的

我视频里那些特效镜头，源码和做法都放在这儿。你说想换成什么，你的 AI 照着做，做出来的是你自己的一条。

现在有十四条，点进去就是做法：

- [钻进一个字](./recipes/dive-into-a-word/RECIPE.md)：镜头冲进屏幕上的一个字，穿过小灯、线路和芯片，再退出来
- [老己，辛苦了](./recipes/thank-you-me/RECIPE.md)：除夕夜一回头，这一年的 365 个自己都站在身后
- [一扇窗到一座城](./recipes/window-to-city/RECIPE.md)：你的每一次记录亮一扇窗，退远了是一座城
- [愿望灯](./recipes/wish-lanterns/RECIPE.md)：大家的愿望，一条点一盏灯
- [小马和小羊](./recipes/pony-and-lamb/RECIPE.md)：新年动画，最后天上显出你的祝福
- [一个字的诞生](./recipes/birth-of-a-word/RECIPE.md)：一句问话冲进屏幕，十五万个小家伙拼出一句回答
- [手搓地球](./recipes/hand-rolled-earth/RECIPE.md)：两手搓出一颗地球，能换成你自己的手
- [电脑拼成火箭](./recipes/pc-to-rocket/RECIPE.md)：一台电脑炸成 2082 个零件，拼成火箭飞走
- [咖啡落地之前](./recipes/before-coffee-lands/RECIPE.md)：咖啡停在半空，屋里涌满数字
- [塑料凳大迁徙](./recipes/plastic-stool-migration/RECIPE.md)：动物纪录片，主角是一大群塑料凳
- [懂你意思](./recipes/i-get-you/RECIPE.md)：两个大爷点了点头，全宇宙都跟着点头
- [一群人一起往上走](./recipes/crowd-mv/RECIPE.md)：五个快撑不住的人互相扶一把，配你的歌
- [卡着鼓点的 MV](./recipes/beat-synced-mv/RECIPE.md)：一扇窗口跳几年，全踩在你那首歌的拍子上
- [倒着走的钟](./recipes/reverse-clock/RECIPE.md)：全世界倒着走，只有一个人往前走

三条配歌的，歌要你自己准备，用你有权用的。

## 最省事的用法，不用装

点开你想做的那条，把最上面那段话复制给你的 AI，比如[「钻进一个字」的这段](./recipes/dive-into-a-word/RECIPE.md)。

要用能在你电脑上跑命令的 AI，比如 Claude Code、Codex。它会先问你换成什么，再看你的电脑行不行，先做一小条糊的给你看。你点头了，它才做正式的。

## 想装上，以后常用

```bash
npx skills add Jun-Rex/rex-skills -g --skill vfx
```

电脑上要有 [Node.js](https://nodejs.org/) 22.20 以上。中间问你什么，一路按回车就行，最后问要不要再装 `find-skills`，那是安装工具自己的，不想要就选 No。

装好后新开一个对话，说「用 vfx 帮我做一条钻进一个字，换成我的字」。

## 什么电脑能做

每条要求不一样，写在它自己的做法里，AI 会先替你查。大体是这样：

- **Linux**：我就是在 Linux 上做的，要英特尔或 AMD 的处理器，不用显卡。「咖啡落地之前」更挑，很多家用电脑的处理器跑不了。
- **Windows 10、11**：要先装一个微软自带的功能，AI 会带你装，中间可能要重启一次。我自己没在 Windows 上试过，所以先看小样。
- **Mac、很旧的电脑**：苹果芯片的 Mac 有几条能装上，但整条没渲过，先看小样。跑不了的，AI 会带你去网上借一台，比如 GitHub 的 Codespaces。个人账号每月有免费额度，多少以[它官网](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)写的为准。这条路我也没试过，先看小样。

做一条要花不少时间。我那台四核的机器一条大约一到四个小时，你的可能更久，开始前 AI 会按你的电脑算一遍。中间电脑别关、别睡眠。硬盘留 15G，「手搓地球」要 50G。

## 只有豆包、Kimi、ChatGPT 这类聊天 AI

它碰不到你的电脑，得你自己动手贴命令。两个办法：

- 装一个能跑命令的，比如 Claude Code、Codex，再把那段话粘给它。推荐这个。
- 打开 [Codespaces](https://codespaces.new/Jun-Rex/rex-skills)，用 GitHub 账号登录，借一台电脑。再把 [SKILL.md](./SKILL.md) 和那条的 `RECIPE.md` 全文贴给聊天 AI，说「一步一步带我做，每次只给我一段命令」。它给一段，你贴进网页下面的黑框里，再把冒出来的字贴回给它。

## 注意

- 做出来的片子归你，随便发。工具和字体都能免费商用，「手搓地球」的地形数据要写一句来源，做法里有。
- 要花钱、要登录、要重启，AI 会先问你。没问就动手的，叫它停下。
- 密码自己输，别发给 AI。
