# X-Templates — Quy trình agent tự chủ theo 5 bước

**Ngày nghiên cứu:** 07/12/2026, múi giờ Việt Nam.
**Trạng thái:** đề xuất nghiên cứu trong PR nháp; các thay đổi runtime, skill, cổng kiểm và quyền được mô tả bên dưới chưa được triển khai. Tài liệu này không thay thế chính sách vận hành đang có.
**Snapshot mã nguồn:** `www-donghanhcungban-org/X-Templates`, commit `5e3e54a7388a311f4c4d0076fdf160d07bdf98f1`.
**Kế thừa:** [nghiên cứu review đã có trong repo](2026-11-30-review-optimization.md) và các phân tích hợp nhất ngày 07/12/2026. Bản này chứa đầy đủ quy trình, roadmap và tiêu chí nghiệm thu mới; các nhãn PR-0…PR-5 được định nghĩa tại mục 12. Phần trình bày vòng đời dùng đúng 5 bước người dùng yêu cầu, giữ các thay đổi giảm chi phí đã có căn cứ.

## 1. Quyết định đề xuất

Dùng đúng hành trình:

1. **Chốt ý tưởng.**
2. **Agent tự nghiên cứu sâu, quyết định và thực thi đến MVP.**
3. **Chốt sửa đổi sau khi thử MVP.**
4. **Agent nghiên cứu bổ sung và thực thi đến bản hoàn thiện.**
5. **Hướng dẫn triển khai hoặc tự triển khai đến kết quả thực tế.**

Người dùng quyết định **mục tiêu sản phẩm và thay đổi có ý nghĩa**. Agent quyết định **cách đạt mục tiêu**, gồm nghiên cứu, lựa chọn kỹ thuật, chia việc, phân công, viết và sửa kế hoạch, thực thi, kiểm thử, xử lý lỗi, review cần thiết và giao hàng trong quyền đã có.

Hai mốc tham gia của người dùng là bước 1 và bước 3 trên đường đi bình thường. Đây là hai quyết định sản phẩm, không phải hai biểu mẫu phải ký lại nếu chỉ thị hiện có đã rõ. Việc tự deploy có thể được giao từ một trong hai mốc; đến bước 5 không cần xin lại cùng quyền.

**Một đầu mối điều phối xuyên suốt; các skill là công cụ nội bộ; bằng chứng xác định lúc chuyển bước.** Giữ ba stage kỹ thuật hiện có, suy ra góc nhìn năm bước từ trạng thái và quyết định sản phẩm. Không tạo thêm bộ trạng thái năm bước để duy trì song song với STAGE.

Mức chất lượng cần giữ là: đúng mục tiêu, luồng sử dụng chạy thật, không mất kiểm soát quan trọng, bằng chứng đúng phiên bản và giao hàng đúng quyền. Giảm chi phí bằng cách bỏ kiểm lặp và thủ tục thừa. Chưa có dữ liệu chứng minh chất lượng sẽ tuyệt đối không đổi hoặc một tỷ lệ tiết kiệm cụ thể.

## 2. Nghiên cứu mới làm thay đổi thiết kế như thế nào?

### 2.1 Tự chủ theo kết quả giúp agent có không gian tìm giải pháp

DORA mô tả đội hiệu quả được thay đổi stories, specifications và công nghệ để đạt kết quả kinh doanh đã thống nhất. Chuyển nguyên tắc này sang agent là **suy luận thiết kế**, cần kiểm chứng riêng: nên giao kết quả và giới hạn, cho agent tự sửa kế hoạch kỹ thuật khi có bằng chứng tốt hơn. Không yêu cầu người dùng duyệt lại từng SPEC hay lựa chọn thư viện. [E3]

### 2.2 Có thể bỏ các vòng đánh giá cố định, nhưng cần đo trên model và công việc thật

Nghiên cứu harness của Anthropic tháng 03/2026 đã bỏ cấu trúc sprint và đánh giá từng sprint khi model mạnh hơn; vẫn giữ đánh giá độc lập ở phần vượt khả năng làm đáng tin cậy của generator. Thử nghiệm vẫn có các vòng sửa sau QA. Điều này hỗ trợ bỏ reviewer theo lịch cố định, không chứng minh rằng mọi công việc chỉ cần một lượt kiểm. Cũng không nên sao chép mục tiêu mở rộng tính năng/AI trong planner của thử nghiệm vào MVP có giới hạn của chúng ta. [E1]

### 2.3 Tự chủ dài hạn cần trạng thái tiếp tục được và kiểm sản phẩm thật

Nghiên cứu harness dài hạn trước đó ghi nhận việc agent làm quá rộng trong một phiên, để trạng thái dở dang hoặc kết luận hoàn tất sớm. Tiến độ nhỏ, Git, trạng thái bàn giao và công cụ kiểm đường dùng thực giúp phiên sau tiếp tục đúng. Với X-Templates, tận dụng loop, PLAN, PROGRESS, Git và receipt hiện có; không thêm một bộ nhật ký mới. [E2]

### 2.4 Hai mốc xác nhận không giới hạn việc thu nhận thông tin

DORA nhấn mạnh phản hồi và việc giải quyết vấn đề thật của người dùng. Agent vẫn được đọc feedback, tài liệu và telemetry đã được phép trong suốt quá trình. Test xanh chứng minh hành vi kỹ thuật được kiểm, chưa chứng minh nhu cầu thị trường. Bước 3 giúp chỉnh hướng trước khi đầu tư hoàn thiện. [E4]

### 2.5 Triển khai phải kết thúc ở bằng chứng tại đích

DORA khuyến nghị dùng cùng artifact đã kiểm và quy trình triển khai nhất quán qua môi trường; Google SRE yêu cầu canary có số đo đại diện và đủ dữ liệu. Áp dụng vào đây: dùng pipeline hiện có, kiểm bản thực tế tại đích, và chỉ chọn canary khi dự án có điều kiện đánh giá có ý nghĩa. [E5][E6]

Các nguồn trên hỗ trợ từng thành phần. Chúng không phải bằng chứng thử nghiệm trực tiếp cho toàn bộ quy trình X-Templates này.

## 3. Quyền tự quyết của agent

