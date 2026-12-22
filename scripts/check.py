"""合并前检查：每个 Skill 都能被安装命令找到，也都写进了总目录。要有 Node.js 22.20 以上。用法：python3 scripts/check.py"""
import filecmp
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 这些 Skill 另有完整项目，两边的文件夹要一致。README.md 是总仓库自己的说明，LICENSE 来自那个项目的根目录。
UPSTREAM = {"attention-router": "https://github.com/Jun-Rex/attention-router.git"}
OWN = {"README.md", "LICENSE"}
problems = []


def tracked(repo, folder):
    listed = subprocess.run(["git", "-C", repo, "ls-files", "-z", folder], check=True, capture_output=True, text=True)
    return {str(Path(name).relative_to(folder)) for name in listed.stdout.split("\0") if name} - OWN


folders = sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir())

# 直接问安装工具认得出哪些，不自己猜 SKILL.md 的写法。
shown = subprocess.run(["npx", "-y", "skills", "add", str(ROOT), "--list"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
plain = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", shown.stdout)
found = set(re.findall(r"^│ {4}(\S+)\s*$", plain, re.M))
if shown.returncode or not found:
    sys.exit("安装工具没跑起来：\n" + (plain + shown.stderr)[-800:])
for name in folders:
    if name not in found or not (ROOT / "skills" / name / "SKILL.md").is_file():
        problems.append(f"安装命令找不到 {name}：skills/{name}/SKILL.md 开头要有 name: {name} 和不为空的 description")

rows = re.findall(r"^\| \*\*\[`([^`]+)`\]\((?:\./)?skills/([^/)]+)/?\)", (ROOT / "README.md").read_text(encoding="utf-8"), re.M)
if any(a != b for a, b in rows) or sorted(b for _, b in rows) != folders:
    problems.append(f"README.md 的 Skills 目录表要和 skills/ 一一对应，现在表里是 {rows}，文件夹是 {folders}")

for name, source in UPSTREAM.items():
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(["git", "clone", "-q", "--depth", "1", source, temp], check=True)
        path = f"skills/{name}"
        ours, theirs = tracked(ROOT, path), tracked(temp, path)
        changed = sorted(ours ^ theirs) + [
            n for n in sorted(ours & theirs) if not filecmp.cmp(ROOT / path / n, Path(temp) / path / n, shallow=False)
        ]
        if changed:
            problems.append(f"{path} 和完整项目不一致，从 {source} 重新复制过来：{'、'.join(changed[:5])}")

if problems:
    sys.exit("\n".join(problems))
print(f"{len(folders)} 个 Skill 都没问题")
