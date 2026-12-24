"""把逐帧图、字、声音合成成片。帧齐了就能跑，make.py 会调它。
  python compose.py 字 0/2      画飞过的那句话，单独一层，两个进程分着画
  python compose.py            出全部成片，再检查一遍
  python compose.py 整片_带字    只出名字里有这几个字的那条
  python compose.py 小样        把小样的图拼成一条
"""
import sys, os, subprocess, wave, json, re, hashlib
这里 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, 这里)
import numpy as np, cv2
import timeline as T
cv2.setNumThreads(4)
工作 = os.environ.get("NOD_WORK") or os.path.expanduser("~/懂你意思/工作"); 帧根 = 工作 + "/frames"
帧 = 帧根 + "/正式"
字存 = 帧根 + "/字_" + hashlib.md5((os.environ.get("NOD_TEXT") or "懂你意思").encode()).hexdigest()[:8]      # 每句话一个文件夹，换句话不会混
出 = os.environ.get("NOD_OUT") or os.path.dirname(工作) + "/成品"; 查 = os.path.dirname(工作) + "/检查"; os.makedirs(出, exist_ok=True); os.makedirs(查, exist_ok=True)
S = lambda k: T.镜头[k]
声, 声无字 = 出 + "/声音_带字.wav", 出 + "/声音_不带字.wav"
# 名字: (起, 止, 带字, 声音, 片尾渐黑帧数)
清单 = {
    "整片_带字": (0, T.总帧数, True, 声, 0),
    "整片_不带字": (0, T.总帧数, False, 声无字, 0),
    "整片_无声_画面有字": (0, T.总帧数, True, None, 0),      # 没有声音，飞过的字还在
    "分段1_两个大爷点头": (S("S01")[0], S("S03")[1], False, 声无字, 0),
    "分段2_整片城市点头": (S("S07")[0], S("S09")[1], False, 声无字, 0),
    "分段3_山点头": (*S("S10"), False, 声无字, 0),
    "分段4_月亮点头_带字": (*S("S11"), True, 声, 0),
    "分段4_月亮点头_不带字": (*S("S11"), False, 声无字, 0),
    # 接话用：停死一秒，点头，第一条字飞到月亮底下停住，收黑，黑里留低音的尾巴。别人说完一句废话直接接上
    "单独_月亮接话版": (T.动作["月亮停死"][1] - 24, T._E["月亮"]["f0"] + 60, True, 声, 8),
}

def 画(f, 带字):
    if f >= T.镜头["BLK"][0]: return np.zeros((T.H, T.W, 3), np.uint8)
    im = cv2.imread(f"{帧}/{f:04d}.png")
    if im is None or im.shape != (T.H, T.W, 3): raise SystemExit(f"第 {f} 帧没有或坏了，先跑 render.py")
    a, b = T.动作["字飞过"]
    if 带字 and a <= f < b:
        p = f"{字存}/{f:04d}.png"; l = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if l is None: raise SystemExit(f"字层第 {f} 帧没有，先跑 python compose.py 字")
        al = l[..., 3:].astype(np.float32) / 255; im = (im * (1 - al) + l[..., :3] * al + .5).astype(np.uint8)
    return im

def 渲字(k=0, n=1):
    import words as 字
    os.makedirs(字存, exist_ok=True); a, b = T.动作["字飞过"]
    for f in range(a + k, b, n):
        p = f"{字存}/{f:04d}.png"
        if os.path.exists(p): continue
        l = 字.draw(f); t = p[:-4] + f".{os.getpid()}.tmp.png"
        cv2.imwrite(t, l[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 3]); os.replace(t, p)

