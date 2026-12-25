"""Hợp đồng fixture giá, dùng lại trong thử tích hợp T-5903."""

from datetime import date
from urllib.parse import urlparse


def valid_url(value):
    u = urlparse(value)
    return u.scheme == "https" and bool(u.netloc)


def check_source(source, bots):
    for key in ("entity", "editor", "claim"):
        if not source[key].strip():
            raise ValueError("nguồn thiếu " + key)
    for key in ("reviewed", "effective"):
        date.fromisoformat(source[key])
    if not valid_url(source["url"]) or not source["internal_links"]:
        raise ValueError("nguồn hoặc liên kết")
    if any(not valid_url(r["url"]) or r["paid_link"] for r in source["referrals"]):
        raise ValueError("liên kết thao túng")
    if set(bots) != {"OAI-SearchBot", "GPTBot"} or any(type(v) is not bool for v in bots.values()):
        raise ValueError("chính sách bot")


def check_answer(source, answer):
    if answer["status"] == "supported":
        if (answer["source_url"], answer["effective"], answer["claim"]) != (
            source["url"],
            source["effective"],
            source["claim"],
        ):
            raise ValueError("dẫn sai nguồn hoặc điều kiện")
    elif answer["status"] != "insufficient" or answer["claim"]:
        raise ValueError("câu trả lời thiếu căn cứ")


def check_report(source, report):
    for key in ("period", "market", "url", "scope"):
        if not report[key]:
            raise ValueError("thiếu phạm vi báo cáo")
    if report["url"] != source["url"]:
        raise ValueError("sai trang")
    for key in ("impressions", "clicks", "citations", "visits", "completions"):
        if type(report[key]) is not int or report[key] < 0:
            raise ValueError("số liệu thiếu")
    if report["clicks"] > report["impressions"]:
        raise ValueError("nhấp vượt hiển thị")
    return report["clicks"] / report["impressions"] if report["impressions"] else None


def validate(document):
    source, answer, bots, report = (document[k] for k in ("source", "answer", "bots", "report"))
    check_source(source, bots)
    check_answer(source, answer)
    return check_report(source, report)


def check_pages(pages):
    """Phát hiện nội dung trùng trong cùng locale, không đánh đồng bản dịch."""
    seen = set()
    for page in pages:
        if not valid_url(page["url"]) or not page["locale"] or not page["text"].strip():
            raise ValueError("trang thiếu nội dung")
        key = (page["locale"], " ".join(page["text"].casefold().split()))
        if key in seen:
            raise ValueError("nội dung lặp cùng ngôn ngữ")
        seen.add(key)


def summarize_observations(mode, observations=None, citations=None):
    """Tổng citation không cho biết số câu có dẫn đúng."""
    if mode == "total":
        if observations is not None or type(citations) is not int or citations < 0:
            raise ValueError("tổng không hợp lệ")
        return {"citations": citations, "ratio": None, "lost": None}
    if mode != "sample" or not observations or citations is not None:
        raise ValueError("mẫu không hợp lệ")
    allowed = {"correct", "wrong", "no_answer", "lost"}
    if any(item not in allowed for item in observations):
        raise ValueError("trạng thái không hợp lệ")
    observed = sum(item != "lost" for item in observations)
    return {
        "ratio": observations.count("correct") / observed if observed else None,
        "lost": observations.count("lost"),
        "wrong": observations.count("wrong"),
        "no_answer": observations.count("no_answer"),
    }
