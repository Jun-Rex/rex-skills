"""机器只有四个核，几个活同时渲会互相拖死。每渲一帧、每跑一段重的计算，都先排队。
用法：from 排队 import 排队
      with 排队(): bpy.ops.render.render(...)
命令行：python 公用/排队.py 命令 参数…"""
import contextlib, fcntl, os, subprocess, sys, tempfile
锁 = os.path.join(tempfile.gettempdir(), '愿望灯-渲染.lock')

@contextlib.contextmanager
def 排队():
    with open(锁, 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(f, fcntl.LOCK_UN)

if __name__ == '__main__':
    with 排队(): sys.exit(subprocess.call(sys.argv[1:]))
