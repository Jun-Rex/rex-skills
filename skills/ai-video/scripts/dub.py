"""照 配音稿.txt 一句一句配音，听写一遍，和稿子对不上就重念，最后拼成整轨、字幕和时间表。

用法：python dub.py <这条视频的文件夹> [--redo 3,5] [--listen-only] [--hub hf]
文件夹里要有：
  字幕稿.txt            一行一句，给人看的
  配音稿.txt            行数和字幕稿一样，每行「语气|要念的话」，拼音写在大括号里代替那个字，如 {chong2}
  参考音/讲解.wav、.txt  稿里用到的每种语气，一段本人录音加一字不差的文字
跑完得到：配音/01.wav…、配音.wav、字幕.srt、时间.json、听写.md。已经念过又没改稿的句子不重念。
  --redo 3,5      这几句换一遍重念
  --listen-only   自己录的，把每句存成 配音/01.wav…，只听写、拼接、出字幕
  --hub hf        从 Hugging Face 下模型。不写就从 ModelScope 下，国内快
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

TRIES = 3  # 一句最多念几遍
PINYIN = r"\{[a-zü]+[1-5]\}"


def sayable(text):
    """只留听得见的字，拼音当成一个「?」，英文拆成字母，好和听写比"""
    text = re.sub(PINYIN, "\0", text)
    return ["?" if x == "\0" else x for x in re.findall(r"[\u4e00-\u9fff\0a-z0-9]", text.lower())]


def words(text):
    """这句念几下：一个汉字算一下，一个英文词算一下"""
    return len(re.findall(r"[\u4e00-\u9fff\0]|[A-Za-z0-9]+", re.sub(PINYIN, "\0", text)))


def compare(want, heard):
    """返回 (错几个字, 哪儿不一样)。拼音代替的那个字听成什么都算对"""
    bad, notes = 0, []
    for op, a, b, c, d in difflib.SequenceMatcher(None, want, heard, autojunk=False).get_opcodes():
        if op == "equal" or (b - a == d - c and all(w in ("?", h) for w, h in zip(want[a:b], heard[c:d]))):
            continue
        bad += max(b - a, d - c)
        notes.append(f"「{''.join(want[a:b])}」听成「{''.join(heard[c:d])}」")
    return bad, notes


def srt_time(x):
    ms = round(x * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def clauses(line):
    return [x.strip() for x in re.split(r"[，。？！；：、,?!;:…]+", line) if x.strip()]


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # 英文 Windows 打不出中文，会直接报错退出
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--redo", default="")
    p.add_argument("--listen-only", action="store_true")
    p.add_argument("--hub", choices=["ms", "hf"], default="ms")
    a = p.parse_args()

    read = lambda name: [x.strip() for x in (a.folder / name).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    shown, script = read("字幕稿.txt"), read("配音稿.txt")
    if len(shown) != len(script):
        sys.exit(f"字幕稿 {len(shown)} 句，配音稿 {len(script)} 句，要一行对一行")
    wrong = [i for i, x in enumerate(script, 1) if "|" not in x or not x.split("|", 1)[1].strip()]
    if wrong:
        sys.exit(f"配音稿第 {wrong} 句要写成「语气|要念的话」")
    lines = [tuple(x.strip() for x in s.split("|", 1)) for s in script]
    redo = {int(x) for x in re.findall(r"\d+", a.redo)}
    if redo - set(range(1, len(lines) + 1)):
        sys.exit(f"一共 {len(lines)} 句，没有第 {sorted(redo - set(range(1, len(lines) + 1)))} 句")

    refs = {}
    for tone in dict.fromkeys(t for t, _ in lines):
        wav, txt = a.folder / f"参考音/{tone}.wav", a.folder / f"参考音/{tone}.txt"
        if not a.listen_only and not (wav.is_file() and txt.is_file()):
            sys.exit(f"缺「{tone}」的参考音，要有 {wav} 和 {txt}")
        refs[tone] = (wav, txt)

    import librosa
    import numpy as np
    import soundfile as sf
    import torch
    from funasr import AutoModel

    out = a.folder / "配音"
    out.mkdir(exist_ok=True)
    ear = AutoModel(model="paraformer-zh", hub=a.hub, disable_update=True, device="cuda" if torch.cuda.is_available() else "cpu")

    def listen(wav):
        """返回 (听到的字, 每个字的起止毫秒)"""
        sound = librosa.load(str(wav), sr=16000, mono=True)[0]
        r = ear.generate(input=sound, disable_pbar=True)[0]
        return sayable(r["text"]), r.get("timestamp") or []

    known = out / "记录.json"
    log = json.loads(known.read_text(encoding="utf-8")) if known.exists() else {}
    voice = None
    if not a.listen_only:
        for tone, (wav, txt) in refs.items():
            bad, notes = compare(sayable(txt.read_text(encoding="utf-8-sig")), listen(wav)[0])
            if bad:
                print(f"参考音「{tone}」和文字对一下：{'，'.join(notes)}。真念错了就照念的改 {txt.name}")

    for i, (tone, text) in enumerate(lines, 1):
        wav, key = out / f"{i:02d}.wav", str(i)
        old = log.get(key, {})
        if a.listen_only:
            if not wav.is_file():
                sys.exit(f"缺 {wav}")
        elif old.get("稿") != f"{tone}|{text}" or not wav.is_file() or i in redo:
            if voice is None:
                from voxcpm import VoxCPM
                if a.hub == "ms":
                    from modelscope import snapshot_download
                    where = snapshot_download("OpenBMB/VoxCPM2")
                else:
                    where = "openbmb/VoxCPM2"
                voice = VoxCPM.from_pretrained(where, load_denoiser=False, optimize=False)
            ref, said = refs[tone]
            first = old.get("种子", 0) + 1 if i in redo else 1
            best = None
            for seed in range(first, first + TRIES):
                torch.manual_seed(seed)
                sound = voice.generate(text=text, prompt_wav_path=str(ref), prompt_text=said.read_text(encoding="utf-8-sig").strip(),
                                       reference_wav_path=str(ref))
                sf.write(out / "试.wav", sound, voice.tts_model.sample_rate)
                bad = compare(sayable(text), listen(out / "试.wav")[0])[0]
                if best is None or bad < best[0]:
                    best = (bad, seed)
                    (out / "试.wav").replace(wav)
                if bad == 0:
                    break
            (out / "试.wav").unlink(missing_ok=True)
            log[key] = {"稿": f"{tone}|{text}", "种子": seed}
            known.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"第 {i} 句念好，对不上 {best[0]} 个字", flush=True)

    # 拼接：每句剪掉头尾空白，音量拉齐，句间停一下
    rate, parts, now, times, cues, report = 48000, [], 0.0, [], [], []
    for i, ((tone, text), line) in enumerate(zip(lines, shown), 1):
        sound = librosa.load(str(out / f"{i:02d}.wav"), sr=rate, mono=True)[0]
        sound, (cut, _) = librosa.effects.trim(sound, top_db=40, frame_length=2048, hop_length=512)
        frames = librosa.feature.rms(y=sound, frame_length=2048, hop_length=512)[0]
        level = np.sqrt(np.mean(frames[frames > frames.max() * .1] ** 2))
        sound = sound * min(.1 / level, .9 / np.abs(sound).max())
        heard, stamps = listen(out / f"{i:02d}.wav")
        bad, notes = compare(sayable(text), heard)
        report.append(f"| {i} | {text} | {''.join(heard)} | {'，'.join(notes) or '一样'} |")
        length = len(sound) / rate
        times.append({"句": i, "开始": round(now, 3), "结束": round(now + length, 3), "字幕": line})
        # 字幕按标点切短。每小句从听写里第几个字开始，就从那个字的时间开始
        show, say = clauses(line), clauses(text)
        size = [words(x) for x in (say if len(say) == len(show) else show)]
        starts = [now]
        for k in range(1, len(show)):
            share = sum(size[:k]) / max(1, sum(size))
            at = stamps[min(len(stamps) - 1, round(share * len(stamps)))][0] / 1000 - cut / rate if stamps else share * length
            starts.append(now + min(max(at, 0), length))
        for k, x in enumerate(show):
            cues.append((starts[k], starts[k + 1] if k + 1 < len(show) else now + length, x))
        gap = .45 if line[-1] in "？?" else .3
        parts += [sound, np.zeros(int(gap * rate), "float32")]
        now += length + gap
    sf.write(out / "整轨.wav", np.concatenate(parts), rate)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "整轨.wav"), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                    str(a.folder / "配音.wav")], check=True)
    (out / "整轨.wav").unlink()
    (a.folder / "时间.json").write_text(json.dumps(times, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.folder / "字幕.srt").write_text("\n".join(f"{n}\n{srt_time(s)} --> {srt_time(e)}\n{x}\n" for n, (s, e, x) in enumerate(cues, 1)), encoding="utf-8")
    (a.folder / "听写.md").write_text("| 句 | 稿子 | 听到的 | 哪儿不一样 |\n|---|---|---|---|\n" + "\n".join(report) + "\n", encoding="utf-8")
    print(f"配音.wav {now:.1f} 秒，{len(lines)} 句。打开 听写.md 看哪句对不上")


if __name__ == "__main__":
    main()
