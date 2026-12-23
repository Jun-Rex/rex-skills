"""一人一桌的回归测试：每条都是会弄丢、改坏用户代码的情况。不联网。用法：python3 scripts/test_desk.py"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DESK = Path(__file__).resolve().parent.parent / "skills/one-desk-each/scripts/desk.py"
SERVER = """const fs=require('fs');if(!process.env.NOKEY&&!fs.existsSync('.env')){console.error('坏了');process.exit(1)}
const k=fs.existsSync('.env')?fs.readFileSync('.env','utf8'):'';if(k.includes('BAD')){console.error('连不上 '+k);process.exit(1)}
require('http').createServer((q,r)=>r.end(fs.readFileSync('a.txt'))).listen(process.env.PORT)"""


class Desk(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve() / "项 目"
        self.root.mkdir()
        self.app(self.root)
        (self.root / ".gitignore").write_text("node_modules\n.env\nprivate/\nlocal.txt\n")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")
        self.save()

    def tearDown(self):
        state = self.root / ".desks/state.json"
        for d in json.loads(state.read_text())["desks"].values() if state.exists() else ():
            if d.get("pid"):
                try:
                    os.killpg(d["pid"], signal.SIGKILL)
                except OSError:
                    pass
        shutil.rmtree(self.root.parent, ignore_errors=True)

    def app(self, d, **scripts):
        d.mkdir(exist_ok=True)
        (d / "node_modules/x").mkdir(parents=True)
        (d / "node_modules/x/i.js").write_text(str(d))
        (d / "s.js").write_text(SERVER)
        (d / "a.txt").write_text("一\n二\n三\n四\n五\n")
        (d / "b.txt").write_text("b\n")
        (d / ".env").write_text("API_KEY=super-secret-77\n")
        (d / "package.json").write_text(json.dumps({"scripts": {"dev": "node s.js", **scripts}}))

    def git(self, *a, cwd=None):
        return subprocess.run(["git", *a], cwd=cwd or self.root, check=True, capture_output=True, text=True).stdout.strip()

    def save(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "存")

    def desk(self, *a, ok=True, cwd=None):
        r = subprocess.run([sys.executable, DESK, *a], cwd=cwd or self.root, capture_output=True, text=True)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertNotIn("super-secret-77", r.stdout + r.stderr)
        return r.stdout + r.stderr

    def at(self, n, f="a.txt"):
        return self.root / ".desks" / n / f

    def state(self):
        return json.loads((self.root / ".desks/state.json").read_text())

    def test_从头到尾_没收的不混进去(self):
        self.assertIn("API_KEY", self.desk("check"))
        self.desk("set", "aa", "bb")
        self.at("aa").write_text("A\n")
        self.at("bb", "b.txt").write_text("B\n")
        self.assertIn("aa 和 bb：合得上", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertEqual((self.root / "a.txt").read_text(), "A\n")
        self.assertEqual((self.root / "b.txt").read_text(), "b\n")
        out = self.desk("clear")
        self.assertEqual(["没收" in x for x in out.splitlines()[:2]], [False, True])
        self.desk("clear", "--yes", "aa", "bb")
        self.assertFalse((self.root / ".desks").exists())
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")
        self.assertNotIn(".desks", (self.root / ".git/info/exclude").read_text())

    def test_跟用户原有的分支重名就不碰(self):
        self.git("branch", "desk/ui")
        self.assertIn("占了", self.desk("set", "ui", ok=False))
        self.desk("clear")
        self.git("rev-parse", "--verify", "desk/ui")

    def test_用户自己的desks文件夹不碰(self):
        (self.root / ".desks").mkdir()
        (self.root / ".desks/我的").write_text("x")
        self.desk("set", "aa", ok=False)
        self.assertTrue((self.root / ".desks/我的").exists())

    def test_清单外的文件和没点名的桌子都留着(self):
        self.desk("set", "aa", "bb")
        (self.root / ".desks/我的").write_text("x")
        self.desk("clear", "--yes", ok=False)
        self.desk("clear", "--yes", "aa")
        self.assertTrue(self.at("bb").exists())
        self.git("worktree", "lock", ".desks/bb")
        self.desk("clear", "--yes", "bb", ok=False)
        self.assertTrue(self.at("bb").exists())
        self.git("worktree", "unlock", ".desks/bb")
        self.desk("clear", "--yes", "bb")
        self.assertTrue((self.root / ".desks/我的").exists())

    def test_桌子认不出来时不会去存原项目(self):
        self.desk("set", "aa")
        (self.root / ".desks/aa/.git").unlink()
        (self.root / "a.txt").write_text("用户没存的\n")
        head = self.git("rev-parse", "HEAD")
        self.desk("verify", ok=False)
        self.desk("clear", "--yes", "aa", ok=False)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_桌子文件夹被手动删了也能收拾(self):
        self.desk("set", "aa")
        shutil.rmtree(self.root / ".desks/aa")
        self.desk("clear", "--yes", "aa")
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")

    def test_不盖掉没进Git的同名文件(self):
        (self.root / "local.txt").write_text("只有这一份")
        self.desk("set", "aa")
        self.at("aa", ".gitignore").write_text("node_modules\n.env\nprivate/\n")
        self.at("aa", "local.txt").write_text("桌子的")
        self.desk("verify")
        self.assertIn("local.txt", self.desk("keep", "aa", ok=False))
        self.assertEqual((self.root / "local.txt").read_text(), "只有这一份")

    def test_换过分支或核对后又改过就不收(self):
        self.desk("set", "aa")
        self.at("aa").write_text("A\n")
        self.desk("keep", "aa", ok=False)
        self.desk("verify")
        self.at("aa").write_text("AA\n")
        self.desk("keep", "aa", ok=False)
        self.desk("verify")
        self.git("checkout", "-q", "-b", "别的")
        self.assertIn("分支", self.desk("keep", "aa", ok=False))
        self.git("checkout", "-q", "main")
        self.desk("keep", "aa")
        self.assertEqual((self.root / "a.txt").read_text(), "AA\n")

    def test_收下以后返工还能再收(self):
        self.desk("set", "aa", "bb")
        self.at("aa").write_text("A\n")
        self.desk("verify")
        self.desk("keep", "aa")
        self.at("aa").write_text("A2\n")
        self.assertIn("没收", self.desk("clear").splitlines()[0])
        self.at("bb").write_text("B\n")
        self.assertIn("bb：跟原来的项目撞在 a.txt", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertEqual((self.root / "a.txt").read_text(), "A2\n")

    def test_撞上了一份都不收(self):
        self.desk("set", "aa", "bb")
        self.at("aa").write_text("A\n")
        self.at("bb").write_text("B\n")
        self.assertIn("一起收会撞在 a.txt", self.desk("verify"))
        head = self.git("rev-parse", "HEAD")
        self.desk("keep", "aa", "bb", ok=False)
        self.assertEqual((self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")), (head, ""))

    def test_钥匙不进Git也不打印(self):
        self.desk("set", "aa")
        self.at("aa", ".gitignore").write_text("node_modules\n")
        self.assertIn(".env", self.desk("verify", ok=False))
        self.assertEqual(self.git("log", "--all", "--oneline", "--", ".env"), "")

    def test_启动报错里的钥匙会盖掉(self):
        (self.root / ".env").write_text("API_KEY=super-secret-77\nX=BAD\n")
        self.assertIn("***", self.desk("set", "aa", ok=False))

    def test_同一个进程号换了人就不关(self):
        self.desk("set", "aa")
        other = subprocess.Popen(["sleep", "60"], start_new_session=True)
        s = self.state()
        os.killpg(s["desks"]["aa"]["pid"], signal.SIGKILL)
        s["desks"]["aa"]["pid"] = other.pid
        (self.root / ".desks/state.json").write_text(json.dumps(s))
        self.assertIn("打得开", self.desk("verify"))
        self.desk("clear", "--yes", "aa")
        self.assertIsNone(other.poll())
        other.kill()

    def test_摆到一半断了接着摆(self):
        p = subprocess.Popen([sys.executable, DESK, "set", "aa", "bb"], cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        p.stdout.readline()
        time.sleep(0.2)
        p.kill()
        p.communicate()
        self.assertIn("还没摆好", self.desk("verify", ok=False) if "bb" in self.state()["desks"] else "还没摆好")
        self.desk("set", "aa", "bb")
        self.desk("verify")

    def test_启动时自己生成的文件留着但不算改动(self):
        (self.root / "package.json").write_text(json.dumps({"scripts": {"predev": "echo 1 > gen.txt; echo 2 >> b.txt", "dev": "node s.js"}}))
        self.save()
        self.desk("set", "aa")
        self.assertTrue(self.at("aa", "gen.txt").exists())
        self.assertIn("什么都没改", self.desk("verify"))
        self.at("aa").write_text("A\n")
        self.assertIn("改了 1 个文件：a.txt", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertFalse((self.root / "gen.txt").exists())

    def test_整个被忽略的文件夹里的配置也带上(self):
        (self.root / "private").mkdir()
        (self.root / "private/config.json").write_text("{}")
        self.desk("set", "aa")
        self.assertTrue(self.at("aa", "private/config.json").exists())

    def test_子文件夹里的网页各用各的依赖(self):
        self.app(self.root / "web")
        self.app(self.root / "admin")
        self.save()
        self.desk("set", "aa", cwd=self.root / "web")
        self.assertTrue(self.at("aa", "web/node_modules/x/i.js").exists())
        self.desk("set", "bb", cwd=self.root / "admin", ok=False)
        self.assertIn("打得开", self.desk("verify", cwd=self.root / "admin"))

    def test_用户关了未跟踪显示也看得到没存的(self):
        self.git("config", "status.showUntrackedFiles", "no")
        (self.root / "新页面.txt").write_text("x")
        self.assertIn("新页面.txt", self.desk("set", "aa", ok=False))


def one(name):
    r = subprocess.run([sys.executable, __file__, f"Desk.{name}"], capture_output=True, text=True)
    return name, r.returncode, r.stderr


if __name__ == "__main__":
    if sys.argv[1:]:
        unittest.main()
    with ThreadPoolExecutor(6) as pool:  # 每条都要真开网页，一条条跑太慢
        done = list(pool.map(one, unittest.defaultTestLoader.getTestCaseNames(Desk)))
    for name, bad, err in done:
        print("没过" if bad else "过", name, err if bad else "")
    sys.exit(any(bad for _, bad, _ in done))
