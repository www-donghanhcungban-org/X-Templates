"""Test kích hoạt skill tất định (XC-DOCAI-025): câu người dùng hay nói → skill mong đợi đứng đầu theo so khớp từ vựng
với `description` (TF-IDF, không gọi model); hai `description` gần trùng bị báo. Tầng hành vi (gọi model, `claude plugin
eval`) để ở eval riêng — đây chỉ bắt hai lỗi thường gặp: description thiếu từ người dùng hay nói, và hai skill giành nhau.

Thêm skill mới → thêm ≥ 2 câu vào PROMPTS (test đỏ nếu thiếu). Đổi `description` làm test đỏ → sửa description, không sửa câu
cho khớp. Người duy trì ghi thay đổi bị loại vào `.out-of-scope/skill-routing.md` (XC-DOCAI-025)."""

from __future__ import annotations

import collections
import math
import re
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".claude" / "skills"
MIN_RANK1 = 0.95  # tỉ lệ câu mà skill mong đợi đứng đầu; đo 2026-10-31: 32/32 (16 skill), 20/20 (10 skill)
MAX_PAIR_COSINE = 0.5  # hai description giống nhau hơn mức này là giành nhau; đo 2026-10-31: cao nhất 0,24
STOP = set(
    "và khi cho của là có không một các những được theo trong với để thì hoặc người dùng gõ này đó từ ra vào lên sau"
    " trước rồi mới nếu như cả mọi đã sẽ đang bị nhưng vì do tới về hay hơn nhất chỉ còn".split()
)
PROMPTS = {
    "factory": [
        "tạo webapp mới từ một câu ý tưởng",
        "muốn có MVP chạy thử với dữ liệu mẫu trên trình duyệt",
        "tạo webapp mới, dựng frontend prototype tương tác bằng mock data trước backend sâu",
        "làm UI UX demo chạy trên trình duyệt để tôi duyệt rồi mới phát triển API database",
        "tiếp tục toàn vòng đời sản phẩm từ repo đang chạy qua ba giai đoạn",
    ],
    "adr": ["ghi lại quyết định kiến trúc chọn PostgreSQL", "tạo ADR cho việc đổi framework"],
    "audit": ["audit toàn diện dự án về bảo mật và chất lượng mã", "rà soát CI/CD, phụ thuộc, tài liệu của cả repo"],
    "autopilot": ["chạy tự động làm hết các task trong kế hoạch", "tự làm vòng lặp build đến khi hết việc"],
    "blueprint": ["dự án còn thiếu gì", "ghép blueprint cho web app thương mại điện tử"],
    "complete": ["hoàn thiện dự án để phát hành", "harden trước khi release, trả nợ review"],
    "gate": ["kiểm tra trước khi đẩy", "chạy lint typecheck test trước khi mở PR"],
    "handover": ["bàn giao, dừng ở đây", "wind-down cập nhật PROGRESS"],
    "optimize": ["tối ưu vì release-check báo perf FAIL", "ngân sách hiệu năng đang đỏ, cần profile"],
    "research": ["nên dùng thư viện nào cho xác thực", "xác minh chuẩn và luật từ nguồn sống"],
    "review": ["có bug không trong diff này", "rà nhanh diff PR"],
    "debug": ["test đỏ không rõ vì sao", "sao cái này hỏng, fix bug giúp"],
    "tdd": ["viết test trước rồi mới code", "làm TDD cho parser tính tiền"],
    "ui-verify": ["xem thử trên trình duyệt có vỡ layout không", "kiểm giao diện trang đăng nhập"],
    "ui-design": [
        "thiết kế UI UX cho landing page có bản sắc",
        "thiết kế dashboard với typography và bố cục phù hợp",
        "mở rộng màn hình trong design system đang có",
    ],
    "ui-system": [
        "chuẩn hóa token và tách design system từ UI hiện có",
        "định nghĩa hợp đồng component với variants và trạng thái",
        "kiểm drift và đồng bộ token giữa thiết kế và code",
    ],
    "ui-motion": [
        "drawer bị nhảy trạng thái khi đóng mở nhanh, sửa chuyển động",
        "thiết kế gesture kéo thả và animation khi thả tay",
        "tinh chỉnh choreography và reduced motion cho chuỗi chuyển cảnh",
    ],
    "ux-flow": [
        "soi luồng onboarding vì người mới bị lạc",
        "rút ngắn thao tác checkout và kiểm khả năng hồi phục sau lỗi",
        "cognitive walkthrough và kiến trúc thông tin cho luồng tìm kiếm",
    ],
    "ui-figma": [
        "dựa vào node này trong Figma, triển khai màn hình quản lý khách hàng bằng component sẵn có",
        "kết nối bộ Button trong Figma với component của repo qua Code Connect, kiểm variant và icon slot",
        "trong file Figma này, sửa raw colors và detached frame về shared components, giữ nội dung và overrides",
    ],
    "ui-swiftui": [
        "List SwiftUI bị nhảy nội dung TextField sang hàng khác sau reorder, sửa identity và giữ draft",
        "rà màn chỉnh sửa SwiftUI, state của sheet theo item và hành vi Cancel Save đang không nhất quán",
        "làm màn list-detail SwiftUI thích ứng cửa sổ iPad và Dynamic Type lớn, giữ selection khi đổi số pane",
    ],
    "ui-material3": [
        "xây màn cài đặt bằng Jetpack Compose Material3, chọn switch checkbox button theo thời điểm lưu",
        "rà theme Material3, semantic color roles light dark và dynamic color đang làm mất phân cấp",
        "chuyển màn Material 3 list-detail giữa compact và expanded, giữ selected item draft và hành vi Back",
    ],
    "ui-mobile": [
        "PWA mở keyboard trên iPhone là nút gửi bị che, sửa viewport vùng cuộn và safe area",
        "màn Expo cộng khoảng trống safe area hai lần và input cuối không hiện khi keyboard mở",
        "carousel mobile web cướp cuộn dọc và bấm nhầm khi kéo, sửa touch-action và gesture cancel",
    ],
    "ui-diagram": [
        "vẽ sơ đồ trạng thái đơn hàng gồm chờ thanh toán đã trả tiền đã hủy và retry khi lỗi",
        "chuyển sơ đồ draw.io sang SVG, giữ node ID các cạnh và điều kiện chuyển",
        "làm rõ diagram kiến trúc luồng đăng nhập, thể hiện trust boundary giữa browser và API",
    ],
    "ui-illustration": [
        "thiết kế bộ illustration cho onboarding và empty state ứng dụng đọc sách cùng ngôn ngữ hình ảnh",
        "tạo hình isometric SVG giải thích cơ chế cache với tương tác và readout đồng bộ",
        "dựng scene 3D sản phẩm theo ảnh mục tiêu, so render thật rồi chỉnh camera ánh sáng vật liệu",
    ],
    "brand-identity": [
        "thiết kế logo và wordmark cho thương hiệu cà phê, kèm bản favicon và nền tối",
        "refresh bộ nhận diện hiện tại, giữ biểu tượng quen thuộc và chuẩn hóa các lockup",
        "làm hệ logo sub-brand cho ba dòng sản phẩm, xuất bộ asset và hướng dẫn sử dụng",
    ],
    "design-presentation": [
        "làm deck trình bày phương án thiết kế cho ban sản phẩm, có bằng chứng và khuyến nghị",
        "tạo board so sánh ba concept theo cùng brief và ngữ cảnh sử dụng",
        "chuyển case study sản phẩm thành slide editable và PDF, kiểm trang font nội dung sau xuất",
    ],
    "ui-marketing": [
        "làm landing ra mắt app quản lý công việc, dùng ảnh sản phẩm thật và dẫn khách tới đăng ký dùng thử",
        "trang dịch vụ chưa giúp khách quyết định đặt lịch, sắp lại nội dung bằng chứng và nút hành động",
        "thiết kế lại trang giá để người mua hiểu khác biệt các gói kỳ thanh toán và bước tiếp theo",
    ],
    "ui-demo": [
        "làm loop ở hero minh họa kéo task sang hoàn tất, có poster cho người giảm chuyển động",
        "tạo product shot và bento demo cho tính năng tổng hợp báo cáo, giữ phong cách UI đang có",
        "dựng walkthrough ngắn có con trỏ chọn bộ lọc rồi biểu đồ cập nhật, giao nguồn sửa được và bản xuất",
    ],
    "ui-store-assets": [
        "tạo bộ screenshot App Store cho iPhone bằng tiếng Việt và tiếng Anh từ các ảnh app",
        "làm ảnh Google Play cho tablet và feature graphic, kiểm yêu cầu kích thước hiện hành trước xuất",
        "bản địa hóa deck screenshot sang tiếng Nhật, kiểm xuống dòng và xuất bundle có manifest",
    ],
    "ui-rebuild": [
        "dựng lại giao diện trong screenshot bằng code dự án, khớp bố cục typography ở đúng viewport",
        "website cũ có menu và section cuộn như URL này, chuyển sang app hiện tại và giữ các hành vi đó",
        "phục dựng hai trang từ bản thiết kế đã gửi, map route và giao cặp ảnh so sánh desktop mobile",
    ],
    "ui-reference": [
        "nghiên cứu mẫu dashboard vận hành dữ liệu dày, chỉ ra phần nào nên áp dụng cho sản phẩm",
        "lập moodboard cho trang ra mắt sản phẩm, so sánh hướng và chọn có căn cứ trước khi dựng",
        "tìm tham chiếu cho flow đổi gói và hủy đăng ký, ghi trạng thái bước khôi phục và điều chưa quan sát",
    ],
    "ux-research": [
        "lập kế hoạch phỏng vấn khách hàng để tìm nhu cầu và kiểm giả định trước khi xây tính năng",
        "viết nhiệm vụ usability test và kịch bản người điều phối cho buổi thử với người thật",
        "tổng hợp transcript phỏng vấn và ghi chép nghiên cứu thành insight, giữ bằng chứng trái giả thuyết",
    ],
    "ux-measure": [
        "gắn event analytics cho tính năng qua wrapper có sẵn, kiểm sự kiện bị đếm trùng",
        "thiết kế tracking plan và adoption funnel, xác định mẫu số activation retention",
        "đánh giá chỉ số sau launch và chẩn đoán vì sao ít người dùng tính năng",
    ],
    "ux-experiment": [
        "thiết kế thử nghiệm A/B với randomization unit MDE và cỡ mẫu phù hợp",
        "đọc kết quả split test, kiểm sample ratio mismatch trước khi kết luận thắng",
        "phân tích confidence interval guardrail và quy tắc dừng của thí nghiệm ngẫu nhiên",
    ],
    "ui-a11y": [
        "sửa dialog kẹt focus và không đóng được bằng bàn phím",
        "combobox không đọc được bằng screen reader, sửa ARIA accessible name và semantic",
        "khắc phục rào cản WCAG trong form, kiểm label thông báo lỗi và thứ tự focus",
    ],
    "ui-content": [
        "viết lại microcopy thông báo lỗi để người dùng biết cách khôi phục",
        "đồng nhất thuật ngữ và nhãn nút bằng tiếng Việt tự nhiên trên các màn",
        "kiểm chuỗi bản địa hóa i18n plural RTL và biến nội suy trong giao diện",
    ],
    "ui-data-viz": [
        "chọn dạng biểu đồ cho chuỗi thời gian có missing và zero, giải thích trục và thang đo",
        "số KPI và tooltip lệch nhau, sửa công thức để chart và bảng dữ liệu cùng một nguồn",
        "thiết kế readout dashboard analytics với mẫu số đơn vị kỳ so sánh rõ ràng",
    ],
    "upgrade": ["nâng cấp dependencies lên bản mới nhất", "update dependencies vì runtime sắp hết hỗ trợ"],
    "migrate-db": ["đổi tên cột trong bảng users", "viết migration thêm index cho bảng lớn"],
    "incident": ["production sập, xử lý sự cố", "viết post-mortem cho sự cố hôm qua"],
    "product-spec": [
        "Chốt quy tắc nghiệp vụ cho đơn hàng hoàn tiền",
        "viết acceptance criteria cho MVP đặt lịch",
        "lập glossary domain và phân loại yêu cầu ngoài phạm vi",
    ],
    "architecture-design": [
        "chia bounded context và module cho hệ thống hóa đơn",
        "chọn modular monolith hay microservice theo coupling",
        "làm rõ dependency direction và failure domain",
    ],
    "api-contract": [
        "định nghĩa OpenAPI request response cho endpoint",
        "kiểm breaking change consumer provider contract",
        "viết schema lỗi và pagination cho REST API",
    ],
    "identity-access": [
        "thiết kế ma trận quyền RBAC cho nhiều tenant",
        "chặn truy cập ngang sang dữ liệu tenant khác",
        "kiểm OIDC PKCE và session lifecycle",
    ],
    "durable-workflow": [
        "worker chết giữa lúc xử lý queue thì resume thế nào",
        "webhook gửi trùng cần idempotency key và outbox",
        "thiết kế replay workflow với compensation",
    ],
    "data-integrity": [
        "tránh race condition khi hai đơn cùng trừ tồn kho",
        "chọn transaction isolation để giữ invariant",
        "kiểm optimistic locking và unique constraint",
    ],
    "data-pipeline": [
        "thiết kế ETL incremental với checkpoint",
        "backfill CDC không đếm trùng bản ghi",
        "kiểm schema drift và reconciliation nguồn đích",
    ],
    "threat-model": [
        "lập threat model cho upload file với STRIDE",
        "xác định trust boundary và abuse case của tính năng",
        "đánh giá rủi ro và mitigation cho cổng thanh toán",
    ],
    "supply-chain": [
        "tạo SBOM và kiểm provenance artifact",
        "ghim SHA GitHub Actions tránh supply chain attack",
        "phân loại dependency CVE theo VEX và reachability",
    ],
    "test-design": [
        "viết property-based test cho parser và shrink counterexample",
        "phân lớp tương đương và boundary values cho nghiệp vụ",
        "dùng mutation testing để phát hiện assertion yếu",
    ],
    "platform-delivery": [
        "lập IaC plan cho staging và production",
        "thiết kế canary rollout với rollback drill",
        "giữ image digest khi promotion qua môi trường",
    ],
    "service-observability": [
        "định nghĩa SLI SLO theo error budget",
        "cấu hình burn-rate alert tránh nhiễu",
        "nối OpenTelemetry trace metric log và kiểm cardinality",
    ],
    "rag-engineering": [
        "thiết kế RAG hybrid search và reranker",
        "đánh giá retrieval recall khác faithfulness thế nào",
        "ngăn truy xuất chunk tài liệu ngoài ACL",
    ],
    "agent-eval": [
        "lập eval holdout cho agent gọi tool",
        "so sánh task success và token cost giữa hai prompt",
        "calibrate LLM judge bằng đối chứng và nhiều lần chạy",
    ],
    "mcp-tools": [
        "viết MCP server với tool schema và capability negotiation",
        "kiểm MCP transport auth scope bằng Inspector",
        "chặn token passthrough và SSRF trong MCP tool",
    ],
    "tech-docs": [
        "viết tutorial how-to và reference cho SDK",
        "đồng bộ CLI reference với output help",
        "kiểm executable examples trong docs-as-code",
    ],
    "privacy-data": [
        "lập data inventory PII và retention policy",
        "xử lý yêu cầu xóa dữ liệu cá nhân trên cache backup",
        "kiểm consent và mục đích sử dụng dữ liệu",
    ],
    "doc-intelligence": [
        "trích bảng từ PDF scan với OCR giữ số trang",
        "đối soát confidence của layout extraction",
        "kiểm tài liệu nhiều cột và bảng qua document intelligence",
    ],
}

