# 用 VoiceStudio 念几句

[VoiceStudio](https://github.com/debpalash/VoiceStudio) 是开源软件，免费，不用注册，装在自己电脑上，声音在本机生成。有中文界面。

下面的按钮名字照 0.6.2 的中文界面写，软件更新快，对不上就看[官方中文说明](https://github.com/debpalash/VoiceStudio/blob/main/docs/readme/README_CN.md)。

## 装

- Windows 10、11，M 系列芯片的 Mac，Linux 都行。Intel 芯片的 Mac 不能在本机跑。
- 没有好显卡也能用，处理器跑，慢一些。
- 硬盘留 10G。软件本身不到 200M，第一次打开还要下运行环境和模型，好几个 G。

到[发布页](https://github.com/debpalash/VoiceStudio/releases/latest)下对应的安装包。替用户装的话，照[官方写给 AI 的安装说明](https://github.com/debpalash/VoiceStudio/blob/main/docs/install/agent.md)做，**下模型之前告诉他多大、许可是什么，等他点头**。

国内下模型慢，软件会自己换到镜像站。没换的话，到设置的模型那页手动选。

Mac 上提示「已损坏，无法打开」，是系统拦了没签名的软件，不是下坏了，照[官方说明](https://github.com/debpalash/VoiceStudio/blob/main/docs/install/macos.md#gatekeeper-quarantine)处理。

## 念

1. 打开「语音克隆」。
2. 把录音拖进「参考录音」，5 到 15 秒，干净的人声。
3. 展开「可选详情」，看「转写文本」。空着它会自己听写，第一次要多装一个听写的模型。听写完扫一眼，整句错的改过来，个别同音字不用管。
4. 在「文稿」里打上要说的话，照 SKILL.md 第 4 步的写法。
5. 点「合成音频」。不满意就再点一遍，每遍都不一样。

整篇贴进去也行。自带的模型碰到长稿，会切成十几秒一小段，每段都重新照着录音念，四十秒的稿子试过，没走样。只是整篇都是那一段录音的口气，想要有起伏，就按口气分开念，或者用脚本。

## 「风格」那一栏

填「东北话」「四川话」「耳语」这类。填了它，VoxCPM2 就只借嗓子，口气照你写的来。只想原样照着录音说，就空着。

## 换模型

| 模型 | 能不能拿去挣钱 | 什么时候用 |
|---|---|---|
| OmniVoice，自带的 | 不能，CC-BY-NC | 自己玩、试效果，出得快 |
| VoxCPM2 | 能，Apache-2.0 | 接广告、卖课，要更清楚的音质 |

在软件的模型列表里装 VoxCPM2，再切过去。大约 6G，也慢一些。它一口气念超过三十秒，声音容易越来越不像，一次贴一两句。

模型的许可会变，商用前到它自己的主页再看一眼。
