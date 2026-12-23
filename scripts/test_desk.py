"""一人一桌的回归测试：每条都是会弄丢、改坏用户代码的情况。不联网。用法：python3 scripts/test_desk.py"""
import fcntl
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DESK = Path(__file__).resolve().parent.parent / "skills/one-desk-each/scripts/desk.py"
SERVER = """const fs=require('fs');if(!process.env.NOKEY&&!fs.existsSync('.env')){console.error('坏了');process.exit(1)}
if(fs.existsSync('.env')&&fs.readFileSync('.env','utf8').includes('LONG')){console.error('Invalid key: '+fs.readFileSync('.env','utf8').split('LONG=')[1]);process.exit(1)}
if(process.env.SLOW)process.on('SIGTERM',()=>{const t=setInterval(()=>{fs.mkdirSync('.cache',{recursive:true});fs.writeFileSync('.cache/x','1')},50);setTimeout(()=>process.exit(),1000)});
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

    def desk(self, *a, ok=True, cwd=None, **env):
        r = subprocess.run([sys.executable, DESK, *a], cwd=cwd or self.root, capture_output=True, text=True, env={**os.environ, **env})
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertNotIn("super-secret-77", r.stdout + r.stderr)
        return r.stdout + r.stderr

    def at(self, n, f="a.txt"):
        return self.root / ".desks" / n / f

    def look(self, n):
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.state()["desks"][n]["url"], timeout=5).read().decode()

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
        self.assertEqual(self.git("log", "--format=%s"), "收下：aa\n存")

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
        self.assertIn("留着没动", self.desk("clear", "--yes", "bb", ok=False))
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
        self.desk("verify")
        self.desk("keep", "aa")
        self.assertEqual((self.root / "a.txt").read_text(), "A2\n")
        self.at("bb").write_text("B\n")
        self.assertIn("让 AI 理顺", self.desk("verify", ok=False))
        self.desk("keep", "bb", ok=False)
        self.at("bb").write_text("A2 和 B\n")
        self.desk("verify")
        self.desk("keep", "bb")
        self.assertEqual((self.root / "a.txt").read_text(), "A2 和 B\n")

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
        p.stdout.readline()  # aa 摆好了，bb 还没有
        p.kill()
        p.communicate()
        self.assertIn("bb 还没摆好", self.desk("verify", ok=False))
        self.desk("set", "aa", "bb")
        self.desk("verify")

    def test_分到一半断了重新分(self):
        self.desk("set", "aa")
        s = self.state()
        s["desks"]["aa"].update(laid=False, ready=False)
        (self.root / ".desks/state.json").write_text(json.dumps(s))
        self.at("aa").unlink()
        self.git("worktree", "lock", "--reason", "initializing", ".desks/aa")
        self.desk("set", "aa")
        self.assertTrue(self.at("aa").exists())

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

    def test_新文件被忽略规则挡住要说出来(self):
        (self.root / ".gitignore").write_text("node_modules\n.env\ndata/\n")
        self.save()
        self.desk("set", "aa")
        self.at("aa").write_text("A\n")
        self.at("aa", "data").mkdir()
        self.at("aa", "data/books.json").write_text("[]")
        self.assertIn("data/books.json 被项目的忽略规则挡住", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertIn("没收", self.desk("clear").splitlines()[0])

    def test_桌子里的env又填了新钥匙_不盖也不算白填(self):
        (self.root / ".env").write_text("X=BAD\n")
        self.desk("set", "aa", ok=False)
        self.at("aa", ".env").write_text("X=GOOD\n")
        self.assertIn("留着没盖", self.desk("set", "aa"))
        self.assertEqual(self.at("aa", ".env").read_text(), "X=GOOD\n")
        self.assertIn("没收", self.desk("clear").splitlines()[0])

    def test_没打开时在桌子里修好的算改动(self):
        (self.root / "s.js").write_text("process.exit(1)")
        self.save()
        self.desk("set", "aa", ok=False)
        self.at("aa", "s.js").write_text(SERVER)
        self.desk("set", "aa")
        self.assertIn("没收", self.desk("clear").splitlines()[0])
        self.assertIn("改了 1 个文件：s.js", self.desk("verify"))

    def test_钥匙进过桌子的历史也不带进原项目(self):
        self.desk("set", "aa")
        d = self.root / ".desks/aa"
        self.git("add", "-f", ".env", cwd=d)
        self.git("commit", "-q", "-m", "x", cwd=d)
        self.assertIn(".env", self.desk("verify", ok=False))
        self.git("rm", "-q", "--cached", ".env", cwd=d)
        self.git("commit", "-q", "-m", "y", cwd=d)
        self.at("aa").write_text("A\n")
        self.desk("verify")
        self.desk("keep", "aa")
        self.assertEqual(self.git("log", "--full-history", "--oneline", "main", "--", ".env"), "")

    def test_AI用git改名删除也存得下(self):
        self.desk("set", "aa")
        self.git("mv", "b.txt", "新 名.txt", cwd=self.root / ".desks/aa")
        self.git("rm", "-q", "s.js", cwd=self.root / ".desks/aa")
        self.at("aa", "s.js").write_text(SERVER + "//x")
        self.assertIn("删掉了 b.txt", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertTrue((self.root / "新 名.txt").exists())
        self.assertFalse((self.root / "b.txt").exists())

    def test_用户的提交检查不拦桌子(self):
        for h in ("pre-commit", "commit-msg"):
            (self.root / ".git/hooks" / h).write_text("#!/bin/sh\nexit 1\n")
            (self.root / ".git/hooks" / h).chmod(0o755)
        self.desk("set", "aa")
        self.at("aa").write_text("A\n")
        self.desk("verify")
        self.desk("keep", "aa")

    def test_收下又撤回_桌子跟着原项目走_不会漏着报收下(self):
        self.desk("set", "aa")
        self.at("aa").write_text("A\n")
        self.desk("verify")
        self.desk("keep", "aa")
        self.assertIn("没有新东西", self.desk("keep", "aa", ok=False))
        self.git("revert", "--no-edit", "HEAD")
        self.git("commit", "-q", "--amend", "-m", "自己写的说明")
        self.at("aa", "b.txt").write_text("B\n")
        self.assertIn("改了 1 个文件：b.txt", self.desk("verify"))
        self.assertEqual(self.at("aa").read_text(), (self.root / "a.txt").read_text())
        self.desk("keep", "aa")
        self.assertEqual((self.root / "b.txt").read_text(), "B\n")

    def test_收下后反悔_桌子改回去就能撤(self):
        self.desk("set", "aa", "bb")
        self.at("aa").write_text("A\n")
        self.at("bb", "b.txt").write_text("B\n")
        self.desk("verify")
        self.desk("keep", "aa", "bb")
        self.git("commit", "-q", "--amend", "-m", "改了说明")
        self.at("aa").write_text("一\n二\n三\n四\n五\n")
        self.desk("verify")
        self.desk("keep", "aa")
        self.assertEqual(((self.root / "a.txt").read_text()[0], (self.root / "b.txt").read_text()), ("一", "B\n"))

    def test_图片或一删一改撞上_停下问人_不悄悄放行(self):
        (self.root / "logo.png").write_bytes(b"\x89PNG\0old")
        self.save()
        self.desk("set", "aa", "bb", "cc")
        self.at("aa", "b.txt").write_text("改了\n")
        self.at("bb", "b.txt").unlink()
        self.at("bb", "logo.png").write_bytes(b"\x89PNG\0bb")
        self.at("cc", "logo.png").write_bytes(b"\x89PNG\0cc")
        self.desk("verify")
        self.desk("keep", "bb")
        for _ in range(2):
            out = self.desk("verify", ok=False)
            self.assertIn("aa：这张先不能收，跟原来的项目撞在 b.txt", out)
            self.assertIn("cc：这张先不能收，跟原来的项目撞在 logo.png", out)
        self.desk("keep", "aa", ok=False)
        self.desk("keep", "cc", ok=False)
        self.assertFalse((self.root / "b.txt").exists())
        self.assertIn(b"bb", (self.root / "logo.png").read_bytes())
        self.at("aa", "b.txt").unlink()
        self.assertIn("aa：http", self.desk("verify", ok=False))

    def tool(self):
        """每次启动都往 conf.txt 加一行的工具"""
        (self.root / "package.json").write_text(json.dumps({"scripts": {"predev": "grep -q tool conf.txt || echo tool >> conf.txt", "dev": "node s.js"}}))
        (self.root / "conf.txt").write_text("1\n2\n3\n4\n")
        self.save()

    def test_工具和AI都改过的文件_重启后再摆也不漏(self):
        self.tool()
        self.desk("set", "aa")
        self.at("aa", "conf.txt").write_text("AI\n2\n3\n4\ntool\n")
        os.killpg(self.state()["desks"]["aa"]["pid"], signal.SIGKILL)
        self.desk("set", "aa")
        self.assertIn("没收", self.desk("clear").splitlines()[0])
        self.assertIn("改了 1 个文件：conf.txt", self.desk("verify"))

    def test_原项目存了工具改的文件_桌子跟得上(self):
        self.tool()
        self.desk("set", "aa", "bb")
        self.at("aa").write_text("A\n")
        (self.root / "conf.txt").write_text("1\n2\n3\n4\ntool\n")
        self.save()
        self.assertIn("aa：http", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertEqual((self.root / "a.txt").read_text(), "A\n")

    def test_收下又整个退回_收拾时要提醒_还能再收(self):
        self.desk("set", "aa")
        self.at("aa").write_text("A\n")
        self.desk("verify")
        self.desk("keep", "aa")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.assertIn("没收", self.desk("clear").splitlines()[0])
        self.assertIn("改了 1 个文件：a.txt", self.desk("verify"))
        self.desk("keep", "aa")
        self.assertEqual((self.root / "a.txt").read_text(), "A\n")

    def test_填过新钥匙的桌子_原项目变了也不重分(self):
        (self.root / ".env").write_text("X=BAD\n")
        self.desk("set", "aa", ok=False)
        self.at("aa", ".env").write_text("X=GOOD\n")
        (self.root / "b.txt").write_text("新\n")
        self.save()
        self.desk("set", "aa")
        self.assertEqual(self.at("aa", ".env").read_text(), "X=GOOD\n")

    def test_依赖没装好时修的也算改动(self):
        shutil.rmtree(self.root / "node_modules")
        p = {"scripts": {"dev": "node s.js", "preinstall": "exit 1"}}
        (self.root / "package.json").write_text(json.dumps(p))
        self.save()
        self.assertIn("依赖没装好", self.desk("set", "aa", ok=False))
        p["scripts"]["preinstall"] = "mkdir -p node_modules/x"
        self.at("aa", "package.json").write_text(json.dumps(p))
        self.desk("set", "aa")
        self.assertIn("package.json", self.desk("verify"))

    def test_深处叫coverage的文件夹被忽略也要说(self):
        (self.root / ".gitignore").write_text("node_modules\n.env\ncoverage\n")
        self.save()
        self.desk("set", "aa")
        (self.root / ".desks/aa/pages/coverage").mkdir(parents=True)
        self.at("aa", "pages/coverage/index.js").write_text("x")
        self.assertIn("pages/coverage/index.js 被项目的忽略规则挡住", self.desk("verify"))
        self.assertIn("没收", self.desk("clear").splitlines()[0])

    def test_进过Git又被忽略的文件也存得下(self):
        (self.root / "dist").mkdir()
        (self.root / "dist/old.js").write_text("x")
        self.save()
        (self.root / ".gitignore").write_text("node_modules\n.env\ndist\n")
        self.save()
        self.desk("set", "aa")
        self.at("aa", "dist/old.js").unlink()
        self.assertIn("删掉了 dist/old.js", self.desk("verify"))
        self.desk("keep", "aa")

    def test_原项目修好再摆_用新代码(self):
        (self.root / "s.js").write_text("process.exit(1)")
        self.save()
        self.desk("set", "aa", ok=False)
        (self.root / "s.js").write_text(SERVER)
        self.save()
        self.desk("set", "aa")
        self.assertIn("什么都没改", self.desk("verify"))

    def test_一起开的后端也关得掉(self):
        with socket.socket() as k:
            k.bind(("127.0.0.1", 0))
            port = k.getsockname()[1]
        (self.root / "api.js").write_text(f"require('http').createServer((q,r)=>r.end()).listen({port})")
        (self.root / "package.json").write_text(json.dumps({"scripts": {"dev": "node api.js & node s.js"}}))
        self.save()
        self.assertIn("同时开几个程序", self.desk("check"))
        self.desk("set", "aa")
        self.at("aa", "s.js").write_text("坏了(")
        self.desk("verify", ok=False)
        self.at("aa", "s.js").write_text(SERVER + "//好了")
        self.desk("verify")
        self.desk("clear", "--yes", "aa")
        with socket.socket() as k:
            self.assertNotEqual(k.connect_ex(("127.0.0.1", port)), 0)

    def test_自带Git的文件夹收不进就直说(self):
        self.desk("set", "aa")
        ui = self.root / ".desks/aa/ui"
        ui.mkdir()
        (ui / "x.js").write_text("x")
        self.git("init", "-q", cwd=ui)
        self.assertIn("自带 Git", self.desk("verify", ok=False))
        shutil.rmtree(ui / ".git")
        self.desk("verify")
        self.desk("keep", "aa")
        self.assertTrue((self.root / "ui/x.js").exists())

    @unittest.skipUnless(sys.platform == "darwin", "只有 Mac 的磁盘不分大小写")
    def test_只改大小写带不过去就直说(self):
        self.desk("set", "aa")
        self.git("mv", "b.txt", "B.txt", cwd=self.root / ".desks/aa")
        self.assertIn("大小写", self.desk("verify", ok=False))

    def test_每次启动都改的文件不算改动_也不害桌子互相撞(self):
        (self.root / "package.json").write_text(json.dumps({"scripts": {"predev": "date +%s%N$$ > gen.txt", "dev": "node s.js"}}))
        (self.root / "gen.txt").write_text("0\n")
        self.save()
        self.desk("set", "aa", "bb")
        for n in ("aa", "bb"):
            os.killpg(self.state()["desks"][n]["pid"], signal.SIGKILL)
        self.desk("set", "aa", "bb")
        self.at("aa").write_text("A\n")
        self.at("bb", "b.txt").write_text("B\n")
        self.assertNotIn("gen.txt", self.desk("verify"))

    def test_带引号的值后面跟着跨行私钥也不漏(self):
        for q in "\"'":
            (self.root / ".env").write_text(f"SITE={q}小站{q}\nPK={q}---BEGIN\nabc+/\nZx9kQ2LmT8sPq3w==\n---END{q}\nexport B=1\n")
            out = self.desk("check")
            self.assertIn("（里面有 SITE、PK、B）", out)

    def test_另一个窗口在用就等(self):
        with open(self.root / ".git/one-desk-each.lock", "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.assertIn("另一个窗口", self.desk("set", "aa", ok=False))

    def test_长钥匙截断前就盖掉_跨行私钥不当名字(self):
        key = "eyJ" + "aB3x" * 80
        (self.root / ".env").write_text(f'PK="---BEGIN\nabc+/\nQWxhZGRpbjpvcGVu==\n---END"\nLONG={key}\n')
        self.assertNotIn("QWxhZGRp", self.desk("check"))
        self.assertNotIn("eyJaB3x", self.desk("set", "aa", ok=False))

    def test_终端设了代理也认得出本机网页(self):
        self.desk("set", "aa", http_proxy="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9", no_proxy="", NO_PROXY="")

    def test_访达留下的文件不碍事(self):
        self.desk("set", "aa")
        (self.root / ".desks/.DS_Store").write_text("x")
        self.desk("clear", "--yes", "aa")
        self.desk("set", "aa")

    def test_改完要重开_坏的不能收_好的不受连累(self):
        self.desk("set", "aa", "bb")
        self.at("aa", "s.js").write_text("坏了(")
        self.at("bb", "s.js").write_text(SERVER.replace("r.end(", "r.end('新的'+"))
        out = self.desk("verify", ok=False)
        self.assertIn("aa：这张先不能收，改完以后打不开", out)
        self.assertIn("bb：http", out)
        self.assertIn("新的", self.look("bb"))
        self.desk("keep", "aa", ok=False)
        self.desk("keep", "bb")

    def test_首页跳到别处不算打得开(self):
        (self.root / "s.js").write_text("""require('http').createServer((q,r)=>{r.writeHead(302,{location:'http://localhost:'+process.env.OLD+'/'});r.end()}).listen(process.env.PORT)""")
        self.save()
        old = subprocess.Popen([sys.executable, "-m", "http.server", "0", "--bind", "127.0.0.1"], cwd=self.root, stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        port = re.search(r"port (\d+)", old.stdout.readline())[1]
        out = self.desk("set", "aa", OLD=port)
        old.kill()
        old.communicate()
        self.assertIn("那不是这张桌子", out)

    def test_页面脚本坏了要说出来(self):
        (self.root / "s.js").write_text("""require('http').createServer((q,r)=>{if(q.url!='/')r.writeHead(500);r.end('<script type="module" src="/main.js"></script>')}).listen(process.env.PORT)""")
        self.save()
        self.assertIn("/main.js 报错", self.desk("set", "aa"))

    def test_后端端口写死就停下(self):
        with socket.socket() as k:
            k.bind(("127.0.0.1", 0))
            port = k.getsockname()[1]
        (self.root / "s.js").write_text(SERVER + f""";const a=require('http').createServer();a.on('error',e=>console.error(e.message));a.listen({port})""")
        self.save()
        self.assertIn("写死", self.desk("set", "aa", "bb", ok=False))

    def test_收拾时网页真的关掉_关得慢也不留残渣(self):
        self.desk("set", "aa", SLOW="1")
        url = self.state()["desks"]["aa"]["url"]
        self.desk("clear", "--yes", "aa")
        with self.assertRaises(urllib.error.URLError):
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=3)
        self.assertFalse((self.root / ".desks").exists())

    def test_不带过去的文件会列出来(self):
        (self.root / "local.txt").write_text("x")
        self.assertIn("不会带过去：local.txt", self.desk("check"))

    def test_网页没了再跑set会重开(self):
        self.desk("set", "aa")
        os.killpg(self.state()["desks"]["aa"]["pid"], signal.SIGKILL)
        self.assertIn("打得开", self.desk("set", "aa"))
        self.assertIn("一", self.look("aa"))

    def test_原项目里有没存的就不收_也说得出是哪个(self):
        self.desk("set", "aa")
        self.at("aa").write_text("A\n")
        (self.root / "b.txt").write_text("用户的\n")
        self.assertIn("有变化", self.desk("verify"))
        self.assertIn("b.txt", self.desk("keep", "aa", ok=False))
        self.assertEqual((self.root / "b.txt").read_text(), "用户的\n")
        self.assertEqual((self.root / "a.txt").read_text()[0], "一")

    def test_端口被别人占了就换下一个(self):
        self.desk("set", "aa")
        port = self.state()["desks"]["aa"]["port"]
        self.desk("clear", "--yes", "aa")
        with socket.socket() as k:
            k.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            k.bind(("127.0.0.1", port))
            k.listen()
            self.desk("set", "aa")
            self.assertNotEqual(self.state()["desks"]["aa"]["port"], port)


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
