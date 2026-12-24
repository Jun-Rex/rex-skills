"""从歌里分出人声，给 align.py 对歌词用。

python split_voice.py <歌.wav> <模型目录> <人声.wav>
歌.wav 是 48k 立体声。模型是 sherpa-onnx-spleeter-2stems-int8，setup.sh 会取。
"""
import sys
import numpy as np, sherpa_onnx as so, soundfile as sf

M = sys.argv[2].rstrip("/") + "/"
分 = so.OfflineSourceSeparation(so.OfflineSourceSeparationConfig(model=so.OfflineSourceSeparationModelConfig(
    spleeter=so.OfflineSourceSeparationSpleeterModelConfig(vocals=M + "vocals.int8.onnx", accompaniment=M + "accompaniment.int8.onnx"), num_threads=3, debug=False, provider="cpu")))
x, sr = sf.read(sys.argv[1], dtype="float32", always_2d=True)
r = 分.process(sample_rate=sr, samples=np.ascontiguousarray(x.T))
sf.write(sys.argv[3], np.array(r.stems[0].data).T, r.sample_rate); print(sys.argv[3], r.sample_rate)
