"""合成垫底的鼓点和音效：全部由代码生成，没有用任何现成音频，也没有旋律。

用途只有一个：让人听得出画面卡在拍子上。配了歌就用不上。
时间全部取自 beats.py，改了速度自动跟着变。随机数固定，跑几次都一样。
用法：python drums.py <输出.wav>
"""
import sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
import beats as J
from beats import B, 秒

SR = 48000
N = int(round(J.总秒数 * SR))
rng = np.random.default_rng(94)


def 时轴(d):
    return np.arange(int(d * SR)) / SR


def 噪(d):
    return rng.standard_normal(int(d * SR))


def 滤(x, 类, f, 阶=2):
    return sosfilt(butter(阶, f, 类, fs=SR, output="sos"), x)


def 收尾(x, a=0.002, r=0.01):
    n, m = int(a * SR), int(r * SR)
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.linspace(1, 0, m)
    return x


# ------------------------------------------------ 鼓
def 底鼓(重=1.0):
    t = 时轴(0.42)
    f = 46 + 95 * np.exp(-t * 34)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8.5)
    x += 0.35 * 滤(噪(0.42), "highpass", 2500) * np.exp(-t * 320)
    return 收尾(np.tanh(1.7 * x)) * 重


def 军鼓():
    t = 时轴(0.30)
    体 = np.sin(2 * np.pi * 186 * t) * np.exp(-t * 26) + 0.6 * np.sin(2 * np.pi * 331 * t) * np.exp(-t * 34)
    沙 = 滤(噪(0.30), "bandpass", [1200, 8200]) * np.exp(-t * 17)
    return 收尾(np.tanh(1.4 * (0.7 * 体 + 0.75 * 沙)))


def 踩镲(d=0.05):
    t = 时轴(max(d * 2.5, 0.06))
    return 收尾(滤(噪(len(t) / SR), "highpass", 7500, 4) * np.exp(-t / d * 2.2))


# ------------------------------------------------ 音效
def 金属(d, 基, 数=9, 衰=6.0, 种=0):
    r = np.random.default_rng(1000 + 种)
    t = 时轴(d)
    x = np.zeros_like(t)
    for k in range(数):
        f = 基 * (1 + k * 1.37 + r.uniform(-0.25, 0.25))
        x += np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t * (衰 * (1 + 0.55 * k))) / (1 + 0.5 * k)
    return x


def 滴(高=1.0):
    t = 时轴(0.09)
    x = 滤(噪(0.09), "bandpass", [2600 * 高, 6800 * 高]) * np.exp(-t * 130)
    x += 0.8 * np.sin(2 * np.pi * 2150 * 高 * t) * np.exp(-t * 95) + 0.5 * np.sin(2 * np.pi * 410 * 高 * t) * np.exp(-t * 55)
    return 收尾(x, 0.0005)


def 倒(x):
    return x[::-1].copy()


def 呼(d, 低, 高):
    """风从身边掠过：中心频率先升后降的带通噪声。"""
    n = int(d * SR)
    x = 噪(d)
    段 = 24
    y = np.zeros(n)
    w = np.linspace(0, 段 - 1, n)
    for k in range(段):
        p = k / (段 - 1)
        c = 低 + (高 - 低) * np.sin(np.pi * p)
        y += 滤(x, "bandpass", [c * 0.7, min(c * 1.4, SR * 0.45)]) * np.clip(1 - abs(w - k), 0, 1)
    return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2


def 轰(d=2.2, 衰=2.2):
    t = 时轴(d)
    f = 34 + 60 * np.exp(-t * 12)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 衰)
    x += 0.7 * 滤(噪(d), "lowpass", 420) * np.exp(-t * 衰 * 1.7) * 2.2
    x += 0.35 * 滤(噪(d), "highpass", 1800) * np.exp(-t * 11)
    return 收尾(np.tanh(1.6 * x), 0.001, 0.2)


def 碎玻璃(d=1.6, 片=90, 种=5):
    r = np.random.default_rng(种)
    n = int(d * SR)
    y = np.zeros(n)
    for _ in range(片):
        a = int((r.beta(1.0, 3.2) * 0.92) * n)
        L = min(n - a, int(r.uniform(0.02, 0.16) * SR))
        t = np.arange(L) / SR
        f = r.uniform(2400, 9800)
        y[a:a + L] += np.sin(2 * np.pi * f * t) * np.exp(-t * r.uniform(28, 110)) * r.uniform(0.15, 0.8)
    y += 滤(噪(d), "highpass", 4200) * np.exp(-时轴(d) * 7) * 0.5
    return y


