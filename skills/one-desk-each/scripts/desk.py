#!/usr/bin/env python3
"""一人一桌：给每件事分一份能直接跑的代码，在放 package.json 的文件夹里用。
desk.py check             先看能不能摆，不动任何东西
desk.py set 名字 …        摆桌子：分一份、带上配置和依赖、换端口、打开一次。断了、电脑重启过，再跑一次同样的
desk.py verify            存下每张桌子的改动，用改完的代码重开网页，查撞不撞、原项目有没有被动过
desk.py keep 名字 …       把这几份收进原项目，撞上就一份都不收
desk.py clear             列出要删的桌子；用户同意了再跑 clear --yes 名字 …"""
import os, sys
if os.name == "nt": sys.exit("这个 Skill 现在只在 Mac 和 Linux 上能用")
import fcntl, hashlib, html, json, re, shutil, signal, socket, subprocess, time, urllib.error, urllib.parse, urllib.request, zlib
from itertools import combinations
from pathlib import Path

def run(*a, cwd=None, **k): return subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, **k)
def git(*a, cwd=None, ok=False):
    r = run("git", "-c", "core.quotepath=off", *a, cwd=cwd or ROOT)
    if r.returncode and not ok: sys.exit(f"没成：git {' '.join(map(str, a[:3]))}\n" + hide(r.stderr or r.stdout)[-1500:])
    return r if ok else r.stdout.rstrip("\n")

top = run("git", "rev-parse", "--show-toplevel")
if top.returncode: sys.exit("先处理：这个文件夹还没用 Git 存过底。问用户要不要存一个，再继续")
ROOT = Path(top.stdout.rstrip("\n")).resolve()
DESKS, STATE = ROOT / ".desks", ROOT / ".desks" / "state.json"
MADE = {"dist", "build", "out", "coverage"}  # 只有在最外层才当成打包出来的
SKIP = {"node_modules", ".next", ".nuxt", ".cache", ".turbo", ".vite", ".desks", ".claude", ".codex", ".agents", ".git", ".DS_Store"}
CONFIG = re.compile(r"^(\.env.*|.*\.local(\..+)?|(config|settings|secrets?).*\.(json|ya?ml|toml|js|ts))$")
SAMPLE = re.compile(r"example|sample|template")
BUSY = re.compile(r"EADDRINUSE|address already in use|port \d+ is (already )?in use", re.I)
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

# ---- 哪些文件归谁管 ----
def ignored(d):
    """被忽略规则挡住的文件，不算依赖和打包出来的东西"""
    found = []
    for p, sub, files in os.walk(d):
        sub[:] = [x for x in sub if x not in SKIP and not (x in MADE and Path(p) in (d, d / APP)) and not (Path(p) / x / ".git").exists()]
        found += [str((Path(p) / f).relative_to(d)) for f in files if f not in SKIP and not f.endswith((".log", ".tsbuildinfo"))]
    return sorted(filter(None, run("git", "check-ignore", "-z", "--stdin", cwd=d, input="\0".join(found)).stdout.split("\0"))) if found else []
