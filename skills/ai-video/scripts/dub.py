"""照 配音稿.txt 一句一句配音，听写一遍，和稿子对不上就重念，最后拼成整轨、字幕和时间表。

用法：python dub.py <这条视频的文件夹> [--redo 3,5] [--own] [--hub hf]
文件夹里要有：
  字幕稿.txt            一行一句，给人看的
  配音稿.txt            行数和字幕稿一样，每行「语气|要念的话」，拼音写在大括号里代替那个字，如 {chong2}
  参考音/讲解.wav、.txt  稿里用到的每种语气，一段本人录音加一字不差的文字
跑完得到：配音.wav、字幕.srt、时间.json、听写.md。每句单独存在 配音/，稿子和参考音都没变的不重念。
  --redo 3,5      这几句换一遍重念，旧的留在 配音/换下来的/
  --own           自己念的，每句录一个文件，按顺序放 自己念/01.wav、02.wav…，只听写、拼接、出字幕，不动录音
  --hub hf        从 Hugging Face 下模型。不写就从 ModelScope 下，国内快
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

TRIES = 3  # 一句最多念几遍
RATE = 48000
PINYIN = r"\{[a-zü]+[1-5]\}"


def sayable(text):
    """只留听得见的字，拼音当成一个「?」，英文拆成字母，好和听写比"""
    text = re.sub(PINYIN, "\0", text)
    return ["?" if x == "\0" else x for x in re.findall(r"[\u4e00-\u9fff\0a-z0-9]", text.lower())]


def words(text):
    """这句念几下：一个汉字算一下，一个英文词算一下"""
    return len(re.findall(r"[\u4e00-\u9fff\0]|[A-Za-z0-9]+", re.sub(PINYIN, "\0", text)))


def compare(want, heard):
    """逐字对齐，返回 (错几个字, 哪儿不一样)。拼音代替的那个字听成什么都算对"""
    n, m = len(want), len(heard)
    cost = [[i + j if not i or not j else 0 for j in range(m + 1)] for i in range(n + 1)]
    same = lambda i, j: want[i - 1] in ("?", heard[j - 1])
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost[i][j] = min(cost[i - 1][j - 1] + (not same(i, j)), cost[i - 1][j] + 1, cost[i][j - 1] + 1)
    i, j, runs = n, m, []
    while i or j:
        if i and j and cost[i][j] == cost[i - 1][j - 1] + (not same(i, j)):
            step = None if same(i, j) else (want[i - 1], heard[j - 1])
            i, j = i - 1, j - 1
        elif i and cost[i][j] == cost[i - 1][j] + 1:
            step, i = (want[i - 1], ""), i - 1
        else:
            step, j = ("", heard[j - 1]), j - 1
        if step is None:
            runs.append(None)
        elif runs and runs[-1]:
            runs[-1] = (step[0] + runs[-1][0], step[1] + runs[-1][1])
        else:
            runs.append(step)
    return cost[n][m], [f"「{a}」听成「{b}」" for a, b in reversed([r for r in runs if r])]


def clauses(line):
    """按标点切成小句。1,967 和 12:30 里的标点不切，切完去掉引号"""
    parts = re.split(r"[，。？！；、…?!;]+|(?<!\d)[：,.:]+|[：,.:]+(?!\d)", line)
    return [x for x in (p.strip(" “”\"‘’") for p in parts) if words(x)]


def cut_points(line, text, stamps, lead, length):
    """这句的几小句各从第几秒开始。听写给的时间够用就用，不够就按字数分，太短的并进旁边那条"""
    show, say = clauses(line) or [line], clauses(text)
    size = [max(1, words(x)) for x in (say if len(say) == len(show) else show)]
    shares = [sum(size[:k]) / sum(size) for k in range(len(show))]
    starts = [x * length for x in shares]
    if len(stamps) >= .8 * sum(size):
        starts = [0.0] + [stamps[min(len(stamps) - 1, round(x * len(stamps)))][0] / 1000 - lead for x in shares[1:]]
    cues = []
    for s, e, x in zip(starts, starts[1:] + [length], show):
        if cues and min(e - s, cues[-1][1] - cues[-1][0]) < .25:
            cues[-1] = (cues[-1][0], e, f"{cues[-1][2]} {x}")
        else:
            cues.append((s, e, x))
    return cues


def srt_time(x):
    ms = round(x * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def read(path):
    return path.read_text(encoding="utf-8-sig").strip()


def place(folder, lines, own):
    """每句对应哪个声音文件。念好的按「参考音、参考文字、稿子」取名，插一句、删一句都认得回来"""
    if own:
        files = [folder / f"自己念/{i:02d}.wav" for i in range(1, len(lines) + 1)]
        have = sorted((folder / "自己念").glob("*.wav"))
        if have != files:
            sys.exit(f"稿子 {len(lines)} 句，自己念/ 里要正好是 01.wav 到 {len(lines):02d}.wav，现在有 {[x.name for x in have]}")
        return files, {}
    refs = {}
    for tone in dict.fromkeys(t for t, _ in lines):
        wav, txt = folder / f"参考音/{tone}.wav", folder / f"参考音/{tone}.txt"
        if not (wav.is_file() and txt.is_file()):
            sys.exit(f"缺「{tone}」的参考音，要有 {wav} 和 {txt}")
        refs[tone] = (wav, read(txt), hashlib.sha1(wav.read_bytes() + read(txt).encode()).hexdigest())
    files = []
    for i, (tone, text) in enumerate(lines):
        again = lines[:i].count((tone, text))  # 同一句话说了两遍，各存各的
        mark = hashlib.sha1((refs[tone][2] + text + str(again or "")).encode()).hexdigest()[:8]
        files.append(folder / f"配音/{''.join(sayable(text)[:8]).replace('?', '')}-{mark}.wav")
    return files, refs


def keep_best(wav, text, first, speak, listen):
    """念几遍，留听写最对得上的，几遍都完了才换上。换下来的旧录音留在 换下来的/，从来不删。返回 (错几个字, 念到第几个种子)"""
    trial, chosen, best, seed = wav.with_name("试.wav.tmp"), wav.with_name("最好.wav.tmp"), None, first
    for seed in range(first, first + TRIES):
        speak(seed, trial)
        heard = listen(trial)[0]
        bad = compare(sayable(text), heard)[0]
        if heard and (best is None or bad < best):
            best = bad
            trial.replace(chosen)
        if not bad:
            break
    trial.unlink(missing_ok=True)
    if best is None:
        sys.exit(f"「{text}」念了 {TRIES} 遍都听不出字，换个说法，或者看看参考音是不是坏了")
    if wav.exists():
        old = wav.parent / "换下来的"
        old.mkdir(exist_ok=True)
        wav.replace(old / f"{wav.stem}-{len(list(old.glob(f'{wav.stem}-*.wav'))) + 1}.wav")
    chosen.replace(wav)
    return best, seed


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # 英文 Windows 打不出中文，会直接报错退出
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--redo", default="")
    p.add_argument("--own", action="store_true")
    p.add_argument("--hub", choices=["ms", "hf"], default="ms")
    a = p.parse_args()

    shown, script = ([x.strip() for x in read(a.folder / f).splitlines() if x.strip()] for f in ("字幕稿.txt", "配音稿.txt"))
    if not shown or len(shown) != len(script):
        sys.exit(f"字幕稿 {len(shown)} 句，配音稿 {len(script)} 句，要一行对一行")
    wrong = [i for i, x in enumerate(script, 1) if "|" not in x or not words(x.split("|", 1)[1])]
    if wrong:
        sys.exit(f"配音稿第 {wrong} 句要写成「语气|要念的话」")
    lines = [tuple(x.strip() for x in s.split("|", 1)) for s in script]
    if a.redo and (a.own or not re.fullmatch(r"\d+([,，]\d+)*", a.redo)):
        sys.exit("自己念的，重录那一句的文件就行" if a.own else "--redo 后面写第几句，如 3 或 3,5")
    redo = {int(x) for x in re.findall(r"\d+", a.redo)}
    if redo - set(range(1, len(lines) + 1)):
        sys.exit(f"一共 {len(lines)} 句，没有第 {sorted(redo - set(range(1, len(lines) + 1)))} 句")

    files, refs = place(a.folder, lines, a.own)

    import librosa
    import numpy as np
    import soundfile as sf
    import torch
    from funasr import AutoModel

    ear = AutoModel(model="paraformer-zh", hub=a.hub, disable_update=True, device="cuda" if torch.cuda.is_available() else "cpu")

    def listen(wav):
        """返回 (听到的字, 每个字的起止毫秒)"""
        got = ear.generate(input=librosa.load(str(wav), sr=16000, mono=True)[0], disable_pbar=True)
        return (sayable(got[0]["text"]), got[0].get("timestamp") or []) if got else ([], [])

    todo = [i for i, f in enumerate(files, 1) if not a.own and (i in redo or not f.is_file())]
    if todo:
        for tone, (wav, said, _) in refs.items():
            bad, notes = compare(sayable(said), listen(wav)[0])
            if bad:
                print(f"参考音「{tone}」和文字对一下：{'，'.join(notes)}。真念错了，就照念的改 {tone}.txt")
        from voxcpm import VoxCPM
        where = "openbmb/VoxCPM2"
        if a.hub == "ms":
            from modelscope import snapshot_download
            where = snapshot_download("OpenBMB/VoxCPM2")
        voice = VoxCPM.from_pretrained(where, load_denoiser=False, optimize=False)
        out = a.folder / "配音"
        out.mkdir(exist_ok=True)
        known = out / "记录.json"
        seeds = json.loads(read(known)) if known.exists() else {}
        for i in todo:
            (tone, text), wav = lines[i - 1], files[i - 1]
            ref, said, _ = refs[tone]

            def speak(seed, to):
                torch.manual_seed(seed)
                sound = voice.generate(text=text, prompt_wav_path=str(ref), prompt_text=said, reference_wav_path=str(ref))
                sf.write(to, sound, voice.tts_model.sample_rate, format="WAV")

            bad, seeds[wav.name] = keep_best(wav, text, seeds.get(wav.name, 0) + 1, speak, listen)
            known.write_text(json.dumps(seeds, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"第 {i} 句念好，对不上 {bad} 个字", flush=True)

    # 拼接：每句剪掉头尾空白，音量拉齐，句间停一下
    parts, now, times, cues, report = [], 0.0, [], [], []
    for i, ((tone, text), line, wav) in enumerate(zip(lines, shown, files), 1):
        sound = librosa.load(str(wav), sr=RATE, mono=True)[0]
        if not len(sound) or np.abs(sound).max() < .003:
            sys.exit(f"第 {i} 句没有声音：{wav}。" + ("重录这一句" if a.own else f"加 --redo {i} 重念"))
        sound, (cut, _) = librosa.effects.trim(sound, top_db=40)
        frames = librosa.feature.rms(y=sound)[0]
        level = np.sqrt(np.mean(frames[frames > frames.max() * .1] ** 2))
        sound = sound * min(.1 / level, .9 / np.abs(sound).max())
        heard, stamps = listen(wav)
        bad, notes = compare(sayable(text), heard)
        if bad > len(sayable(text)) / 2:
            print(f"第 {i} 句差得太多，看看录音和稿子是不是错位了：听到「{''.join(heard)}」")
        if re.search(PINYIN, text):
            notes.append("标了拼音的字听写查不出来，自己听")
        report.append(f"| {i} | {text} | {''.join(heard)} | {'，'.join(notes) or '一样'} |")
        length = len(sound) / RATE
        times.append({"句": i, "开始": round(now, 3), "结束": round(now + length, 3), "字幕": line})
        cues += [(now + s, now + e, x) for s, e, x in cut_points(line, text, stamps, cut / RATE, length)]
        gap = .45 if re.search(r"[？?][”\"’]?$", line) else .3
        parts += [sound, np.zeros(int(gap * RATE), "float32")]
        now += length + gap
    whole = a.folder / "整轨.wav.tmp"
    sf.write(whole, np.concatenate(parts), RATE, format="WAV")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(whole), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(RATE),
                    str(a.folder / "配音.wav")], check=True)
    whole.unlink()
    (a.folder / "时间.json").write_text(json.dumps(times, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.folder / "字幕.srt").write_text("\n".join(f"{n}\n{srt_time(s)} --> {srt_time(e)}\n{x}\n" for n, (s, e, x) in enumerate(cues, 1)), encoding="utf-8")
    (a.folder / "听写.md").write_text("| 句 | 稿子 | 听到的 | 哪儿不一样 |\n|---|---|---|---|\n" + "\n".join(report) + "\n", encoding="utf-8")
    print(f"配音.wav {now:.1f} 秒，{len(lines)} 句。打开 听写.md 看哪句对不上")


if __name__ == "__main__":
    main()
