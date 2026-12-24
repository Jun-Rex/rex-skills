"""成片自动检查：帧数、规格、黑帧、一闪一闪、声音峰值、灯数。有一样不过就退出 1。"""
import glob, json, os, subprocess, sys
import numpy as np
这 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [这, os.path.join(os.path.dirname(这), 'common')]
import paths, play as X
片, 留言, 夹 = sys.argv[1:4]; 戏 = X.戏(留言); 报, 坏 = [], 0
def 记(好, 话):
    global 坏; 坏 += not 好; 报.append(('过  ' if 好 else '不过 ') + 话)
流 = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-count_frames', '-of', 'json', 片]))['streams']; v = [s for s in 流 if s['codec_type'] == 'video'][0]
记(int(v['nb_read_frames']) == X.总, f"帧数 {v['nb_read_frames']}，应该 {X.总}"); 记((v['width'], v['height'], v['r_frame_rate'], v['codec_name'], v['pix_fmt']) == (1920, 1080, '24/1', 'h264', 'yuv420p'), f"规格 {v['width']}x{v['height']} {v['r_frame_rate']} {v['codec_name']} {v['pix_fmt']}")
b = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', 片, '-vf', 'scale=320:180:flags=area,format=gray', '-f', 'rawvideo', '-']), np.uint8).reshape(-1, 180, 320).astype(float); 亮 = b.mean((1, 2))
转 = set(range(0, 10)) | set(range(X.幕[4] - 8, X.幕[4] + 10)); 黑 = [i for i in range(len(b)) if b[i].max() < 40 and i not in 转]; 记(not 黑, f'黑帧 {黑[:10] or "没有"}（两幕之间故意暗下去的不算）')
闪 = [i for i in range(1, len(b) - 1) if i not in 转 and abs(亮[i] - (亮[i - 1] + 亮[i + 1]) / 2) > max(1.2, .10 * 亮[i])]; 记(not 闪, f'单帧跳亮跳暗 {闪[:10] or "没有"}')
import re
峰 = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', 片, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr); 记(bool(峰) and float(峰[-1]) <= -1, f'声音真峰值 {峰[-1] if 峰 else "没有声音"} dB')
数 = [json.load(open(p)) for p in glob.glob(f'{夹}/灯数-{X.数帧:04d}.json')]; 记(bool(数) and 数[0]['实例'] == 数[0]['画面里'] == 戏.N, f"第 {X.数帧} 帧天上 {数[0]['实例'] if 数 else '没记'} 盏、都在画面里的 {数[0]['画面里'] if 数 else '没记'} 盏，留言 {戏.N} 条，屏幕上写 {戏.N:,}")
记(len(set(戏.句)) == 戏.N, '没有重复的留言'); 文 = '\n'.join(报); print(文); open(paths.出夹 + '/满天的灯_检查.txt', 'w').write(文 + '\n'); sys.exit(坏 > 0)