# Bộ GIỮ RIÊNG (held-out, T-5707): đo định tuyến giữa bốn skill dễ lẫn nhau của Design-First. Viết một lần, không dùng để
# tinh chỉnh `description`; câu nào định tuyến sai là số đo khoảng trống — không sửa câu/`description` cho xanh. Chấm cùng
# phương pháp với PROMPTS (TF-IDF trên toàn bộ skill, xét hạng 1). Hai điều được ghim: không câu nào lẫn giữa bốn skill
# (căn cứ "chỉ thêm skill khi có khoảng trống"), và danh sách câu sai đúng bằng số đo (KNOWN_HELD_OUT_MISSES).
HELD_OUT = {
    "factory": [
        "dựng prototype trước khi làm backend",  # đường design_first
        "có ý tưởng app đặt lịch cắt tóc, dựng giúp bản chạy thử có dữ liệu mẫu để tôi xem",
        "tiếp tục sản phẩm này qua hết các giai đoạn từ MVP tới phát hành",
        "tạo sản phẩm mới chỉ có API và CLI, không có giao diện, từ một câu ý tưởng",  # đường non_ui
        "chọn đường design_first hay non_ui cho sản phẩm mới này",
        "tôi muốn duyệt demo trên trình duyệt trước, đừng viết cơ sở dữ liệu vội",
    ],
    "ui-design": [
        "chỉnh màu nút",  # đường fast_ui_change
        "làm lại bố cục trang chủ cho có cá tính hơn, đổi cả phông chữ",
        "xây màn hình quản lý đơn hàng mới, giữ nguyên design system hiện có",
        "redesign trang hồ sơ cá nhân cho dễ nhìn",
        "giao diện dashboard này xấu quá, thiết kế lại giúp tôi",
        "sửa khoảng cách giữa các thẻ và cỡ chữ tiêu đề ở màn cài đặt",
    ],
    "ux-flow": [
        "soi luồng đăng ký",
        "khách khó tìm chức năng đổi mật khẩu, xem cấu trúc điều hướng giúp",
        "so sánh hai cách thanh toán một bước và ba bước xem cái nào ít ma sát hơn",
        "người dùng mới bỏ ngang giữa chừng ở các bước tạo tài khoản, tìm chỗ vướng",
        "rà các bước từ chọn hàng tới thanh toán xem chỗ nào thừa thao tác",
        "đi thử từng bước của luồng quên mật khẩu như một người chưa quen",
    ],
    "ux-research": [
        "phỏng vấn khách hàng",
        "cần tuyển mười người để thử nghiệm với người thật cho bản demo này",
        "tôi có ghi chép buổi phỏng vấn hôm qua, rút ra các phát hiện chính",
        "soạn câu hỏi để tìm hiểu nhu cầu thật của chủ cửa hàng nhỏ",
        "viết kịch bản cho người điều phối buổi usability test",
        "chúng ta đang giả định người dùng muốn nhắc lịch, làm sao kiểm chứng bằng nghiên cứu",
    ],
}

