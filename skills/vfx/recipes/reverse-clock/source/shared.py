"""各场公用：缓动、齿格、按帧直取的主角布料。"""
import os, hashlib, time
import numpy as np
from beats import *
import beats as J
from mo import *
import mo
from hero import *
from body import walk_pose, STEP, T_STEP, A3, euler, assemble, Pose

HERE = os.path.dirname(os.path.abspath(__file__))
布目录 = os.path.join(mo.家, "cache", "布")


def clamp01(x): return np.clip(x, 0.0, 1.0)
def lerp(a, b, u): return a + (b - a) * u
def ease(x): x = clamp01(x); return x * x * (3 - 2 * x)
def ease5(x): x = clamp01(x); return x ** 3 * (x * (6 * x - 15) + 10)


def snap(x, 过冲=.22, 振=2.2, 衰=6.0):
    """x 从 0 起是「到位以后过了多少」（拍）。0 之前返回 0，到位瞬间冲过头再抖回 1。"""
    x = np.maximum(np.asarray(x, float), 0)
    return np.where(x <= 0, 0.0, 1 - np.exp(-衰 * x * 1.6) * np.cos(2 * np.pi * 振 * x) * (1 + 过冲 * 0))


def 齿格(b, 占=.30):
    """每拍跳一格：整拍那一刻开始转，占 这么多拍转完，带一点过冲。返回累计格数（浮点）。"""
    n = np.floor(b); u = b - n
    v = np.clip(u / 占, 0, 1)
    s = v * v * (3 - 2 * v)
    余 = np.where(u > 占, np.exp(-(u - 占) * 11) * np.sin((u - 占) * 26) * .10, 0)
    return n + s + 余


def catmull(时, 点, b):
    """关键点插值：时 是递增的拍数，点 (n,k)。Hermite 单调时间，端点停住。"""
    时 = np.asarray(时, float); 点 = np.asarray(点, float)
    if b <= 时[0]: return 点[0].copy()
    if b >= 时[-1]: return 点[-1].copy()
    i = int(np.searchsorted(时, b, side="right") - 1); n = len(时)
    def 切(k):
        if k == 0: return (点[1] - 点[0]) / (时[1] - 时[0])
        if k == n - 1: return (点[-1] - 点[-2]) / (时[-1] - 时[-2])
        return (点[k + 1] - 点[k - 1]) / (时[k + 1] - 时[k - 1])
    h = 时[i + 1] - 时[i]; u = (b - 时[i]) / h
    return ((2*u**3 - 3*u**2 + 1) * 点[i] + (u**3 - 2*u**2 + u) * h * 切(i)
            + (-2*u**3 + 3*u**2) * 点[i + 1] + (u**3 - u**2) * h * 切(i + 1))


def 震(b, 起, 强=1.0, 衰=5.0, 种=0):
    """镜头震动：从 起 这一拍开始衰减，返回 3 个分量。平滑、固定。"""
    x = b - 起
    if x < 0: return np.zeros(3)
    r = np.random.default_rng(900 + 种).uniform(0, 6.28, 6)
    e = 强 * np.exp(-衰 * x)
    return e * np.array([np.sin(x * 38 + r[0]) + .5 * np.sin(x * 71 + r[1]),
                         np.sin(x * 43 + r[2]) + .5 * np.sin(x * 67 + r[3]),
                         np.sin(x * 35 + r[4]) + .5 * np.sin(x * 79 + r[5])]) * .6


def 走(t, look=0.0, step=STEP):
    """一拍一步。t 是全片秒数，整拍那一刻脚跟落地（偶数拍右脚）。身体沿 +y 每拍前进 step 米。"""
    return walk_pose(t, step=step, look=look)


class 演员:
    """主角加按帧存好的布料。第一次用时从 f0 顺着算到 f1 存盘，之后任意帧直接取。

    pose：秒→Pose。风：秒→dict(wind,gust,swind,sgust,puff,…)，原样交给布料。
    姿势或风改了会自动重算（逐帧算指纹）。
    """
    def __init__(s, S, 键, pose, f0, f1, 风, 养=2.0, init=None, **hero):
        s.S, s.pose, s.风, s.f0, s.f1 = S, pose, 风, int(f0), int(f1)
        s.H = Hero(S, **hero); s.init = dict(init or {}); s.养 = 养
        h = hashlib.sha1(f"{J.BPM}|{f0}|{f1}|{养}|{sorted(s.init.items(), key=str)}".encode())
        for f in range(int(f0), max(int(f0) + 1, int(f1))):
            P = pose(f / FPS); h.update(np.round(np.concatenate([P.waist, P.neck, P.head, *P.knee, *P.ank, *P.wri, P.Rc.ravel()]), 4).tobytes())
            h.update(repr(sorted((k, np.round(np.asarray(v, float), 4).tolist()) for k, v in 风(f / FPS).items())).encode())
        s.档 = os.path.join(布目录, f"{键}_{h.hexdigest()[:10]}.npy")
        if not os.path.exists(s.档): s._烤()
        s.X = np.load(s.档, mmap_mode="r"); s.H.cloth_init(pose(f0 / FPS), **s.init)
        s.段 = np.cumsum([0, len(s.H.skirt.x)] + [len(q.x) for q in s.H.tails])

    def _烤(s):
        os.makedirs(布目录, exist_ok=True); 锁 = s.档 + ".lock"
        while True:
            try:
                d = os.open(锁, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(d, str(os.getpid()).encode()); os.close(d); break
            except FileExistsError:                  # 别的进程正在算，等它；它死了就接手
                if os.path.exists(s.档): return
                try:
                    号 = int(open(锁).read() or 0)
                    if 号 and not os.path.exists(f"/proc/{号}"): os.remove(锁); continue
                except (FileNotFoundError, ValueError): pass
                time.sleep(.5)
        if os.path.exists(s.档): os.remove(锁); return
        try:
            H = s.H; n = int(round(s.养 * FPS)); f = s.f0 - n; H.cloth_init(s.pose(f / FPS), **s.init); 出 = []
            while f < s.f1:
                if f >= s.f0: 出.append(np.concatenate([H.skirt.x] + [q.x for q in H.tails]).astype(np.float32))
                f += 1
                if f < s.f1: H.cloth_step(s.pose(f / FPS), f / FPS, **s.风(f / FPS))
            t = f"{s.档}.{os.getpid()}.npy"; np.save(t, np.stack(出)); os.replace(t, s.档)
        finally:
            if os.path.exists(锁): os.remove(锁)

    def 到(s, f, up=3):
        """摆到第 f 帧并建好网格，返回当帧的 Pose。"""
        f = int(np.clip(f, s.f0, s.f1 - 1)); P = s.pose(f / FPS); H = s.H; x = np.asarray(s.X[f - s.f0], float)
        H.skirt.x[:] = x[s.段[0]:s.段[1]]
        for i, q in enumerate(H.tails): q.x[:] = x[s.段[i + 1]:s.段[i + 2]]
        H.P = P; H.build(up); return P


def 黑(w, h): return np.zeros((h, w, 3), np.uint8)
