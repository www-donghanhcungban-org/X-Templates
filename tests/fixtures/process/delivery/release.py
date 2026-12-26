"""Máy trạng thái mô phỏng giao bản và phục hồi bằng tệp cục bộ."""

import hashlib
import json
import math
import shutil
from collections import Counter

STAGES = ("unit", "integration", "e2e", "load")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def approved(path, expected_source, receipt):
    return (
        receipt["source"] == expected_source
        and receipt["digest"] == digest(path)
        and receipt["stages"].keys() == set(STAGES)
        and all(type(code) is int and code == 0 for code in receipt["stages"].values())
    )


def serve(artifact, data):
    build = json.loads(artifact.read_bytes())
    rows = json.loads(data.read_bytes())
    return build["version"], rows["items"], build["latency_ms"]


def observe(base, candidate, data, count):
    routes = Counter()
    latencies = []
    errors = 0
    for request_id in range(count):
        side = "candidate" if request_id % 10 == 0 else "base"
        routes[side] += 1
        try:
            _, _, latency = serve(candidate if side == "candidate" else base, data)
        except (KeyError, ValueError):
            if side == "candidate":
                errors += 1
        else:
            if side == "candidate":
                latencies.append(latency)
    return routes, errors, sorted(latencies)


def within_slo(routes, errors, latencies):
    count = routes["candidate"]
    if count < 10 or not latencies:
        return False
    p95 = latencies[math.ceil(len(latencies) * 0.95) - 1]
    return errors / count <= 0.01 and p95 <= 50


def check_build(candidate, data, source, expected_version, expected_items):
    build = json.loads(candidate.read_bytes())
    version, items, latency = serve(candidate, data)
    _, errors, samples = observe(candidate, candidate, data, 100)
    stages = {
        "unit": int(build["version"] != expected_version),
        "integration": int(items != expected_items),
        "e2e": int((version, items) != (expected_version, expected_items)),
        "load": int(errors != 0 or samples != [latency] * 10),
    }
    return {"source": source, "digest": digest(candidate), "stages": stages}


def release(base, candidate, data, receipt, source, *, count=100):
    if not approved(candidate, source, receipt):
        return base, "NO-GO", ["evidence-invalid"]
    routes, errors, latencies = observe(base, candidate, data, count)
    if not within_slo(routes, errors, latencies):
        return base, "NO-GO", ["canary-slo"]
    return candidate, "GO", []


def restore(copy, data, disruption, recovered):
    snapshot = json.loads(copy.read_bytes())
    if recovered < disruption or snapshot["at"] > disruption:
        raise ValueError("mốc diễn tập không hợp lệ")
    shutil.copyfile(copy, data)
    return {"rpo": disruption - snapshot["at"], "rto": recovered - disruption}
