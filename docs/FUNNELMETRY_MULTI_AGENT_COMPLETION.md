# Hoàn thành và phục hồi tác vụ multi-agent

Ứng dụng `auto_plan` giữ các Agent và model do người dùng cấu hình. Các kiểm
tra dưới đây bổ sung cho luồng DataScientist → Summarizer, không thay bằng một
bộ câu hỏi, SQL hoặc dataset cố định.

## Kết quả khám phá và kết quả phân tích

DataScientist nhận phản hồi `ANALYSIS_EVIDENCE_MISSING` khi một nhiệm vụ phân
tích chỉ trả kết quả truy vấn system catalog. Agent tiếp tục bằng cơ chế retry
hiện có, dùng schema đã khám phá để truy vấn dữ liệu. Nhiệm vụ yêu cầu metadata
vẫn được phép trả metadata.

Bộ nhận diện đọc nguồn FROM/JOIN, gồm CTE và subquery; bỏ qua chuỗi/comment.
Nó nhận diện `information_schema`, `pg_catalog`, `sys` và SQLite catalog.
SQL dữ liệu được yêu cầu rõ trong nhiệm vụ ưu tiên hơn một gợi ý khám phá
schema trong cùng câu. Với nhiệm vụ không có SQL, bộ nhận diện dùng từ ngữ
metadata của nhiệm vụ. Đây là kiểm tra hẹp cho lỗi khám phá bị coi là hoàn
thành, không chứng nhận mọi truy vấn đều đúng đầy đủ ngữ nghĩa nghiệp vụ.

## Thiếu bằng chứng khi tổng hợp

Summarizer báo `MISSING_DEPENDENCY_EVIDENCE: ...` khi thiếu kết quả đầu vào,
kèm mô tả phần còn thiếu. Kết quả này, cùng fallback cũ nguyên văn, không được
đánh dấu thành công. Agent tổng hợp không tự gọi lại nhiều lần để tìm một dữ
liệu nó không có; bộ điều phối đưa việc phục hồi về dependency.

Phục hồi tự động áp dụng cho kết quả SELECT của DataScientist và bước tổng
hợp. Truy vấn ghi và các Agent/tool khác đã chạy không được tự phát lại theo
tín hiệu này; khi không phục hồi được thì trả trạng thái chưa hoàn tất. Khả
năng thực thi bình thường của các Agent/tool không đổi. Quyền datasource chỉ
đọc vẫn do credential/backend thực thi; kiểm tra SELECT không phải sandbox
hay bộ chứng nhận SQL không có tác dụng phụ.

Khi chạy lại producer, bộ điều phối làm mất hiệu lực các bước phụ thuộc đã
tính từ kết quả cũ, giữ kết quả thành công độc lập và không tăng retry cho
bước downstream chưa chạy. Dùng ngân sách retry/round hiện hành, không có
lượt model phụ để đánh giá hoặc trần phân tích mới.

Một bước chỉ chạy khi mọi dependency COMPLETE. FAILED, dependency thiếu,
vòng phụ thuộc, action thất bại hoặc kết quả rỗng không được coi là hoàn tất
chỉ vì danh sách TODO đã trống.

## Ngôn ngữ và nội dung nhiệm vụ

Bộ điều phối giữ riêng `current_goal` đầy đủ và `original_user_request`,
truyền yêu cầu gốc cho các Agent. Planner phải giữ yêu cầu SQL/ngôn ngữ.
Summarizer ưu tiên ngôn ngữ được yêu cầu trong câu gốc, sau đó ngôn ngữ của
câu gốc, thay vì mặc định tiếng Anh hoặc ngôn ngữ câu giao việc nội bộ.
Các key kỹ thuật và tên bảng không bị dịch.

## Kiểm thử

```sh
python -m unittest discover -s packages/dbgpt-app/tests -p test_multi_agent_completion.py -v
```

Các test dùng mock cho model/database và memory kế hoạch trong bộ nhớ:
khám phá → phục hồi, metadata hợp lệ, readiness, handoff thiếu dữ liệu,
budget retry, mất hiệu lực dependency, bảo toàn bước độc lập, không tự phát
lại tool tùy ý, và prompt giữ ngôn ngữ gốc. Chúng không tiêu tốn token LLM.
Vẫn cần triển khai và kiểm thử UI thực tế để xác nhận hành vi model.

## Mẫu chỉ dẫn chung và cách chọn mô hình

Form ứng dụng dùng nhãn **Cách chọn mô hình**, **Mô hình ưu tiên** và
**Mẫu chỉ dẫn cho Agent**. Priority hiển thị **Ưu tiên mô hình đã chọn**,
Default hiển thị **Để hệ thống chọn**. Nhãn không đổi giá trị cấu hình lưu trữ.

Danh sách prompt của form có mẫu tích hợp
**Funnelmetry — Chỉ dẫn Agent mặc định**, mã `funnelmetry-agent-default-v1`.
Nội dung nguồn ở `dbgpt/agent/core/default_prompt.py`. Đây là lựa chọn có sẵn
theo version source, không phải bản ghi tự thêm vào MySQL. Không tự áp dụng
cho các ứng dụng đã lưu. Chọn mẫu cho từng Agent muốn dùng.

