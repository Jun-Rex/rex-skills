"""给歌词的每个字定时间：把用户给的词对齐到他的歌上，换算成片子里的秒。

python align.py <歌词> <歌.wav> <人声.wav> <SenseVoice 模型目录> <输出.json>
歌词是普通的 lrc 文件，每行开头带时间：[01:02.50]这一行唱什么。时间差一秒以内都行，每个字的准确时间由这里来找。
"""
import json, re, sys
import numpy as np, soundfile as sf, librosa, onnxruntime as ort, kaldi_native_fbank as knf
import beats as J
from beats import B, 秒

副 = float(J.设["副歌在歌的第几秒"]); 片 = lambda t: t - 副 + 秒(B(13)); D = sys.argv[4].rstrip("/") + "/"
行 = []
for l in open(sys.argv[1], encoding="utf-8-sig"):
    标 = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", l); 字 = re.sub(r"[^\w]+", " ", re.sub(r"\[.*?\]", "", l)).strip()
    行 += [(int(m) * 60 + float(s), 字) for m, s in 标]
行.sort(); 段 = []
for (a, 字), z in zip(行, [q[0] for q in 行[1:]] + [1e9]):
    if re.search("[A-Za-z]", 字): print("这一行有英文，字幕只做中文，跳过：", 字); continue
    p = 片(a)      # 只留片子里真放出来的：3.1 到 12.4、13.1 到 19.4
    if 字 and (秒(B(3)) - .3 <= p < 秒(B(12, 4)) - .5 or 秒(B(13)) - .6 <= p < 秒(B(19, 4)) - .3): 段.append((a, min(z, a + 8), 字))
if not 段: sys.exit("片子用到的那一段里没有歌词，看看歌词文件每行前面的时间对不对")
网 = ort.InferenceSession(D + "model.int8.onnx"); 参 = 网.get_modelmeta().custom_metadata_map; 表 = {a: int(b) for a, b in (l.rstrip("\n").rsplit(" ", 1) for l in open(D + "tokens.txt", encoding="utf-8"))}
均, 倒差 = (np.array([float(x) for x in 参[k].split(",")], np.float32) for k in ("neg_mean", "inv_stddev")); 窗, 跳 = int(参["lfr_window_size"]), int(参["lfr_window_shift"])


def 读(p): x, r = sf.read(p); return librosa.resample(x.mean(1).astype(np.float32), orig_sr=r, target_sr=16000)


def 率(x):      # 每 60 毫秒一格，每个字的对数概率
    o = knf.FbankOptions(); o.frame_opts.samp_freq = 16000; o.frame_opts.dither = 0; o.frame_opts.window_type = "hamming"; o.frame_opts.snip_edges = False; o.mel_opts.num_bins = 80; o.mel_opts.high_freq = 0
    f = knf.OnlineFbank(o); f.accept_waveform(16000, (x * 32768).tolist()); f.input_finished(); F = np.stack([f.get_frame(i) for i in range(f.num_frames_ready)])
    P = np.vstack([np.repeat(F[:1], (窗 - 1) // 2, 0), F, np.repeat(F[-1:], 窗, 0)]); X = ((np.stack([P[i * 跳:i * 跳 + 窗].ravel() for i in range(-(-len(F) // 跳))]) + 均) * 倒差).astype(np.float32)[None]
    名 = [q.name for q in 网.get_inputs()]; y = 网.run(None, dict(zip(名, (X, np.array([X.shape[1]], np.int32), np.array([int(参["lang_zh"])], np.int32), np.array([int(参["without_itn"])], np.int32)))))[0][0]
    y = y - y.max(1, keepdims=True); return (y - np.log(np.exp(y).sum(1, keepdims=True)))[4:]


def 贴(lp, 号):   # CTC 强制对齐，给每个字的起点格和把握
    q = [0]; [q.extend((i, 0)) for i in 号]; T, n = len(lp), len(q); V = np.full((T, n), -1e9); K = np.zeros((T, n), int); V[0, 0], V[0, 1] = lp[0, 0], lp[0, q[1]]
    for t in range(1, T):
        for j in range(n):
            c = [(V[t - 1, j], j)] + ([(V[t - 1, j - 1], j - 1)] if j else []) + ([(V[t - 1, j - 2], j - 2)] if j > 1 and q[j] and q[j] != q[j - 2] else []); v, K[t, j] = max(c); V[t, j] = v + lp[t, q[j]]
    j = n - 1 if V[-1, -1] > V[-1, -2] else n - 2; 路 = [j]
    for t in range(T - 1, 0, -1): j = K[t, j]; 路.append(j)
    路 = np.array(路[::-1]); return [(k[0], float(np.mean(lp[k, q[2 * z + 1]]))) for z in range(len(号)) for k in [np.nonzero(路 == 2 * z + 1)[0]]]


人, 混 = 读(sys.argv[3]), 读(sys.argv[2]); M = librosa.power_to_db(librosa.feature.melspectrogram(y=人, sr=16000, n_fft=512, hop_length=80, n_mels=80), ref=np.max, top_db=60)
起音 = librosa.onset.onset_strength(S=M, sr=16000, lag=3, max_size=3); 刻 = np.arange(len(起音)) / 200; h = 160; 响 = np.sqrt(np.convolve(人 ** 2, np.ones(3 * h) / (3 * h), "same"))[::h]; 响 = 20 * np.log10(响 / 响.max() + 1e-6); 出 = []
for a, z, 字 in 段:       # 一行一行对。人声和原混各对一遍，取把握大的，再吸到最近的起音上
    净 = 字.replace(" ", ""); 头, 末 = max(0, a - 1.), min(z + .5, len(人) / 16000); 上 = 0; 时 = []
    try: 号 = [表[c] for c in 净]; A, C = (贴(率(x[int(头 * 16000):int(末 * 16000)]), 号) for x in (人, 混))
    except (KeyError, IndexError):       # 有不认识的字，或者字太密：平均分
        print(f"第 {len(出) + 1} 行对不出每个字的时间，按平均分"); 时 = [a + min(z - a, .45 * len(净)) * i / len(净) for i in range(len(净))]
    else:
        for i in range(len(净)):
            t = 头 + .06 * (A[i][0] if A[i][1] >= C[i][1] - 1 else C[i][0]); w = (刻 > t - .15) & (刻 < t + .07) & (刻 > 上 + .06); 上 = float(刻[w][np.argmax(起音[w] * np.exp(-((刻[w] - t + .03) / .09) ** 2))]) if w.any() else t; 时.append(上)
    q = np.nonzero(响[int((时[-1] + .1) * 100):int((z - .05) * 100)] < -34)[0]; 收 = max(时[-1] + .1 + q[0] / 100 if len(q) else z - .05, 时[-1] + .25); i = iter(时)
    出.append({"字": [[c, 0 if c == " " else round(片(next(i)), 3)] for c in 字], "收": round(min(片(收), 秒(B(19, 4)) + .2 if 片(a) >= 秒(B(13)) - .6 else 秒(B(12, 4)) + .3), 3)})
json.dump(出, open(sys.argv[5], "w", encoding="utf-8"), ensure_ascii=False); print("对好了", len(出), "行歌词")
