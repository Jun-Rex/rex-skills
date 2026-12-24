# 卡着鼓点的 MV

把这段话粘给你的 AI，它就知道怎么做：

```text
下载 https://github.com/Jun-Rex/rex-skills ，先读 skills/vfx/SKILL.md，再读 skills/vfx/recipes/beat-synced-mv/RECIPE.md，照着帮我做一条「卡着鼓点的 MV」。
先问我用哪首歌、年份和屏幕里的字要不要换，再查我的电脑能不能跑，跑不了就告诉我走哪条路。
歌我自己给，要有权用的。先告诉我你打算从歌的第几秒放起，再出小样给我听，我点头了，你说清大概要多久，再渲整条，渲完自己检查好再给我。
我不懂技术，命令你来跑。要花钱、要登录、要重启，先问我。
```

下面写给 AI 看。

## 做出来什么

一条动画 MV，1920×1080，24 帧，一共 128 拍，每分钟 128 拍的歌正好一分钟。镜头钻进一台九十年代的老电脑，一扇窗口跳几年：像素桌面、网吧、聊天和博客、手机，然后猛地停住、全静，一只蓝色小水獭冲破屏幕，跳到今天的桌子上。它每到一个年代，就换成那个年代的画法。

换年代、起跳、弹窗、滑手机、招手，全都落在拍子上。程序会听你的歌，自己量出速度和拍子。

画面和音效全是代码做的，没用别人的素材。歌不带，要用户自己给。

## 先问用户

**1. 用哪首歌？** 要一个音频文件，mp3、m4a、wav 都行。

- 要有权用的：自己写的、买了授权的、写明能免费用的。平台上听得到的歌，不等于能拿来做视频。
- 要四拍子、节奏稳的，至少一分钟。越录越快的现场版、没有鼓的慢歌、三拍子的歌，踩不准。
- 没有歌也行，程序会配一套自己合成的鼓点。

**2. 年份换不换？** 左下角那七个年份，比如换成他自己人生里的七年。只换数字，场景还是老电脑、网吧、手机那几样。

**3. 屏幕里的字换不换？** 能换的有：网吧招牌、聊天的六句话、个人主页、好友名字、彩色大字、今天那段的海报和待办。都写在 `设置.json` 里，不写就用例子里的。

**4. 要不要歌词字幕？** 歌词和每句的时间由他给，有带时间的歌词文件（.lrc）最好。歌词也有版权，和歌一样要有权用。

**不支持的**：换主角、放照片、改竖版。主角的样子写在代码里，换起来等于重做。

## 要什么电脑

- **系统**：Ubuntu 24.04。只在 Linux 上跑过。WSL2 和 Codespaces 里没实跑过，先拿小样看。Mac 上装工具那一步会直接停下，走云端。
- **处理器**：英特尔或 AMD 的 64 位（`uname -m` 是 `x86_64`）。
- **显卡**：不用。
- **核数**：四核跑过。核越多，三维那几步越快。
- **内存**：没量过最少要多少，不到 8G 的先拿小样试。
- **空间**：留 20G。

## 1. 下载，装工具

都在 Linux 里做。先跑 `sudo -n true`：不报错，下面几句你直接跑。已经是 root 就去掉 `sudo`。要密码的话你输不了，**别问用户要密码**：WSL 里在 PowerShell 用 `wsl -d Ubuntu-24.04 -u root -- bash -c "…"` 装，别的电脑请用户自己贴、自己输密码。

第一条装工具和字体，第二条是 Blender 和无界面浏览器要的系统库：

```bash
sudo apt-get update && sudo apt-get install -y git curl xz-utils ffmpeg util-linux fontconfig fonts-unifont fonts-wqy-zenhei fonts-inter fonts-liberation
sudo apt-get install -y libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libcairo2 libcups2t64 libdbus-1-3 libdrm2 libegl1 libgbm1 libgl1 libglib2.0-0t64 libice6 libnspr4 libnss3 libpango-1.0-0 libsm6 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxi6 libxkbcommon0 libxrandr2 libxrender1 libxxf86vm1
```

```bash
[ -d ~/rex-skills ] || git clone --depth 1 https://github.com/Jun-Rex/rex-skills.git ~/rex-skills
```

剩下的不用 `sudo`，第一次跑的时候自己装，放在 `~/.beat-mv-tools`。要下载一两个 G，这会儿没有新图是正常的，别再开一份。装到一半断了，同一条命令再跑一次。

## 2. 填设置

一首歌一个文件夹：

```bash
mkdir -p ~/卡着鼓点的MV/我的歌
cp ~/rex-skills/skills/vfx/recipes/beat-synced-mv/source/settings.example.json ~/卡着鼓点的MV/我的歌/设置.json
```

歌也拷进这个文件夹，再改 `设置.json`：