| Tự quyết trong mục tiêu và quyền đã giao | Đưa người dùng vào lại khi có quyết định thực sự mới |
|---|---|
| Chọn nguồn nghiên cứu, đối chiếu giải pháp, làm thử nghiệm nhỏ | Dữ kiện mới cho thấy mục tiêu không khả thi trong giới hạn hiện có |
| Chọn stack phù hợp; với repo có sẵn, xét lợi ích và chi phí trước khi thay | Đổi người dùng mục tiêu, kết quả nghiệp vụ chính hoặc ranh giới dữ liệu |
| Viết/sửa PLAN, SPEC kỹ thuật, ADR cần thiết; thay thứ tự công việc | Hai cách hiểu còn lại dẫn tới hai sản phẩm khác nhau |
| Giao việc độc lập cho subagent; thay phương pháp khi hướng cũ không hiệu quả | Cần tăng chi tiêu hoặc tạo cam kết ngoài ngân sách/quyền đã giao |
| Viết code, test, debug, sửa CI, xử lý conflict, chia PR và tiếp tục skill | Cần tài khoản, môi trường hoặc quyền thực sự chưa có |
| Chọn phạm vi review theo rủi ro; sửa finding có căn cứ | Hợp đồng riêng còn yêu cầu quyết định của người giữ thẩm quyền |
| Dùng quyền deploy, rollback và công cụ đã được cấp đúng phạm vi | Quyền bị thu hồi, hoặc hành động sắp làm vượt đích/tác động được phép |

Một việc mới phát hiện là cần thiết để hoàn thành kết quả đã giao vẫn nằm trong công việc của agent. Không cần xin mở scope cho từng bước kỹ thuật. Một mục tiêu sản phẩm độc lập, chi phí mới ngoài giới hạn hoặc thay đổi đối tượng sử dụng cần được chốt rõ.

Trước khi hỏi, agent phải tự nghiên cứu phần có thể làm, đưa lựa chọn cụ thể và khuyến nghị. Không chuyển câu hỏi “nên làm gì tiếp?” về người dùng khi còn đủ thông tin để quyết định.

Lỗi test, task khó, merge conflict, hết một phiên context hoặc chuyển tên skill không tự tạo điểm dừng xin phép. Nếu host hỗ trợ tiếp tục, agent lưu trạng thái và tiếp tục. Nếu host thực sự dừng hoặc không có worker thường trực, phải bàn giao trạng thái trung thực; prompt không tạo ra khả năng chạy nền vô thời hạn.

## 4. Bước 1 — Chốt ý tưởng bằng một bản giao việc ngắn

### Việc agent làm trước khi chốt

Đọc ý tưởng và tài liệu đã có, xem repo nếu có, kiểm nhanh những giả định có thể làm dự án sai hướng ngay từ đầu. Đề xuất cách hiểu tốt nhất và giới hạn MVP. Chỉ hỏi các thông tin chưa biết có ảnh hưởng lớn đến sản phẩm.

Tận dụng PROJECT và các quyết định hiện có. Không yêu cầu người dùng điền lại thông tin, chọn framework, duyệt kiến trúc hoặc duyệt danh sách task.

### Nội dung tối thiểu cần rõ

| Nội dung | Ví dụ câu trả lời đủ dùng |
|---|---|
| Ai dùng, cần giải quyết việc gì | Nhân viên studio cần quản lý đặt lịch mà không trùng giờ |
| MVP phải chứng minh kết quả nào | Tạo lịch hẹn, xem lịch, ngăn đặt trùng; mở lại vẫn còn dữ liệu |
| Giới hạn sản phẩm | Chưa làm thanh toán, đa chi nhánh hoặc marketing tự động |
| Ràng buộc đã biết | Dùng repo/stack hiện có nếu phù hợp; ngôn ngữ, dữ liệu, thiết bị mục tiêu |
| Nguồn lực và quyền hiện có | Dùng ngân sách, tài khoản và hạ tầng đã cấp; tổng hợp phần còn thiếu nếu ảnh hưởng việc tiếp theo |
| Cách giao hàng | Hướng dẫn deploy hoặc tự deploy vào đích đã giao quyền |
| Điểm người dùng quay lại | Xem MVP và chốt sửa đổi ở bước 3 |

Không phải mọi trường đều cần một câu hỏi. Agent có thể ghi giả định hợp lý cho lựa chọn dễ đổi và tiếp tục. Nếu chỉ thị của người dùng đã đủ các quyết định sản phẩm thì coi bước 1 đã hoàn tất.

**Đầu ra:** mục tiêu đủ rõ để xây và nghiệm thu; những giới hạn có ý nghĩa đã xác định; agent được tự chọn phương pháp. PLAN chi tiết do agent lập trong bước 2.

**Thiết lập quyền:** dùng lại quyền đang có. Nếu thiếu quyền kỹ thuật cần cho toàn hành trình, trình một gói thiết lập cụ thể ở bước 1 hoặc ghép với bước 3. Không biến toàn bộ inventory của admin-plan thành điều kiện bắt đầu.

## 5. Bước 2 — Nghiên cứu sâu và tự làm đến MVP

### 5.1 Nghiên cứu gắn với quyết định

Mỗi nhánh nghiên cứu cần trả lời một điều chưa biết có thể làm chọn sai hướng. Độ sâu đi theo **ảnh hưởng, mức chưa chắc chắn và độ khó đảo**.

Vòng làm việc nội bộ:

1. Xác định câu hỏi ảnh hưởng tới quyết định tiếp theo.
2. Tìm bằng chứng có sức phân biệt: mã hiện có, tài liệu gốc, dữ kiện người dùng đã có, một phép đo hoặc thử nghiệm nhỏ.
3. So các phương án khả thi theo mục tiêu, độ phức tạp, chi phí vận hành và khả năng đổi về sau.
4. Chọn phương án, ghi lý do một lần ở nơi phù hợp.
5. Thực thi một phần có thể kiểm; cập nhật quyết định khi có dữ kiện mới.

Nghiên cứu đủ sâu khi đã giảm những bất định quan trọng cho quyết định sắp làm, giải thích được lựa chọn và xác định được cách kiểm. Không phải đọc đủ một số bài, viết đủ số trang hoặc gọi đủ số chuyên gia.

Không bắt nghiên cứu thị trường, bảo mật, kiến trúc, UI và tăng trưởng thành năm báo cáo riêng cho mọi sản phẩm. Với một nút giao diện dễ đổi, thử trực tiếp có thể tốt hơn nghiên cứu dài. Với mô hình quyền hoặc dữ liệu cần giữ, phải làm rõ trước khi xây các phần phụ thuộc.

Các nhận định thay đổi theo thời gian cần nguồn và ngày kiểm. Tách dữ kiện đã xác minh, giả định, kết luận từ thử nghiệm và lựa chọn của agent.

### 5.2 Tự tổ chức công việc

Một coordinator giữ mục tiêu và tiến độ. Tách agent khi công việc độc lập có thể giúp giảm thời gian hoặc cải thiện chất lượng, hoặc khi cần kiểm chứng độc lập. Không mặc định chạy một chuỗi researcher → architect → designer → implementer → reviewer → reviewer-alt cho mỗi task.

