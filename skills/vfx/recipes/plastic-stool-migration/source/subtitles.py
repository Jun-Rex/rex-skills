#!/usr/bin/env python3
"""给带旁白的正片压字幕，另出一份 .srt。字和时间从 声音/摆放.json 来，它是 narration.py 按你的旁白写出来的。
  subtitles.py --帧目录 X --声音 Y --出 Z              出 塑料凳大迁徙_带旁白_带字幕.mp4 和 塑料凳大迁徙.srt
  subtitles.py --帧目录 X --声音 Y --出 Z --试 20,150  只出这几帧的 png，看位置和清楚不清楚"""
import argparse, json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from encode import 视, 表, FPS, N

片 = '塑料凳大迁徙'
W, H = 表['width'], 表['height']
宋, 黑 = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'


def 排(摆):
    """旁白的摆放（秒）→ 字幕（起帧、止帧、字、谁说的）。说完多留一会儿，但不压到下一条，也不拖过剪辑点闪几帧。"""
    切 = [c['start'] for c in 表['shots']]; 条 = []
    for i, r in enumerate(摆):
        x = max(0, int(r['起'] * FPS)); 说完 = int(np.ceil(r['止'] * FPS)); y = 说完 + 10
        if i + 1 < len(摆): y = min(y, int(摆[i+1]['起'] * FPS))
        y = min([y] + [c for c in 切 if 说完 <= c < y]); 条.append((x, max(y, x + 6), r['字'], r['谁']))
    return 条


# 解说是纪录片的宋体。喊话换黑体、大一点，像外面的世界闯进来
样 = {'解说': dict(字体=宋, 号=64, 距=.06, 色=(255, 252, 244)), '喊话': dict(字体=黑, 号=72, 距=.04, 色=(255, 255, 255))}
中线 = 1004         # 字的中线离顶多少像素
淡 = 3              # 淡入淡出几帧。落在剪辑点上的那头不淡，跟着画面硬切


def 画条(字, 谁):
    """一条字幕 → 预乘的颜色层和遮盖层（整行宽度的一条带子）。"""
    s = 样[谁]; ft = ImageFont.truetype(s['字体'], s['号'], index=2); 空 = s['号'] * s['距']
    # 句中的空格代替逗号，留宽一点；数字旁边的只是中西文间隔，窄
    def 空宽(i): return .13 if 字[i-1].isdigit() or 字[i+1:i+2].isdigit() else .42
    宽 = [s['号'] * 空宽(i) if c == ' ' else ft.getlength(c) for i, c in enumerate(字)]
    全 = sum(宽) + 空 * (len(字) - 1); 高 = 260; 面 = Image.new('L', (W, 高), 0); d = ImageDraw.Draw(面); x = (W - 全) / 2
    for c, w in zip(字, 宽):
        d.text((x, 高 / 2), c, fill=255, font=ft, anchor='lm'); x += w + 空
    m = np.asarray(面, np.float32) / 255
    影 = lambda sg, dy, k: np.clip(cv2.GaussianBlur(np.roll(m, dy, 0), (0, 0), sg) * k, 0, 1)
    # 近处一圈实的把笔画托住，远处一片虚的压暗底，不用底条
    暗 = 1 - (1 - .62 * 影(2.2, 2, 2.0)) * (1 - .50 * 影(16, 3, 2.6))
    return m[..., None], 暗[..., None], np.array(s['色'], np.float32)


def 压(g, 层, k):
    m, 暗, 色 = 层; y = 中线 - 130; h = min(260, H - y); b = g[y:y+h].astype(np.float32)
    b = b * (1 - 暗[:h] * k); b = b * (1 - m[:h] * k) + 色 * (m[:h] * k)
    g[y:y+h] = np.clip(b + .5, 0, 255).astype(np.uint8); return g


def 浓(f, a, b, 切):
    k = 1.
    if a not in 切: k = min(k, (f - a + 1) / 淡)
    if b not in 切: k = min(k, (b - f) / 淡)
    return max(0., min(1., k))


def 时(f):
    ms = round(f * 1000 / FPS); return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}'


def main():
    q = argparse.ArgumentParser(); q.add_argument('--帧目录', required=True); q.add_argument('--声音', required=True); q.add_argument('--出', required=True); q.add_argument('--试')
    a = q.parse_args(); os.makedirs(a.出, exist_ok=True)
    条 = 排(json.load(open(os.path.join(a.声音, '摆放.json'), encoding='utf-8')))
    切 = {s['start'] for s in 表['shots']}; 层 = {c[2:]: 画条(*c[2:]) for c in 条}
    def 帧(f):
        g = cv2.imread(os.path.join(a.帧目录, f'f{f:04d}.png'))[..., ::-1].copy()
        if g.shape[1] != W: g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)          # 小样：放大了再压字，字是清楚的
        for x, y, 字, 谁 in 条:
            if x <= f < y: 压(g, 层[(字, 谁)], 浓(f, x, y, 切))
        return g
    if a.试:
        for f in map(int, a.试.split(',')): cv2.imwrite(os.path.join(a.出, f'字{f:04d}.png'), 帧(f)[..., ::-1])
        return
    with open(os.path.join(a.出, f'{片}.srt'), 'w', encoding='utf-8') as h:
        for i, (x, y, 字, _) in enumerate(条, 1): h.write(f'{i}\n{时(x)} --> {时(y)}\n{字}\n\n')
    # 有不带字幕的正片就直接拷它的声音，小样没有，从 wav 压
    源, 成 = os.path.join(a.出, f'{片}_带旁白.mp4'), os.path.join(a.出, f'{片}_带旁白_带字幕.mp4')
    音 = ['-i', 源, '-c:a', 'copy'] if os.path.exists(源) else ['-i', os.path.join(a.声音, '带旁白.wav'), '-c:a', 'aac', '-b:a', '256k']
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-framerate', str(FPS), '-i', '-',
                          *音[:2], '-map', '0:v', '-map', '1:a', *音[2:], *视, 成 + '.tmp.mp4'], stdin=subprocess.PIPE)
    for f in range(N): p.stdin.write(帧(f).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('压字幕失败')
    os.replace(成 + '.tmp.mp4', 成); print(f'字幕 {len(条)} 条，出了带字幕的正片和 srt')


if __name__ == '__main__': main()