| 写什么 | 怎么写 |
|---|---|
| 歌 | 文件名，比如 `"歌.mp3"`。留空就用合成的鼓点 |
| 速度 | `null` 是让程序听。没给歌的时候，填 90 到 180 |
| 前半段、后半段从第几秒放 | `null` 是让程序挑，下一步再改 |
| 年份 | 七个，每个四位数字，带引号 |
| 招牌 | 最多 5 个字 |
| 聊天 | 对方的名字，和正好六句话。第一句是对方说的，轮着来，每句最多 11 个字 |
| 主页 | 名字、标题最多 6 个字，正好三行，每行最多 9 个字 |
| 好友、彩字、海报、待办 | 分别要 8、4、4、12 个。最多 7、6、2、6 个字 |
| 字幕 | 见下面。不要就留空 |

英文和数字算半个字。写多了程序会停下来说是哪一句。

字幕写成一行一句，`[开始唱, 唱完, 这一句]`。时间是**歌里**的时间，写秒数或者 `"1:05.2"`：

```json
"字幕": [[12.5, 15.8, "这里是第一句，例子"], ["1:05.2", "1:08.0", "这里是副歌，例子"]]
```

一句里的字平均分时间，一个个亮起来。片子没用到的那几句会自动跳过。

## 3. 看它打算怎么用这首歌

片子要歌里的两段，中间全静六拍：

| 片子第几拍 | 画面 | 放歌的哪儿 |
|---|---|---|
| 0 到 16 | 老房间，慢慢推向老电脑 | 前奏或者安静的地方 |
| 16 到 74 | 撞进屏幕，一路跳到手机 | 紧接着往下放。第 16 拍最好正好鼓进来 |
| 74 到 80 | 停住，只剩一个空输入框 | 不放，全静 |
| 80 到 126 | 小水獭冲出屏幕，今天 | 副歌，一上来就要炸 |

程序会自己挑，挑得对不对要你看。跑小样（下一步）的日志开头有速度、挑的秒数，还有整首歌每 8 拍有多响。照着想：

- 后半段是不是落在副歌的第一下。不是就在 `设置.json` 里填秒数，填个大概就行，会自动挪到最近的一拍上。
- 「踩得住这个拍子」低于八成，跟用户说一声，这首可能不合适。
- 你听不见声音，挑好了把秒数告诉用户，请他自己在播放器里拖过去听一下对不对。
- 改秒数不影响画面，随时能改，只重做声音。

## 4. 出小样

```bash
cd ~/rex-skills/skills/vfx/recipes/beat-synced-mv/source
QUICK=1 nohup bash render.sh ~/卡着鼓点的MV/我的歌 > ~/卡着鼓点的MV/我的歌/小样.log 2>&1 &
```

日志最后一行是「全部完成」才算跑完，`小样/完成` 这个文件也会出现。在 `小样/` 里：

- `成品/整片_配歌.mp4`，480×270，一秒 8 张，发给用户。填了字幕就发带字幕那条。
- `检查/关键画面.jpg` 和两张总览，你先看。

小样一顿一顿的、有点糊是正常的。请用户戴耳机听三个地方：第 16 拍撞进屏幕、停住那一下、小水獭冲出来那一下，声音和画面是不是一起到。

小样要多久没量过，今天那段最慢，占大头。

## 5. 量一量要多久

```bash
cd ~/rex-skills/skills/vfx/recipes/beat-synced-mv/source
ESTIMATE=1 bash render.sh ~/卡着鼓点的MV/我的歌
```

它用正片的尺寸各渲几张，最后一行说整条大约要多少分钟。渲出来的就是正片的图，后面接着用。

我那台四核、没有显卡的机器，58 秒的片子一共渲了大约四小时，今天那段占两个半小时。用户的以量出来的为准。慢歌拍子长，片子长，也更久。

## 6. 渲整条

用户点头了再跑：

```bash
cd ~/rex-skills/skills/vfx/recipes/beat-synced-mv/source
nohup bash render.sh ~/卡着鼓点的MV/我的歌 > ~/卡着鼓点的MV/我的歌/正片.log 2>&1 &
```

日志里每一步有「好了」，按这个顺序走：网页段、老屏内容、大屏内容、窗口内容、镜头表、老房间、今天、合成、音效、铺歌、字幕、导出、检查。看今天那段渲了多少张：

```bash
find ~/卡着鼓点的MV/我的歌/正片/工作/今天 -name '*.png' | wc -l
```

断了先看 `pgrep -f '[r]ender.sh'` 有没有在跑，没有就把同一条命令再跑一遍，只补缺的。`正片/失败` 里写着卡在哪一步，原因在日志里那一步的下面。

换了年份、字或者另一首歌，旧图不能接着用。程序会停下来，说要删哪几个文件夹。换歌最好另开一个文件夹。

## 7. 检查

1. 看 `正片/检查/结果.txt`，最后一行要是「共 0 处不对」。
2. 看 `检查/` 里的七张「连续」图，每张是一次大变化前后二十帧，有没有花屏、白屏。
3. 看 `检查/关键画面.jpg`，它是从做好的视频里抽的。从左到右、从上到下：

