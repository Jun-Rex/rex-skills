"""成片的画面编码参数。compose.py 和 subtitles.py 共用，两边压出来一个质量。"""
import json, os

表 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timeline.json'), encoding='utf-8'))
FPS, N = 表['fps'], 表['frames']

视 = ['-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,'
      'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
      '-c:v', 'libx264', '-profile:v', 'high', '-level:v', '4.1', '-preset', os.environ.get('X264', 'slow'), '-crf', '15', '-tune', 'film',
      '-maxrate', '24M', '-bufsize', '40M', '-g', str(FPS * 2), '-bf', '2',
      '-color_range', 'tv', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart']
