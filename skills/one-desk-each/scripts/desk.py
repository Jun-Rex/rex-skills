#!/usr/bin/env python3
"""一人一桌：给每件事分一份能直接跑的代码，在放 package.json 的文件夹里用。
desk.py check            先看能不能摆，不动任何东西
desk.py set 名字 …       摆桌子：分一份、带上配置和依赖、换端口、打开一次
desk.py verify           存下每张桌子的改动，查撞不撞、原项目有没有被动过
desk.py keep 名字 …      把这几份收进原项目，撞上就退回
desk.py clear [--yes]    收拾桌子，不加 --yes 只列清单"""
import json, os, re, shutil, signal, socket, subprocess, sys, time, urllib.error, urllib.request
from itertools import combinations
from pathlib import Path

if os.name == "nt": sys.exit("这个 Skill 现在只在 Mac 和 Linux 上能用")

def git(*a, cwd=None, ok=False):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=cwd or ROOT, capture_output=True, text=True)
    if r.returncode and not ok: sys.exit(f"没成：git {' '.join(a[:3])}\n{(r.stderr or r.stdout).strip()[-1500:]}")
    return r if ok else r.stdout.rstrip()

top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
if top.returncode: sys.exit("先处理：这个文件夹还没用 Git 存过底。问用户要不要存一个，再继续")
ROOT = Path(top.stdout.strip())
HERE = Path.cwd().resolve()
# 网页代码常放在子文件夹里：从当前文件夹往上找最近的 package.json
APP = next((d for d in (HERE, *HERE.parents) if (d / "package.json").exists() and (d == ROOT.resolve() or ROOT.resolve() in d.parents)), ROOT.resolve()).relative_to(ROOT.resolve())
DESKS, STATE = ROOT / ".desks", ROOT / ".desks" / "state.json"
CONFIG = re.compile(r"(^|/)(\.env[^/]*|[^/]*\.local(\.[^/]+)?|(config|settings|secrets?)[^/]*\.(json|ya?ml|toml|js|ts))$")
SKIP = re.compile(r"(^|/)(node_modules|dist|build|out|coverage|\.next|\.nuxt|\.cache|\.turbo|\.vite|\.desks|\.claude|\.codex|\.agents)(/|$)|\.(log|tsbuildinfo)$|\.DS_Store$|next-env\.d\.ts$")
LOCKS = (("pnpm-lock.yaml", "pnpm install --frozen-lockfile"), ("yarn.lock", "yarn install"), ("bun.lock", "bun install"), ("bun.lockb", "bun install"), ("package-lock.json", "npm ci --prefer-offline --no-audit --no-fund"))

def load(): return json.loads(STATE.read_text()) if STATE.exists() else {"desks": {}}
def save(s): DESKS.mkdir(exist_ok=True); STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1))

def project():
    """装依赖的命令、打开网页的脚本名、脚本内容"""
    f = ROOT / APP / "package.json"
    scripts = json.loads(f.read_text()).get("scripts", {}) if f.exists() else {}
    install = next((c for lock, c in LOCKS if (ROOT / APP / lock).exists() or (ROOT / lock).exists()), "npm install --prefer-offline --no-audit --no-fund")
    name = next((n for n in ("dev", "start") if n in scripts), None)
    return install, name, scripts.get(name, "")

