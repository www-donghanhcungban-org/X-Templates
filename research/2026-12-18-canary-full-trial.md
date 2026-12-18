# Thử trọn vòng canary bằng adapter giả

Ngày chạy: **2026-12-18**. Task T-5751 (T-5258 cũ của [PLAN-l4-canary](../docs/autopilot/PLAN-l4-canary-2026-12-03.md));
hợp đồng [SPEC-l4-canary](../docs/specs/SPEC-l4-canary.md), [ADR-0136](../docs/adr/0136-l4-canary-in-fence.md).

> **Giới hạn:** adapter giả, repo tạm, GitHub giả. Chưa có đích production thật. Ghi chú này **không chứng minh gì về
> production**: nó chỉ cho thấy trình tự của khung (`deploy run` → `deploy canary` / `deploy halt` → sổ triển khai →
> khối `autonomy`) chạy đúng hợp đồng khi adapter làm đúng giao ước D-749. Không đụng `docs/ops/DEPLOYS.json` của repo.

## 1. Kết luận

| # | Kịch bản | Kết quả | Đạt |
|---|---|---|---|
| 1 | Số đo đạt cổng SLO (đúng bằng ngưỡng) sau cửa sổ | `promoted`, bản mới phục vụ trọn; trước cửa sổ cổng chỉ `wait` | đạt |
| 2 | p95 vượt ngưỡng | tự quay lui `rolled_back`, `reason: slo_p95`, bản cũ vẫn phục vụ | đạt |
| 3 | Số đo không đọc được (đầu ra không phải JSON) | **không** thăng cấp, quay lui `rolled_back`, `reason: unknown_metrics` | đạt |
| 4a | Kill switch giữa chừng | `halted`, `by: human`, bản cũ là `current` | đạt |
| 4b | Kill switch khi `rollback_prod` hỏng | `halt_failed`, `current: null` + `unknown: true`, vòng bị `blocked` | đạt |

Khối `autonomy` của `scripts/xt_flow.py --json` đọc lại đúng sổ đó: 2 can thiệp (`halted` 1, `halt_failed` 1, đều
`by: human`), 2 lần cổng tự lùi, 1 lần thăng cấp. Khối chỉ tư vấn: số này không đổi `eligible`.

Lần thử không bắt được lỗi nào của mã canary/halt, nhưng điều đó **không** có nghĩa là không có lỗi: rà độc lập sau đó
(D-898, 2026-12-19) tìm thêm hai lỗi 🟠 ngoài các kịch bản trên — `deploy run` theo đường thường sau `halt_failed` không bị
chặn (bản lỗi có thể lên 100 % qua `deploy rollback` kế), và `deploy halt` thoát 2 ngay khi lệnh deploy khác đang giữ khoá
điều phối — cùng đã sửa và có test. Có hai chỗ cần phiên chính xem (mục 5).

## 2. Cách chạy

- Test: `CanaryFullTrialTest.test_full_canary_loop_with_a_fake_adapter` ở
  [`tests/test_deploy_canary.py`](../tests/test_deploy_canary.py). Fixture `CanaryFixture`/`ProductionFixture`: repo git
  tạm, adapter giả `adapter.py` và lệnh canary giả `shift.py`, GitHub giả trả `xt.yaml`, sổ và chữ ký GO của nhánh chính,
  `merge_autonomy: L4`, `canary_percent: 10`, `canary_window_minutes: 30`, ngưỡng `p95_ms 300`, `error_pct 1.5`,
  `min_requests 100`.
- Mỗi bước gọi CLI thật trong tiến trình (`xt.main` qua `run_main`): `xt.py deploy run|canary|halt --env prod`. Cửa sổ
  được "đủ" bằng cách lùi `started` 31 phút rồi công bố sổ lên nhánh chính giả (như `CanaryGateTest.age`).
- Bảng ở mục 3 lấy từ `self.trial` của test, in bằng một script tạm ngoài repo chạy đúng test đó (exit 0,
  `wasSuccessful: true`). Digest rút 12 ký tự đầu. Đính chính (D-898): bản đầu của ghi chú này nói bảng được test kiểm,
  nhưng khi đó test chỉ assert cột `live`; từ 2026-12-19 test assert thêm `Exit`, `canary.state`, `reason`, `by` của từng
  dòng. Cột `current` vẫn chỉ là số in ra, không assert theo từng dòng.

## 3. Các bước đã chạy

Bản A lên production bằng đường cũ trước (chưa khai canary), rồi khai canary. Cột `live` là nội dung adapter giả đang
phục vụ trọn (`live.bin`).

