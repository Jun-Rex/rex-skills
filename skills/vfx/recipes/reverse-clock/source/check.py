"""成片自查：规格、帧数、黑帧、定帧、闪烁、那一种颜色以外的彩色、声音，外加每半秒一格的总览图。
python check.py 成片目录 结果放哪    有硬伤时返回 1
"""
import json, os, subprocess, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import beats as J
from beats import B, 帧

出, 查 = sys.argv[1:3]; os.makedirs(查, exist_ok=True); 伤 = []; 注 = []
def 探(p): return json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", p], capture_output=True, text=True, check=True).stdout)["streams"]
有, 无, 高 = (f"{出}/倒着走的钟_{n}.mp4" for n in ("带鼓点音效", "无声", "高潮_带鼓点音效"))
for p, n, 声 in ((有, J.总帧数, 1), (无, J.总帧数, 0), (高, 帧(B(20)) - 帧(B(13)), 1)):
    s = 探(p); v = [x for x in s if x["codec_type"] == "video"][0]; a = [x for x in s if x["codec_type"] == "audio"]
    ok = (v["width"], v["height"], v["r_frame_rate"], v["codec_name"], int(v["nb_read_frames"]), len(a)) == (J.W, J.H, f"{J.FPS}/1", "h264", n, 声)
    print(os.path.basename(p), v["width"], v["height"], v["r_frame_rate"], v["codec_name"], v["nb_read_frames"], "帧", len(a), "条音轨", "对" if ok else "不对")
    if not ok: 伤.append(f"{os.path.basename(p)} 规格不对")

允黑 = lambda f: f < 帧(B(1, 2)) or 帧(B(19, 4)) - 1 <= f < 帧(B(20)) + 6 or f >= 帧(B(22, 3)) - 1
向色 = np.array(J.红[::-1], float); 向色 -= 向色.mean(); 向色 /= np.linalg.norm(向色) + 1e-6      # 那一种颜色偏向哪边
c = cv2.VideoCapture(有); 上 = None; 亮 = []; 格 = []; 总览 = []; 红 = []; 杂 = []
for f in range(J.总帧数):
    ok, im = c.read()
    if not ok: 伤.append(f"第 {f} 帧读不出"); break
    小 = cv2.resize(im, (320, 180), interpolation=cv2.INTER_AREA); x = 小.astype(np.float32) / 255; L = (x ** 2.2) @ np.float32([.0722, .7152, .2126]); 亮.append(float(L.mean())); 格.append(cv2.resize(L, (32, 18), interpolation=cv2.INTER_AREA))
    if im.max() < 40 and not 允黑(f): 伤.append(f"第 {f} 帧（{J.写法(J.拍于(f))}）是黑的")
    if 上 is not None and np.abs(小.astype(int) - 上).mean() < .05 and not 允黑(f): 注.append(f"第 {f} 帧和上一帧几乎一样")
    上 = 小.astype(int); 彩 = 上 - 上.mean(2, keepdims=True); 朝 = 彩 @ 向色; 红.append(float((朝 > 38).mean())); 杂.append(float(((上.max(2) - 上.min(2) > 30) & (朝 < .7 * np.linalg.norm(彩, axis=2))).mean()))
    if f % (J.FPS // 2) == 0: g = cv2.resize(im, (384, 216), interpolation=cv2.INTER_AREA); cv2.putText(g, f"{J.写法(np.floor(J.拍于(f) * 4) / 4)}  f{f}", (6, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA); 总览.append(g)
while len(总览) % 8: 总览.append(np.zeros_like(总览[0]))
每 = 40
for i in range(0, len(总览), 每): cv2.imwrite(f"{查}/每半秒一格_{i // 每 + 1}.png", np.vstack([np.hstack(总览[k:k + 8]) for k in range(i, min(i + 每, len(总览)), 8)]))
# 闪烁：按通行的防闪标准，四分之一以上的画面在两帧之内一起变亮或一起变暗才算一次，一明一暗算一闪，一秒超过 3 闪不行
G = np.stack(格).reshape(len(格), -1); 上翻 = np.zeros_like(G, bool); 下翻 = np.zeros_like(G, bool); 极 = G[0].copy(); 向 = np.zeros(G.shape[1])
for f in range(1, len(G)):
    d = G[f] - 极; 上翻[f] = (d > .10) & (向 <= 0) & (极 < .8); 下翻[f] = (d < -.10) & (向 >= 0) & (G[f] < .8); 向 = np.where(上翻[f], 1, np.where(下翻[f], -1, 向)); 续 = ((向 > 0) & (d > 0)) | ((向 < 0) & (d < 0)) | 上翻[f] | 下翻[f]; 极 = np.where(续, G[f], 极)
事 = []; 末 = 0
for f in range(1, len(G)):
    u, w = ((翻[f - 1] | 翻[f]).mean() for 翻 in (上翻, 下翻)); 号 = 1 if u > .25 and u >= w else -1 if w > .25 else 0
    if 号 and 号 != 末: 事.append(f); 末 = 号
密 = [sum(f <= e < f + J.FPS for e in 事) for f in range(len(G))]; 最 = int(np.argmax(密)); print(f"闪烁 最密的一秒从第 {最} 帧起，明暗翻 {密[最]} 次，合 {密[最] // 2} 闪（超过 3 闪不行）")
if max(密) > 6: 伤.append(f"闪得太快：第 {最} 帧起一秒里 {密[最] // 2} 闪")
累 = np.cumsum(np.vstack([np.zeros((1, G.shape[1])), 上翻 | 下翻]), 0); 花 = [f for f in range(len(G) - J.FPS) if ((累[f + J.FPS] - 累[f]) > 6).mean() > .25]
if 花: 注.append(f"黑白细纹理动得密，不算频闪但要逐帧看一眼：第 {花[0]} 到 {花[-1] + J.FPS} 帧之间，共 {len(花)} 个一秒窗口")
if max(杂) > .002: 注.append(f"有别的彩色，最多的一帧是第 {int(np.argmax(杂))} 帧，占 {max(杂) * 100:.2f}%")
无红 = [f for f in range(len(红)) if 红[f] < 2e-5 and not 允黑(f)]
注.append(f"画面里看不到那种颜色的有 {len(无红)} 帧" + (f"，从第 {无红[0]} 帧起" if 无红 else ""))
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", 有, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]
print("响度", *[l.strip() for l in r.splitlines() if "I:" in l or "Peak:" in l])
print("注意：", *(注[:12] or ["没有"]), sep="\n  "); print("硬伤：", *(伤[:20] or ["没有"]), sep="\n  "); sys.exit(1 if 伤 else 0)