Trong repo hiện có, dùng đúng đường nhẹ: sửa trực tiếp đủ điều kiện, PLAN ngắn, autopilot hoặc factory. Năm bước là trải nghiệm toàn sản phẩm; không biến mỗi sửa lỗi thành một vòng factory đầy đủ.

Agent tự quyết thứ tự và cách chia việc. Ưu tiên hoàn thành luồng người dùng từ đầu đến cuối trước, để kiểm giả định sớm. Giữ một người sở hữu mỗi vùng chỉnh sửa, phân công song song khi thực sự độc lập. Chờ CI và thời gian cửa sổ bằng máy khi có thể, không dùng vòng hội thoại LLM chỉ để hỏi trạng thái.

### 5.3 Hợp đồng nghiệm thu đủ chặt nhưng cho phép đổi cách làm

Giữ kết quả người dùng cần và các ràng buộc. Agent được đổi layout, thư viện, cấu trúc code, task và cách chia chức năng để đạt kết quả ấy tốt hơn.

Acceptance quan trọng được chuẩn bị độc lập trước implementation theo cơ chế hiện có. Không cho implementer sửa expectation chỉ để code hiện tại được xanh. Khi yêu cầu thay đổi thực sự, dùng amendment có nguồn và kiểm độc lập.

Không cần một tài liệu cho mỗi vai. PROJECT/SPEC chứa phạm vi; PLAN chứa việc; DECISIONS/ADR chứa lựa chọn đáng lưu; bằng chứng kiểm thử nằm ở receipt/report hiện có.

### 5.4 Điều kiện hoàn tất MVP

MVP sẵn sàng bước 3 khi:

- Luồng nghiệp vụ chính chạy hết trên ứng dụng thực tế.
- Những yêu cầu đã cam kết được kiểm; persistence qua phiên mới và ca từ chối được kiểm khi liên quan.
- Nút, form, API và dữ liệu cốt lõi không chỉ là mock hoặc stub mà chưa khai rõ.
- Bản thử gắn với đúng SHA/content/artifact, có cách mở và thử cụ thể.
- Các lỗi chặn việc dùng thử đã sửa; giới hạn cố ý còn lại được công bố ngắn gọn.
- Có bằng chứng kiểm đường dùng, không chỉ ảnh hoặc log build xanh.

X-Templates factory hiện đã có phần lớn tiêu chí này, gồm acceptance độc lập, dev receipt và fallback bundle. Khi người dùng muốn xem MVP trước, skill yêu cầu dừng ở bản thử dù agent có quyền duyệt stage. Giữ hành vi này. [R1][R4]

Đạt MVP thì đưa bản thử cho người dùng. Agent không tự thêm billing, dashboard, AI hoặc growth để kéo dài bước 2 nếu chúng chưa cần cho mục tiêu đã giao.

## 6. Bước 3 — Chốt sửa đổi trên đúng bản MVP

### Người dùng nhận gì?

Một gói ngắn, có thể xem ngay:

- URL hoặc bản chạy được.
- Một vài thao tác thử luồng cốt lõi.
- Phiên bản đã thử và phần đã có bằng chứng.
- Giới hạn còn lại, giả định sản phẩm chưa được xác nhận.
- Đề xuất sửa đổi quan trọng nếu agent có căn cứ.

Người dùng phản hồi về sản phẩm; agent tự chuyển phản hồi thành tiêu chí và công việc.

### Xử lý feedback

| Feedback | Agent xử lý |
|---|---|
| Lỗi so với mục tiêu đã chốt | Sửa trong phạm vi cũ; nếu MVP chưa đạt thì reopen, kiểm và trình lại |
| Yêu cầu sửa rõ, vẫn phục vụ mục tiêu và trong quyền/ngân sách | Ghi cách hiểu ngắn, cập nhật tiêu chí, tự thực hiện; không xin xác nhận lại cùng chỉ thị |
| Thêm mục tiêu hoặc đổi hành vi nghiệp vụ có ý nghĩa | Chốt amendment rõ với người dùng trước khi đổi mục tiêu |
| Dữ kiện cho thấy ý tưởng gốc sai | Điều chỉnh mục tiêu và làm vòng MVP phù hợp trước khi harden |
| Chưa có phản hồi tại điểm người dùng yêu cầu được thử | Giữ checkpoint; không tự ghi là người dùng đã chấp thuận |

### Giữ riêng ba sự thật

- MVP H1 đã đáp ứng phạm vi R1.
- Người dùng dựa trên H1 để chốt thay đổi thành R2.
- Bản hoàn thiện H2 sẽ phải được kiểm theo R2.

Approval H1/R1 không chứng minh R2 đã hoàn thành.

**Thứ tự tương thích với runtime hiện tại:**

1. Ghi quyết định mới liên kết đúng bản MVP đã trình và sửa đổi được giao.
2. Khi R1 đã đạt, đóng milestone kỹ thuật của bản MVP còn nguyên; agent được ủy quyền vẫn ghi actor là agent.
3. Sau đó cập nhật PROJECT/SPEC và liên kết revision mới.
4. Dùng instance độc lập để cập nhật acceptance cho phần thay đổi qua `acceptance amend`.
5. Agent lập PLAN và thực hiện bước 4.

Nếu đổi PROJECT/SPEC trước khi duyệt bản đã trình, submission có thể stale. DECISIONS là metadata được loại khỏi một số kiểm thay đổi của submission; điều này cho phép ghi quyết định, không cho phép lén thay hợp đồng trong approval cũ. Nếu MVP cũ chưa đạt R1, phải sửa và trình lại, không dùng amendment để hợp thức hóa lỗi. [R2][R4]

## 7. Bước 4 — Nghiên cứu bổ sung và hoàn thiện sản phẩm

### 7.1 Nghiên cứu phần bị ảnh hưởng

Nghiên cứu lại các quyết định mà feedback hoặc yêu cầu vận hành làm thay đổi: mô hình dữ liệu, quyền, tích hợp, cách sử dụng, hiệu năng, triển khai. Giữ các kết luận còn đúng. Không tự bắt đầu lại toàn bộ lựa chọn thị trường/stack/kiến trúc.

Agent tiếp tục tự chọn thứ tự, giải pháp và cách chia PR; tự sửa đến khi đạt tiêu chí. Không tạo một checkpoint người dùng mới chỉ vì chuyển từ autopilot sang complete.

### 7.2 Hoàn thiện theo quy mô sản phẩm

Phần bắt buộc gồm các sửa đổi đã chốt và các điều kiện để giao sản phẩm đúng cam kết: độ đúng nghiệp vụ, quyền và dữ liệu, xử lý lỗi, UX của luồng chính, hiệu năng đủ mục tiêu, triển khai lặp lại được và vận hành/rollback phù hợp.

