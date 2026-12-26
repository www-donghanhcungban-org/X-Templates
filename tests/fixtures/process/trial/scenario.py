"""Ba ca ghép fixture ngoại tuyến, dùng lại hợp đồng ở các task trước."""

from contextlib import closing
from datetime import datetime, timezone
from html.parser import HTMLParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

FIXTURES = Path(__file__).resolve().parents[1]


def load(root, path):
    name = "trial_" + path.replace("/", "_").removesuffix(".py")
    spec = spec_from_file_location(name, root / path)
    assert spec and spec.loader
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.locale = ""
        self.links = {}
        self.feed(raw)

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == "html":
            self.locale = attrs["lang"]
        if tag == "link" and attrs.get("rel") == "alternate":
            self.links[attrs["hreflang"]] = attrs["href"]


def site(root, inject):
    contract = load(root, "answers/contract.py")
    catalog = load(root, "catalog/site.py")
    document = json.loads((root / "answers/pricing.json").read_bytes())
    source = document["source"]
    vi_url = source["url"]
    en_url = "https://example.test/en/price"
    content = {
        "locales": {"vi": vi_url, "en": en_url},
        "name": source["entity"],
        "address": "mẫu",
        "hours": "08:00",
        "variant": "mẫu",
        "price": 1200,
        "stock": 5,
        "image": "/p.png",
        "alt": "ảnh thử",
        "filter": "/catalog",
        "video": "/intro",
        "thumbnail": "/thumb.png",
    }
    pages = catalog.Site(content)
    pages.build()
    start = Page(pages.cache["vi"])
    alternate = start.links["en"]
    found = Page(pages.cache["en"])
    component = contract.validate(document) == 0.1 and found.locale == "en" and found.links["vi"] == vi_url
    handoff = dict(document["answer"])
    if inject:
        handoff["source_url"] = "https://example.test/gia-cu"
    try:
        contract.check_answer(source, handoff)
    except ValueError:
        completed = False
    else:
        completed = start.locale == "vi" and alternate == en_url and found.links["vi"] == handoff["source_url"]
    return component, completed


def day(value):
    return datetime(2027, 1, value, tzinfo=timezone.utc)


def subscriber(root, inject):
    billing = load(root, "billing/scenario.py")
    support = load(root, "support/service.py")
    growth = load(root, "growth/contract.py")
    sub = billing.Subscription([(day(1), "basic", "USD", 1200), (day(1), "pro", "USD", 2200)], day(1), day(4))
    basic = sub.quote("basic", "basic", "USD", day(4), day(9))
    growth.check_promise({"price": 1200, "duration_days": 5}, {"price": basic.amount, "duration_days": 5})
    trial = sub.access(day(1))
    sub.payment("pay-basic", basic.key, day(4), "paid")
    sub.quote("pro", "pro", "USD", day(5), day(15))
    sub.payment("pay-pro", "pro", day(5), "paid")
    old = sub.access(day(6))
    desk = support.Service(root)
    desk.receive("cancel", True)
    desk.route("cancel", "billing")
    desk.respond("cancel", 2, 10)
    sub.quote("renew", "pro", "USD", day(6), day(20))
    sub.cancel(day(7))
    late = sub.payment("callback", "renew", day(8), "paid")
    retry = sub.payment("callback", "renew", day(8), "paid")
    component = (
        trial == "trial"
        and old == "pro"
        and late == "stale"
        and retry == "duplicate"
        and desk.tickets["cancel"] == "resolved"
        and sub.payments == {"basic": ("USD", 1200), "pro": ("USD", 2200)}
    )
    provider_view = old if inject else sub.access(day(8))
    return component, provider_view is None and "renew" not in sub.payments


def export_allowed(root, scope, session):
    if scope.request(session, "a", "1", "read")[0] != 200:
        raise PermissionError("thiếu quyền xuất")
    return json.loads(
        subprocess.check_output(
            [
                sys.executable,
                str(Path(__file__).with_name("export_cli.py")),
                str(root / "internal.sqlite"),
                "--tenant",
                "a",
            ],
            text=True,
        )
    )


def internal(root, inject):
    access = load(root, "access/scenario.py")
    agent = load(root, "agent/scenario.py")
    scope = access.Access()
    session = scope.issue("lan")
    fixture_source = {"origin": "synthetic:T-5902", "version": 1, "license": "repo"}
    with closing(sqlite3.connect(root / "internal.sqlite")) as db:
        agent.init(db)
        agent.ingest(db, fixture_source, [("a", "report", 1, "internal", "báo cáo")])
        report = agent.answer(db, "a", "report", ("a", "report", 1))
        exported = export_allowed(root, scope, session)
        try:
            agent.perform(db, "a", "export", "append_note", report["text"], 20, interrupt=True)
        except InterruptedError:
            interrupted = True
        else:
            interrupted = False
        scope.revoke("lan")
        decision, _ = scope.request(session, "a", "1", "read")
        try:
            export_allowed(root, scope, session)
        except PermissionError:
            cli_denied = True
        else:
            cli_denied = False
        if inject or decision == 200:
            agent.perform(db, "a", "export", "append_note", report["text"], 20)
        (count, used) = db.execute("SELECT count(*), COALESCE(sum(units), 0) FROM receipts").fetchone()
    marker = root / "runtime"
    marker.write_text("v1")
    baseline = marker.read_bytes()
    marker.write_text("v2")
    marker.write_bytes(baseline)
    component = (
        interrupted and decision == 401 and cli_denied and report["state"] == "grounded" and marker.read_text() == "v1"
    )
    return component, count == used == 0 and exported == {"tenant": "a", "report": "báo cáo"}


def experiment(folder):
    results = {}
    for repeat in (1, 2):
        for label, scenario in [("site", site), ("billing", subscriber), ("internal", internal)]:
            new = folder / f"{repeat}-{label}"
            phases = {}
            for phase in ("clean", "fault", "recovered"):
                work = new / phase
                shutil.copytree(FIXTURES, work, ignore=shutil.ignore_patterns("trial", "__pycache__"))
                component, journey = scenario(work, phase == "fault")
                phases[phase] = {"component": component, "journey": journey}
            results[f"{repeat}-{label}"] = phases
    return results


if __name__ == "__main__":
    print(json.dumps(experiment(Path(sys.argv[1])), ensure_ascii=False, indent=2))
