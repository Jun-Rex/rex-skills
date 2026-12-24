"""帧和垫音合成三条片：带鼓点音效的整片、完全无声的整片、单独的高潮。
python compose.py 帧目录 成片目录 [小样]
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import beats as J
from beats import B, 帧

帧目录, 出 = sys.argv[1:3]; 小 = len(sys.argv) > 3
os.makedirs(出, exist_ok=True); 缺 = [f for f in range(J.总帧数) if not os.path.exists(f"{帧目录}/{f:05d}.png")]
if 缺: sys.exit(f"还缺 {len(缺)} 帧，先跑 render.py：{缺[:10]}")
跑 = lambda *a: subprocess.run([str(x) for x in a], check=True)
音 = os.path.join(出, "鼓点音效.wav"); 跑(sys.executable, os.path.join(HERE, "drums.py"), 音)
视 = ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", os.environ.get("CRF", "20"), "-profile:v", "high", "-g", "48",
     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart"]
图 = ["-framerate", J.FPS, "-start_number", 0, "-i", f"{帧目录}/%05d.png"]; ff = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error"]
if 小:
    跑(*ff, *图, "-i", 音, "-frames:v", J.总帧数, *视, "-c:a", "aac", "-b:a", "192k", "-t", f"{J.总秒数:.6f}", f"{出}/小样_带鼓点.mp4")
    跑(*ff, *图, "-vf", "select=not(mod(n\\,12)),scale=320:-2,tile=10x20", "-frames:v", 1, f"{出}/每半秒一格.jpg"); sys.exit()
无, 有, 高 = (f"{出}/倒着走的钟_{n}.mp4" for n in ("无声", "带鼓点音效", "高潮_带鼓点音效"))
跑(*ff, *图, "-frames:v", J.总帧数, *视, "-an", 无)
声 = ["-c:a", "aac", "-b:a", "320k"]
跑(*ff, "-i", 无, "-i", 音, "-map", "0:v", "-map", "1:a", "-c:v", "copy", *声, "-t", f"{J.总秒数:.6f}", "-movflags", "+faststart", 有)
a, z = 帧(B(13)), 帧(B(20))
跑(*ff, "-framerate", J.FPS, "-start_number", a, "-i", f"{帧目录}/%05d.png", "-ss", f"{a / J.FPS:.6f}", "-i", 音, "-map", "0:v", "-map", "1:a", "-frames:v", z - a, *视, *声, "-t", f"{(z - a) / J.FPS:.6f}", 高)
for p in (有, 无, 高): print(p, f"{os.path.getsize(p) / 1e6:.1f} MB")