Một website đơn giản không cần bị ép thành kiến trúc SaaS đa tenant. Một hệ thống có dữ liệu thật cũng không được gọi là “MVP” để bỏ điều kiện an toàn cần thiết. Quy mô và bằng chứng thực tế quyết định các gate áp dụng.

**Tiêu chí dừng:** bản ứng viên đáp ứng R2, các nghĩa vụ bắt buộc đã đóng, các kiểm áp dụng đạt, và có đường giao hàng kiểm được. “Hoàn thiện” nghĩa là đủ cho lần phát hành đã giao; tối ưu hoặc tính năng mới không cần thiết đi vào chu kỳ sau.

### 7.3 Bỏ tối ưu bắt buộc khi mục tiêu đã đạt

Runtime stage 3 hiện đòi `perf` PASS, không đòi một diff tối ưu hoặc một trial cải thiện. Trong khi đó flow/factory đang thiên về yêu cầu measure-baseline rồi optimize. [R2][R3]

Đề xuất thay routing:

- Đo hoặc đọc bằng chứng hiệu năng còn hiệu lực.
- Đã đạt mục tiêu: ghi kết quả và hoàn thành milestone kỹ thuật, có thể không sửa code.
- Chưa đạt: agent tự tìm nguyên nhân, chọn thử nghiệm và sửa đúng phần cần.
- Bằng chứng thiếu hoặc N/A không tự thành PASS.

Cách này giữ gate thật, giảm công việc không cần thiết và không cần viết lại stage machine. Runtime cũng đã cho phép phát hành từ stage 2; thời điểm phát hành vẫn phải phù hợp delivery policy và các gate áp dụng. Không dùng khả năng đó để tự bỏ nghĩa vụ hoàn thành chu kỳ.

## 8. Bước 5 — Giao hàng có hướng dẫn hoặc tự triển khai

### 8.1 Hai đầu ra khác nhau

| Chế độ đã thống nhất | Đầu ra đủ để báo hoàn tất |
|---|---|
| Hướng dẫn triển khai | Mã/artifact đúng bản, chạy lại được; hướng dẫn đúng đích; biến môi trường cần thiết; bước kiểm tra và quay lui; các việc còn cần quyền được chỉ rõ |
| Tự triển khai | Bản đúng đã chạy tại đích được cấp quyền; pipeline hoàn tất; smoke/luồng nghiệp vụ tại đích đạt; có receipt và trạng thái vận hành đúng |

Nếu nhiệm vụ nhận là tự deploy mà còn thiếu quyền, báo “sản phẩm hoàn tất, triển khai chờ X”. Không âm thầm đổi tiêu chí thành bàn giao tài liệu rồi tính nhiệm vụ đã triển khai xong.

### 8.2 Hướng dẫn triển khai phải dùng được

Chuẩn bị lệnh và cấu hình đúng môi trường, tên secret cần cấp, dữ liệu/migration nếu có, cách kiểm hoạt động, cách rollback và cách xác định phiên bản. Thử phần có thể thử trên checkout sạch.

Không có remote thì dùng bundle verify → clone → so SHA → kiểm phần được bàn giao. `rollout-drill` là diễn tập, hiện trả `deployed_to_target: false`; nó không phải biên nhận production. [R1][R7]

Bundle giải quyết giao mã, **không giải quyết quyền stage hoặc release**. Xem giới hạn runtime ở mục 10.

### 8.3 Tự deploy đến trạng thái cuối

Dùng pipeline và adapter hiện có:

1. Chọn ứng viên đã kiểm và quyền hiệu lực.
2. Triển khai đúng artifact vào đúng môi trường.
3. Kiểm smoke, digest và luồng phù hợp tại đích.
4. Nếu cấu hình canary: chờ bằng máy, đọc số đo, promote hoặc rollback.
5. Xác minh kết quả cuối, ghi receipt và kiểm vận hành.

X-Templates đã kiểm remote grant, adapter/config, quan hệ HEAD với main, dev receipt, promotion và signoff. Quyền ký và quyền deploy là hai quyền khác nhau. [R5][R6][R9]

**Khoảng trống cụ thể:** `deploy run` có thể kết thúc ở canary. Spec nói framework không tự gọi định kỳ `deploy canary`; pipeline/steward của dự án phải gọi tiếp. Cần nối phần điều khiển này vào pipeline hiện có, có resume và một writer cho mỗi môi trường. Exit 0 khi vừa vào canary chưa phải phát hành hoàn tất. [R8]

Canary chỉ dùng nếu adapter, lưu lượng và số đo phù hợp. Đích không khai canary giữ cơ chế triển khai trực tiếp được phép với smoke/digest/rollback. Không vô hiệu cấu hình canary đã có chỉ để bỏ một bước. Khi rollback, phải kiểm bản phục hồi; nếu chưa biết trạng thái thì báo chưa biết.

## 9. Review và review-alt tối thiểu trong cả hành trình

Giữ các thành phần của kế hoạch trước và áp vào bước 2/4:

| Tình huống | Cách xử lý đề xuất |
|---|---|
| Status, chờ CI, render báo cáo | Máy đọc nguồn và trả trạng thái; không gọi reviewer |
| Thay đổi được phép đi đường nhẹ | Dùng quyết định chung và kiểm phù hợp; không thêm chuỗi ceremony |
| Review độc lập cần thiết | Một owner điều phối, instance thực sự độc lập với tác giả |
| Bản sửa sau finding | Kiểm phần thay đổi và tác động liên quan; không đọc lại toàn sản phẩm nếu bằng chứng còn đủ |
| Nghiệm thu MVP | Kiểm ứng dụng chạy thật theo hợp đồng, không chỉ đọc diff |
| Hoàn thiện sau feedback | Kiểm amendment, readiness và phạm vi chưa được bằng chứng trước phủ |
| Vùng khó hoặc có ảnh hưởng lớn | Dùng profile/chuyên môn mạnh hơn hoặc kiểm độc lập bổ sung có mục đích |
| Advice về phong cách/tái cấu trúc tùy chọn | Không tự sinh nợ bắt buộc mới |

Không bắt `reviewer-alt` chạy ở mọi PR, mọi milestone hoặc chỉ vì tác giả dùng model mạnh. Có thể giữ tên alt như profile tương thích nếu host cố định effort; đổi tên agent tự nó không giảm số lần gọi.

High mặc định cho phạm vi phù hợp là **thử nghiệm cần đo**; không có chứng cứ rằng nó tương đương xhigh trên mọi nhiệm vụ. Tách lợi ích do bỏ lượt trùng khỏi lợi ích do đổi effort.

Giữ các ranh giới:

