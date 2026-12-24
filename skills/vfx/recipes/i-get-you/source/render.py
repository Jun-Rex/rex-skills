"""逐帧渲染。断了重跑同一条命令，已经有的帧会跳过。

  python render.py S08                渲正式 1080p
  python render.py S08 --档 小样       960×540 低采样，看动作用
  python render.py S08 --从 370 --到 380 --每 2
  python render.py 全部 --分 0/2       两个进程分着渲，另一个写 1/2
  python render.py 全部 --取 4         每个镜头只渲四张，量时间用
平时不用自己敲，make.py 会调它。

镜头文件叫 shot_S08.py，里面有：
  设置 = dict(采样=8, 反弹=2, ...)   正式档的参数
  建()                             搭场景、放灯、放摄影机，只跑一次
  摆(f)                            按全片帧号 f 摆好所有东西和摄影机，只由 f 决定，跳着渲也一样
  同帧(f)                          可以不写。返回和 f 画面完全一样的那一帧，直接复制不重渲
  设置 里还可以写 底片帧=帧号, 动区=函数(f)->(x0,y0,x1,y1)   机位锁死时用，静止部分只渲一次，每帧只渲动区
  后期(f, 图, 层)                   图是线性浮点 (高,宽,3)，层里有 深度、透明（天空处透明，自己垫天空）；
                                   返回 uint8 或 0~1 的显示值 (高,宽,3)。不写就用 common.后期默认
"""
import sys, os, time, shutil, argparse, importlib, traceback
这里 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, 这里)
import timeline as T
帧根 = (os.environ.get("NOD_WORK") or os.path.expanduser("~/懂你意思/工作")) + "/frames"
档位 = {"正式": (1920, 1080, 1.0), "小样": (960, 540, .5), "草": (480, 270, .5)}

def 帧路径(f, 档="正式", 根=None):
    return f"{根 or 帧根}/{档}/{f:04d}.png"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("镜头"); ap.add_argument("--档", default="正式", choices=list(档位))
    ap.add_argument("--从", type=int); ap.add_argument("--到", type=int); ap.add_argument("--每", type=int, default=1)
    ap.add_argument("--分", default="0/1"); ap.add_argument("--线程", type=int, default=4)
    ap.add_argument("--取", type=int); ap.add_argument("--根"); ap.add_argument("--重渲", action="store_true"); ap.add_argument("--采样", type=int)
    a = ap.parse_args()
    名单 = [k for k in T.镜头 if k != "BLK"] if a.镜头 == "全部" else a.镜头.split(",")
    k, n = map(int, a.分.split("/"))
    宽, 高, 折 = 档位[a.档]
    for s in 名单:
        起, 止 = T.镜头[s]
        起 = max(起, a.从) if a.从 is not None else 起
        止 = min(止, a.到 + 1) if a.到 is not None else 止
        要 = range(起, 止, a.每) if not a.取 else [round(起 + (止 - 1 - 起) * i / (a.取 - 1)) for i in range(a.取)]
        帧 = [f for i, f in enumerate(要) if i % n == k]
        if not a.重渲: 帧 = [f for f in 帧 if not os.path.exists(帧路径(f, a.档, a.根))]
        if not 帧: print(s, "都有了"); continue
        try:
            import common as C
            m = importlib.import_module("shot_" + s)
            t0 = time.time(); C.清空(); m.建()
            设 = dict(m.设置)
            设["采样"] = a.采样 or max(3, round(设.get("采样", 8) * 折))
            C.渲染设置(宽, 高, 线程=a.线程, **设)
            print(f"{s} 搭好 {time.time()-t0:.1f}s，要渲 {len(帧)} 帧", flush=True)
            同 = getattr(m, "同帧", lambda f: f); 临 = f"/tmp/nod_{os.getpid()}.exr"; 底 = None
            if 设.get("底片帧") is not None:       # 机位锁死的镜头，静止部分只渲一次
                m.摆(设["底片帧"]); 底 = C.渲一帧(设["底片帧"], 临)
            for f in 帧:
                代 = 帧路径(同(f), a.档, a.根)
                if 同(f) != f and os.path.exists(代) and not a.重渲:
                    t = 帧路径(f, a.档, a.根) + f".{os.getpid()}"; shutil.copy(代, t); os.replace(t, 帧路径(f, a.档, a.根)); continue
                t = time.time(); m.摆(f)
                图, 层 = C.渲动区(f, 设["动区"](f), 底, 临) if 底 else C.渲一帧(f, 临); t1 = time.time()
                后 = getattr(m, "后期", None) or C.后期默认
                C.存(后(f, 图, 层), 帧路径(f, a.档, a.根), f)
                print(f"{s} {f} 渲{t1-t:.1f}s 后期{time.time()-t1:.1f}s", flush=True)
        except Exception:                    # 一个镜头出错不连累别的镜头
            print(s, "Error", flush=True); traceback.print_exc()

if __name__ == "__main__": main()
