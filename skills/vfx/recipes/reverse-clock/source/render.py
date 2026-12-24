"""按帧渲染，断了接着渲。

python render.py --出 帧                正式 1080p
python render.py --出 小样 --档 小样     480×270 走一遍
--帧 735:796 只渲这几帧（左闭右开）；--步 12 隔着抽；--估 渲完算算整条要多久
每一帧只由帧号算出来，已经有的帧自动跳过。改了哪场，删掉那几帧再跑。
"""
import queue, argparse, importlib, os, sys, time, traceback
import multiprocessing as mp

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import beats as J

场文件 = ["scene1_open", "scene2_street", "scene3_clock", "scene4a_push", "scene4b_city", "scene4c_through", "scene5_station"]
档位 = {"正式": (1920, 1080, 4, 16), "小样": (480, 270, 2, 4), "半": (960, 540, 3, 8)}


def 段表():
    出 = []
    for m in 场文件:
        r = importlib.import_module(m).范围
        出 += [(m, a, z) for a, z in (r if isinstance(r[0], (tuple, list)) else [r])]
    出.sort(key=lambda x: x[1])
    游标 = 0
    for m, a, z in 出:
        assert a == 游标, f"{m} 从第 {a} 帧起，前面断在 {游标}"
        游标 = z
    assert 游标 == J.总帧数, f"只排到第 {游标} 帧，全片 {J.总帧数} 帧"
    return 出


def 名(出, f): return os.path.join(出, f"{f:05d}.png")


def 工(m, 帧们, 果, 出, 档):
    """一个进程只渲一场里的一小段，渲完就退，内存全还给系统。"""
    import cv2
    w, h, s0, s1 = 档; cv2.setNumThreads(1)
    try: 镜 = importlib.import_module(m).镜(1)
    except Exception: print("出错", m, traceback.format_exc(), flush=True); return
    for f in 帧们:
        p = 名(出, f)
        if os.path.exists(p): continue
        try:
            t = time.process_time(); 图 = 镜.画(f, w, h, s0, s1)
            assert 图.shape == (h, w, 3), 图.shape
            q = f"{p}.{os.getpid()}.tmp.png"; cv2.imwrite(q, 图[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 3]); os.replace(q, p)
            果.put((f, time.process_time() - t, None))
        except Exception: 果.put((f, 0, f"{m} 第 {f} 帧\n" + traceback.format_exc()))


def 余():
    """还能用的内存，GB。"""
    try: return int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1]) / 1048576
    except Exception: return 99.


def 备(m):
    """先把每场的布料算好存盘，免得渲的时候几个进程干等。"""
    t = time.time(); importlib.import_module(m).镜(1); return f"{m} 备好 {time.time() - t:.0f} 秒"


def 主():
    a = argparse.ArgumentParser(); a.add_argument("--档", default="正式", choices=档位); a.add_argument("--出", required=True); a.add_argument("--估", action="store_true"); a.add_argument("--帧", default="")
    a.add_argument("--步", type=int, default=1); a.add_argument("--进程", type=int, default=os.cpu_count()); a.add_argument("--场", default="")
    g = a.parse_args(); 出 = g.出; os.makedirs(出, exist_ok=True); 记号 = os.path.join(出, "这批图的设置.txt"); 现 = f"每分钟 {J.BPM:g} 拍，颜色 {J.红}"
    if not g.估 and os.path.exists(记号) and open(记号, encoding="utf-8").read() != 现: sys.exit(f"速度或颜色改过了，{出} 里还是旧的图。不要了就删掉这个文件夹再跑，还要就先改个名字")
    open(记号, "w", encoding="utf-8").write(现)
    x, z = (int(v) for v in g.帧.split(":")) if g.帧 else (0, J.总帧数)
    if g.估:                                   # 重新量，旧的那几张不算
        for f in range(x, z, g.步):
            if os.path.exists(名(出, f)): os.remove(名(出, f))
    段 = 段表(); 要 = [(m, [f for f in range(s, e) if x <= f < z and (f - x) % g.步 == 0 and not os.path.exists(名(出, f))]) for m, s, e in 段 if not g.场 or g.场 in m]
    总 = sum(len(q) for _, q in 要); print(f"{总} 帧要渲，{g.进程} 个进程，{档位[g.档]}", flush=True)
    os.environ["OMP_NUM_THREADS"] = "1"; os.environ["NUMBA_NUM_THREADS"] = "1"; os.environ["OPENBLAS_NUM_THREADS"] = "1"
    c = mp.get_context("spawn"); 果 = c.Queue(); 坏 = []
    with c.Pool(min(g.进程, 4), maxtasksperchild=1) as 池:
        for 话 in 池.imap_unordered(备, sorted({m for m, q in 要 if q})): print(话, flush=True)
    完 = 耗 = 0
    for 轮 in range(3):                       # 某个进程被系统杀掉，或者有帧报错，就再补一轮
        活 = []
        for m, q in 要:
            q = [f for f in q if not os.path.exists(名(出, f))]; k = 40
            活 += [(m, q[i:i + k]) for i in range(0, len(q), k)]
        if not 活: break
        t0 = time.time(); 完 = 0; 耗 = 0; 应 = sum(len(q) for _, q in 活); 工们 = []
        while 活 or 工们 or not 果.empty():
            工们 = [p for p in 工们 if p.is_alive()]
            if 活 and len(工们) < g.进程 and (not 工们 or 余() > 3.2):
                p = c.Process(target=工, args=(*活.pop(0), 果, 出, 档位[g.档])); p.start(); 工们.append(p); time.sleep(1.5); continue
            try: f, 秒, 错 = 果.get(timeout=1)
            except queue.Empty: continue
            完 += 1; 耗 += 秒
            if 错: print("出错", 错, flush=True)
            if 完 % 24 == 0 or 完 == 应: 用 = time.time() - t0; print(f"{完}/{应}  每帧 {耗 / 完:.1f} CPU 秒  已用 {用 / 60:.1f} 分  还要 {用 / 完 * (应 - 完) / 60:.0f} 分", flush=True)
    if g.估 and 总 and 完: print(f"整条 {J.总帧数} 帧，大约 {耗 / 完 * J.总帧数 / g.进程 / 60 * 1.06 + 10:.0f} 分钟，含合成和检查", flush=True)
    缺 = [f for _, q in 要 for f in q if not os.path.exists(名(出, f))]
    print("全部渲完" if not 缺 else f"还缺 {len(缺)} 帧：{缺[:20]}", flush=True); sys.exit(1 if 缺 else 0)


if __name__ == "__main__": 主()
