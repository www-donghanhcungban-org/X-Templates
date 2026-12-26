"""Dựng thư mục plugin tạm để chạy `claude plugin eval` thu nhỏ trên các skill có ca (T-5778, lượt thử).

Dùng: python3 tests/fixtures/evaluation/skill-ablation/build_plugin.py [--routing] <thư mục đích mới>
Không nhân đôi skill trong repo: chép `.claude/skills/<tên>` và bộ ca `evals/` vào thư mục đích, kèm `plugin.json`.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CASE_SKILL = {
    "adr-postgres": "adr",
    "debug-total-even": "debug",
    "tdd-slugify": "tdd",
    "review-discount": "review",
    "incident-stuck-payments": "incident",
    "migrate-fk-index": "migrate-db",
    "threat-avatar-upload": "threat-model",
    "test-design-split-bill": "test-design",
}
SKILLS = tuple(sorted(set(CASE_SKILL.values())))
NAME = "xt-skill-ablation-pilot"
ROUTING_CASES = ("debug-total-even", "review-discount", "tdd-slugify")


def build(dest: Path, *, routing: bool = False) -> list[str]:
    """Dựng plugin ở `dest` (phải chưa tồn tại); trả danh sách ca đã chép."""
    if dest.exists():
        raise FileExistsError(f"{dest} đã tồn tại: chọn thư mục mới")
    catalog = ROOT / ".claude" / "skills"
    names = sorted(p.parent.name for p in catalog.glob("*/SKILL.md")) if routing else SKILLS
    for name in names:
        shutil.copytree(catalog / name, dest / "skills" / name)
    for case in ROUTING_CASES if routing else CASE_SKILL:
        target = dest / "evals" / case
        shutil.copytree(HERE / "evals" / case, target, ignore=shutil.ignore_patterns(".*"))
        if routing:
            shutil.copyfile(HERE / "routing" / f"{case}.md", target / "prompt.md")
    manifest = {
        "name": NAME,
        "version": "0.0.1",
        "description": "Bản chép tạm các skill của X-Templates để đo ablation có/không skill; không phát hành.",
    }
    (dest / ".claude-plugin").mkdir()
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return sorted(p.name for p in (dest / "evals").iterdir() if p.is_dir())


def main(argv: list[str]) -> int:
    routing = argv[1:2] == ["--routing"]
    if len(argv) != (3 if routing else 2) or argv[-1].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        dest = Path(argv[-1]).resolve()
        cases = build(dest, routing=routing)
    except FileExistsError as error:
        print(f"LỖI: {error}", file=sys.stderr)
        return 2
    count = len(list((dest / "skills").glob("*/SKILL.md")))
    print(f"đã dựng {dest}: {count} skill, {len(cases)} ca ({', '.join(cases)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
