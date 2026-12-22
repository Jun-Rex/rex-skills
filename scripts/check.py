"""合并前检查：每个 Skill 都能被 npx skills add 找到，也都写进了总目录。用法：python3 scripts/check.py"""
import filecmp
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 这些 Skill 另有完整项目，两边的文件夹要一致；README.md 是总仓库自己的说明。
UPSTREAM = {"attention-router": "https://github.com/Jun-Rex/attention-router.git"}
problems = []


def files(folder):
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


catalog = (ROOT / "README.md").read_text(encoding="utf-8")
skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
for skill in skills:
    entry = skill / "SKILL.md"
    if not entry.is_file():
        problems.append(f"skills/{skill.name} 缺 SKILL.md")
        continue
    head = re.match(r"---\n(.*?)\n---\n", entry.read_text(encoding="utf-8"), re.S)
    fields = dict(re.findall(r"^(\w+): *(.+)$", head[1], re.M)) if head else {}
    if fields.get("name", "").strip("\"'") != skill.name:
        problems.append(f"skills/{skill.name}/SKILL.md 开头的 name 要写成 {skill.name}，不然 --skill 找不到它")
    if not fields.get("description"):
        problems.append(f"skills/{skill.name}/SKILL.md 开头缺 description")
    if f"(./skills/{skill.name}/)" not in catalog:
        problems.append(f"README.md 的 Skills 目录表里补上 {skill.name}")

for name, source in UPSTREAM.items():
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(["git", "clone", "-q", "--depth", "1", source, temp], check=True)
        ours, theirs = ROOT / "skills" / name, Path(temp) / "skills" / name
        left, right = files(ours) - {"README.md"}, files(theirs) - {"README.md"}
        changed = sorted(left ^ right) + [n for n in sorted(left & right) if not filecmp.cmp(ours / n, theirs / n, shallow=False)]
        if changed:
            problems.append(f"skills/{name} 和完整项目不一致，从 {source} 重新复制过来：{'、'.join(changed[:5])}")

if problems:
    sys.exit("\n".join(problems))
print(f"{len(skills)} 个 Skill 都没问题")