def carry():
    """没进 Git 的文件里，配置要带过去，别的只报名字"""
    out = [f for f in git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory").splitlines() if not SKIP.search(f)]
    files = [f for f in out if CONFIG.search(f) and (ROOT / f).is_file()]
    return files, [f for f in out if f not in files]

def keys(f): return re.findall(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=", (ROOT / f).read_text(errors="ignore"), re.M) if ".env" in f else []
def main_state(): return [git("rev-parse", "HEAD"), git("status", "--porcelain"), git("diff", "HEAD")]

def problems():
    bad = []
    if git("rev-parse", "HEAD", ok=True).returncode: return ["还没存过第一个底，一次提交都没有"]
    if not git("config", "user.email", ok=True).stdout.strip(): bad.append("Git 没填名字和邮箱，存不了改动")
    dirty = git("status", "--porcelain")
    if dirty: bad.append("手上有没存的改动，新桌子上看不到它们：\n" + dirty[:1500])
    install, name, _ = project()
    if not name: bad.append("这个文件夹的 package.json 里没有 dev 或 start，不知道怎么打开网页。网页代码在子文件夹里的，进到那个文件夹再跑")
    if not shutil.which(install.split()[0]): bad.append(f"电脑上没有 {install.split()[0]}，装不了依赖")
    return bad

def check():
    bad = problems(); install, name, _ = project(); files, left = carry()
    print(("依赖：从原项目复制一份\n" if modules(ROOT) else "依赖：原项目没装过，要联网装，" + install + "\n") + (f"网页代码在：{APP}\n" if str(APP) != "." else "") + (f"打开网页：npm run {name}" if name else ""))
    for f in files: print("要带过去：" + f + ("（里面有 " + "、".join(keys(f)) + "）" if keys(f) else ""))
    if left: print("不带，用得上就告诉用户：" + "、".join(left[:10]))
    if any(re.search(r"DATABASE|DB_|MONGO|REDIS|SUPABASE|POSTGRES|MYSQL", k) for f in files for k in keys(f)): print("提醒：几张桌子会连同一个数据库，改数据库的活别同时开")
    print("\n".join("先处理：" + b for b in bad) or "可以摆桌子")

def free(n):
    while True:
        n += 1
        if all(socket.socket(k).connect_ex((h, n)) for k, h in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1"))): return n

def alive(url):
    try: return urllib.request.urlopen(url, timeout=5).status < 500
    except urllib.error.HTTPError as e: return e.code < 500
    except Exception: return False

def stop(pid):
    # 电脑重启过，这个号可能已经是别的程序
    if pid and "npm run" in subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout:
        try: os.killpg(pid, signal.SIGTERM)
        except OSError: pass

def serve(n, d):
    _, name, text = project(); log = DESKS / f"{n}.log"; port = free(4100)
    extra = ["--", "-p", str(port)] if re.search(r"\bnext\b", text) else ["--", "--port", str(port)] if re.search(r"\b(vite|astro|nuxt|webpack)\b", text) else []
    pr = subprocess.Popen(["npm", "run", name, *extra], cwd=DESKS / n / APP, env={**os.environ, "PORT": str(port), "BROWSER": "none"}, stdin=subprocess.DEVNULL, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
    d.update(pid=pr.pid, url=f"http://localhost:{port}/")
    for _ in range(80):
        if alive(d["url"]): return
        if pr.poll() is not None: break
        time.sleep(.5)
    stop(pr.pid); d["pid"] = None
    tail = [l[:200] for l in log.read_text(errors="ignore").splitlines() if l.strip() and not l.lstrip().startswith("at ")][-10:]
    sys.exit(f"{n} 这张桌子在 {d['url']} 打不开，先别派 AI。常见原因是缺配置，或者端口写死在代码里。最后几行：\n" + "\n".join(tail))

def modules(d): return [f.rstrip("/") for f in git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory", cwd=d).splitlines() if re.search(r"(^|/)node_modules/?$", f) and not f.startswith(".desks")]

def tidy(n):
    """装依赖、开网页时工具自己改的文件不算 AI 的改动，还原。只在桌子上没有没存的活时用"""
    git("checkout", "-q", "--", ".", cwd=DESKS / n); git("clean", "-fdq", cwd=DESKS / n)

def equip(n):
    """每张桌子要有自己的一份依赖：原项目装好了就复制过来，没装过才联网装"""
    if not modules(ROOT):
        for other, d in load()["desks"].items():
            if d.get("ready"): src = DESKS / other; break
        else:
            install = project()[0]; r = subprocess.Popen(install.split(), cwd=DESKS / n / APP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            try: out = r.communicate()[0]
            finally: r.poll() is None and r.kill()
            if r.returncode or not modules(DESKS / n): sys.exit(f"{n} 的依赖没装好，先别派 AI：\n{out[-1500:]}")
            return
    else: src = ROOT
    for m in modules(src):
        to = DESKS / n / m; shutil.rmtree(to, ignore_errors=True); to.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([*(["/bin/cp", "-cR"] if sys.platform == "darwin" else ["cp", "-a", "--reflink=auto"]), str(src / m), str(to)], capture_output=True, text=True)
        if r.returncode: sys.exit(f"{n} 的依赖没复制成，先别派 AI：\n{r.stderr[-800:]}")

def set_(names):
    s = load(); redo = [n for n in names if n in s["desks"] and not s["desks"][n].get("ready")]
    if not names or any(not re.fullmatch(r"[a-z][a-z0-9-]{1,20}", n) for n in names): sys.exit("桌子名用小写英文，两个字母以上")
    if len(set(names) | set(s["desks"])) > 3: sys.exit("最多同时三张桌子，多的排队")
    if set(names) & set(s["desks"]) - set(redo): sys.exit("这个名字已经有桌子了")
    if problems(): sys.exit("\n".join("先处理：" + b for b in problems()))
    ex = ROOT / git("rev-parse", "--git-path", "info/exclude"); ex.parent.mkdir(exist_ok=True)
    if ".desks/" not in (ex.read_text() if ex.exists() else ""):
        with ex.open("a") as f: f.write("\n.desks/\n")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("被打断了，再跑一次同样的 set 就能接着摆"))
    files = carry()[0]; s["main"] = main_state(); base = git("rev-parse", "HEAD")
    for n in names:
        if n not in redo:
            s["desks"][n] = {"base": base}; save(s); git("worktree", "add", "-q", "-b", f"desk/{n}", str(DESKS / n))
        for f in files: (DESKS / n / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / f, DESKS / n / f)
        equip(n); serve(n, s["desks"][n]); tidy(n); s["desks"][n]["ready"] = True; save(s)
        print(f"{n}：{DESKS / n / APP}\n   {s['desks'][n]['url']} 打得开，带过去 {len(files)} 个配置文件，依赖齐了", flush=True)

def verify():
    s = load(); names = [n for n, d in s["desks"].items() if not d.get("kept")]
    half = [n for n in names if not s["desks"][n].get("ready")]
    if half: sys.exit("、".join(half) + " 还没摆好，先再跑一次 set")
    for n in names:
        d = s["desks"][n]; w = DESKS / n; git("add", "-A", cwd=w)
        if git("diff", "--cached", "--name-only", cwd=w): git("commit", "-q", "-m", f"一人一桌：{n}", cwd=w)
        if not alive(d.get("url", "")): stop(d.get("pid")); serve(n, d); tidy(n); save(s)
        ch = git("diff", "--name-only", d["base"], f"desk/{n}").splitlines()
        print(f"{n}：{d['url']} 打得开，改了 {len(ch)} 个文件：{'、'.join(ch) or '什么都没改'}")
    print("原来的项目：" + ("没被动过" if main_state() == s.get("main") else "被动过了，先停下查清楚再收"))
    for a, b in combinations(names, 2):
        r = git("merge-tree", "--write-tree", "--name-only", "--no-messages", f"desk/{a}", f"desk/{b}", ok=True)
        print(f"{a} 和 {b}：" + ("合得上" if r.returncode == 0 else "会撞在 " + "、".join(r.stdout.splitlines()[1:]) if r.returncode == 1 else "Git 版本旧，没法提前看，收的时候会查"))

def keep(names):
    s = load(); before = git("rev-parse", "HEAD")
    if not names or set(names) - set(s["desks"]): sys.exit("没有这张桌子，现在有：" + "、".join(s["desks"]))
    if git("status", "--porcelain"): sys.exit("原来的项目里有没存的改动，先处理再收")
    if any(git("status", "--porcelain", cwd=DESKS / n) for n in names): sys.exit("桌子上还有没存的改动，先跑 verify")
    for n in names:
        r = git("merge", "--no-ff", "-q", "-m", f"收下：{n}", f"desk/{n}", ok=True)
        if r.returncode:
            hit = git("diff", "--name-only", "--diff-filter=U"); git("merge", "--abort", ok=True); git("reset", "-q", "--keep", before)
            sys.exit(f"{n} 收不进来，已经退回收之前的样子，这次一份都没收。" + (f"撞在：{hit}" if hit else (r.stderr or r.stdout)[-800:]))
    for n in names: s["desks"][n]["kept"] = True
    s["main"] = main_state(); save(s)
    print("收下了：" + "、".join(names) + f"。收之前的位置是 {before[:8]}" + ("" if git("diff", "--quiet", before, "--", str(APP / "package.json"), ok=True).returncode == 0 else "。依赖变了，原项目要重新装一次"))

def clear(yes):
    s = load()
    for n, d in s["desks"].items(): print(("删掉 " if yes else "要删 ") + str(DESKS / n) + ("" if d.get("kept") else "（这份没收，删了就没了）"))
    if not s["desks"]: return print("没有桌子")
    if not yes: return print("还没删。用户同意了再加 --yes")
    for n, d in s["desks"].items():
        stop(d.get("pid")); git("worktree", "remove", "--force", str(DESKS / n), ok=True); git("branch", "-q", "-D", f"desk/{n}", ok=True)
    shutil.rmtree(DESKS); print("收拾好了")

a = sys.argv[1:] or [""]
{"check": check, "set": lambda: set_(a[1:]), "verify": verify, "keep": lambda: keep(a[1:]), "clear": lambda: clear("--yes" in a)}.get(a[0], lambda: print(__doc__))()
