"""Gắn báo cáo runner và ảnh native vào baseline. Không chạy hoặc tự duyệt bài kiểm."""

import argparse
import hashlib
import json
import re
from pathlib import Path

TARGETS = {
    "ios": ("device", "runtime", "text_size"),
    "android": ("device", "runtime", "text_size"),
    "windows": ("window", "scale", "input"),
    "macos": ("window", "scale", "input"),
    "linux": ("window", "scale", "input"),
}


def digest(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Thiếu tệp bằng chứng hoặc tệp rỗng: {path.name}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(root, spec):
    target = spec["target"]
    fields = {"target", "os", "build", "commit", "fixture", "task", "result", "report", "image", *TARGETS[target]}
    if set(spec) != fields or any(not isinstance(v, str) or not v.strip() for v in spec.values()):
        raise ValueError(f"Cần đúng các trường có nội dung: {sorted(fields)}")
    if not re.fullmatch("[0-9a-f]{40}", spec["commit"]) or spec["result"] not in ("pass", "fail"):
        raise ValueError("Cần SHA đầy đủ và kết quả pass hoặc fail của runner")
    if "runtime" in spec and spec["runtime"] not in ("physical", "emulator", "simulator"):
        raise ValueError("Ghi rõ thiết bị thật, emulator hoặc simulator")
    hashes = {}
    for field in ("report", "image"):
        name = Path(spec[field])
        path = (root / name).resolve(strict=True)
        if name.is_absolute() or not path.is_relative_to(root) or ".." in name.parts:
            raise ValueError("Bằng chứng phải nằm trong thư mục hồ sơ")
        hashes[field] = digest(path)
    if hashes["report"] == hashes["image"]:
        raise ValueError("Báo cáo và ảnh phải riêng biệt")
    return {"schema": 1, "kind": "native-evidence", "run": spec, "sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["build", "check"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--target", required=True, choices=TARGETS)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    try:
        doc = json.loads(args.file.read_text(encoding="utf-8"))
        spec = doc if args.mode == "build" else doc["run"]
        if spec["target"] != args.target or spec["commit"] != args.commit:
            raise ValueError("Sai đích hoặc commit")
        result = manifest(args.file.resolve().parent, spec)
        if args.mode == "build":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif doc != result or type(doc["schema"]) is not int:
            raise ValueError("Sai dạng hoặc bằng chứng đã đổi")
        return 0 if spec["result"] == "pass" else 1
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
