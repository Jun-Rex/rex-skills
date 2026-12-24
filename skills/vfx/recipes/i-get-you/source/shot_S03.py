"""S03 老王近景：眯眼，压眉，掂量一下，点头。"""
from common import *
import grandpas as 大爷
设置 = dict(采样=4, 反弹=2, 底片帧=128, 动区=lambda f: (.34, .0, .80, 1.))
def 建():
    大爷.搭(摘=False); c = bpy.context.scene.camera; bpy.data.objects.remove(c)
    camera((-1.30, -3.45, 1.22), (.40, 0, 1.12), 88)
def 摆(f): 大爷.演(f)
def 后期(f, 图, 层): return 大爷.调(f, 图, 层, 焦=(3.35, 4.3), 虚=26., 上限=17., 杯=False, 推=1 + .03 * (f - 126) / 56, 心=(.58, .42), 肩=(-.01, .20, 3.8))
