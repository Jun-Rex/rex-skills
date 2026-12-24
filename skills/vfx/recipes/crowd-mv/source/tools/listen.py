"""听歌找拍子，只用 numpy。每分钟多少拍、第一拍在第几秒、哪一拍是小节的头一拍、每拍有多响。"""
import subprocess, numpy as np
SR, HOP, WIN = 22050, 256, 1024; FR = SR / HOP; LAG = WIN * .5 / SR + .006             # 一格的窗口有四十几毫秒宽，换回真的起音
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if raw.returncode or not raw.stdout: raise SystemExit('停：这个音频读不出来：' + raw.stderr.decode(errors='replace')[-300:])
    x = np.frombuffer(raw.stdout, '<f4').astype(float); return x / (np.abs(x).max() + 1e-9)
def flux(x):                                                              # 每一小格有多少新的声音冒出来，全频一条、低音一条
    n = (len(x) - WIN) // HOP; w = np.hanning(WIN); P = None; full, low = np.zeros(n), np.zeros(n); lo = int(160 / SR * WIN) + 1
    for i in range(0, n, 2000):
        j = min(n, i + 2000); S = np.log1p(200 * np.abs(np.fft.rfft(np.stack([x[k * HOP:k * HOP + WIN] for k in range(i, j)]) * w, axis=1)) / WIN)
        d = np.maximum(0, np.diff(S, axis=0, prepend=S[:1] if P is None else P)); P = S[-1:]; full[i:j] = d.mean(1); low[i:j] = d[:, :lo].mean(1)
    k = np.ones(int(FR)) / int(FR); return [np.maximum(0, e - np.convolve(e, k, 'same')) for e in (full, low)]
def grid(e, bpm):
    P = 60 / bpm * FR; n = np.arange(int((len(e) - 2) / P)); o = np.arange(0, P, .25); X = np.arange(len(e)); s = [np.interp(a + n * P, X, e).mean() for a in o]; return float(o[int(np.argmax(s))]), P
def drift(e, o, P):                                                       # 每 16 拍重新对一次，看拍子跑没跑，毫秒
    out = []; X = np.arange(len(e))
    for i in range(0, int((len(e) - o) / P) - 16, 16):
        b = o + (i + np.arange(16)) * P; c = np.arange(-.45 * P, .45 * P, .5); s = np.array([np.interp(b + a, X, e).mean() for a in c])
        if s.max() > 2 * (np.median(s) + 1e-9): out.append(c[int(np.argmax(s))] / FR * 1000)
    return np.array(out)
def tempo(e, lo, hi):                                                     # 自相关挑几个可能的速度，各自对细，留下整首都踩得住的那个
    f = np.fft.rfft(e, 2 * len(e)); ac = np.fft.irfft(np.abs(f) ** 2)[:len(e)]; ac /= ac[0]; at = lambda lag: np.interp(lag, np.arange(len(ac)), ac); t = np.arange(len(e)) / FR
    B = np.arange(lo, hi, .25); s = np.array([sum(at(60 / b * FR * k) for k in (1, 2, 4)) for b in B]); peaks = [i for i in range(len(B)) if s[i] == s[max(0, i - 8):i + 9].max()]; peaks = sorted(peaks, key=lambda i: -s[i])[:8]
    power = lambda b: sum(abs(np.dot(e, np.exp(-2j * np.pi * k * b / 60 * t))) for k in (1, 2)); best = []
    for i in peaks:
        b = B[i]
        for w, st in ((.012, .02), (.0004, .002)): c = np.arange(b * (1 - w), b * (1 + w), st); b = c[int(np.argmax([power(v) for v in c]))]
        o, P = grid(e, b); d = drift(e, o, P); hold = np.mean(np.abs(d) < 30) if len(d) else 0; best.append((hold * (.3 + s[i] / s.max()), float(b), round(hold, 2), round(s[i] / s.max(), 2)))
    best.sort(reverse=True); return best
def chroma(x, t0, spb, n):                                                # 每拍里十二个音各有多少
    N = 8192; f = np.fft.rfftfreq(N, 1 / SR); ok = (f > 80) & (f < 2000); pc = np.round(12 * np.log2(f[ok] / 440)).astype(int) % 12; w = np.hanning(N); C = np.zeros((n, 12))
    for i in range(n):
        s = int((t0 + i * spb) * SR); m = int(spb * SR); y = x[max(0, s):s + m]; y = np.pad(y, (0, max(0, N - len(y)))) if len(y) < N else y; k = [y[a:a + N] for a in range(0, len(y) - N + 1, N // 2)] or [y[:N]]
        for z in k: C[i] += np.bincount(pc, np.abs(np.fft.rfft(z * w))[ok], 12)
    return C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-9)
def analyse(x, bpm=None, lo=90, hi=180):
    """小节头一拍看三样：低音重不重、和弦换没换、响度变没变。→ bpm、t0（第 0 拍在第几秒）、head（0 到 3，哪一拍是小节的头一拍）、db（每拍多响）、hold（一边走一边对，多少段踩得住）、bad、drift（毫秒）"""
    full, low = flux(x); hold = 1.
    if bpm: bpm = float(bpm)
    else: r = tempo(full, lo, hi)[0]; bpm, hold = r[1], float(r[2])
    o, P = grid(full, bpm); spb = 60 / bpm; t0 = o / FR + LAG; t0 -= spb if t0 > spb else 0; n = int((len(x) / SR - t0) / spb); d = drift(full, o, P); bad = np.abs(d) >= 30
    L = np.interp((t0 - LAG) * FR + np.arange(n) * P, np.arange(len(low)), low); C = chroma(x, t0, spb, n); nx = np.vstack([C[1:], C[-1:]]); pv = np.vstack([C[:1], C[:-1]]); ch = 1 - .5 * (C * pv).sum(1) - .5 * (nx * pv).sum(1)      # 和弦在这一拍换了没有
    db = 20 * np.log10(np.array([np.sqrt((x[max(0, int((t0 + i * spb) * SR)):int((t0 + (i + 1) * spb) * SR)] ** 2).mean()) for i in range(n)]) + 1e-4); jump = np.maximum(0, np.array([db[i:i + 4].mean() - db[max(0, i - 4):i].mean() if i else 0 for i in range(n)]))
    z = lambda v: np.array([v[k::4].mean() for k in range(4)]) / (v.mean() + 1e-9); parts = z(L), z(ch), z(np.minimum(jump, 12)); score = .5 * parts[0] + parts[1] + .5 * parts[2]
    return dict(bpm=bpm, t0=t0, head=int(np.argmax(score)), n=n, spb=spb, db=db, hold=hold, bad=float(bad.mean()) if len(d) else 1., drift=float(np.median(np.abs(d[~bad]))) if (~bad).any() else 99.)