| 第几拍 | 看到什么 |
|---|---|
| 1.8 | 午后的老房间，木桌上一台米白的老电脑，屏幕是黑的 |
| 11 | 屏幕亮了，蓝色小水獭探出头 |
| 14.8 | 镜头快贴上屏幕，它转身往里跑，里面开了一扇小窗 |
| 16.6 | 穿过一颗颗红绿蓝的荧光粉，正中是像素世界 |
| 24 | 像素街道，它在蓝白条的路上跑 |
| 33.2 | 网吧，两排老显示器，它在屏幕之间跳 |
| 46.2 | 朝一台大屏幕起跳，屏幕里是下一个年代 |
| 51.7、61.4 | 蓝天、玻璃一样的窗口、音乐播放器，越弹越多 |
| 68.3 | 手机里的信息流，红点、贴纸、一根手指在滑 |
| 76.6 | 白底，只有一个空输入框 |
| 80.3 | 小水獭冲出大屏，蓝色小方块飞得到处都是 |
| 90.5 | 它凑近看镜头 |
| 97 | 桌边坐着，身边浮着一圈窗口 |
| 121 | 老电脑自己亮了，里面的小水獭在招手 |
| 127.5 | 全黑 |

拍数换成秒：拍数 × 60 ÷ 速度。

哪几张坏了，删掉 `工作/` 里对应文件夹的那几张 png，再删 `成片帧` 里同号的，跑同一条命令补上。

## 8. 交给用户

`正片/成品/` 整个拷给他：

| 文件 | 是什么 |
|---|---|
| `整片_配歌.mp4` | 正片 |
| `整片_配歌_带字幕.mp4`、`字幕.srt` | 填了字幕才有 |
| `整片_带鼓点.mp4` | 配合成的鼓点，没有歌 |
| `整片_无声.mp4` | 想在剪辑软件里自己铺歌用这条 |
| `单段_钻进老电脑.mp4`、`单段_走出屏幕.mp4` | 两段短的，适合剪进别的视频 |

`工作/` 最占地方，用 `du -sh` 看看多大。用户说不改了，再问他要不要删。不再做别的歌，`小样/` 和 `~/.beat-mv-tools` 也可以删。

## 想改别的

| 改什么 | 文件 |
|---|---|
| 某个动作早一点晚一点 | `source/timeline.json` |
| 像素街道、网吧、聊天博客、手机 | `source/web/` 里的 `w1.mjs`、`w2.mjs`、`w3.mjs`、`w4.mjs` |
| 小水獭在屏幕里的样子和跑跳 | `source/web/otter.mjs`、`director.mjs`、`director45.mjs` |
| 房间、桌上的东西、镜头 | `source/room/` 里的 `room.py`、`room_props.py`、`room_camera.py` |
| 小水獭在桌上的样子和动作 | `source/room/otter_body.py`、`otter_moves.py` |
| 悬浮窗口里的内容 | `source/windows/windows.mjs` |
| 鼓点和音效 | `source/sound.py` |
| 字幕的样子 | `source/subtitles/subtitles.html` |

- 只改声音、字幕，跑同一条命令就行，不用重渲。改了画面，先删 `工作/` 里那一段的文件夹和 `成片帧`。
- 动作按第几小节第几拍排，不管什么歌都一样，所以换歌不用重排。用户觉得哪个动作该对上歌里的某一下，先挪放歌的秒数，挪不过去再改 `timeline.json`，一次只挪半拍到一拍。
- 第 13 到 19 小节，也就是聊天、博客和手机那段，动作的拍数还写在 `director45.mjs` 里。房间镜头的写在 `room_camera.py` 里。这两处要跟着一起改，大改等于重做，先劝用户换歌里的位置。

## 用了谁的东西

都是装的时候从官方源下载的，仓库里不带。

| 东西 | 许可 |
|---|---|
| [Blender 的 Python 版](https://pypi.org/project/bpy/)，渲房间 | GPL-3.0，只拿来渲，做出来的画面归你 |
| [three.js](https://github.com/mrdoob/three.js)，网页三维 | MIT |
| [Playwright](https://github.com/microsoft/playwright)，开无界面浏览器 | Apache-2.0 |
| [Unifont](https://unifoundry.com/unifont/)，点阵字 | SIL OFL 1.1，也可以选 GPL |
| [文泉驿正黑](http://wenq.org/wqy2/index.cgi?ZenHei)，网吧和聊天的字 | GPL-2，带字体嵌入例外，做视频不受限 |
| [Noto Sans SC](https://github.com/notofonts/noto-cjk)、[站酷快乐体](https://github.com/googlefonts/zcool-kuaile)、[Press Start 2P](https://github.com/google/fonts/tree/main/ofl/pressstart2p)、[Fredoka](https://github.com/google/fonts/tree/main/ofl/fredoka)、[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono)、[Inter](https://github.com/rsms/inter)、[Liberation](https://github.com/liberationfonts/liberation-fonts) | SIL OFL 1.1 |
| [FFmpeg](https://ffmpeg.org/legal.html)，合成视频 | Ubuntu 自带的那版，含 GPL 部分，只拿来用不影响成片 |
| NumPy、SciPy、scikit-image、Numba、Pillow | BSD、MIT 这几种 |

网页那段的调色用了 Stephen Hill 写的 ACES 近似曲线，来自 [Baking Lab](https://github.com/TheRealMJP/BakingLab)，MIT，出处写在 `source/web/engine.mjs` 里，改源码时留着。