| Kịch bản | Lệnh | Exit | `canary.state` | `reason` | `by` | `current` | `live` |
|---|---|---|---|---|---|---|---|
| 1 | `deploy run --env prod` (bản B) | 0 | `canary` (10%) | – | – | `98dba2c71a2f` (A) | A |
| 1 | `deploy canary --json --env prod` (chưa đủ cửa sổ) | 0 | `canary` | – | – | A | A |
| 1 | `deploy canary --json --env prod` (31 phút, số đo đúng ngưỡng) | 0 | `promoted` (100%) | – | – | `eaa9f7f8d13c` (B) | B |
| 2 | `deploy run --env prod` (bản C) | 0 | `canary` | – | – | B | B |
| 2 | `deploy canary --json --env prod` (`p95_ms: 900`) | 1 | `rolled_back` | `slo_p95` | – | B | B |
| 3 | `deploy run --env prod` (bản D) | 0 | `canary` | – | – | B | B |
| 3 | `deploy canary --json --env prod` (đầu ra "không phải JSON") | 1 | `rolled_back` | `unknown_metrics` | – | B | B |
| 4a | `deploy run --env prod` (bản E) | 0 | `canary` | – | – | B | B |
| 4a | `deploy halt --env prod` | 0 | `halted` | – | `human` | B | B |
| 4b | `deploy run --env prod` (bản F) | 0 | `canary` | – | – | B | B |
| 4b | `deploy halt --env prod` (`rollback_prod` thoát 1) | 1 | `halt_failed` | – | `human` | `null`, `unknown: true` | B |

Dòng cuối của đầu ra từng lệnh (trích):

```text
prod: canary 10% — chưa thăng cấp, quyết bằng `xt.py deploy canary --env prod` (docs/ops/DEPLOYS.json)
{"env": "prod", "decision": "wait", "state": "canary", "reason": null, "metrics": null, "receipt": null}
{"env": "prod", "decision": "promote", "state": "promoted", "reason": null, "metrics": {"requests": 1000, "errors": 15, "p95_ms": 300}, …}
{"env": "prod", "decision": "rollback", "state": "rolled_back", "reason": "slo_p95", "metrics": {"requests": 1000, "errors": 15, "p95_ms": 900}, …}
{"env": "prod", "decision": "rollback", "state": "rolled_back", "reason": "unknown_metrics", "metrics": null, …}
prod: halted (by human) — eaa9f7f8d13c… (docs/ops/DEPLOYS.json)
prod: halt_failed (by human) — chưa xác nhận được bản đang phục vụ (docs/ops/DEPLOYS.json)
```

Sau 4b: `previous` giữ B, `state.json` của vòng có `blocked: true`.

## 4. Trích sổ triển khai và khối `autonomy`

Sự kiện `env: prod` trong `events` theo thứ tự ghi (loại, kết quả/trạng thái, lý do):

```text
receipt deployed · receipt deployed · canary canary · receipt deployed · canary promoted ·
receipt deployed · canary canary · receipt rolled_back · canary rolled_back slo_p95 ·
receipt deployed · canary canary · receipt rolled_back · canary rolled_back unknown_metrics ·
receipt deployed · canary canary · receipt rolled_back · canary halted ·
receipt deployed · canary canary · receipt rollback_failed · canary halt_failed
```

`autonomy.deploy_interventions` (mới, T-5751):

```json
{"window_days": 28, "interventions": 2, "by": {"human": 2, "agent": 0, "unrecorded": 0},
 "states": {"promoted": 1, "gate_rollback": 2, "manual_rollback": 0, "halted": 1, "halt_failed": 1}}
```

Cùng lần đọc: `declared: L4`, `eligible: L0` (repo tạm không có lịch sử Gate), `change_failure_vs_baseline` là `null`
với `window_short` (mọi lần phát hành nằm trong 28 ngày gần nhất, chưa có baseline). Lỗi lọt (`escaped_vs_baseline`,
`escaped_two_weeks`) đọc từ sổ lát như trước; trong lần thử này không có sự cố nên không có số.

## 5. Điều cần phiên chính xem

1. **`halt_failed` tính là một lần phát hành không hỏng ở `change_failure`.** `_releases` giữ biên nhận
   `rollback_failed` của 4b; `change_failure` chỉ đếm `result == "rolled_back"` là hỏng, nên dãy phát hành của lần thử là
   `deployed, deployed, rolled_back ×3, rollback_failed` và lần halt hỏng vào mẫu số như một lần đạt. Tái hiện: chạy test
   trên, gọi `xt_flow._releases` trên `events` của `prod`. Có tính `rollback_failed` là hỏng hay không là quyết định ngữ
   nghĩa; task này không đổi.
2. **`deploy rollback` lùi canary không ghi người bấm.** Đính chính (D-898): bản đầu ghi `rollback_events` chép `by` của
   canary "luôn `null`" — sai: sau `halt_failed` object canary đã có `by` của lần halt, nên lần lùi tay chép lại `human`/
   `agent` của người khác. Đã sửa: lần lùi tay luôn ghi `by: null`, vào `deploy_interventions.by.unrecorded`. SPEC §2.5
   chỉ đòi `by` cho `halt`.
3. Bảng exit của SPEC §2.2 ghi `deploy run` "0 `promoted`", còn §2.3 bước 4 (và mã) là 0 khi đã vào `canary`, chưa thăng
   cấp. Lần thử đo được exit 0 ở trạng thái `canary`. Đây là lệch giữa hai đoạn của SPEC, không phải lỗi mã.

## 6. Lệnh kiểm

- `python3 -m unittest tests.test_flow tests.test_deploy_canary`
- `python3 -m mypy --strict --python-version 3.13 scripts/xt_flow.py`
- `python3 -m ruff check` và `ruff format --check` trên ba tệp Python đã sửa
- `python3 scripts/xt.py validate`, `python3 scripts/xt.py changelog-check`, `python3 scripts/check-links.py`
