"""点火的烟和火，对外就用这个文件。

    simulate(max_seconds)                     算烟场，存工具文件夹的 smoke_cache/，断了再调接着算
    render_layer(frame, cam, lens, depth)     一帧 1080p 预乘透明线性 RGBA
    flame_light(frame)                        点火后灯的位置、颜色、强度
    rocket_z(frame), rocket_shake(frame)      火箭离桌高度、抖动
    scene_shadow(frame, cam, lens, depth)     烟落在桌面和火箭上的影子（可选）

命令行：
    python smoke.py sim            接着算烟场，没算完返回 3，再跑一次
    python smoke.py still 帧号…    用圆柱替身出单帧
    python smoke.py contact        七帧拼图
    python smoke.py preview        640x360 连续小样，断点续渲
"""
import os, sys, math, time, subprocess
import numpy as np
import timeline as TL
import smoke_sim as SM
from smoke_sim import simulate, key_level, rocket_z, rocket_shake, nozzle, thrust, P
import smoke_render as SR
from smoke_render import render_layer, flame_light, scene_shadow, LOOK

TEST = SM.ROOT + '/smoke_test'


def test_cam():
    """替身镜头：(0,-95,24) 平视，37 毫米。"""
    m = np.eye(4); m[:3, 0] = (1, 0, 0); m[:3, 1] = (0, 0, 1); m[:3, 2] = (0, -1, 0); m[:3, 3] = (0, -95, 24)
    return m, 37.0


