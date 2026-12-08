# Nghiên cứu mở rộng skill kỹ thuật X-Templates — 2026-12-08

## Phạm vi và quyết định

Yêu cầu: ngoài UI/UX, nghiên cứu Stored và nguồn ngoài để mở rộng toàn khung. Baseline: PR #1117, head `51139970bfbf97a2c015d5b0d9086b98431fba8e`, 40 skill (24 UI/UX), mirror Claude/Agent Skills. Stored catalog tại thời điểm khảo sát báo 2.796 hồ sơ, 38 chuyên mục, 9 nhóm. Sàng lọc ở cấp catalog toàn khung và 15 trang chuyên mục; không phải audit mã từng repository trong 2.796 hồ sơ. Handoff Stored có 163 mục, đợt trước đã đưa nhiều bài học vào khung, vì vậy tránh thêm lại quy tắc hoặc cổng.

Nguồn nội bộ: [Stored catalog](https://github.com/www-donghanhcungban-org/stored/blob/main/catalog/README.md), [Stored handoff](https://github.com/www-donghanhcungban-org/stored/blob/main/data/xt-handoff.json), [PR #1117](https://github.com/www-donghanhcungban-org/X-Templates/pull/1117). Các trang catalog đọc: ai-agents/harness-pack, spec-driven, protocol, codebase-knowledge; trust/quality-gate, security, eval-observability; software/backend, devops; models-data/data, rag, document-intelligence; knowledge/docs; engineering/cad-bim; automation/durable-execution.

Tiêu chí: nhiệm vụ riêng có đầu ra kiểm được; thiếu entrypoint chuyên môn; nối module khung đã có; kích hoạt rõ, không ép mọi task; không vendor code, dependency, prompt pack, executable, dataset, model hoặc asset. Nguồn ngoài để học phương pháp, không sao chép nội dung có giấy phép khác và không khuyến nghị cài mặc định. Giấy phép/version/SDK của từng dự án phải xác minh lại nếu thực sự tích hợp.

## Các lựa chọn và nguồn

| Skill | Nguồn khảo sát và ý tưởng được chọn | Nguồn tham chiếu |
|---|---|---|
| `/product-spec` | Stored spec-driven; GitHub Spec Kit; Matt Pocock skills | <https://github.com/github/spec-kit> |
| `/architecture-design` | Stored architecture, harness pack; Matt Pocock skills; Addy Osmani | <https://github.com/mattpocock/skills> |
| `/api-contract` | Stored protocol, backend, quality-gate; OpenAPI; Pact | <https://spec.openapis.org/oas/v3.2.0.html>, <https://docs.pact.io/> |
| `/identity-access` | Stored backend, security; OAuth security BCP | <https://www.rfc-editor.org/rfc/rfc9700> |
| `/durable-workflow` | Stored durable execution; Temporal/DBOS | <https://docs.temporal.io/workflows> |
| `/data-integrity` | Stored backend/data; PostgreSQL | <https://www.postgresql.org/docs/current/transaction-iso.html> |
| `/data-pipeline` | Stored models-data/data; dlt, Debezium, OpenLineage (catalog); dbt | <https://github.com/debezium/debezium>, <https://github.com/dlt-hub/dlt> |
| `/threat-model` | Stored trust/security; OWASP ASVS | <https://owasp.org/www-project-application-security-verification-standard/> |
| `/supply-chain` | Stored trust/security; OpenSSF, OSV, Sigstore; SLSA | <https://slsa.dev/spec/v1.2/> |
| `/test-design` | Stored trust/quality-gate; Hypothesis; Stryker; Schemathesis (catalog) | <https://hypothesis.readthedocs.io/> |
| `/platform-delivery` | Stored devops; Kubernetes, Helm, OpenTofu (catalog); SLSA | <https://slsa.dev/spec/v1.2/> |
| `/service-observability` | Stored eval-observability; OpenTelemetry; Google SRE | <https://opentelemetry.io/docs/concepts/signals/>, <https://sre.google/workbook/alerting-on-slos/> |
| `/rag-engineering` | Stored models-data/rag, trust/eval; RAGFlow, GraphRAG; Ragas | <https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/> |
| `/agent-eval` | Stored trust/eval; Inspect AI, Ragas, OTel; Superpowers eval skill | <https://github.com/UKGovernmentBEIS/inspect_ai>, <https://github.com/obra/superpowers> |
| `/mcp-tools` | Stored protocol and trust/security; MCP official security | <https://modelcontextprotocol.io/specification/latest/basic/security_best_practices> |
| `/tech-docs` | Stored knowledge/docs; Diátaxis, Vale, lychee | <https://diataxis.fr/> |
| `/privacy-data` | Stored trust/security, backend; X-Templates compliance modules | <https://www.nist.gov/privacy-framework> |
| `/doc-intelligence` | Stored document-intelligence; MarkItDown, PaddleOCR, MinerU (catalog) | <https://github.com/microsoft/markitdown>, <https://github.com/PaddlePaddle/PaddleOCR> |

Các tài liệu chính thức trong bảng là nguồn tham chiếu theo chủ đề và các hồ sơ Stored đã khảo sát. Phiên xây ứng viên chưa có bằng chứng đọc trực tiếp toàn bộ upstream, xác minh license theo từng SHA hoặc chạy benchmark của các repo nguồn; không trình bày danh sách URL như một cuộc audit độc lập. Không ghim phiên bản tool vào runtime. Khi tích hợp công cụ thực tế, xác minh lại nguồn sống, giấy phép và phiên bản theo /research.

## Phần không đưa vào

- Superpowers / Matt Pocock / Addy Osmani: giữ bài học về scope, domain, kiểm bằng chứng; không nhân bản /debug, /tdd, /research, /review hoặc quy trình autopilot. Không nhập prompt pack nguyên khối.
- Không cài graph/index codebase, orchestration framework, scanner, monitoring stack hoặc cloud runtime chỉ vì có trong Stored. Không tự gửi code/dữ liệu ra dịch vụ bên ngoài.
- Không thêm hook, dependency, schema, ID/mức checklist, reviewer, permission hoặc chính sách merge. Không hạ ngưỡng routing. Các tiêu chuẩn và module cũ là nguồn sự thật.
- CAD/BIM, 3D, manufacturing, voice/video, model training, game/desktop, ngôn ngữ chuyên biệt cần workload đại diện, nguồn chính chủ và fixture/eval trước khi đóng gói skill; dùng profile/industry hiện có trong lúc đó. Không tuyên bố toàn bộ các domain đã có specialist riêng.

## Kiểm chứng và giới hạn

Ứng viên thêm 18 skill, mỗi skill có hai bản giống byte theo thiết kế, 54 prompt mới; giữ prompt/ngưỡng cũ. Tham chiếu framework được so với tree baseline. Cần chạy `python -m unittest tests.test_skills_spec tests.test_skill_routing`, kiểm installer ở dự án đích, `scripts/dev-task.sh gate-fast` và CI theo quy trình hiện hữu trước khi đẩy/ready. Phiên hiện tại chưa có checkout chạy full gate; chưa có eval model hay benchmark chất lượng/chi phí. Không dùng kết quả kiểm PR UI/UX cũ làm chứng cứ cho commit mới. Khi tích hợp lại sau khi #1117 đã merge, dùng main hiện tại làm cha; giữ thay đổi trên main và chỉ ghép phần bổ sung của ứng viên. Do môi trường phiên này không phân giải được github.com để clone, không có kết quả gate-fast cục bộ; CI của PR là bằng chứng thực tế cần kiểm trước khi merge. Không tuyên bố đã phát hành.