- Code/hook/policy/runtime có hiệu lực trước merge cần kiểm đúng lúc; không dồn mọi kiểm về cuối sản phẩm.
- Cùng một người tìm finding không tự đóng vai verifier độc lập khi cần xác minh riêng.
- Clean review không tự chứng minh toàn bộ audit SEC/ARCH/TEST đã đủ.
- Scope mới, artifact mới hoặc bằng chứng thay đổi có thể làm kết quả cũ hết hiệu lực.
- Giữ nghĩa vụ debt cũ; chỉ phân loại/chuyển advice có căn cứ, không xóa hàng loạt.
- `verify --all`, chữ ký, grant và kiểm tại đích không bị bỏ vì một kết quả test cục bộ xanh.

Một gói bằng chứng có thể phục vụ nhiều gate khi phạm vi và phiên bản khớp; mỗi nghĩa vụ còn thiếu vẫn phải hiện rõ.

## 10. Những gì X-Templates đã có và khoảng trống thật

| Thành phần | Hiện trạng tại snapshot | Thay đổi cần thiết |
|---|---|---|
| Điều phối từ ý tưởng đến MVP/hoàn thiện/release | Factory và các skill đã có | Trình bày 5 bước, giữ quyền chọn phương pháp, tự nối skill trong nhiệm vụ |
| PLAN kỹ thuật | Autopilot/complete đã tự duyệt qua loop decide | Gỡ hướng dẫn mâu thuẫn khiến hỏi lại người dùng |
| Stage | Ba stage, submission và history | Suy ra user_step; liên kết scope/checkpoint; không tạo ledger song song |
| Acceptance | Lock, amend và lịch sử previous đã có | Gắn revision/nguồn feedback và provenance cần thiết; giữ instance độc lập thật |
| Duyệt stage bằng agent | Local + remote policy; max mặc định 1 | Thiết lập đúng phạm vi cần dùng; không tự nâng local để vượt gate |
| Stage 2/3 | Cần candidate trên remote main, bằng chứng và digest; stage 3 thêm perf | Tự làm các kiểm; đổi routing perf khi mục tiêu đã đạt |
| Retry chuyển stage | Chưa có request-id idempotent; SHA đơn lẻ chưa đủ | Expected cycle/stage/revision và request-id dưới lock |
| Ký release | Quyền riêng, mặc định scale S; scale cao có điều kiện bổ sung | Tổng hợp quyền đúng scale, giữ nhãn simulated và điều kiện thật |
| Deploy | Adapter, receipt, quyền, canary/rollback đã có | Nối controller của pipeline đến trạng thái cuối |
| Metrics | Slice/history/flow đã có nhiều dữ liệu | Đo toàn nhiệm vụ và coverage usage, không dựng hệ telemetry mới |

Nguồn: factory, stage, flow, acceptance, scale và deployment. [R1–R9]

### 10.1 Những giới hạn phải nói đúng

**Hai checkpoint sản phẩm:** một ghi chú “user approved”, tên actor hoặc D-NNN do agent tự ghi chưa phải bằng chứng consent được máy xác thực. Bản triển khai đầu phải phân biệt quy ước orchestration với checkpoint được bảo vệ. Nếu cần chặn bằng máy, dùng nguồn xác nhận tin cậy từ UI/harness hoặc đường người dùng hiện có; version schema và reader tương thích.

**Tự duyệt stage:** quyền agent phải có hiệu lực ở cả local và nhánh mặc định mới đọc từ remote; stage 2/3 còn có điều kiện candidate và bằng chứng. `stage init --adopt` hiện vẫn human-only. Các khóa mở rộng quyền thuộc hard gate; không giải quyết bằng lời ghi “tự chủ” hoặc đổi cờ ở worktree. Dùng một gói setup cụ thể ở bước 1/3 và dùng lại về sau. [R2]

**Không có remote:** agent không tự approve stage 1 bằng runtime hiện tại; stage 2 PLAN bị chặn nếu stage 1 chưa được duyệt hợp lệ. Người thực sự duyệt stage 1 có thể mở đường harden, nhưng agent tự duyệt stage 2/3 và ký vẫn cần remote authority. Phương án nhỏ nhất cho hành trình tự chủ đầy đủ là thiết lập remote/policy phù hợp trong lượt setup đã chốt. Nếu muốn hỗ trợ đầy đủ offline/local trust, đó là thay đổi authority riêng, chưa nằm trong gói tối giản đầu tiên. Không trình bundle fallback như cách vượt giới hạn này.

**Giới hạn chi phí/hạ tầng:** deploy grant hiện chỉ kiểm `env`; thêm `max_usd`, region hoặc domain không tự thực thi giới hạn tương ứng vì caller chưa gửi các giá trị đó. Muốn ràng buộc phải dựa vào provider/adapter thực sự kiểm được, hoặc sửa binding với thao tác thật. [R6]

**Ký máy:** cơ chế scale hiện ghi MÁY MÔ PHỎNG và `promotion.simulated` cho ký máy; không biến thành người dùng thật đã nghiệm thu. Scale L có cửa sổ lỗi 14 ngày và các điều kiện bổ sung. Không bật trần cao nhất cho mọi dự án để giảm câu hỏi. [R9]

### 10.2 Resume không được duyệt nhầm milestone

Đề xuất dùng khóa thao tác gồm:

`cycle + stage + submitted_sha + scope_revision + operation + request_id`

Cùng request, cùng payload đã ghi: trả lại kết quả trước. Cùng request, payload khác: từ chối. Cycle/stage/revision thay đổi: đọc lại flow và quyết định mới.

Đây là thay đổi API đề xuất. Các cờ như `--expect-cycle`, `--expect-stage`, `--request-id` chưa có; phải cập nhật CLI, schema/reader và guard cùng nhau. Kiểm và ghi dưới lock hiện có, lưu trong STAGE history. Không gọi hàm nội bộ để tránh guard.

SHA đơn lẻ chưa đủ: hai stage có thể trình cùng SHA, nên retry approval cũ không được tác động vào stage kế tiếp. Local lock cũng không tự bảo đảm exactly-once nhiều host; deployment cần một owner thực sự theo môi trường.

## 11. Lưu thông tin một lần và tiếp tục được qua nhiều phiên

| Sự thật | Nơi giữ |
|---|---|
| Mục tiêu, giới hạn, acceptance criteria | PROJECT/SPEC |
| Việc cần làm và trạng thái thực thi | PLAN và loop hiện có |
| Lựa chọn quan trọng, sửa đổi của người dùng | DECISIONS; ADR khi đủ mức quan trọng |
| Bản trình và chuyển milestone | STAGE history |
| Hợp đồng nghiệm thu và amendment | ACCEPTANCE ledger |
| Review/audit và phần chưa được phủ | Ledger/receipt tương ứng |
| Artifact, deployment, rollback | Sổ và biên nhận release/deploy hiện có |
| Usage, thời gian, execution liên quan | Slice/history/runner records hiện có |