def stand_in(frame, cam, lens, W, H):
    """圆柱火箭加木桌的替身，只为看烟火合成对不对。返回线性图、桌面背景深度、火箭深度、覆盖率。"""
    fx = lens / 36 * W; ss = 2
    x = ((np.arange(W * ss) + .5) / ss - W / 2) / fx; y = -((np.arange(H * ss) + .5) / ss - H / 2) / fx
    d = np.stack(np.broadcast_arrays(x[None], y[:, None], np.array([[-1.0]])), -1) @ cam[:3, :3].T
    o = cam[:3, 3]
    kd = np.array(LOOK['key_dir'], float); kd /= np.linalg.norm(kd)
    lights = flame_light(frame)

    def shade(p, n, alb, gloss=0.0):
        c = np.maximum((n * kd).sum(-1), 0)[..., None] * np.array([1.0, .93, .84]) * .8 * key_level(frame) + np.array([.10, .11, .13]) * (.4 + .6 * key_level(frame))
        for l in lights:
            v = np.array(l['pos']) - p; r2 = (v ** 2).sum(-1) + 4
            c = c + (np.maximum((v * n).sum(-1), 0) / np.sqrt(r2) * l['energy'] / (4 * math.pi * r2 * math.pi))[..., None] * np.array(l['color'])
        return c * alb
    # 桌面
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where(d[..., 2] < -1e-6, -o[2] / d[..., 2], 1e6)
    p = o + d * np.minimum(t, 1e4)[..., None]
    grain = .75 + .25 * np.sin(p[..., 1] * 1.3 + 1.5 * np.sin(p[..., 0] * .05)) * np.sin(p[..., 1] * .37)
    img = shade(p, np.array([0, 0, 1.0]), np.array([.24, .13, .065]) * grain[..., None])
    img = np.where((t < 260)[..., None], img, np.array([.03, .033, .04]))
    bg = np.where(t < 260, t, 1e6)
    # 火箭：圆柱、锥头、喷口
    z0 = SM.nozzle(frame); R = 4.6; hh = P['rocket_h']
    ox, oy = o[0] - z0[0], o[1] - z0[1]
    A = d[..., 0] ** 2 + d[..., 1] ** 2; best = np.full(A.shape, 1e6); col = np.zeros(A.shape + (3,))

    def body(za, zb, ra, rb, alb):
        nonlocal best, col
        k = (rb - ra) / (zb - za)
        # 圆台：r = ra + k (z - za)
        q = ra + k * (o[2] - za); a = A - (k * d[..., 2]) ** 2; b = ox * d[..., 0] + oy * d[..., 1] - q * k * d[..., 2]; c = ox * ox + oy * oy - q * q
        D = b * b - a * c
        t = np.where(D > 0, (-b - np.sqrt(np.maximum(D, 0))) / a, 1e6); z = o[2] + d[..., 2] * t
        ok = (D > 0) & (z > za) & (z < zb) & (t > 0) & (t < best)
        pp = o + d * t[..., None]; n = np.stack([pp[..., 0] - z0[0], pp[..., 1] - z0[1], np.full(t.shape, -k * ra)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        cc = shade(pp, n, alb); best = np.where(ok, t, best); col = np.where(ok[..., None], cc, col)
    Z = z0[2]
    body(Z, Z + 5, 3.0, 1.8, np.array([.35, .28, .22])); body(Z + 5, Z + 37, R, R, np.array([.30, .31, .33]))
    body(Z + 37, Z + hh, R, .3, np.array([.42, .42, .44]))
    m = best < 1e5
    img = np.where(m[..., None], col, img)
    f = lambda a: a.reshape(H, ss, W, ss, *a.shape[2:]).mean((1, 3))
    cov = f(m.astype(np.float32)); fgd = np.where(cov > 0, f(np.where(m, best, 0)) / np.maximum(cov, 1e-6), 1e6)
    return f(img).astype(np.float32), f(np.minimum(bg, 1e6)).astype(np.float32), fgd.astype(np.float32), cov.astype(np.float32)


def tonemap(c):
    """自测用的显影：高光慢慢收，火芯变白不变平。正式片由合成模块显影。"""
    c = np.maximum(c, 0) * 1.0
    m = c.max(-1, keepdims=True)
    c = c + np.maximum(m - 1.2, 0) * .10
    a = c * (2.51 * .62 * c + .03) / (c * (2.43 * .62 * c + .59) + .14) * 1.02
    return np.clip(a, 0, 1) ** (1 / 2.2)


def still(frame, W=1920, H=1080, parts=False):
    cam, lens = test_cam()
    img, bg, fgd, cov = stand_in(frame, cam, lens, W, H)
    t = time.time()
    L = render_layer(frame, cam, lens, bg, (W, H), fg=(fgd, cov))
    t = time.time() - t
    d = np.where(cov > .5, fgd, bg)
    img = img * scene_shadow(frame, cam, lens, d, (W, H))[..., None]
    out = L[..., :3] + (1 - L[..., 3:]) * img
    return tonemap(out), L, t


def save(path, img):
    import cv2
    cv2.imwrite(path, (np.clip(img[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8))


KEYS = lambda: [TL.IGNITE + 4, TL.LIFTOFF, TL.LIFTOFF + 12, TL.LIFTOFF + 26, TL.FULL_SMOKE - 8, TL.FULL_SMOKE, TL.END - 1]


def contact(W=960, H=540, tag='', frames=None):
    import cv2
    ims = []
    for f in frames or KEYS():
        im, L, t = still(f, W, H); im = (im * 255 + .5).astype(np.uint8).copy(); ims.append(im)
        print('帧 %d  %.1fs  烟盖住 最少%.3f 平均%.3f' % (f, t, L[..., 3].min(), L[..., 3].mean()), flush=True)
        cv2.putText(im, str(f), (12, 34), 0, 1, (255, 80, 80), 2)
    while len(ims) % 2: ims.append(np.zeros_like(ims[0]))
    rows = [np.hstack(ims[i:i + 2]) for i in range(0, len(ims), 2)]
    p = '%s/contact%s.png' % (TEST, tag); save(p, np.vstack(rows) / 255.0); print(p)


def preview(W=640, H=360, tag='', budget=140):
    """连续小样。逐帧存，断点续渲，齐了再合成 mp4。"""
    d = '%s/prev%s' % (TEST, tag); os.makedirs(d, exist_ok=True); t0 = time.time(); done = True
    for f in range(TL.IGNITE - 4, TL.END):
        p = '%s/%04d.png' % (d, f)
        if os.path.exists(p): continue
        if time.time() - t0 > budget: done = False; break
        im, _, _ = still(f, W, H); save(p, im)
    if done:
        o = '%s/preview%s.mp4' % (TEST, tag)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(TL.FPS), '-start_number', str(TL.IGNITE - 4), '-i', d + '/%04d.png',
                        '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', o], check=True); print(o)
    return done


if __name__ == '__main__':
    os.makedirs(TEST, exist_ok=True)
    c = sys.argv[1] if len(sys.argv) > 1 else 'sim'; a = sys.argv[2:]
    if c == 'sim':
        ok = simulate(float(a[0]) if a else 140); print('烟场算完' if ok else '还没算完，再跑一次'); sys.exit(0 if ok else 3)
    if c == 'still':
        for f in a:
            im, L, t = still(int(f)); save('%s/still_%s.png' % (TEST, f), im); print(f, '%.1fs' % t, flush=True)
    if c == 'contact': contact(tag=a[0] if a else '')
    if c == 'preview': sys.exit(0 if preview(tag=a[0] if a else '') else 3)
