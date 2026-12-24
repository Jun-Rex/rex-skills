"""全片时间轴。所有模块只从这里取时间，改节奏只改这一处。帧号从 0 开始，24 帧一秒。"""
FPS = 24
W, H = 1920, 1080

STILL = 0          # 完整的电脑，静止
EXPLODE = 24       # 炸开（1.0 秒）
HOVER = 72         # 悬停循环起点（3.0 秒）
LOOP = 96          # 循环长度 4.0 秒，第 HOVER 帧和第 HOVER+LOOP 帧完全一样
ASSEMBLE = 168     # 开始拼（7.0 秒）
CLICK = 312        # 最后一颗螺丝拧到底，咔哒（13.0 秒）
IGNITE = 334       # 点火（约 13.9 秒，咔哒后停将近一秒，够看清字）
LIFTOFF = 346      # 离开桌面（约 14.4 秒）
FULL_SMOKE = 396   # 从这一帧起画面全是烟
END = 408          # 总帧数，17.0 秒


def seconds(frame):
    return frame / FPS