Metadata mới chỉ nên là liên kết có phiên bản: revision, scope_ref, product_decision_ref, based_on_submission, request_id và nguồn ghi nhận. Không sao chép toàn bộ scope vào mọi ledger.

Ở đầu phiên, agent đọc một bản trạng thái gọn: mục tiêu/revision đang làm, bản code, việc đã chứng minh, nghĩa vụ còn thiếu, quyền hiệu lực và hành động kế tiếp. Full report dành cho lúc cần phân tích lịch sử.

Ngân sách tính cả nhiệm vụ, mọi agent con, retry và lượt lỗi/hủy. Không reset budget bằng cách đổi phiên hoặc mở wave. Không dùng elapsed của workflow làm tổng runner minutes; không dùng giá API để suy ra hóa đơn của gói thuê bao. Thiếu usage ghi unknown/null.

## 12. Kế hoạch triển khai hợp nhất

Giữ nhãn PR-0…PR-5 của kế hoạch trước. Bổ sung **hai hạng mục có hành vi riêng**: PR-A cho checkpoint/revision/resume và PR-B cho triển khai tự chạy đến cuối. Không mở một dự án refactor riêng. Các nhãn dưới đây chỉ các PR triển khai được đề xuất, chưa được mở; PR tài liệu hiện tại trình bày kế hoạch để xem xét.

### Đợt 1 — Chốt hợp đồng và đo trước khi giảm gate

**PR-0 — Quy trình và nguồn luật**

- Factory hiển thị đúng năm bước; hai mốc sản phẩm; agent tự quyết phương pháp.
- Căn chỉnh lifecycle, SDD, template và skill về đường nhẹ, PLAN, chuyển skill và authority.
- Định nghĩa MVP, bản hoàn thiện và hai chế độ giao hàng.
- Hướng dẫn setup theo quyền còn thiếu thực tế; giữ special contract/design approval khi có.

**PR-1 — Quyết định dùng chung và quan sát**

- Quyết định review thuần, compact flow không ghi trạng thái.
- User_step là projection; thiếu dữ kiện thì báo thiếu, không đoán đã consent.
- Usage toàn hành trình từ nguồn hiện có, gồm retry/hủy; dedupe cha/con.
- Reader bằng chứng có phiên bản và tương thích trước khi writer tạo format mới.
- Chưa giảm gate trong PR này.

### Đợt 2 — Hoàn thiện cơ chế tự chủ qua MVP và sửa đổi

**PR-A — Checkpoint, amendment và resume**

- Liên kết product decision với MVP/revision; giữ approval R1 khác acceptance R2.
- Dùng acceptance amend; giữ độc lập thực sự.
- Expected cycle/stage/revision, request-id và retry idempotent.
- Cập nhật guard và schema/reader cùng hợp đồng API.
- Factory tiếp tục qua skill khi được giao toàn vòng đời; vẫn dừng đúng checkpoint sản phẩm.
- Đường consent được bảo vệ phải dùng input tin cậy; nếu chỉ là orchestration thì mô tả đúng mức đảm bảo.

**PR-2 — Caller và reviewer theo rủi ro**

- Một owner điều phối review, local claim chống trùng trong cùng store.
- Dùng chung facts/context; không hỏi lại GitHub và tái nghiên cứu cùng phần vô ích.
- Profile theo rủi ro, independent instance/provenance; dùng lại kết quả publish retry.
- Giữ các ranh giới immediate-effect, queue, merge actor và quyền.

### Đợt 3 — Giảm công việc không cần thiết và tái sử dụng bằng chứng

**PR-3 — Dừng đúng mục tiêu**

- Advice mới không tự thành debt bắt buộc; giữ validator và lịch sử debt cũ.
- Harden kết thúc theo hợp đồng; không mở refactor/làm đẹp vô hạn.
- Stage 3 đã có perf PASS thì không ép tạo optimization diff.
- Không đổi N/A thành PASS hoặc xóa lỗi để giảm số đếm.

**PR-4 — Kiểm phần còn thiếu và báo cáo từ dữ kiện**

- Tách review coverage, audit rubric và claim cần verifier.
- Kiểm delta có tác động; bằng chứng cũ chỉ dùng khi subject/scope/policy còn đúng.
- PR description, PROGRESS và báo cáo lấy cùng receipt/ID.
- Release binding vẫn theo artifact/quyền/waiver/evidence; không thêm cache tổng quát.

### Đợt 4 — Hoàn tất tự triển khai

**PR-B — Pipeline đến trạng thái cuối**

- Nối deploy → machine wait → canary decision nếu áp dụng → promote/rollback → receipt/ops-check.
- Một writer/env, resume qua restart và job boundary, không deploy chồng.
- Tách rõ ready, rehearsed, canary, deployed, rolled_back và unknown.
- Guided mode tạo gói chạy lại được, quyền thiếu được tổng hợp một lần.
- Giữ remote authority, signoff, adapter và các điều kiện production.

### Để sau khi dữ liệu biện minh

**PR-5** giữ phạm vi cũ: miễn phần comment config không đổi nghĩa và generated output đã chứng minh từ source/generator/toolchain. Không miễn mọi Markdown, mọi refactor, mọi diff nhỏ hoặc hạ fallback CI tùy ý.

Không cần làm PR-5 trước để có hành trình năm bước. Số PR là cách chia thay đổi kỹ thuật để kiểm và quay lui; không tạo thêm bước người dùng phải tham gia.

### Thứ tự và quay lui

PR-0/1 tạo nền. PR-A đi trước khi tuyên bố hỗ trợ checkpoint/revision/resume đầy đủ. PR-2/3/4 giảm chi phí trên nền bằng chứng có phiên bản. PR-B kiểm riêng vì tác động đích triển khai.

Khi quay lui một routing hoặc policy tối ưu, giữ log và reader đọc được receipt/schema đã sinh. Không revert về reader cũ làm evidence hẹp bị hiểu thành clean toàn bộ. Bản writer cũ phải từ chối schema/checkpoint mới nếu nó không bảo toàn được nghĩa.

## 13. Nghiệm thu và pilot

### 13.1 Các ca kiểm bắt buộc theo rủi ro