# Sáu câu định tuyến sai khi đo 2026-12-17 (18/24 đúng); cả sáu rơi vào skill NGOÀI bộ bốn, không câu nào lẫn giữa bốn skill.
# Là số đo ghi ở AUD-TEST-172, không phải kỳ vọng: khi `description` được sửa, cập nhật danh sách này cùng bộ giữ riêng mới.
KNOWN_HELD_OUT_MISSES = {
    ("ui-design", "chỉnh màu nút"),
    ("ui-design", "redesign trang hồ sơ cá nhân cho dễ nhìn"),
    ("ui-design", "sửa khoảng cách giữa các thẻ và cỡ chữ tiêu đề ở màn cài đặt"),
    ("ux-flow", "người dùng mới bỏ ngang giữa chừng ở các bước tạo tài khoản, tìm chỗ vướng"),
    ("ux-flow", "rà các bước từ chọn hàng tới thanh toán xem chỗ nào thừa thao tác"),
    ("ux-research", "cần tuyển mười người để thử nghiệm với người thật cho bản demo này"),
}


def tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).lower()  # chữ Việt dạng NFD (dấu tách rời) không bị cắt vụn
    return [w for w in re.findall(r"[^\W\d_]+", text) if len(w) > 1 and w not in STOP]


def skill_docs() -> dict[str, list[str]]:
    out = {}
    for p in sorted(SKILLS.glob("*/SKILL.md")):
        m = re.search(r"^description:\s*(.*)$", p.read_text(encoding="utf-8"), re.M)
        out[p.parent.name] = tokens(p.parent.name.replace("-", " ") + " " + (m.group(1) if m else ""))
    return out


