#!/usr/bin/env python3
"""一人一桌：给每件事分一份能直接跑的代码，在放 package.json 的文件夹里用。
desk.py check             先看能不能摆，不动任何东西
desk.py set 名字 …        摆桌子：分一份、带上配置和依赖、换端口、打开一次。断了就再跑一次同样的
desk.py verify            存下每张桌子的改动，查撞不撞、原项目有没有被动过
desk.py keep 名字 …       把这几份收进原项目，撞上就一份都不收
desk.py clear             列出要删的桌子；用户同意了再跑 clear --yes 名字 …"""
import hashlib, json, os, re, shutil, signal, socket, subprocess, sys, time, urllib.error, urllib.request, zlib
from itertools import combinations
from pathlib import Path

if os.name == "nt": sys.exit("这个 Skill 现在只在 Mac 和 Linux 上能用")

def run(*a, cwd=None, **k): return subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, **k)
def git(*a, cwd=None, ok=False):
    r = run("git", "-c", "core.quotepath=off", *a, cwd=cwd or ROOT)
    if r.returncode and not ok: sys.exit(f"没成：git {' '.join(map(str, a[:3]))}\n" + hide(r.stderr or r.stdout)[-1500:])
    return r if ok else r.stdout.rstrip("\n")

top = run("git", "rev-parse", "--show-toplevel")
if top.returncode: sys.exit("先处理：这个文件夹还没用 Git 存过底。问用户要不要存一个，再继续")
ROOT = Path(top.stdout.rstrip("\n")).resolve()
DESKS, STATE = ROOT / ".desks", ROOT / ".desks" / "state.json"
IGNORE = "/.desks/"
SKIP = {"node_modules", "dist", "build", "out", "coverage", ".next", ".nuxt", ".cache", ".turbo", ".vite", ".desks", ".claude", ".codex", ".agents", ".git"}
CONFIG = re.compile(r"^(\.env.*|.*\.local(\..+)?|(config|settings|secrets?).*\.(json|ya?ml|toml|js|ts))$")
SAMPLE = re.compile(r"example|sample|template")
LOCKS = (("pnpm-lock.yaml", "pnpm install --frozen-lockfile"), ("yarn.lock", "yarn install"), ("bun.lock", "bun install"), ("bun.lockb", "bun install"), ("package-lock.json", "npm ci --prefer-offline --no-audit --no-fund"))

def load(): return json.loads(STATE.read_text()) if STATE.exists() else {"desks": {}}
def save(s):
    new = STATE.with_suffix(".new"); new.write_text(json.dumps(s, ensure_ascii=False, indent=1)); os.replace(new, STATE)

def here():
    """网页代码常放在子文件夹里：从当前文件夹往上找最近的 package.json"""
    d = Path.cwd().resolve()
    while d != ROOT and not (d / "package.json").exists() and ROOT in d.parents: d = d.parent
    return d.relative_to(ROOT)
APP = Path(load().get("app") or here())

def project():
    f = ROOT / APP / "package.json"; scripts = json.loads(f.read_text()).get("scripts", {}) if f.exists() else {}
    install = next((c for lock, c in LOCKS if (ROOT / APP / lock).exists() or (ROOT / lock).exists()), "npm install --prefer-offline --no-audit --no-fund")
    return install, next((n for n in ("dev", "start") if n in scripts), None), scripts

def carry():
    """被 Git 忽略的配置文件，新桌子上得有"""
    found = []
    for d, sub, files in os.walk(ROOT):
        sub[:] = [x for x in sub if x not in SKIP and not (Path(d) / x / ".git").exists()]
        found += [str((Path(d) / f).relative_to(ROOT)) for f in files if CONFIG.match(f)]
    return sorted(filter(None, run("git", "check-ignore", "-z", "--stdin", cwd=ROOT, input="\0".join(found)).stdout.split("\0"))) if found else []