def 上扬(d, 起=180, 止=5200):
    """越来越紧的噪声，收在下一个重拍上。"""
    n = int(d * SR)
    p = np.linspace(0, 1, n)
    x = 噪(d)
    y = np.zeros(n)
    段 = 32
    for k in range(段):
        c = 起 * (止 / 起) ** (k / (段 - 1))
        y += 滤(x, "bandpass", [c * 0.75, min(c * 1.35, SR * .45)]) * np.clip(1 - abs(p * (段 - 1) - k), 0, 1)
    f = 40 * 2 ** (p * 1.6)
    y += 0.4 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    return y * p ** 2.4


def 呻吟(d=1.3, 基=70, 种=3):
    """大铁件被硬推的声音：慢慢爬升、带毛刺的锯齿，过几个共振峰。"""
    r = np.random.default_rng(种)
    t = 时轴(d)
    抖 = np.interp(t, np.linspace(0, d, 18), r.uniform(-1, 1, 18))
    f = 基 * (1 + 0.35 * t / d + 0.05 * 抖)
    锯 = 2 * ((np.cumsum(f) / SR) % 1) - 1
    y = sum(滤(锯, "bandpass", [c * .88, c * 1.12]) * g for c, g in ((240, 1.2), (560, .9), (1130, .6), (2300, .25)))
    return y * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7


# ------------------------------------------------ 混响和铺轨
def 混响核(d, 种):
    r = np.random.default_rng(种)
    t = 时轴(d)
    return np.stack([滤(r.standard_normal(len(t)), "bandpass", [180, 6500]) * np.exp(-t * 6.9 / d) for _ in range(2)])


轨 = {k: np.zeros((2, N)) for k in ("鼓", "干", "湿")}


def 放(名, x, 时, 音量=1.0, 声像=0.0, 到位在尾=False):
    """时：秒。到位在尾=True 时，声音的结尾对准这个时刻，倒着放的音效都这样用。"""
    a = int(round(时 * SR)) - (len(x) if 到位在尾 else 0)
    s, e = max(a, 0), min(a + len(x), N)
    if e <= s:
        return
    左, 右 = np.cos((声像 + 1) * np.pi / 4) * 1.414, np.sin((声像 + 1) * np.pi / 4) * 1.414
    轨[名][0, s:e] += x[s - a:e - a] * 音量 * 左
    轨[名][1, s:e] += x[s - a:e - a] * 音量 * 右