def tfidf(docs: dict[str, list[str]]) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    df = collections.Counter(w for d in docs.values() for w in set(d))
    idf = {w: math.log((len(docs) + 1) / (c + 0.5)) for w, c in df.items()}
    vecs = {}
    for name, d in docs.items():
        v = {w: (1 + math.log(c)) * idf[w] for w, c in collections.Counter(d).items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs[name] = {w: x / norm for w, x in v.items()}
    return idf, vecs


def ranked(query: str, idf: dict[str, float], vecs: dict[str, dict[str, float]]) -> list[str]:
    q = set(tokens(query))
    return sorted(vecs, key=lambda k: (-sum(idf.get(w, 0.0) * vecs[k].get(w, 0.0) for w in q), k))


class SkillRoutingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.docs = skill_docs()
        self.idf, self.vecs = tfidf(self.docs)

    def test_every_skill_has_prompts(self) -> None:
        missing = sorted(k for k in self.docs if len(PROMPTS.get(k, [])) < 2)
        self.assertEqual(missing, [], "skill thiếu ≥ 2 câu mẫu trong PROMPTS")

    def test_expected_skill_ranks_first(self) -> None:
        misses, total = [], 0
        for skill, prompts in PROMPTS.items():
            if skill not in self.docs:  # skill chưa có trong bản này (vd nhánh cũ) — bỏ qua câu của nó
                continue
            for q in prompts:
                total += 1
                top = ranked(q, self.idf, self.vecs)[:3]
                if top[0] != skill:
                    misses.append(f"{skill}: {q!r} → {top}")
        self.assertGreater(total, 0)
        self.assertGreaterEqual((total - len(misses)) / total, MIN_RANK1, "\n".join(misses))

    def test_tokens_ignore_unicode_form(self) -> None:
        nfc = "kiểm giao diện"
        self.assertEqual(tokens(unicodedata.normalize("NFD", nfc)), tokens(nfc))

    def test_descriptions_do_not_collide(self) -> None:
        names = sorted(self.vecs)
        close = [
            f"{a} ~ {b}: {cos:.2f}"
            for i, a in enumerate(names)
            for b in names[i + 1 :]
            if (cos := sum(x * self.vecs[b].get(w, 0.0) for w, x in self.vecs[a].items())) >= MAX_PAIR_COSINE
        ]
        self.assertEqual(close, [], "hai description quá giống nhau — skill sẽ giành nhau")

    def test_held_out_disjoint_from_tuning_prompts(self) -> None:
        def norm(q: str) -> str:  # so khớp sau chuẩn hóa token
            return " ".join(tokens(q))

        tuned = {norm(q) for qs in PROMPTS.values() for q in qs}
        seen: set[str] = set()
        dup = []
        for skill, qs in HELD_OUT.items():
            for q in qs:
                if norm(q) in tuned or norm(q) in seen:
                    dup.append(f"{skill}: {q!r}")
                seen.add(norm(q))
        self.assertEqual(dup, [], "câu giữ riêng trùng câu tinh chỉnh (hoặc trùng nhau)")
        self.assertEqual(sorted(HELD_OUT), ["factory", "ui-design", "ux-flow", "ux-research"])
        self.assertEqual([k for k, v in HELD_OUT.items() if len(v) < 5], [], "mỗi skill cần ≥ 5 câu giữ riêng")
        self.assertEqual([k for k in HELD_OUT if k not in self.docs], [], "skill thiếu trong .claude/skills")

    def held_out_report(self) -> tuple[list[tuple[str, str, str]], str]:
        """(skill mong đợi, câu, hạng 1) của mọi câu sai và bản báo cáo ma trận nhầm lẫn."""
        confusion: collections.Counter[tuple[str, str]] = collections.Counter()
        wrong: list[tuple[str, str, str]] = []
        total = 0
        for skill, prompts in HELD_OUT.items():
            for q in prompts:
                total += 1
                top = ranked(q, self.idf, self.vecs)[0]
                confusion[(skill, top)] += 1
                if top != skill:
                    wrong.append((skill, q, top))
        rows = [f"  mong đợi {s:<12} → {got:<12}: {n}" for (s, got), n in sorted(confusion.items())]
        lines = [f"đúng {total - len(wrong)}/{total}", "ma trận nhầm lẫn (mong đợi → hạng 1):", *rows, "câu sai:"]
        lines += [f"  {s}: {q!r} → {top}" for s, q, top in wrong]
        return wrong, "\n".join(lines)

    def test_held_out_never_confuses_the_four_skills(self) -> None:
        """T-5707: chỉ thêm skill khi bốn skill giành nhau; không câu nào được rơi sang skill khác trong bộ bốn."""
        wrong, report = self.held_out_report()
        four = set(HELD_OUT)
        crossed = [(s, q, top) for s, q, top in wrong if top in four]
        self.assertEqual(crossed, [], report)
        factory_wrong = [w for w in wrong if w[0] == "factory"]
        self.assertEqual(factory_wrong, [], report)

    def test_held_out_known_misses_are_exactly_the_measured_ones(self) -> None:
        """Ghim số đo 18/24 của 2026-12-17: câu sai nay chỉ rơi vào skill ngoài bộ bốn (khoảng trống ở `description`
        của ui-design, ux-flow, ux-research, ghi ở AUD-TEST-152). Sửa `description` làm danh sách đổi thì test đỏ:
        cập nhật danh sách VÀ dựng bộ giữ riêng mới (bộ này đã dùng để đo, không dùng để tinh chỉnh)."""
        wrong, report = self.held_out_report()
        self.assertEqual({(s, q) for s, q, _ in wrong}, KNOWN_HELD_OUT_MISSES, report)
        self.assertEqual(sum(len(v) for v in HELD_OUT.values()) - len(wrong), 18, report)


if __name__ == "__main__":
    unittest.main()
