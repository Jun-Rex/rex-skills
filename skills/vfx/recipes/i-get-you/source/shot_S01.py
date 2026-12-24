"""S01 长椅双人中景：老李慢慢转头看老王，沉默。远山正抬回去。"""
from common import *
import grandpas as 大爷
设置 = dict(采样=4, 反弹=2, 底片帧=55, 动区=lambda f: (.19, .05, .85, .86) if f < 60 else (.19, .13, .85, .86))
def 建(): 大爷.搭(摘=False)
def 摆(f): 大爷.演(f)
def 后期(f, 图, 层): return 大爷.调(f, 图, 层)