def keys(f): return re.findall(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=", (ROOT / f).read_text(errors="ignore"), re.M) if ".env" in f else []
def hide(text):
    """报错里可能带着配置的内容，打出来之前盖掉"""
    words = {w for f in carry() for w in re.split(r"[\s\"'`=:/@?&,;{}()\[\]]+", (ROOT / f).read_text(errors="ignore")) if len(w) > 5} - {k for f in carry() for k in keys(f)}
    for w in sorted(words, key=len, reverse=True): text = text.replace(w, "***")
    return text.strip()

def changed(d):
    """没存的改动。用户自己的 Git 显示设置不影响结果"""
    return [x[3:] for x in git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames", cwd=d).split("\0") if x]
def mark(p): return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def branch(d=None): return git("symbolic-ref", "-q", "HEAD", cwd=d, ok=True).stdout.strip()
def mine(n):
    """桌子的 .git 没了，Git 会往上找到原项目，所以动手前先认清楚"""
    d = DESKS / n
    return d.is_dir() and Path(git("rev-parse", "--show-toplevel", cwd=d)).resolve() == d.resolve() and branch(d) == f"refs/heads/desk/{n}"
def desk(n):
    if not mine(n): sys.exit(f"{n} 这张桌子不完整，可能被手动动过，先停下告诉用户，别往里写东西")
    return DESKS / n
def work(n, d):
    """AI 在这张桌子上没存的改动，不算工具自己改的那几个文件"""
    return [f for f in changed(desk(n)) if f not in d.get("noise", {}) or d["noise"][f] != mark(DESKS / n / f)]
def note(n, d): d["noise"] = {f: mark(DESKS / n / f) for f in changed(desk(n))}
def received(n): return git("merge-base", "--is-ancestor", f"desk/{n}", "HEAD", ok=True).returncode == 0

def modules(d): return [f.rstrip("/") for f in git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory", cwd=d).splitlines() if re.search(r"(^|/)node_modules/?$", f) and not f.startswith(".desks")]
def installed(d): return any((d / p / "node_modules").is_dir() for p in (APP, *APP.parents))

def problems():
    bad = []
    if git("rev-parse", "HEAD", ok=True).returncode: return ["还没存过第一个底，一次提交都没有"]
    if tuple(map(int, re.findall(r"\d+", run("git", "--version").stdout)[:2])) < (2, 38): bad.append("Git 版本太旧，要 2.38 以上")
    if not git("config", "user.email", ok=True).stdout.strip(): bad.append("Git 没填名字和邮箱，存不了改动")
    if DESKS.exists() and not STATE.exists(): bad.append("项目里已经有一个 .desks 文件夹，不是这个 Skill 建的，不能用")
    dirty = changed(ROOT)
    if dirty: bad.append("手上有没存的改动，新桌子上看不到它们：" + "、".join(dirty[:20]))
    install, name, _ = project()
    if not name: bad.append("这个文件夹的 package.json 里没有 dev 或 start，不知道怎么打开网页。网页代码在子文件夹里的，进到那个文件夹再跑")
    for tool in {"npm"} | (set() if installed(ROOT) else {install.split()[0]}):
        if not shutil.which(tool): bad.append(f"电脑上没有 {tool}")
    return bad

def check():
    bad = problems(); install, name, scripts = project(); files = carry()
    print("依赖：" + ("从原项目复制一份" if installed(ROOT) else "原项目没装过，要联网装，" + install))
    if str(APP) != ".": print(f"网页代码在：{APP}")
    for k in ("preinstall", "install", "postinstall", "prepare") if not installed(ROOT) else ():
        if k in scripts: print(f"装的时候会跑 {k}：{scripts[k]}")
    for k in (f"pre{name}", name):
        if k in scripts: print(f"打开网页会跑 {k}：{scripts[k]}")
    for f in files: print("要带过去：" + f + ("（里面有 " + "、".join(keys(f)) + "）" if keys(f) else ""))
    if any(re.search(r"DATABASE|DB_|MONGO|REDIS|SUPABASE|POSTGRES|MYSQL", k) for f in files for k in keys(f)): print("提醒：几张桌子会连同一个数据库，改数据库的活别同时开")
    print("\n".join("先处理：" + b for b in bad) or "可以摆桌子")

def free(s):
    # 每个项目用自己的一段，两个项目同时摆桌子才不会抢
    n, used = 4100 + zlib.crc32(str(ROOT).encode()) % 400 * 10, {d.get("port") for d in s["desks"].values()}
    while True:
        n += 1
        if n not in used and all(socket.socket(k).connect_ex((h, n)) for k, h in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1"))): return n

def born(pid): return run("ps", "-o", "lstart=", "-p", pid).stdout.strip() if pid else ""
def running(d): return bool(d.get("pid")) and born(d["pid"]) == d.get("born")  # 重启过的电脑，同一个号可能是别的程序
def stop(d):
    if running(d):
        try: os.killpg(d["pid"], signal.SIGTERM)
        except OSError: pass
    d["pid"] = None
def page(d):
    """首页的状态码，打不开是 None"""
    if not running(d): return None
    try: return urllib.request.urlopen(d["url"], timeout=5).status
    except urllib.error.HTTPError as e: return e.code
    except Exception: return None
def opened(c): return "打得开" if c < 400 else f"起来了，但首页回的是 {c}，请用户自己看一眼"

def serve(n, s):
    d = s["desks"][n]; _, name, scripts = project(); text = scripts[name]; log = DESKS / f"{n}.log"; port = str(free(s)); stop(d)
    extra = ["--", "-p", port] if re.search(r"\bnext\b", text) else ["--", "--port", port] if re.search(r"\b(vite|astro|nuxt|webpack)\b", text) else []
    pr = subprocess.Popen(["npm", "run", name, *extra], cwd=desk(n) / APP, env={**os.environ, "PORT": port, "BROWSER": "none"}, stdin=subprocess.DEVNULL, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
    d.update(pid=pr.pid, born=born(pr.pid), port=int(port), url=f"http://localhost:{port}/"); save(s)
    good = 0
    for _ in range(80):
        time.sleep(.5)
        if pr.poll() is not None: break
        good = good + 1 if (page(d) or 500) < 500 else 0
        if good == 2: return
    stop(d); save(s)
    tail = [x[:200] for x in log.read_text(errors="ignore").splitlines() if x.strip() and not x.lstrip().startswith("at ")][-10:]
    sys.exit(f"{n} 这张桌子在 {d['url']} 打不开，先别派 AI。常见原因是缺配置，或者端口写死在代码里。最后几行：\n" + hide("\n".join(tail)))

def equip(n, s):
    """每张桌子要有自己的一份依赖：原项目装好了就复制过来，没装过才联网装"""
    src = next((d for d in (ROOT, *(DESKS / k for k, v in s["desks"].items() if v.get("ready"))) if installed(d)), None)
    if not src:
        r = subprocess.Popen(project()[0].split(), cwd=desk(n) / APP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try: out = r.communicate()[0]
        finally: r.poll() is None and r.kill()
        if r.returncode or not installed(DESKS / n): sys.exit(f"{n} 的依赖没装好，先别派 AI：\n" + hide(out)[-1500:])
    for m in modules(src) if src else ():
        to = desk(n) / m; shutil.rmtree(to, ignore_errors=True); to.parent.mkdir(parents=True, exist_ok=True)
        r = run(*(("/bin/cp", "-cR") if sys.platform == "darwin" else ("cp", "-a", "--reflink=auto")), src / m, to)
        if r.returncode: sys.exit(f"{n} 的依赖没复制成，先别派 AI：\n{r.stderr[-800:]}")

def set_(names):
    s = load(); names = list(dict.fromkeys(names)); todo = [n for n in names if not s["desks"].get(n, {}).get("ready")]
    if not names or any(not re.fullmatch(r"[a-z][a-z0-9-]{1,20}", n) for n in names): sys.exit("桌子名用小写英文，两个字母以上")
    if len(set(names) | set(s["desks"])) > 3: sys.exit("最多同时三张桌子，多的排队")
    if s.get("app") and Path(s["app"]) != here(): sys.exit(f"现在的桌子是给 {s['app']} 摆的，先收拾掉再给别的文件夹摆")
    if s.get("branch", branch()) != branch(): sys.exit("原来的项目换过分支了，先切回去，或者先收拾掉桌子")
    if problems(): sys.exit("\n".join("先处理：" + b for b in problems()))
    for n in todo:  # 只接着用自己建的，跟用户原有的重名就不碰
        if not mine(n) and ((DESKS / n).exists() or git("rev-parse", "-q", "--verify", f"refs/heads/desk/{n}", ok=True).returncode == 0): sys.exit(f"{n} 这个名字已经被占了，换一个")
    ex = ROOT / git("rev-parse", "--git-path", "info/exclude"); ex.parent.mkdir(exist_ok=True)
    if IGNORE not in (ex.read_text().splitlines() if ex.exists() else ()):
        with ex.open("a") as f: f.write(f"\n{IGNORE}\n")
    if git("check-ignore", "-q", ".desks/x", ok=True).returncode: sys.exit("项目的忽略规则不让藏 .desks，摆不了")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("被打断了，再跑一次同样的 set 就能接着摆"))
    DESKS.mkdir(exist_ok=True); files = carry(); s.update(app=str(APP), branch=branch(), main=git("rev-parse", "HEAD")); save(s)
    for n in names:
        if n in todo:
            if not mine(n): git("worktree", "add", "-q", "-b", f"desk/{n}", DESKS / n)
            s["desks"].setdefault(n, {}); save(s)
            for f in files: (desk(n) / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / f, DESKS / n / f)
            equip(n, s); serve(n, s); note(n, s["desks"][n]); s["desks"][n]["ready"] = True; save(s)
        d = s["desks"][n]; print(f"{n}：{DESKS / n / APP}\n   {d['url']} {opened(page(d) or 500)}，带过去 {len(files)} 个配置文件，依赖齐了", flush=True)

def stack(names):
    """在旁边把几份依次合到原项目最新的样子上，不碰任何文件。返回合好的提交，或者撞上的桌子和文件"""
    tip = git("rev-parse", "HEAD")
    for n in names:
        if git("merge-base", "--is-ancestor", f"desk/{n}", tip, ok=True).returncode == 0: continue
        r = git("merge-tree", "--write-tree", "--name-only", "--no-messages", tip, f"desk/{n}", ok=True); out = r.stdout.splitlines()
        if r.returncode == 1: return None, n, out[1:]
        if r.returncode: sys.exit("没法预演合并：\n" + hide(r.stderr)[-800:])
        tip = git("commit-tree", out[0], "-p", tip, "-p", f"desk/{n}", "-m", f"收下：{n}")
    return tip, None, []

def verify():
    s = load(); names = list(s["desks"])
    if not names: sys.exit("没有桌子")
    half = [n for n in names if not s["desks"][n].get("ready")]
    if half: sys.exit("、".join(half) + " 还没摆好，先再跑一次 set")
    for n in names:
        d = s["desks"][n]; todo = work(n, d)
        new = {*todo, *git("diff", "--name-only", "--diff-filter=A", f"HEAD...desk/{n}").splitlines()}
        leak = [f for f in sorted(new) if (Path(f).name.startswith(".env") and not SAMPLE.search(f) or f in carry()) and git("cat-file", "-e", f"HEAD:{f}", ok=True).returncode]
        if leak: sys.exit(f"{n} 这张桌子要把配置文件存进 Git：{'、'.join(leak)}。先停下，让 AI 把忽略规则改回去")
        if todo: git("add", "-A", "--", *todo, cwd=desk(n)); git("commit", "-q", "-m", f"一人一桌：{n}", "--", *todo, cwd=desk(n))
        if not page(d): serve(n, s); note(n, d)
        d["seen"] = git("rev-parse", f"desk/{n}"); save(s)
        ch = git("diff", "--name-only", f"HEAD...desk/{n}").splitlines()
        print(f"{n}：{d['url']} {opened(page(d) or 500)}，" + (f"改了 {len(ch)} 个文件：{'、'.join(ch)}" if ch else "已经收下，没有新改动" if d.get("kept") else "什么都没改"))
    same = branch() == s["branch"] and git("rev-parse", "HEAD") == s["main"] and not changed(ROOT)
    print("原来的项目：" + ("没被动过" if same else "摆桌子以后有变化，先弄清是用户自己改的，还是 AI 跑错了地方"))
    for group in [[n] for n in names] + [list(x) for k in (2, 3) for x in combinations(names, k)]:
        tip, n, files = stack(group)
        if not tip: print(" 和 ".join(group) + ("：跟原来的项目撞在 " if len(group) == 1 else "：一起收会撞在 ") + "、".join(files))
        elif len(group) == 2: print(" 和 ".join(group) + "：合得上")

def keep(names):
    s = load(); names = list(dict.fromkeys(names))
    if not names or set(names) - set(s["desks"]): sys.exit("没有这张桌子，现在有：" + "、".join(s["desks"]))
    if branch() != s["branch"]: sys.exit("原来的项目换过分支了，先切回摆桌子时的那个，不然会收错地方")
    if changed(ROOT): sys.exit("原来的项目里有没存的改动，先处理再收")
    for n in names:
        if s["desks"][n].get("seen") != git("rev-parse", f"desk/{n}") or work(n, s["desks"][n]): sys.exit(f"{n} 在核对之后又改过，先再跑一次 verify")
    before = git("rev-parse", "HEAD"); tip, n, files = stack(names)
    if not tip: sys.exit(f"{n} 撞上了，这次一份都没收，原来的项目没动。撞在：{'、'.join(files)}")
    cover = [f for f in git("diff", "--name-only", "--diff-filter=A", before, tip).splitlines() if os.path.lexists(ROOT / f)]
    if cover: sys.exit("一份都没收。原来的项目里有没进 Git 的同名文件，收下会盖掉它：" + "、".join(cover))
    git("merge", "-q", "--ff-only", "--no-overwrite-ignore", tip)  # 结果早就合好了，这一步要么全进，要么不动
    s["main"] = tip
    for n in names: s["desks"][n]["kept"] = True
    save(s)
    again = git("diff", "--quiet", before, tip, "--", APP / "package.json", ok=True).returncode
    print("收下了：" + "、".join(names) + f"。收之前的位置是 {before[:8]}" + ("。依赖变了，原项目要重新装一次" if again else ""))

def clear(args):
    s = load(); names = [a for a in args if a != "--yes"]
    if "--yes" not in args:
        for n, d in s["desks"].items():
            whole = mine(n) and received(n) and not work(n, d)
            print(f"要删 {DESKS / n}" + ("" if whole else "（有没收的改动，删了就没了）"))
        if s["desks"]: return print("还没删。用户同意了，跑 clear --yes " + " ".join(s["desks"]))
        if not STATE.exists(): return print("没有桌子")
    elif not names or set(names) - set(s["desks"]): sys.exit("写清要删哪几张，现在有：" + "、".join(s["desks"]))
    for n in names:
        d = s["desks"][n]; stop(d); save(s)
        if (DESKS / n).exists(): desk(n)
        r = git("worktree", "remove", "--force", DESKS / n, ok=True)
        if r.returncode: sys.exit(f"{n} 没删成，留着没动：{r.stderr.strip()[-300:]}")
        git("branch", "-q", "-D", f"desk/{n}"); (DESKS / f"{n}.log").unlink(missing_ok=True); del s["desks"][n]; save(s); print(f"删掉了 {DESKS / n}")
    if s["desks"]: return
    STATE.unlink(); ex = ROOT / git("rev-parse", "--git-path", "info/exclude")
    if any(DESKS.iterdir()): return print("桌子都删了。.desks 里还有别的文件，不是我放的，留着没动")
    DESKS.rmdir(); ex.write_text(ex.read_text().replace(f"\n{IGNORE}\n", "")); print("收拾好了")

a = sys.argv[1:] or [""]
{"check": check, "set": lambda: set_(a[1:]), "verify": verify, "keep": lambda: keep(a[1:]), "clear": lambda: clear(a[1:])}.get(a[0], lambda: print(__doc__))()