def carry(): return [f for f in ignored(ROOT) if CONFIG.match(Path(f).name)]
def changed(d):
    """没存的改动。用户自己的 Git 显示设置不影响结果"""
    return [x[3:] for x in git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames", cwd=d).split("\0") if x]
def mark(p): return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def stamp(p): return [p.stat().st_size, p.stat().st_mtime_ns]
def few(x): return "、".join(x[:12]) + (f" 等 {len(x)} 个" if len(x) > 12 else "")

def keys(f):
    # 名字和整个值一起认，跨行的私钥才不会漏出一截
    value = r"""[ \t]*(?:"(?:[^"\\]|\\.)*"|'[^']*'|[^\n]*)"""
    return re.findall(r"^[ \t]*(?:export[ \t]+)?([A-Za-z_]\w*)[ \t]*=" + value, (ROOT / f).read_text(errors="ignore"), re.M) if ".env" in f else []
def hide(text):
    """报错里可能带着配置的内容，打出来之前盖掉"""
    words = {w for f in carry() for w in re.split(r"[\s\"'`=:/@?&,;{}()\[\]]+", (ROOT / f).read_text(errors="ignore")) if len(w) > 5} - {k for f in carry() for k in keys(f)}
    for w in sorted(words, key=len, reverse=True): text = text.replace(w, "***")
    return text.strip()

# ---- 桌子 ----
def branch(d=None): return git("symbolic-ref", "-q", "HEAD", cwd=d, ok=True).stdout.strip()
def mine(n):
    """桌子的 .git 没了，Git 会往上找到原项目，所以动手前先认清楚"""
    d = DESKS / n
    return d.is_dir() and Path(git("rev-parse", "--show-toplevel", cwd=d)).resolve() == d.resolve() and branch(d) == f"refs/heads/desk/{n}"
def desk(n):
    if not mine(n): sys.exit(f"{n} 这张桌子不完整，可能被手动动过，先停下告诉用户，别往里写东西")
    return DESKS / n
def work(n, d):
    """桌子上没存的改动，不算摆桌子时工具自己改的那几个文件"""
    return [f for f in changed(desk(n)) if f not in d.get("noise", {}) or d["noise"][f] != mark(DESKS / n / f)]
def stuck(n, d):
    """摆好以后新冒出来、或者变了的被忽略文件：存不进 Git，收的时候带不过去"""
    return [f for f in ignored(desk(n)) if d.get("hidden", {}).get(f) != stamp(DESKS / n / f)]
def fresh(n, d): return [x.split("\t") for x in git("diff", "--no-renames", "--name-status", d["base"], f"desk/{n}").splitlines()]
def settle(n, d):
    """收下的那次后来被用户整个撤掉了，就当没收过"""
    if d.get("got") and git("merge-base", "--is-ancestor", d["got"], "HEAD", ok=True).returncode and git("diff", "--quiet", d["back"], "HEAD", "--", *d["files"], ok=True).returncode == 0:
        d["base"] = d["from"]; del d["got"]
def follow(n, d):
    """把原项目最新的样子合进桌子，桌子上看到的就是收下以后的样子。撞上的文字两边都写进去，留给 AI 理顺；别的撞法不猜，返回原因"""
    head = git("rev-parse", "HEAD"); w = desk(n)
    r = git("merge-tree", "--write-tree", "--name-only", "--no-messages", f"--merge-base={d['base']}", f"desk/{n}", head, ok=True); out = r.stdout.splitlines()
    if r.returncode > 1: return "没法跟原来的项目合：" + hide(r.stderr)[-800:]
    marked = {x.split(":", 1)[1] for x in git("grep", "-l", "-e", "^<<<<<<< ", out[0], "--", *out[1:], ok=True).stdout.splitlines()} if out[1:] else set()
    odd = [f for f in out[1:] if f not in marked]
    if odd: return f"跟原来的项目撞在 {few(odd)}，一边删了一边改了，或者是图片这类合不了的。问用户留哪边：留原项目的，让 AI 把桌子上这个文件弄成跟原项目一样；留桌子的，先收拾掉这张，照现在的项目重摆再做"
    moved = git("diff", "--no-renames", "--name-only", f"desk/{n}", out[0]).splitlines()
    for f in moved:  # 工具自己改过的先还原，重开网页时它会再改
        if f in d["noise"] and d["noise"][f] == mark(w / f):
            if git("cat-file", "-e", f"desk/{n}:{f}", ok=True).returncode: (w / f).unlink(missing_ok=True)
            else: git("checkout", "-q", "--", f, cwd=w)
    if moved:
        r = git("merge", "-q", "--ff-only", git("commit-tree", out[0], "-p", f"desk/{n}", "-m", "跟上原来的项目"), cwd=w, ok=True)
        if r.returncode: return "没法跟原来的项目合：" + hide(r.stderr)[-800:]
        print(f"{n}：原来的项目有新内容，已经合进这张桌子")
    d["base"], d["clash"] = head, sorted({*d.get("clash", []), *marked}); return ""

def modules(d): return [f.rstrip("/") for f in git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory", cwd=d).splitlines() if re.search(r"(^|/)node_modules/?$", f) and not f.startswith(".desks")]
def installed(d):
    own = any((d / APP / lock).exists() for lock, _ in LOCKS)
    return any((d / p / "node_modules").is_dir() for p in ((APP,) if own else (APP, *APP.parents)))

def problems():
    bad = []
    if git("rev-parse", "HEAD", ok=True).returncode: return ["还没存过第一个底，一次提交都没有"]
    if tuple(map(int, re.findall(r"\d+", run("git", "--version").stdout)[:2])) < (2, 40): bad.append("Git 版本太旧，要 2.40 以上")
    if not git("config", "user.email", ok=True).stdout.strip(): bad.append("Git 没填名字和邮箱，存不了改动")
    if DESKS.exists() and not STATE.exists(): bad.append("项目里已经有一个 .desks 文件夹，不是这个 Skill 建的，不能用")
    dirty = changed(ROOT)
    if dirty: bad.append("手上有没存的改动，新桌子上看不到它们，要先存：" + few(dirty))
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
    if re.search(r"(?<!&)&(?!&)|concurrently|npm-run-all|run-p\b", scripts.get(name) or ""): print("提醒：一条命令同时开几个程序，桌子的网址可能是后端的，也可能摆不了。摆好先打开看一眼是不是网页")
    for f in files: print("要带过去：" + f + ("（里面有 " + "、".join(keys(f)) + "）" if keys(f) else ""))
    left = [f for f in ignored(ROOT) if f not in files]
    if left: print("没进 Git、也不会带过去：" + few(left))
    if any(re.search(r"DATABASE|DB_|MONGO|REDIS|SUPABASE|POSTGRES|MYSQL", k) for f in files for k in keys(f)): print("提醒：几张桌子会连同一个数据库，改数据库的活别同时开")
    print("\n".join("先处理：" + b for b in bad) or "可以摆桌子")

# ---- 网页 ----
def free(s, d):
    """每个项目用自己的一段，两个项目同时摆桌子才不会抢。重开时先用回原来的"""
    used = {x.get("port") for x in s["desks"].values() if x is not d}; n = 4100 + zlib.crc32(str(ROOT).encode()) % 400 * 10
    for p in [d.get("port") or n + 1, *range(n + 1, n + 500)]:
        if p not in used and all(socket.socket(k).connect_ex((h, p)) for k, h in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1"))): return p
def born(pid): return run("ps", "-o", "lstart=", "-p", pid, env={**os.environ, "LC_ALL": "C", "TZ": "UTC"}).stdout.strip() if pid else ""
def boot(): return run("sysctl", "-n", "kern.boottime").stdout if sys.platform == "darwin" else Path("/proc/sys/kernel/random/boot_id").read_text()
def running(d):
    """是不是自己开的那一组。电脑重启过、号被别人用了，都不算"""
    now = born(d.get("pid"))
    if now or not d.get("pid"): return bool(now) and now == d.get("born")
    try: os.killpg(d["pid"], 0); return boot() == d.get("boot")  # 带头的退了，同组别的还在
    except OSError: return False
def stop(d):
    for sig in (signal.SIGTERM, signal.SIGKILL) if running(d) else ():
        try:
            os.killpg(d["pid"], sig)
            for _ in range(50):
                try: os.waitpid(d["pid"], os.WNOHANG)
                except ChildProcessError: pass  # 上一次命令开的，不归这次收尸
                os.killpg(d["pid"], 0); time.sleep(.1)
        except OSError: break  # 整组都退了
    d["pid"] = None
def page(d):
    """没开是 None；打得开是空字符串；别的是哪里不对"""
    get = urllib.request.build_opener(urllib.request.ProxyHandler({})).open  # 本机的网页不走代理
    def code(url):
        try: r = get(url, timeout=10); return r.status, r.geturl(), r.read(300_000).decode(errors="ignore")
        except urllib.error.HTTPError as e: return e.code, e.geturl(), ""
        except Exception: return None, url, ""
    c, url, text = code(d["url"]) if running(d) else (None, "", "")
    if c is None: return None
    if urllib.parse.urlsplit(url).port != d["port"]: return f"首页会跳到 {url}，那不是这张桌子"
    if c >= 400: return f"首页回的是 {c}"
    for src in re.findall(r"""<script[^>]+src=["'](/[^/"'][^"']*)""", text)[:10]:
        c = code(urllib.parse.urljoin(d["url"], html.unescape(src)))[0]
        if not c or c >= 400: return f"首页在，但 {src} 报错"
    return ""
def says(d): p = page(d); return "没开着" if p is None else "起来了，但" + p if p else "打得开"

def busy(n): return "它要用的端口被占了，多半是端口写死在代码里，几份没法同时开。" if BUSY.search((DESKS / f"{n}.log").read_text(errors="ignore")) else ""
def reopen(n, s):
    """重开已经摆好的桌子。重开时工具又会改它自己那几个文件，跟着记"""
    d = s["desks"][n]; ai = work(n, d); why = serve(n, s)
    d["noise"] = {f: m if f in ai else mark(DESKS / n / f) for f, m in d["noise"].items()}; save(s); return why

def serve(n, s):
    """开这张桌子的网页，开不了就返回原因"""
    d = s["desks"][n]; _, name, scripts = project(); text = scripts[name]; log = DESKS / f"{n}.log"; stop(d); port = str(free(s, d)); env = {**os.environ, "BROWSER": "none"}
    extra = ["--", "-p", port] if re.search(r"\bnext\b", text) else ["--", "--port", port] if re.search(r"\b(vite|astro|nuxt|webpack)\b", text) else []
    if not extra: env["PORT"] = port  # 两样都给，一起开的后端会先占掉网页的端口
    pr = subprocess.Popen(["npm", "run", name, *extra], cwd=desk(n) / APP, env=env, stdin=subprocess.DEVNULL, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
    d.update(pid=pr.pid, born=born(pr.pid), boot=boot(), port=int(port), url=f"http://localhost:{port}/"); save(s); good = 0
    for _ in range(80):
        time.sleep(.5)
        if pr.poll() is not None or busy(n): break
        good = good + 1 if page(d) is not None else 0
        if good == 2: return ""
    why = busy(n); stop(d); save(s)
    tail = [x[:200] for x in hide(log.read_text(errors="ignore")).splitlines() if x.strip() and not x.lstrip().startswith("at ")][-10:]
    return why + "最后几行：\n" + "\n".join(tail)

def equip(n, s):
    """每张桌子要有自己的一份依赖：原项目装好了就复制过来，没装过才联网装"""
    src = next((d for d in (ROOT, *(DESKS / k for k, v in s["desks"].items() if v.get("ready"))) if installed(d)), None)
    if not src:
        r = subprocess.Popen(project()[0].split(), cwd=desk(n) / APP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try: out = r.communicate()[0]
        finally: r.poll() is None and r.kill()
        if r.returncode or not installed(DESKS / n): return "依赖没装好：\n" + hide(out)[-1500:]
    for m in modules(src) if src else ():
        to = desk(n) / m; shutil.rmtree(to, ignore_errors=True); to.parent.mkdir(parents=True, exist_ok=True)
        r = run(*(("/bin/cp", "-cR") if sys.platform == "darwin" else ("cp", "-a", "--reflink=auto")), src / m, to)
        if r.returncode: return "依赖没复制成：\n" + r.stderr[-800:]
    return ""

def lay(n, s, files):
    d = s["desks"][n]
    head = git("rev-parse", "HEAD")
    if not d.get("laid") or d["base"] != head and not (work(n, d) or fresh(n, d) or any(mark(DESKS / n / f) != m for f, m in d["carried"].items())):  # 分到一半断过，或者照旧代码摆的又没人动过，重新分
        stop(d); d.update(base=head, laid=False, noise={}, carried={}); d.pop("before", None); save(s)
        git("worktree", "remove", "-f", "-f", DESKS / n, ok=True); git("branch", "-q", "-D", f"desk/{n}", ok=True); shutil.rmtree(DESKS / n, ignore_errors=True)
        git("worktree", "add", "-q", "-b", f"desk/{n}", DESKS / n, d["base"]); d["laid"] = True; save(s)
    before = d["before"] = d.get("before", work(n, d)); save(s); mine_env = []  # 上次没打开、在桌子里动手修过的，算改动；工具改到一半断了的，不算
    for f in files:
        to = desk(n) / f
        if to.exists() and mark(to) != d["carried"].get(f): mine_env.append(f); continue
        to.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / f, to); d["carried"][f] = mark(to)
    if mine_env: print(f"{n} 里的 {few(mine_env)} 改过，留着没盖")
    why = equip(n, s) or serve(n, s); d["noise"] = {f: mark(DESKS / n / f) for f in changed(desk(n)) if f not in before}; del d["before"]
    if why: save(s); sys.exit(f"{n} 这张桌子打不开，先别派 AI。常见原因是缺配置，或者端口写死在代码里。{why}")
    d["hidden"] = {f: stamp(DESKS / n / f) for f in ignored(DESKS / n) if f not in mine_env}; d["tested"] = git("rev-parse", f"desk/{n}"); d["ready"] = True; save(s)

def set_(names):
    s = load(); names = list(dict.fromkeys(names)); more = [n for n in names if n not in s["desks"]]
    if not names or any(not re.fullmatch(r"[a-z][a-z0-9-]{1,20}", n) for n in names): sys.exit("桌子名用小写英文，两个字母以上")
    if len(more) + len(s["desks"]) > 3: sys.exit("最多同时三张桌子" + (f"，现在有 {'、'.join(s['desks'])}，先收拾掉做完的再摆" if s["desks"] else "，多的排队"))
    if s["desks"] and Path(s["app"]) != here(): sys.exit(f"现在的桌子是给 {s['app']} 摆的，先收拾掉再给别的文件夹摆")
    if s["desks"] and s["branch"] != branch(): sys.exit("原来的项目换过分支了，先切回去，或者先收拾掉桌子")
    if problems(): sys.exit("\n".join("先处理：" + b for b in problems()))
    for n in more:  # 跟用户原有的重名就不碰
        if (DESKS / n).exists() or git("rev-parse", "-q", "--verify", f"refs/heads/desk/{n}", ok=True).returncode == 0: sys.exit(f"{n} 这个名字已经被占了，换一个")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("被打断了，再跑一次同样的 set 就能接着摆"))
    DESKS.mkdir(exist_ok=True); (DESKS / ".gitignore").write_text("*\n"); files = carry(); head = git("rev-parse", "HEAD")
    s.update(app=str(APP), branch=branch(), main=head); s["desks"].update({n: {"base": head, "carried": {}} for n in more}); save(s)
    for n in names:
        d = s["desks"][n]
        if not d.get("ready"): lay(n, s, files)
        elif page(d) is None:
            why = reopen(n, s)
            if why: sys.exit(f"{n} 这张桌子现在打不开了。{why}")
        print(f"{n}：{DESKS / n / APP}\n   {d['url']} {says(d)}，带过去 {len(files)} 个配置文件，依赖齐了", flush=True)
    for n in names:
        if busy(n): sys.exit(f"{n} 不能用，先别派 AI。" + busy(n))

# ---- 核对和收下 ----
def stack(names, s):
    """在旁边把几份依次放到原项目最新的样子上，不碰任何文件。桌子里的中间记录不带进来，只要最后的样子"""
    tip = git("rev-parse", "HEAD")
    for n in names:
        if not fresh(n, s["desks"][n]): continue
        r = git("merge-tree", "--write-tree", "--name-only", "--no-messages", f"--merge-base={s['desks'][n]['base']}", tip, f"desk/{n}", ok=True); out = r.stdout.splitlines()
        if r.returncode == 1: return None, n, out[1:]
        if r.returncode: sys.exit("没法预演合并：\n" + hide(r.stderr)[-800:])
        tip = git("commit-tree", out[0], "-p", tip, "-m", f"收下：{n}")
    return tip, None, []

def store(n, d):
    git("reset", "-q", cwd=desk(n)); todo = work(n, d)  # AI 自己暂存过的先放开，不然改名、删除会对不上
    own = [f for f in todo if f.endswith("/")]
    if own: return f"{few(own)} 是个自带 Git 的文件夹，收不进去。让 AI 把里面的 .git 删掉"
    left = [f for f in d.get("clash", []) if (DESKS / n / f).is_file() and re.search(r"^(<{7}|>{7}) ", (DESKS / n / f).read_text(errors="ignore"), re.M)]
    if left: return f"跟原来的项目撞在 {few(left)}。两边的写法都放进桌子上这几个文件了，用 <<<<<<< 和 >>>>>>> 隔开，让 AI 理顺"
    d["clash"] = []; have = {f.lower(): f for f in git("ls-files", cwd=desk(n)).splitlines()}
    case = [f for f in git("-c", "core.ignorecase=false", "ls-files", "--others", "--exclude-standard", cwd=desk(n)).splitlines() if have.get(f.lower(), f) != f and (DESKS / n / have[f.lower()]).exists() and os.path.samefile(DESKS / n / f, DESKS / n / have[f.lower()])]
    if case: return f"{few(case)} 只改了名字的大小写，这台电脑上带不过去。让 AI 换个名字"
    leak = [f for f in todo if (Path(f).name.startswith(".env") and not SAMPLE.search(f) or f in d["carried"]) and git("cat-file", "-e", f"HEAD:{f}", ok=True).returncode]
    leak += [f for k, f in fresh(n, d) if k == "A" and (Path(f).name.startswith(".env") and not SAMPLE.search(f) or f in d["carried"])]
    if leak: return f"要把配置文件存进 Git：{few(leak)}。让 AI 把忽略规则改回去，再把它从 Git 里拿掉，文件留着"
    if todo: git("add", "-A", "-f", "--", *todo, cwd=desk(n)); git("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", f"一人一桌：{n}", cwd=desk(n))  # 只是中间记录，不跑用户的提交检查
    return ""

def verify():
    s = load(); names = list(s["desks"]); good = []
    if not names: sys.exit("没有桌子")
    half = [n for n in names if not s["desks"][n].get("ready")]
    if half: sys.exit("、".join(half) + " 还没摆好，先再跑一次 set")
    for n in names:
        d = s["desks"][n]; desk(n); settle(n, d); why = store(n, d)
        if not why and d["base"] != git("rev-parse", "HEAD"):
            why = follow(n, d); save(s); why = why or store(n, d)
        if not why and (d.get("tested") != git("rev-parse", f"desk/{n}") or page(d) is None):  # 有的项目不会自己更新，要用改完的代码重开
            why = reopen(n, s); why = "改完以后打不开。" + why if why else store(n, d); d["tested"] = git("rev-parse", f"desk/{n}")
        why = why or busy(n)
        if why: d["seen"] = d["tested"] = None; save(s); print(f"{n}：这张先不能收，{why}"); continue
        d["seen"] = git("rev-parse", f"desk/{n}"); save(s); good.append(n); ch = fresh(n, d)
        print(f"{n}：{d['url']} {says(d)}，" + (f"改了 {len(ch)} 个文件：" + "、".join(("删掉了 " if k == "D" else "") + f for k, f in ch) if ch else "没有要收的新改动" if d.get("kept") else "什么都没改"))
        if stuck(n, d): print(f"   {few(stuck(n, d))} 被项目的忽略规则挡住，收的时候带不过去。网页要用到的，让 AI 换个地方放")
    dirty = changed(ROOT); same = branch() == s["branch"] and git("rev-parse", "HEAD") == s["main"]
    print("原来的项目：" + ("没被动过" if same and not dirty else "摆桌子以后有变化，先弄清是用户自己改的，还是 AI 跑错了地方" + ("：" + few(dirty) if dirty else "")))
    for group in [[n] for n in good] + [list(x) for k in (2, 3) for x in combinations(good, k)]:
        tip, _, files = stack(group, s)
        if not tip: print(" 和 ".join(group) + ("：跟原来的项目撞在 " if len(group) == 1 else "：一起收会撞在 ") + few(files))
        elif len(group) == 2: print(" 和 ".join(group) + "：合得上")
    if len(good) < len(names): sys.exit(1)

def keep(names):
    s = load(); names = list(dict.fromkeys(names))
    if not names or set(names) - set(s["desks"]): sys.exit("没有这张桌子，现在有：" + "、".join(s["desks"]))
    if branch() != s["branch"]: sys.exit("原来的项目换过分支了，先切回摆桌子时的那个，不然会收错地方")
    if changed(ROOT): sys.exit("原来的项目里有没存的改动，先问用户怎么办，别替他存、也别替他撤：" + few(changed(ROOT)))
    for n in names:
        d = s["desks"][n]; desk(n); settle(n, d); late = work(n, d)
        if late or d.get("seen") != git("rev-parse", f"desk/{n}"): sys.exit(f"{n} 还没核对过，或者核对以后又变了，先再跑一次 verify。" + few(late))
        if not fresh(n, d): sys.exit(f"{n} 没有新东西可收")
    before = git("rev-parse", "HEAD"); tip, hit, files = stack(names, s)
    if not tip: sys.exit(f"{hit} 撞上了，这次一份都没收，原来的项目没动。撞在：{few(files)}")
    cover = [f for f in git("diff", "--no-renames", "--name-only", "--diff-filter=A", before, tip).splitlines() if os.path.lexists(ROOT / f)]
    if cover: sys.exit("一份都没收。原来的项目里有没进 Git 的同名文件，收下会盖掉它：" + few(cover))
    git("merge", "-q", "--ff-only", "--no-overwrite-ignore", tip)  # 结果早就合好了，这一步要么全进，要么不动
    s["main"] = tip
    for n in names:
        d = s["desks"][n]; d.update({"kept": True, "got": tip, "back": before, "from": d["base"], "files": [f for _, f in fresh(n, d)], "base": d["seen"]})
    save(s)
    again = git("diff", "--quiet", before, tip, "--", APP / "package.json", ok=True).returncode
    print("收下了：" + "、".join(names) + f"。收之前的位置是 {before[:8]}" + ("。依赖变了，原项目要重新装一次" if again else ""))

def clear(args):
    s = load(); names = [a for a in args if a != "--yes"]
    if "--yes" not in args:
        for n, d in s["desks"].items():
            if mine(n): settle(n, d)
            whole = not d.get("laid") or mine(n) and not (work(n, d) or stuck(n, d) or fresh(n, d))
            print(f"要删 {DESKS / n}" + ("" if whole else "（有没收的改动，删了就没了）"))
        return print("还没删。用户同意了，跑 clear --yes " + " ".join(s["desks"]) if s["desks"] else "没有桌子")
    if not names or set(names) - set(s["desks"]): sys.exit("写清要删哪几张，现在有：" + "、".join(s["desks"]))
    for n in names:
        d = s["desks"][n]; stop(d); save(s)
        if (DESKS / n).exists() and d.get("laid"): desk(n)
        r = git("worktree", "remove", "--force", DESKS / n, ok=True)
        if r.returncode and (DESKS / n / ".git").exists() and d.get("laid"): sys.exit(f"{n} 没删成，留着没动：{r.stderr.strip()[-300:]}")
        if r.returncode: shutil.rmtree(DESKS / n, ignore_errors=True); git("worktree", "remove", "-f", "-f", DESKS / n, ok=True)  # 删到一半剩下的
        git("branch", "-q", "-D", f"desk/{n}", ok=True); (DESKS / f"{n}.log").unlink(missing_ok=True); del s["desks"][n]; save(s); print(f"删掉了 {DESKS / n}")
    if s["desks"]: return
    (DESKS / ".DS_Store").unlink(missing_ok=True)
    if {x.name for x in DESKS.iterdir()} - {"state.json", ".gitignore"}: return print("桌子都删了。.desks 里还有别的文件，不是我放的，留着没动")
    shutil.rmtree(DESKS); print("收拾好了")

a = sys.argv[1:] or [""]
if a[0] in ("set", "verify", "keep", "clear"):
    lock = open(ROOT / git("rev-parse", "--git-path", "one-desk-each.lock"), "w")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: sys.exit("另一个窗口正在动这些桌子，等它完了再来")
{"check": check, "set": lambda: set_(a[1:]), "verify": verify, "keep": lambda: keep(a[1:]), "clear": lambda: clear(a[1:])}.get(a[0], lambda: print(__doc__))()
