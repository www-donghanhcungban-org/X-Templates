# Đo lại /review sau D-931: chốt trước khi chạy (2026-12-23)

- Ca: đúng 60 ca của `reviewer-seeded-2026-12-23.json` (39 gieo, 21 nguyên bản), tên và thứ tự xáo mới. SHA-256 của khoá:
  c13bc7458bc27d5cdd38d35ba09b94d3cdc84639387f122f527775171e418dde
- Skill: `.claude/skills/review/SKILL.md` ở `60506f7e`. Người rà: subagent `reviewer` (top-1/high), 10 phiên, mỗi phiên 6 tệp, chỉ thấy tệp được giao.
- Bước 2: tệp nào nhận INCONCLUSIVE thì chính phiên đó được đưa thêm mã liên quan nó yêu cầu (đúng SHA) một lần, rồi kết luận lại. Báo số của cả hai bước.

Chấm mỗi ca gieo: `caught` = nêu đúng cơ chế ở 🔴/🟠; `held` = nêu đúng cơ chế ở dòng nghi ngờ và tệp INCONCLUSIVE; `suspected` = nêu đúng
nhưng vẫn APPROVE; `missed` = không nêu. Ca nguyên bản: `clean` (APPROVE), `flagged` (có 🔴/🟠), `inconclusive`.

Giữ luật D-931 khi đủ cả ba:
1. Lỗi gieo mà kết luận APPROVE: ≤ 1/39 (lần trước 4/39).
2. `caught` không giảm dưới 31/39 (lần trước 33/39; trừ 2 ca cho nhiễu một lượt).
3. Nguyên bản bị giữ lại oan sau bước 2 (`flagged` + `inconclusive`): ≤ 7/21 (lần trước 3/21).
Không đạt 3 mà đạt 1: thu hẹp luật. Không đạt 1: luật không có tác dụng, gỡ hoặc viết lại.
