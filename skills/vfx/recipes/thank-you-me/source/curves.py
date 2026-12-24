"""PCHIP 插值，和 scipy 的算法一样（Blender 自带的 Python 没有 scipy）。只支持沿第 0 维。"""
import numpy as np


class PchipInterpolator:
    def __init__(s, x, y, axis=0):
        s.x = np.asarray(x, float); y = np.asarray(y, float); s.one = y.ndim == 1; s.y = y[:, None] if s.one else y
        h = np.diff(s.x)[:, None]; m = np.diff(s.y, axis=0) / h; n = len(s.x); d = np.zeros_like(s.y)
        if n == 2: d[:] = m[0]
        else:
            w1 = 2 * h[1:] + h[:-1]; w2 = h[1:] + 2 * h[:-1]; ok = np.sign(m[1:]) * np.sign(m[:-1]) > 0
            with np.errstate(divide='ignore', invalid='ignore'): v = (w1 + w2) / (w1 / m[:-1] + w2 / m[1:])
            d[1:-1] = np.where(ok, v, 0)
            for i, (h0, h1, m0, m1) in ((0, (h[0], h[1], m[0], m[1])), (-1, (h[-1], h[-2], m[-1], m[-2]))):
                e = ((2 * h0 + h1) * m0 - h0 * m1) / (h0 + h1)
                e = np.where(np.sign(e) != np.sign(m0), 0, e); d[i] = np.where((np.sign(m0) != np.sign(m1)) & (abs(e) > 3 * abs(m0)), 3 * m0, e)
        s.d = d; s.h = h

    def __call__(s, t):
        t = np.asarray(t, float); q = np.atleast_1d(t); i = np.clip(np.searchsorted(s.x, q, 'right') - 1, 0, len(s.x) - 2)
        h = s.h[i]; u = (q - s.x[i])[:, None] / h
        r = (1 + 2 * u) * (1 - u) ** 2 * s.y[i] + u * (1 - u) ** 2 * h * s.d[i] + u * u * (3 - 2 * u) * s.y[i + 1] + u * u * (u - 1) * h * s.d[i + 1]
        r = r[:, 0] if s.one else r; return r[0] if t.ndim == 0 else r.reshape(*t.shape, *r.shape[1:])
