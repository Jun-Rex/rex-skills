"""把时间分给各个镜头。frame(st, t) 搭好第 t 秒的画面。"""
import importlib
from timing import S
_m = {}


def mod(n):
    if n not in _m: _m[n] = importlib.import_module(n)
    return _m[n]


def seg(t):
    """第几个镜头文件。换镜头时要重开一个干净的场景，免得上一镜的灯留下来"""
    t = t + 1e-6; return 0 if t < S['那一下'] else 1 if t < S['拥抱'] else 2 if t < S['收'] else 3


def frame(st, t):
    t = t + 1e-6
    if t < S['那一下']: mod('at_door').shot(st, t)
    elif t < S['拥抱']: mod('walk').shot(st, t)
    elif t < S['收']: mod('embrace').shot(st, t)
    else: mod('ending').shot(st, t)
