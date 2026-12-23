"""voice-clone 配音脚本里不用装模型就能查的部分：比对、切字幕、哪句用哪个文件、重念时不丢旧的。用法：python3 scripts/test_dub.py"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/voice-clone/scripts"))
import dub  # noqa: E402


def compare(want, heard):
    return dub.compare(dub.sayable(want), dub.sayable(heard))


class Dub(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for d in ("参考音", "配音", "自己念"):
            (self.folder / d).mkdir()
        (self.folder / "参考音/讲解.wav").write_bytes(b"ref")
        (self.folder / "参考音/讲解.txt").write_text("参考", encoding="utf-8")

    def names(self, *texts, own=False):
        return [f.name for f in dub.place(self.folder, [("讲解", t) for t in texts], own)[0]]

    def test_compare(self):
        for want, heard in [("银{hang2}行{zhang3}", "银行行长"), ("全得{chong2}来，对吧？", "全得重来对吧"), ("AI 写稿", "a i 写稿")]:
            self.assertEqual(compare(want, heard), (0, []))
        self.assertEqual(compare("一共三个", "一共四个"), (1, ["「三」听成「四」"]))
        self.assertEqual(compare("甲乙", ""), (2, ["「甲乙」听成「」"]))

    def test_captions(self):
        self.assertEqual(dub.clauses("播放 1,967，是真的吗？"), ["播放 1,967", "是真的吗"])
        self.assertEqual(dub.clauses("他说：“我赢了！”"), ["他说", "我赢了"])
        self.assertEqual(dub.clauses("12:30 到，今晚19：45，准时开播"), ["12:30 到", "今晚19：45", "准时开播"])
        stamps = [[i * 100, i * 100 + 90] for i in range(13)]
        self.assertEqual(dub.cut_points("播放 1,967，是真的吗？", "播放一千九百六十七，是真的吗？", stamps, 0, 1.4)[1][0], .9)
        for stamps in ([], [[0, 90]], [[0, 90], [200, 290]]):  # 听写给的时间不够，也不许出一闪而过的字幕
            cut = dub.cut_points("好，好，好", "好，好，好", stamps, 0, 1.2)
            self.assertEqual(len(cut), 3)
            self.assertTrue(all(e - s >= .25 for s, e, _ in cut))
        long = [[0, 90]] + [[200 + i * 700, 290 + i * 700] for i in range(4)] + [[3800 + i * 200, 3890 + i * 200] for i in range(5)]
        self.assertEqual(dub.cut_points("对，这是真事，后面更离谱", "对，这是真事，后面更离谱", long, 0, 5), [(0.0, 3.8, "对 这是真事"), (3.8, 5, "后面更离谱")])
        self.assertEqual(dub.clauses("我花了1999，3天回本"), ["我花了1999", "3天回本"])
        self.assertEqual(dub.cut_points("快，快，快！", "快，快，快！", [], 0, .4), [(0.0, .4, "快 快 快")])  # 分不开也不许丢字

    def test_insert_keeps_the_rest(self):
        a, b, c = self.names("甲", "乙", "丙")
        self.assertEqual(self.names("甲", "丁", "乙", "丙")[2:], [b, c])
        self.assertEqual(self.names("甲", "丙"), [a, c])
        self.assertEqual(len(set(self.names("甲", "乙", "甲"))), 3)  # 同一句说两遍，重念一遍不能动另一遍
        (self.folder / "参考音/讲解.wav").write_bytes(b"new")
        self.assertNotEqual(self.names("甲"), [a])  # 重录参考音，要重念

    def test_own_recordings(self):
        for n in ("01", "02", "03"):
            (self.folder / f"自己念/{n}.wav").write_bytes(b"x")
        self.assertEqual(self.names("甲", "乙", "丙", own=True), ["01.wav", "02.wav", "03.wav"])
        self.assertRaises(SystemExit, self.names, "甲", "丙", own=True)  # 删了一句，录音没跟着动，不能错位拼
        self.assertTrue(all("自己念" not in str(f) for f in dub.place(self.folder, [("讲解", "甲")], False)[0]))

    def test_redo(self):
        wav = self.folder / "配音/甲.wav"
        wav.write_bytes(b"old")

        def crash(seed, to):
            if seed == 3:
                raise KeyboardInterrupt
            to.write_bytes(b"half")

        self.assertRaises(KeyboardInterrupt, dub.keep_best, wav, "甲乙", 2, crash, lambda w: (["甲"], []))
        self.assertEqual(wav.read_bytes(), b"old")  # 念到一半停了，旧的还在
        self.assertRaises(SystemExit, dub.keep_best, wav, "甲乙", 2, lambda seed, to: to.write_bytes(b"silent"), lambda w: ([], []))
        self.assertEqual(wav.read_bytes(), b"old")  # 几遍都没声音，旧的也还在
        heard = {b"2": ["甲"], b"3": ["甲", "乙"]}
        got = dub.keep_best(wav, "甲乙", 2, lambda seed, to: to.write_bytes(str(seed).encode()), lambda w: (heard[w.read_bytes()], []))
        self.assertEqual((got, wav.read_bytes()), ((0, 3), b"3"))
        dub.keep_best(wav, "甲乙", 3, lambda seed, to: to.write_bytes(str(seed).encode()), lambda w: (heard[w.read_bytes()], []))
        self.assertEqual(sorted(p.read_bytes() for p in (self.folder / "配音/换下来的").glob("*.wav")), [b"3", b"old"])  # 换下来的都留着


if __name__ == "__main__":
    unittest.main()