| Ca | Kết quả cần thấy |
|---|---|
| Ý tưởng rõ, chưa chọn stack | Agent tự nghiên cứu/chọn, không hỏi kỹ thuật có thể tự quyết |
| MVP có nghiệp vụ mới | Luồng thực, dữ liệu và ca lỗi đúng; không chỉ đổi tên starter |
| Phản hồi rõ ở bước 3 | Agent tạo amendment đúng, tiếp tục không xin xác nhận lặp |
| MVP cũ chưa đạt | Reopen/sửa/kiểm; không dùng sửa contract để hợp thức hóa |
| Scope đổi sau MVP | Approval cũ không chứng minh scope mới; kiểm đúng revision |
| Stage kế tiếp cùng SHA | Retry request cũ không approve nhầm milestone mới |
| Hai writer hoặc restart | Không mất event; không tạo deployment chồng; đọc lại trạng thái |
| Quyền đã cấp/đã thu hồi | Dùng lại quyền hợp lệ; chặn quyền bị thu hồi trước/sau gate |
| Perf đạt sẵn | Hoàn tất kiểm mà không cần sửa code; N/A vẫn không đạt |
| Feedback có thay đổi khó | Có nghiên cứu delta và lý do, không tự viết lại toàn sản phẩm |
| Thiếu quyền production | Phần công việc độc lập và gói giao hàng vẫn hoàn tất; trạng thái còn chờ nói đúng |
| Không có remote | Bundle đúng; không giả stage authority đã giải quyết |
| Canary chưa đủ/sai số đo | Không báo phát hành; xử lý theo policy và cửa sổ thật |
| Smoke/digest sai | Rollback và kiểm bản phục hồi hoặc báo unknown |
| Usage một agent thiếu | Không công bố chi phí đầy đủ như đã đo xong |
| Receipt hẹp, policy/scope đổi | Không tái sử dụng ngoài phạm vi; reader tương thích hoặc từ chối rõ |

Tận dụng các suite stage, stage-agent/max, acceptance-lock, factory-metrics, next-step, stage-release-flow, release-signoff-scale, canary và review/scope/debt hiện có. Thêm test cho hành vi thay đổi có rủi ro cụ thể; không chạy lại toàn bộ nhiều lần chỉ để có thêm dấu xanh.

### 13.2 Pilot toàn hành trình

Khởi đầu với ba loại dự án:

1. Sản phẩm nhỏ không ép starter web-api-ts, giao hàng có hướng dẫn.
2. Ứng dụng nghiệp vụ có luồng mới, có một đợt feedback và tự deploy lên đích thử đã cấp quyền.
3. Repo có sẵn stack/pipeline, có resume/restart và tình huống thiếu quyền hoặc rollback.

Chọn thêm biến thể theo rủi ro thực tế, không tạo PR/dự án giả cho đủ mẫu. Pilot factory cũ chỉ có MVP dùng chức năng starter, production chưa làm và cost null; không dùng nó làm bằng chứng hoàn tất năm bước. [R10]

Đối với thay đổi review, giữ lộ trình quan sát → pilot nhỏ → mở rộng theo nhóm tương đương của kế hoạch trước. Mốc 10 rồi 30 task là cỡ rollout đề xuất, không phải bảo đảm thống kê. Không gọi hai reviewer AI trên mọi task chỉ để làm đối chứng thường trực.

### 13.3 Các số đo đủ dùng

| Nhóm | Định nghĩa |
|---|---|
| Tự chủ | Hành trình đạt đúng đầu ra đã nhận / mọi hành trình bắt đầu; báo riêng đủ quyền và chờ quyền |
| Công sức người dùng | Quyết định sản phẩm có ý nghĩa, setup thật, câu hỏi lặp và thời gian thao tác |
| Thời gian | Idea→MVP; feedback→candidate; ready→giao hàng; tách thực thi và thời gian chờ |
| Chi phí | Research, điều phối, mọi agent, review, sửa/retry/hủy, CI/local compute; báo coverage |
| Chất lượng | Đúng contract, lỗi lọt, rework/revert, quyền, artifact, deploy/rollback và SLO |
| Chất lượng quyết định | Replan có bằng chứng và tác động rõ; churn không có thông tin mới |

So nhóm tương đương về sản phẩm, độ khó, repo mới/cũ, lượng feedback và mode triển khai. Tỷ lệ hoàn tất không được đẹp lên bằng cách bỏ các hành trình bị chặn khỏi mẫu.

Theo dõi lỗi sau giao trong cửa sổ áp dụng; cửa sổ 14 ngày của kế hoạch cũ chưa đóng thì ghi đang mở. Mẫu nhỏ không chứng minh lỗi hiếm không tăng.

**Tiêu chí mở rộng:** không mất invariant hoặc chấp nhận bằng chứng sai; các ca quan trọng đạt; số lần hỏi và review trùng giảm; usage đủ để đánh giá chi phí. Nếu có miễn sai, candidate tự ảnh hưởng policy, approval sai subject hoặc bỏ blocker: dừng đường tối ưu liên quan, phục hồi đường trước và giữ dữ kiện điều tra. Thiếu số đo thì dừng kết luận tiết kiệm, không tự động dừng mọi việc khác.

## 14. Ví dụ hành trình người dùng nhìn thấy

**Bước 1:** “Làm ứng dụng đặt lịch cho studio; ưu tiên tránh trùng lịch và dùng trên điện thoại.” Agent đề xuất MVP, ghi phạm vi chưa làm và dùng quyền hiện có.

**Bước 2:** Agent tự kiểm repo/giải pháp, chọn thiết kế dữ liệu, tạo acceptance, thực hiện đặt lịch/xem lịch/chặn trùng, kiểm trên ứng dụng và giao bản thử.

**Bước 3:** Người dùng nói: “Cho đổi lịch và lọc theo nhân viên; phần còn lại ổn.” Agent ghi amendment và tự làm tiếp. Không hỏi người dùng chọn bảng dữ liệu, thư viện UI hoặc thứ tự PR.

**Bước 4:** Agent nghiên cứu tác động của đổi lịch, kiểm quyền và cạnh tranh dữ liệu, hoàn thiện luồng và vận hành phù hợp; chỉ tối ưu nếu số đo chưa đạt.

**Bước 5:** Nếu đã có quyền, agent tự triển khai và trả URL cùng kết quả kiểm tại đích. Nếu đã chọn hướng dẫn, giao bản chạy lại được và các lệnh đúng môi trường. Nếu mục tiêu là auto-deploy nhưng quyền thiếu, giữ trạng thái triển khai đang chờ.

## 15. Chỉ thị ngắn có thể dùng để giao việc

