"""Kiểm giao ước giữa bảng quy trình, skill, CLI và bản cài dự án đích."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / "framework"
sys.path.insert(0, str(ROOT / "scripts"))
import xt_find as xf

# Các nhóm theo việc trong recipes/README.md ở mốc đối chiếu ngày 27/12, độc lập với bảng phân phối.
CATEGORIES = (
    "design-skill design-tool ui-library layout-template ai-ui-generator agentic-ui frontend mobile localization",
    "animation-library motion-design video-engine agentic-video",
    "speech image-gen computer-vision",
    "coding-agent coding-tool-commercial agent-workspace harness-pack plugin-marketplace spec-driven code-review "
    "codebase-knowledge context-optimization pattern-loop reasoning-skill",
    "agent-framework personal-agent autonomous-agent-history protocol agent-memory llm-gateway browser-agent sandbox "
    "remote-access",
    "prompt eval-observability",
    "rag vector-db document-intelligence",
    "backend data",
    "security policy-as-code checklist reverse-engineering",
    "quality-gate",
    "devops feature-management",
    "workflow-automation durable-execution low-code scheduling project-management",
    "model-training data-curation inference",
    "cad-bim geospatial simulation quality-mgmt manufacturing",
    "product-research product-analytics",
    "docs learning awesome-list vietnam own-repo",
    "desktop-utility app-launcher",
)
DETAILS = {
    "01": 57,
    "02": 15,
    "03": 13,
    "04": 26,
    "05": 21,
    "06": 13,
    "07": 17,
    "08": 36,
    "09": 33,
    "10": 15,
    "11": 19,
    "12": 22,
    "13": 12,
    "14": 31,
    "15": 13,
    "16": 39,
    "17": 12,
}
# Mô tả ngắn theo đầu ra cần tìm, gồm viết tắt, không dấu, đảo từ và các skill dễ nhầm.
CASES = {
    "muon do lcp tren web": "ui-verify",
    "thiết kế dashboard": "ui-data-viz",
    "người dùng tắt chuyển động giao diện": "ui-motion",
    "đồng bộ phụ đề video": "ui-content",
    "đánh giá giọng nói": "agent-eval",
    "duyet plugin truoc khi cai": "supply-chain",
    "giải thích kiến trúc mã nguồn": "architecture-design",
    "chuyển quyền trình duyệt": "mcp-tools",
    "chi phí đánh giá agent": "agent-eval",
    "truy hồi tài liệu RAG": "rag-engineering",
    "OCR bảng trong PDF": "doc-intelligence",
    "migration đổi schema": "migrate-db",
    "nhan webhook bi trung": "durable-workflow",
    "phân quyền tenant": "identity-access",
    "chạy lại CDC": "data-pipeline",
    "vòng đời dữ liệu cá nhân": "privacy-data",
    "test hay lỗi khi chạy khác thứ tự": "debug",
    "test theo tính chất": "test-design",
    "rollback canary": "platform-delivery",
    "cảnh báo SLO": "service-observability",
    "quy trình phê duyệt nhiều cấp": "durable-workflow",
    "đánh giá LoRA": "agent-eval",
    "đối soát lô sản xuất": "data-integrity",
    "đo chuyển đổi": "ux-measure",
    "kiểm bot SEO GEO": "ui-marketing",
    "viết hướng dẫn CLI": "tech-docs",
    "chọn tiện ích desktop": "research",
    # Lượt hai dùng các cách gọi khác, bao gồm thuật ngữ tiếng Anh lẫn tiếng Việt.
    "Cần chống trùng webhook": "durable-workflow",
    "Kiểm tra tương phản màu chữ": "ui-a11y",
    "Thiết kế form đăng ký": "ux-flow",
    "Đo lỗi nhận dạng giọng nói": "agent-eval",
    "lập kế hoạch chuyển đổi schema": "migrate-db",
    "Quyền truy cập giữa các tenant": "identity-access",
    "Xem lại API bị lỗi tương thích": "api-contract",
    "Phục hồi từ bản backup": "platform-delivery",
    "Theo dõi độ trễ và chi phí AI": "service-observability",
    "RAG nguồn trích dẫn": "rag-engineering",
    "so anh giao dien web": "ui-verify",
    "Kiểm thử app di động": "ui-verify",
    "SEO cho trang web": "ui-marketing",
    "lỗi test phụ thuộc thứ tự": "debug",
    "Thiết kế cổng cho pipeline CI": "platform-delivery",
    "chọn mô hình theo chi phí": "agent-eval",
    "Rà soát plugin có quyền gì": "supply-chain",
    "kiểm soát log có dữ liệu cá nhân": "privacy-data",
    "vẽ sơ đồ hệ thống": "ui-diagram",
    "Chuyển giao quyền cho người dùng trong trình duyệt": "mcp-tools",
    # Cách gọi theo triệu chứng hoặc đầu ra, tránh chỉ kiểm tên việc nguyên văn.
    "nội dung chính hiển thị chậm LCP": "ui-verify",
    "bấm chậm phản hồi INP": "ui-verify",
    "bố cục trang nhảy CLS": "ui-verify",
    "component dễ tiếp cận": "ui-a11y",
    "giao diện đa ngôn ngữ tiếng Việt": "ui-content",
    "cat dung canh quay": "ui-motion",
    "phóng to và tách nền ảnh": "ui-illustration",
    "hiểu kho mã lạ": "architecture-design",
    "review mã AI viết": "review",
    "cô lập khi chạy mã AI viết": "threat-model",
    "đầu ra AI đúng khuôn": "api-contract",
    "điều phối chạy lại pipeline": "data-pipeline",
    "kiểm tải đột biến": "test-design",
    "môi trường dev": "platform-delivery",
    "quan sát dịch vụ": "service-observability",
    "an toàn chuỗi cung ứng bản dựng": "supply-chain",
    "chạy model trên máy cá nhân": "agent-eval",
}


def lookup(text: str) -> list[xf.Workflow]:
    return xf._search_workflows(FW, text, xf._workflow_words(text))


SCENARIOS = {
    "Tôi cần xem tương phản của dòng chữ nhỏ": "thiet-ke-ui",
    "khi bấm xong hộp thoại bị mất focus": "frontend",
    "lỗi sau khi tải bản thử từ TestFlight": "mobile",
    "du an da ngon ngu lam hong chuoi dich": "mau-ngon-ngu",
    "phụ đề xuất ra bị trễ mất hai giây": "motion-video",
    "chất lượng chép lời giảm khi có tiếng ồn": "am-thanh-hinh-anh",
    "đã noindex nhưng vẫn thấy URL trong kết quả": "marketing-seo",
    "README cũ chưa nói cách dựng môi trường": "tai-lieu",
    "SRM ảnh hưởng tới thử nghiệm A/B này ra sao": "san-pham",
    "cần rà diff của pull request đang mở": "agent-code",
    "làm sao để nhiều agent có điều kiện dừng": "vong-lap-agent",
    "thu hồi quyền khi lệnh MCP đang chờ": "xay-agent",
    "so chi phí AI khi đổi prompt thế nào": "prompt-danh-gia",
    "bản quét OCR có bảng bị mất nguồn trích dẫn": "rag",
    "sau tinh chỉnh thấy loss thấp nhưng kết quả sai": "mo-hinh",
    "bộ gõ gửi dấu tổ hợp trùng tên không dấu": "viet-nam",
    "gửi lại webhook có làm trùng giao dịch": "backend",
    "doanh thu lệch sau lần chạy backfill": "data",
    "cách kiểm thử rollback bản canary": "devops",
    "n8n duyệt chi hai lần sau lỗi mạng": "tu-dong-hoa",
    "cần xử lý sự cố lộ mật khẩu": "bao-mat",
    "kiểm bảng kiểm ASVS theo phiên bản": "kiem-soat",
    "Playwright chỉ pass khi retry": "kiem-thu",
    "tại sao WIP trên bảng Kanban vẫn tăng": "du-an-ho-tro",
    "kinh độ trong GeoJSON bị đảo với vĩ độ": "cad-ban-do",
    "có thể tính Cpk trước khi kiểm hệ đo không": "xuong-chat-luong",
    "giúp lên lộ trình học để luyện phỏng vấn": "hoc-tap",
    "sau khi dọn ổ cần khôi phục tệp trên NAS": "may-tinh-ca-nhan",
}


class WorkflowCatalogTest(unittest.TestCase):
    def test_symptoms_across_domains(self) -> None:
        routes = xf._guides(FW)
        for query, expected in (
            ("Khách bị trừ tiền hai lần khi mạng chập chờn", "backend"),
            ("Bấm lưu hai lần sinh hai đơn hàng", "backend"),
            ("Mo app tren iPhone bi trang man hinh", "mobile"),
            ("Chatbot bịa câu trả lời khi tra tài liệu công ty", "rag"),
            ("Đổi nhà cung cấp AI mà vẫn dùng API cũ", "xay-agent"),
            ("Sau khi deploy thì API chậm gấp ba", "devops"),
            ("Sau khi đổi ngôn ngữ sang tiếng Việt, nút thanh toán bị mất chữ trên điện thoại", "mau-ngon-ngu"),
            ("Doi ngon ngu tren trang dat hang", "mau-ngon-ngu"),
            ("Nhập tên tiếng Việt có dấu tổ hợp", "viet-nam"),
        ):
            with self.subTest(query=query):
                self.assertEqual(xf._match_guides(routes, tuple(xf.words(query)))[0].name, expected)
        for query in ("hai lần đi học", "tính tiền đi chợ", "hai đơn xin nghỉ"):
            self.assertFalse(xf._match_guides(routes, tuple(xf.words(query))))

    def test_guide_routes_and_evidence(self) -> None:
        routes = xf._guides(FW)
        guides = set(routes.values())
        self.assertEqual(len(guides), 28)
        self.assertEqual({g.name for g in guides}, set(SCENARIOS.values()))
        self.assertEqual({key for key in routes if not key.startswith("/")}, set(" ".join(CATEGORIES).split()))
        for guide in guides:
            self.assertEqual(len({guide.start, guide.steps, guide.check, guide.stop, guide.handover}), 5)
            self.assertEqual(xf._match_guides(routes, xf._workflow_words("kho-" + guide.name))[0].name, guide.name)
            for harness in (".agents", ".claude"):
                skill = ROOT / harness / "skills" / guide.skill / "SKILL.md"
                self.assertIn(f"name: {guide.skill}\n", skill.read_text(encoding="utf-8"))
        used = set()
        for name in xf.WORKFLOW_FILES:
            for row in xf._workflow_table(FW / "workflows" / name, name):
                used.add(xf._attach_guide(row, routes).guide)
        self.assertEqual(used, guides)
        for query, expected in SCENARIOS.items():
            with self.subTest(query=query):
                self.assertEqual(xf._match_guides(routes, tuple(xf.words(query)))[0].name, expected)
        for query in ("giúp mình với", "vườn dưa", "websockets", "cách xếp vali", "bảo quản đồ ăn khi bị mất điện"):
            self.assertFalse(xf._match_guides(routes, tuple(xf.words(query))))

    def test_coverage_and_skill_targets(self) -> None:
        groups = {name: f"{i:02}" for i, names in enumerate(CATEGORIES, 1) for name in names.split()}
        overview, product, delivery = [
            xf._workflow_table(FW / "workflows" / name, f"workflows/{name}") for name in xf.WORKFLOW_FILES
        ]
        self.assertEqual(len(overview), 72)
        self.assertEqual({row.category: row.group for row in overview}, groups)
        self.assertEqual((len(product), len(delivery)), (188, 206))
        self.assertEqual(Counter(row.group for row in product + delivery), DETAILS)
        self.assertEqual({row.group for row in product}, {f"{i:02}" for i in (*range(1, 8), 11, 15, 16)})
        self.assertEqual({row.group for row in delivery}, {"05", "08", "09", "10", "11", "12", "13", "14", "16", "17"})
        self.assertEqual({row.category for row in product + delivery}, set(groups))
        all_rows = overview + product + delivery
        self.assertEqual(len({xf._workflow_words(row.task) for row in all_rows}), len(all_rows))
        for row in all_rows:
            with self.subTest(task=row.task):
                self.assertEqual(groups[row.category], row.group)
                self.assertEqual(len({row.evidence, row.negative, row.metric}), 3)
                for harness in (".claude", ".agents"):
                    skill = ROOT / harness / "skills" / row.skill / "SKILL.md"
                    self.assertIn(f"name: {row.skill}\n", skill.read_text(encoding="utf-8"))

    def test_every_task_and_category_is_reachable(self) -> None:
        for name in xf.WORKFLOW_FILES:
            path = f"workflows/{name}"
            for row in xf._workflow_table(FW / path, path):
                with self.subTest(path=path, task=row.task):
                    self.assertEqual(lookup(row.task)[0], row)
                    if name == "README.md":
                        self.assertEqual(lookup(row.category)[0], row)

    def test_queries_by_intent(self) -> None:
        for query, expected in CASES.items():
            with self.subTest(query=query):
                self.assertEqual([row.skill for row in lookup(query)[:1]], [expected])
        for query in ("abcxyz qqqwww", "ai có thể giúp tôi", "tưới vườn dưa lưới"):
            self.assertEqual(lookup(query), [], query)

    def test_installed_cli(self) -> None:
        for layout in ("tree", "artifact"):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as folder:
                project = Path(folder)
                env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "CLAUDE_PROJECT_DIR")}
                install = subprocess.run(
                    [sys.executable, str(ROOT / "scripts/install.py"), folder, "--no-git-hooks", "--layout", layout],
                    cwd=project,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(install.returncode, 0, install.stdout + install.stderr)

                def installed(*args: str) -> dict[str, Any]:
                    run = subprocess.run(
                        [sys.executable, ".xtemplates/scripts/xt.py", "find", "--json", "--limit", "1", *args],
                        cwd=project,
                        env=env,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(run.returncode, 0, run.stderr)
                    result: dict[str, Any]
                    (result,) = json.loads(run.stdout)["results"]
                    return result

                row = installed("--workflow", "nhan webhook trung")
                self.assertEqual(row["skill"], "durable-workflow")
                guide = project / ".xtemplates/framework" / row["path"]
                self.assertIn(row["task"], guide.read_text(encoding="utf-8").splitlines()[row["line"] - 1])
                expanded = installed("--workflow", "--guide", "nhan webhook trung")
                linked = expanded.pop("guide")
                self.assertEqual(expanded, row)
                self.assertEqual(linked["name"], "backend")
                page = project / ".xtemplates/framework" / linked["path"]
                self.assertIn(linked["stop"], page.read_text(encoding="utf-8").splitlines()[linked["line"] - 1])
                self.assertEqual(installed("--guide", "thu hoi quyen MCP")["name"], "xay-agent")
