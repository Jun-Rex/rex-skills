"""S02 老李近景：停一拍，眉毛抬一点，很慢很深地点一下头。"""
from common import *
import grandpas as 大爷
设置 = dict(采样=4, 反弹=2, 底片帧=70, 动区=lambda f: (.23, .0, .66, 1.))
def 建():
    大爷.搭(摘=False); c = bpy.context.scene.camera; bpy.data.objects.remove(c)
    camera((1.35, -3.45, 1.32), (-.36, 0, 1.24), 88)
    light('AREA', (1.9, -2.3, 2.3), (-.45, 0, 1.3), 46, lin('#ffb47c'), .5)
def 摆(f): 大爷.演(f)
def 后期(f, 图, 层): return 大爷.调(f, 图, 层, 焦=(3.35, 4.3), 虚=26., 上限=17., 杯=False, 推=1 + .03 * (f - 70) / 56, 心=(.42, .42), 肩=(.84, 1.01, 3.85))