> Hãy làm chủ toàn bộ việc thực hiện sản phẩm trong phạm vi mục tiêu tôi đã giao.
>
> Quy trình gồm 5 bước: chốt ý tưởng; tự nghiên cứu sâu và thực thi đến MVP; nhận và chốt sửa đổi; nghiên cứu bổ sung và hoàn thiện; hướng dẫn deploy hoặc tự deploy theo quyền đã có.
>
> Tôi quyết định mục tiêu sản phẩm và phản hồi sau MVP. Bạn tự quyết phương pháp nghiên cứu, giải pháp kỹ thuật, kế hoạch, thứ tự công việc, phân công agent, code, test, sửa lỗi và cách kiểm chứng. Khi có dữ kiện tốt hơn, tự sửa phương pháp và kế hoạch trong mục tiêu/ngân sách/quyền đã giao.
>
> Nghiên cứu phải giúp quyết định hoặc kiểm một giả định quan trọng. Thực thi đến khi có sản phẩm chạy thật đạt tiêu chí; đừng dừng ở kế hoạch, ở lỗi kỹ thuật còn xử lý được hoặc chỉ vì đổi skill.
>
> Dùng quy trình nhẹ nhất phù hợp. Ghi thông tin ở nơi hiện có, kiểm phần còn thiếu, giữ kiểm độc lập khi có ý nghĩa. Không tự thêm tính năng hay tối ưu không cần để đạt mục tiêu.
>
> Đưa MVP dùng thử ở bước 3. Khi tôi đưa sửa đổi rõ, cập nhật yêu cầu/acceptance có dấu vết rồi tiếp tục; không hỏi lại đúng điều tôi vừa giao.
>
> Dùng lại quyền hiện có. Chỉ hỏi thêm nếu cần đổi mục tiêu có ý nghĩa, vượt giới hạn thật hoặc dùng quyền còn thiếu. Trước khi hỏi, hoàn thành phần có thể làm và đưa khuyến nghị cụ thể.
>
> Báo đúng bản đã kiểm, phần đã làm, giới hạn còn lại và trạng thái triển khai thực tế. Khi ngắt phiên, lưu trạng thái đủ để tiếp tục đúng việc, đúng phiên bản và đúng ngân sách.

Chỉ thị này hướng dẫn hành vi. Nó không tự tạo credential, remote grant, quyền human-only hoặc bằng chứng user consent của runtime.

## 16. Trạng thái đánh giá độc lập và yêu cầu phản biện

Người dùng đã yêu cầu thêm một lượt phản biện bằng model được chỉ định. Môi trường nghiên cứu hiện chưa có đường thực thi model đó. Bản nghiên cứu đã được đối chiếu qua ba nhánh agent khả dụng; **lượt phản biện riêng được yêu cầu vẫn chưa thực hiện**. Khi thực hiện, phải xác nhận model thực tế từ metadata theo cấu hình hiện có. [R11]

Khi có runtime đúng, giao bản này cùng hai kế hoạch trước và dữ liệu kèm theo; yêu cầu metadata xác nhận model thực tế. Nhiệm vụ phản biện:

1. Thử phá sự tách biệt giữa mục tiêu người dùng và quyền chọn phương pháp.
2. Tìm checkpoint thừa hoặc gate chất lượng bị mất.
3. Kiểm H1/R1 → feedback → H2/R2, stale submission và retry cùng SHA.
4. Kiểm giới hạn remote, stage max, signoff, grant, consent và offline/bundle.
5. Kiểm lời hứa tự deploy đến cuối, restart, canary thiếu số đo và rollback.
6. Đề xuất phương án ít thay đổi hơn cho từng PR nếu bảo toàn cùng nghĩa vụ.
7. Đánh giá sự cần thiết của từng reviewer/evaluator và các số đo chứng minh lợi ích.
8. Trả verdict giữ/sửa/bỏ/hoãn, blocker có nguồn và ca tái hiện; không mở rộng tính năng chỉ để làm sản phẩm tham vọng hơn.

Đây là một lượt phản biện thiết kế được yêu cầu, không trở thành một reviewer thường trực cho mọi PR.

## 17. Nguồn và giới hạn bằng chứng

### Mã nguồn X-Templates

Mọi liên kết dưới đây cố định ở snapshot nghiên cứu, không ngầm khẳng định main sau này vẫn như vậy.

- **R1 — Factory:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/.claude/skills/factory/SKILL.md
- **R2 — Stage, quyền, fingerprints, release:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/scripts/xt.py
- **R3 — Flow, routing và metrics:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/scripts/xt_flow.py
- **R4 — Acceptance lock/amend:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/scripts/xt_acceptance.py
- **R5 — Deploy, candidate, canary:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/scripts/xt_deploy.py
- **R6 — Setup, target, grant:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/scripts/xt_ops_setup.py
- **R7 — Rollout rehearsal:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/scripts/xt_release_ops.py
- **R8 — Canary contract:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/docs/specs/SPEC-l4-canary.md
- **R9 — Stage/signoff scale:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/docs/specs/SPEC-factory-scale.md
- **R10 — Factory Pilot 1:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/docs/ops/FACTORY-PILOT-1.md
- **R11 — Model tiers:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/framework/templates/harness/model-tiers.json
- **R12 — Guard grammar:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/.claude/hooks/guard.py
- **R13 — Autopilot:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/.claude/skills/autopilot/SKILL.md
- **R14 — Complete:** https://github.com/www-donghanhcungban-org/X-Templates/blob/5e3e54a7388a311f4c4d0076fdf160d07bdf98f1/.claude/skills/complete/SKILL.md

### Nghiên cứu gốc bên ngoài

- **E1 — Anthropic, Harness design for long-running application development, 24/03/2026:** https://www.anthropic.com/research/harness-design-long-running-apps
- **E2 — Anthropic, Effective harnesses for long-running agents, 26/11/2025:** https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
- **E3 — DORA, Team experimentation:** https://dora.dev/capabilities/team-experimentation/
- **E4 — DORA, Customer feedback:** https://dora.dev/capabilities/customer-feedback/
- **E5 — DORA, Deployment automation:** https://dora.dev/capabilities/deployment-automation/
- **E6 — Google SRE, Canarying Releases:** https://sre.google/workbook/canarying-releases/

### Cách hiểu bằng chứng của bản nghiên cứu

Đã đọc mã/spec/skill hiện có, đối chiếu nghiên cứu gốc và phản biện qua ba nhánh độc lập về runtime, policy và triển khai/đo chi phí. Chưa chạy thử toàn hành trình năm bước mới, chưa thay đổi runtime, chưa đo được tỷ lệ giảm chi phí của phương án này.

Tập 58 PR và các phép đếm tĩnh trong kế hoạch trước vẫn là dữ liệu cho những predicate đã phân tích, không đại diện cho chi phí end-to-end của hành trình năm bước. Mọi dự báo tiết kiệm và tuyên bố giữ chất lượng cần dựa trên pilot với usage, kết quả và lỗi sau giao được theo dõi đầy đủ.