Mẫu hướng dẫn làm việc theo bằng chứng, tái sử dụng kết quả phù hợp khi
follow-up, tự chọn SQL/Python/KB/tool, phục hồi lỗi và giữ ngôn ngữ người dùng.
Mẫu được ghép sau prompt native để giữ vai trò, resource context và output
schema. Để trống dùng prompt vai trò. Prompt tùy chỉnh khác vẫn giữ cơ chế
thay system prompt hiện có; mô tả UI phân biệt rõ mẫu Funnelmetry bổ sung.

API danh sách prompt chỉ đưa mẫu này vào khi `include_agent_defaults=true`;
đường quản lý prompt thông thường giữ nguyên. Bản mẫu tích hợp không có ID
bản ghi để sửa/xóa trong MySQL. Không cần migration hoặc publish Knowledge Base.

## Thực thi code và trạng thái hiển thị

CodeAction tách code thực thi bằng `dbgpt.util.execution_code`, không lấy các
ví dụ nằm trong `vis-thinking` hoặc `<think>` làm hành động. Block Python/shell
có nhãn được ưu tiên; block đầu ra minh họa không được chạy thêm sau code.
Vẫn hỗ trợ suy luận ngôn ngữ cho bare code/block không nhãn, alias Python và
nhiều block thực thi. Fence chưa đóng hoặc câu trả lời không có code trả lỗi
cụ thể cho cơ chế retry hiện hành; không thay thinking mode hoặc ngân sách Agent.

Phần hiển thị kế hoạch lấy trạng thái từ action report và cờ thành công của
message, thay vì coi mọi message đã ghi là `complete`. Bước thất bại hiển thị
biểu tượng lỗi; bước đang chạy chưa có action report giữ trạng thái chạy/chờ.

Kiểm thử hồi quy:

```sh
python -m unittest discover -s packages/dbgpt-app/tests -p test_multi_agent_code_execution.py -v
```

## Quay về Pipeline và đồng bộ theme

Endpoint xác thực `/api/auth/funnelmetry/me` trả thêm `ui_origin` từ cấu hình
backend `DBGPT_PIPELINE_UI_ORIGIN`. UI dùng giá trị này trong identity context
cho nút **Về Funnelmetry**, message ready và đồng bộ sáng/tối. Cấu hình build
`NEXT_PUBLIC_FUNNELMETRY_UI_ORIGIN` vẫn làm fallback cho backend cũ. Không lấy
origin từ referrer/query và không gửi message với target `*`.

Cơ chế này tránh nút im lặng khi static UI thiếu biến origin lúc build. Không
đổi phiên đăng nhập hay quyền API; parent Pipeline tiếp tục kiểm tra origin và
source iframe trước khi điều hướng. Không cần thay source Pipeline.

## Danh sách hội thoại và header ứng dụng

Danh sách hỗ trợ `list_scope=all|native|workspace`, mặc định `all`. DAO lọc
nhóm chat trước COUNT/OFFSET/LIMIT. Trang chat ứng dụng dùng `native`, sidebar
chính dùng `workspace` (ReAct và chat_flow). Đây là bộ lọc hiển thị; điều kiện
owner vẫn áp dụng: Admin đọc mọi owner, Analyst chỉ đọc owner của phiên đã
xác thực. Admin xem hội thoại người khác ở trạng thái read-only; các thao tác
xóa/chia sẻ trong danh sách native được ẩn cho dòng read-only.

Hội thoại chưa có câu hỏi có tiêu đề dự phòng và mã ngắn. Header ứng dụng và
danh sách dùng CSS truncate với giới hạn flex, giữ tooltip chứa tên/mô tả đầy
đủ; không phụ thuộc phép đo JS ellipsis khi sidebar/layout thay kích thước.
Không có migration hoặc thay dữ liệu hội thoại lịch sử.

## Đọc đáp án cuối của model có thinking

`dbgpt.util.model_output.answer_content` tách wrapper `vis-thinking` và XML
thinking ở ngoài phần đáp án trước khi parser xử lý protocol. Nội dung marker
nằm trong code/JSON của đáp án được giữ nguyên. Thinking chưa đóng không được
coi là đáp án. Hàm này không tắt reasoning hoặc xóa trace lưu trữ.

CodeEngineer đọc boolean cuối qua `verification_verdict`: nhận True/False
(kể cả fence và lý do đi kèm), từ chối đáp án thiếu/mơ hồ. Runtime failure
hoặc output rỗng không gọi model đánh giá. Generic Action JSON parser (Planner,
DataScientist, Reporter), tín hiệu thiếu bằng chứng của Summarizer và bộ chọn
Agent cùng bỏ reasoning trước khi đọc nội dung. Bộ chọn tự động ánh xạ tên
profile sang role của team; phân công trước bằng role giữ nguyên.

Reporter không báo thành công khi danh sách chart rỗng hoặc có truy vấn chart
thất bại. Kết quả partial vẫn có view để xem, kèm `CHART_QUERY_FAILED` và lỗi
theo từng chart cho retry hiện hành. Khi tất cả query thành công, content/view
giữ protocol native. Không thay quyền tool, nguồn số liệu hoặc ngân sách Agent.

Kiểm thử: `packages/dbgpt-app/tests/test_multi_agent_protocols.py` dùng model
mock, không gọi LLM. Cần chạy lại chuỗi bốn Agent trên UI sau khi triển khai;
unit test không chứng nhận model tạo chart và tổng hợp đúng trong mọi tình huống.
