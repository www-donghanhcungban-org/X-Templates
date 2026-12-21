"""Dựng thư mục plugin tạm để chạy `claude plugin eval` thu nhỏ trên các skill có ca (T-5778, lượt thử).

Dùng: python3 tests/fixtures/evaluation/skill-ablation/build_plugin.py <thư mục đích mới>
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
    "incident-bad-deploy": "incident",
    "migrate-rename-column": "migrate-db",
    "threat-avatar-upload": "threat-model",
    "test-design-split-bill": "test-design",
}
SKILLS = tuple(sorted(set(CASE_SKILL.values())))
NAME = "xt-skill-ablation-pilot"


def build(dest: Path) -> list[str]:
    """Dựng plugin ở `dest` (phải chưa tồn tại); trả danh sách ca đã chép."""
    if dest.exists():
        raise FileExistsError(f"{dest} đã tồn tại: chọn thư mục mới")
    for name in SKILLS:
        shutil.copytree(ROOT / ".claude" / "skills" / name, dest / "skills" / name)
    shutil.copytree(
        HERE / "evals", dest / "evals", ignore=shutil.ignore_patterns(".*")
    )  # bỏ thư mục giữ chỗ của sandbox
    manifest = {
        "name": NAME,
        "version": "0.0.1",
        "description": "Bản chép tạm các skill của X-Templates để đo ablation có/không skill; không phát hành.",
    }
    (dest / ".claude-plugin").mkdir()
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return sorted(p.name for p in (dest / "evals").iterdir() if p.is_dir())


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        cases = build(Path(argv[1]).resolve())
    except FileExistsError as error:
        print(f"LỖI: {error}", file=sys.stderr)
        return 2
    print(f"đã dựng {argv[1]}: {len(SKILLS)} skill, {len(cases)} ca ({', '.join(cases)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