def 剪声(src, a, b, dst, 收=0):
    w = wave.open(src); r, c, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
    i, j = round(a / T.FPS * r), round(b / T.FPS * r); w.setpos(min(i, w.getnframes())); d = w.readframes(j - i); w.close()
    if sw == 2: x = np.frombuffer(d, "<i2").astype(np.float64) / 32768
    else: q = np.frombuffer(d, np.uint8).reshape(-1, 3).astype(np.int32); q = q[:, 0] | q[:, 1] << 8 | q[:, 2] << 16; x = np.where(q >= 1 << 23, q - (1 << 24), q) / 8388608
    x = x.reshape(-1, c); x = np.r_[x, np.zeros((max(0, j - i - len(x)), c))]
    if (a, b) != (0, T.总帧数):          # 分段两头收干净，不咔哒
        n = min(len(x) // 4, int(.03 * r)); x[:n] *= np.linspace(0, 1, n)[:, None]; m = max(int(.12 * r), round(收 / T.FPS * r * 2.5)); x[-m:] *= np.linspace(1, 0, m)[:, None] ** 1.5
    o = wave.open(dst, "wb"); o.setnchannels(c); o.setsampwidth(2); o.setframerate(r); o.writeframes((np.clip(x, -1, 1) * 32767).round().astype("<i2").tobytes()); o.close()

def 出片(名):
    a, b, 带字, 音, 收 = 清单[名]; mp4 = f"{出}/{名}.mp4"; tmp = f"{出}/.{名}.tmp.mp4"; wav = f"{出}/.{os.getpid()}.wav"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{T.W}x{T.H}", "-r", str(T.FPS), "-i", "-"]
    if 音: 剪声(音, a, b, wav, 收); cmd += ["-i", wav]
    cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart"]
    cmd += ["-c:a", "aac", "-b:a", "320k", "-shortest"] if 音 else ["-an"]
    p = subprocess.Popen(cmd + [tmp], stdin=subprocess.PIPE)
    for f in range(a, b):
        im = 画(f, 带字)
        亮 = min(1, max(0, (b - 14 - f) / 收)) if 收 else 1       # 最后 14 帧全黑
        if 亮 < 1: im = (im * 亮).astype(np.uint8)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("ffmpeg 失败 " + 名)
    if 音: os.remove(wav)
    os.replace(tmp, mp4); print("出好", 名, f"{(b-a)/T.FPS:.2f}s {os.path.getsize(mp4)/1e6:.1f}MB", flush=True)

def 出小样():
    """四张里取一张，每秒放六张，快慢和正片一样。字是这会儿现画的，只画用得上的几张。"""
    import words as 字
    mp4 = 出 + "/小样.mp4"; tmp = 出 + "/.小样.tmp.mp4"; a, b = T.动作["字飞过"]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "960x540", "-r", "6", "-i", "-", "-i", 声, "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for f in range(0, T.总帧数, 4):
        if f >= T.镜头["BLK"][0]: im = np.zeros((540, 960, 3), np.uint8)
        else: im = cv2.imread(f"{帧根}/小样/{f:04d}.png")
        if im is None: raise SystemExit(f"小样第 {f} 帧没有")
        if a <= f < b:
            l = 字.draw(f)[..., [2, 1, 0, 3]].astype(np.float32); al = l[..., 3:] / 255; 预 = cv2.resize(np.dstack([l[..., :3] * al, al]), (960, 540), interpolation=cv2.INTER_AREA)
            im = np.clip(im * (1 - 预[..., 3:]) + 预[..., :3] + .5, 0, 255).astype(np.uint8)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("ffmpeg 失败 小样")
    os.replace(tmp, mp4); print("小样做好了", mp4)

def 拼图(路=None, 带字=True):
    """每半秒一帧，看全片。"""
    fs = list(range(0, T.总帧数, 12)); w, h = 480, 270; 列 = 7; im = np.zeros(((len(fs) + 列 - 1) // 列 * h, 列 * w, 3), np.uint8)
    for i, f in enumerate(fs):
        x = cv2.resize(画(f, 带字), (w, h), interpolation=cv2.INTER_AREA); cv2.putText(x, str(f), (6, 20), 0, .6, (255, 255, 255), 2)
        im[i // 列 * h:(i // 列 + 1) * h, i % 列 * w:(i % 列 + 1) * w] = x
    cv2.imwrite(路 or 查 + "/全片每半秒一帧.png", im)

def 质检():
    """自动查：缺帧坏帧、黑帧、突然闪一下、首尾、规格、响度。写到 检查/质检.txt"""
    报 = []; 坏 = 0; 亮 = np.zeros(T.总帧数); 小 = []
    for f in range(T.总帧数):
        im = cv2.resize(画(f, False), (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32); 小.append(im); 亮[f] = im.mean()
    黑 = [f for f in range(T.镜头["BLK"][0]) if 亮[f] < 6]; 报.append(f"不该黑却黑的帧：{黑 or '没有'}"); 坏 += bool(黑)
    切 = {a for a, _ in T.镜头.values()}; 闪 = []
    for f in range(1, T.镜头["BLK"][0] - 1):
        if f in 切 or f + 1 in 切: continue
        d1, d2, d3 = [np.abs(小[i] - 小[j]).mean() for i, j in ((f, f - 1), (f + 1, f), (f + 1, f - 1))]
        if min(d1, d2) > 2.5 and min(d1, d2) > 2.2 * max(d3, .6): 闪.append(f)
    报.append(f"只闪一帧的地方：{闪 or '没有'}"); 坏 += bool(闪)
    for 名, (a, b, _, 音, _) in 清单.items():
        p = f"{出}/{名}.mp4"; j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-of", "json", p], capture_output=True, text=True).stdout)["streams"]
        v = [s for s in j if s["codec_type"] == "video"][0]; ok = v["codec_name"] == "h264" and (v["width"], v["height"]) == (T.W, T.H) and v["r_frame_rate"] == "24/1" and int(v["nb_read_packets"]) == b - a and (len(j) == 2) == bool(音)
        报.append(f"{'好' if ok else '错'}  {名}  {v['width']}x{v['height']} {v['r_frame_rate']} {v['nb_read_packets']}帧 声音{'有' if len(j)==2 else '无'} {os.path.getsize(p)/1e6:.1f}MB"); 坏 += not ok
    for p in (f"{出}/整片_带字.mp4", f"{出}/整片_不带字.mp4"):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr[-900:]
        I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r); 报.append(f"{os.path.basename(p)} 响度 {I[-1:]} LUFS，真峰值 {P[-1:]} dB"); 坏 += not P or float(P[-1]) > -1
    报.append("结论：" + ("全部通过" if not 坏 else f"有 {坏} 处要看")); open(查 + "/质检.txt", "w").write("\n".join(报) + "\n"); print("\n".join(报)); return 坏

if __name__ == "__main__":
    x = sys.argv[1:]
    if x[:1] == ["字"]: 渲字(*(map(int, x[1].split("/")) if len(x) > 1 else (0, 1)))
    elif x[:1] == ["小样"]: 出小样()
    else:
        渲字()
        for 名 in 清单:
            if not x or x[0] in 名: 出片(名)
        if not x: 拼图(); sys.exit(质检() > 0)