def 音效(名, b):
    T = 秒(b)
    if 名 == "滴":
        放("湿", 滴(1.0), T, 0.9)
    elif 名 == "答":
        放("湿", 滴(0.8), T, 0.8)
    elif 名 == "倒格":
        放("湿", 滴(0.7), T, 1.0)
        放("湿", 金属(0.9, 260, 8, 7, 1), T, 0.22)
        放("干", 轰(1.0, 5), T, 0.5)
        放("湿", 滴(1.1), T + 0.07, 0.35)
    elif 名 == "定住":
        放("湿", 倒(滤(噪(0.8), "highpass", 1500) * np.exp(-时轴(0.8) * 5)), T, 0.32, 0, True)
        放("湿", 金属(1.6, 1300, 6, 3.2, 2), T, 0.07)
    elif 名 == "吸上去":
        放("湿", 上扬(秒(2), 300, 7000), T + 秒(2), 0.5, 0, True)
    elif 名 == "踏水":
        放("湿", 倒(滤(噪(0.5), "bandpass", [700, 7000]) * np.exp(-时轴(0.5) * 9)), T, 0.55, 0, True)
        放("干", 轰(1.4, 4), T, 0.6)
    elif 名 == "掠过":
        for k in range(4):
            放("湿", 呼(秒(0.9), 260, 1500 + 200 * k), T + 秒(k), 0.6, (-0.7, 0.7)[k % 2])
    elif 名 == "玻璃起":
        放("湿", 倒(碎玻璃(秒(3))), T + 秒(3), 0.62, 0.35, True)
    elif 名 == "玻璃合":
        放("湿", 金属(0.5, 1850, 7, 16, 6), T, 0.4, 0.3)
        放("干", 滴(0.6), T, 0.9, 0.3)
    elif 名 == "倒吸":
        d = 秒(3)
        放("湿", 滤(噪(d), "bandpass", [350, 3200]) * np.linspace(0, 1, int(d * SR)) ** 2, T + d, 0.35, -0.3, True)
    elif 名 == "纸":
        for k in range(10):
            d = rng.uniform(0.06, 0.16)
            放("湿", 滤(噪(d), "bandpass", [1500, 7800]) * np.sin(np.pi * np.linspace(0, 1, int(d * SR))),
              T + 秒(k * 0.36), 0.35, rng.uniform(-0.8, 0.8))
    elif 名 == "低鸣":
        d = 秒(2)
        t = 时轴(d)
        放("湿", (np.sin(2 * np.pi * 41 * t) + .5 * np.sin(2 * np.pi * 61.5 * t)) * (t / d) ** 2, T, 0.5)
    elif 名 == "推门":
        放("湿", 呻吟(秒(1.6), 52, 7), T, 0.55)
        放("湿", 上扬(秒(2), 160, 6000), T + 秒(2), 0.7, 0, True)
    elif 名 == "巨响":
        放("湿", 轰(3.2, 1.5), T, 1.0)
        放("湿", 金属(3.5, 98, 10, 1.6, 8), T, 0.42)
    elif 名 == "齿轮":
        放("湿", 金属(1.6, 122, 9, 3.4, 9), T, 0.4)
        放("干", 轰(1.2, 4), T, 0.4)
    elif 名 == "抓":
        放("干", 底鼓(1.0), T, 0.8)
        放("湿", 金属(1.0, 205, 8, 7, 10), T, 0.38)
    elif 名 == "爆":
        放("湿", 轰(2.8, 1.8), T, 1.15)
        放("湿", 金属(2.4, 82, 9, 2.4, 11), T, 0.3)
        放("湿", 倒(轰(1.0, 3.5)), T, 0.35, 0, True)
    elif 名 == "撬动":
        放("湿", 呻吟(秒(1.7), 74, 12), T, 0.6)
        放("干", 轰(1.6, 3), T, 0.8)
    elif 名 == "收":
        放("湿", 倒(轰(秒(2.0), 2.0)), T, 0.9, 0, True)
        放("干", 底鼓(1.0), T, 1.0)
    elif 名 == "电流声":
        d = 秒(B(22, 3) - b)
        t = 时轴(d)
        x = sum(np.sin(2 * np.pi * 100 * k * t + k) / k for k in (1, 2, 3, 5, 8)) * 0.05
        x += 滤(噪(d), "bandpass", [200, 900]) * 0.02
        放("干", 收尾(x, 0.6, 0.004), T, 0.55)
    elif 名 in ("停", "静", ""):
        pass
    else:
        raise ValueError(f"没有这个音效：{名}")


