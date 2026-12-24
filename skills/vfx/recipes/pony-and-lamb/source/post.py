"""后期：灯火的光晕、一点暗角、细颗粒（防止夜空出现色带），叠上祝福，直接送进 ffmpeg。
用法：python post.py 图目录 起:止:步长 输出.mp4 [声音.wav 或 -] [循环次数] [祝福.png 从第几帧开始]
步长是 4 就每秒放 6 张，快慢和正片一样，声音对得上。
"""
import sys, os, subprocess
import numpy as np, cv2
from multiprocessing import Pool
def one(a):
    path, f, cap, k0 = a
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)[..., :3]; x = im.astype(np.float32) / (65535 if im.dtype == np.uint16 else 255)
    h, w = x.shape[:2]; lin = x ** 2.2
    lum = lin.max(-1, keepdims=True); hot = lin * np.clip((lum - .55) / .45, 0, 1) ** 1.5
    d = cv2.resize(hot, (w // 4, h // 4), interpolation=cv2.INTER_AREA); g = np.zeros_like(d); k = w / 1920
    for s, m in ((4, .30), (14, .22), (45, .16)): g += cv2.GaussianBlur(d, (0, 0), s * k) * m
    lin = lin + cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR) * (1 - np.clip(lin, 0, 1)); y = np.clip(lin, 0, 1) ** (1 / 2.2)
    u, v = np.meshgrid(np.linspace(-1, 1, w, dtype=np.float32), np.linspace(-1, 1, h, dtype=np.float32)); y *= (1 - .10 * np.clip(u * u * .7 + v * v * .5 - .25, 0, 1) ** 1.3)[..., None]
    if cap and f > k0:                                                            # 祝福半秒里慢慢显出来
        c = cv2.resize(cv2.imread(cap, cv2.IMREAD_UNCHANGED), (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; al = c[..., 3:] * min(1, (f - k0) / 12); y = y * (1 - al) + c[..., :3] * al
    n = np.random.default_rng(1000 + f); y += (n.normal(0, 1, (h, w, 1)).astype(np.float32) * .0045 + (n.random((h, w, 3), dtype=np.float32) - .5) / 255)
    return (np.clip(y, 0, 1) * 255 + .5).astype(np.uint8).tobytes()
if __name__ == '__main__':
    A = sys.argv[1:] + [None] * 5; d, out, wav, rep, cap, k0 = A[0], A[2], A[3], int(A[4] or 1), A[5], int(A[6] or 0); wav = None if wav == '-' else wav
    a, b, step = map(int, A[1].split(':')); one_round = range(a, b, step); fs = [f for _ in range(rep) for f in one_round]
    miss = [f for f in one_round if not os.path.exists(f'{d}/{f:04d}.png')]
    if miss: sys.exit(f'缺 {len(miss)} 帧，头几个 {miss[:8]}')
    h, w = cv2.imread(f'{d}/{a:04d}.png').shape[:2]; tmp = out[:-4] + '.tmp.mp4'
    c = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(24 // step), '-i', '-'] + (['-i', wav] if wav else [])
    c += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart']
    c += (['-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest'] if wav else ['-an']) + [tmp]
    p = subprocess.Popen(c, stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for buf in pool.imap(one, [(f'{d}/{f:04d}.png', f, cap, k0) for f in fs], 4): p.stdin.write(buf)
    p.stdin.close()
    if p.wait(): sys.exit('ffmpeg 出错：' + out)
    os.replace(tmp, out)