def 铺():
    for b, _, 名 in J.卡点:
        音效(名, b)

    # 开场和街上的雨：噪声做成一颗颗，再整段倒放
    a, z = 秒(B(2, 3)), 秒(B(9, 1))
    雨 = 滤(噪(z - a), "bandpass", [900, 9000]) * 0.03
    粒 = np.zeros(len(雨))
    for p in rng.integers(0, len(雨) - 900, 5200):
        粒[p:p + 800] += np.exp(-np.arange(800) / 95.0) * rng.uniform(.02, .1) * rng.standard_normal(800)
    雨 = 倒(雨 + 粒)
    放("干", 收尾(雨, 0.6, 0.05), a, 0.75)

    # 脚步：一拍一步
    for b in range(int(B(3, 1)), int(B(8, 3)) + 1):
        放("干", 底鼓(0.5)[: int(.12 * SR)], 秒(b), 0.5)
        放("湿", 倒(滤(噪(.16), "bandpass", [900, 6000]) * np.exp(-时轴(.16) * 28)), 秒(b), 0.18, 0.1 * (-1) ** b, True)
    for b in range(int(B(9, 1)), int(B(12, 3))):
        放("湿", 金属(0.35, 330, 6, 18, 20 + b % 2), 秒(b), 0.22, 0.12 * (-1) ** b)

    # 齿轮：每拍一格，反拍再带一声小的
    for b in range(int(B(9, 1)), int(B(12, 4))):
        放("湿", 金属(0.7, 150, 8, 8, 30), 秒(b), 0.30, -0.4)
        放("湿", 金属(0.4, 240, 7, 14, 31), 秒(b + .5), 0.14, 0.5)

    # 鼓组：街上铺开，钟里抽空只留低音，高潮全开
    for n in range(3, 9):
        for p in (0, 1.5, 2.5):
            放("鼓", 底鼓(1.0 if p == 0 else .75), 秒(B(n) + p), 0.85)
        for p in (1, 3):
            放("鼓", 军鼓(), 秒(B(n) + p), 0.5)
        for p in np.arange(0, 4, .5):
            放("鼓", 踩镲(.035 if p % 1 else .055), 秒(B(n) + p), 0.16 if p % 1 else .22, .25)
        if n % 2 == 0:
            for p in (3.5, 3.75):
                放("鼓", 军鼓(), 秒(B(n) + p), 0.24)
    for n in range(9, 13):
        for p in (0, 2):
            if B(n) + p < B(12, 4):
                放("鼓", 底鼓(1.0), 秒(B(n) + p), 0.9)
    for n in range(13, 20):
        止 = B(19, 3)
        for p in (0, .75, 2, 2.5) if n % 2 else (0, 1.5, 2, 2.75):
            if B(n) + p < 止:
                放("鼓", 底鼓(1.0), 秒(B(n) + p), 1.0)
        for p in (1, 3):
            if B(n) + p < 止:
                放("鼓", 军鼓(), 秒(B(n) + p), 0.72)
        for p in np.arange(0, 4, .25):
            if B(n) + p < 止:
                放("鼓", 踩镲(.03 if p % .5 else .05), 秒(B(n) + p), .13 if p % .5 else .21, .25)
    # 高潮的底：每拍一口往回吸的低频，越往后越厚
    for b in range(int(B(13, 2)), int(B(19, 3)) + 1):
        进 = (b - B(13)) / (B(19, 3) - B(13))
        放("湿", 倒(轰(拍 := J.拍秒 * .95, 5)), 秒(b), 0.22 + .3 * 进, 0, True)
    放("湿", 上扬(秒(B(19, 3) - B(17)), 120, 8000), 秒(B(19, 3)), 0.75, 0, True)


def 混():
    铺()
    核 = 混响核(2.6, 77)
    # 12.4 和 19.4 两整拍全静。把全片切成三段各算各的，前一段的余响不会漏到后一段
    边 = int(.045 * SR)
    段 = [(0, B(12, 4)), (B(13, 1), B(19, 4)), (B(20, 1), J.总拍数)]
    总 = np.zeros((2, N))
    for a, z in 段:
        s, e = int(秒(a) * SR), min(int(秒(z) * SR) + (边 if z < J.总拍数 else 0), N)
        for c in range(2):
            湿 = 轨["湿"][c, s:e]
            总[c, s:e] = 轨["鼓"][c, s:e] + 轨["干"][c, s:e] + 湿 * 0.85 + fftconvolve(湿, 核[c])[:e - s] * 0.055
        if z < J.总拍数:
            总[:, e - 边:e] *= np.linspace(1, 0, 边)
    总 = np.stack([滤(c - c.mean(), "highpass", 26) for c in 总])
    for a, z in ((B(12, 4), B(13, 1)), (B(19, 4), B(20, 1))):
        总[:, int(秒(a) * SR) + 边:int(秒(z) * SR)] = 0
    # 整体推响再软限幅，留 2.2 dB 顶，转成 AAC 也不破
    总 = np.tanh(总 / np.percentile(np.abs(总), 99.6) * 0.95)
    return 总 / np.abs(总).max() * 10 ** (-2.2 / 20)


if __name__ == "__main__":
    出 = sys.argv[1] if len(sys.argv) > 1 else "垫音.wav"
    x = 混()
    wavfile.write(出, SR, (x.T * 32767).astype(np.int16))
    print(出, f"{x.shape[1] / SR:.3f} 秒")
