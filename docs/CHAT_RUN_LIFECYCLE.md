# Vòng đời chat trong Funnelmetry

Chat vẫn chạy qua stream do trình duyệt sở hữu. Việc đổi module hoặc đổi hội
thoại trong workspace đang mở giữ stream; reload, đóng tab hoặc restart dịch
vụ không có bảo đảm tiếp tục chạy như một job nền trên server.

## Gửi tiếp sau khi đổi tài nguyên

DB, KB, skill, connector, file, model và flow được gắn theo lượt chạy. Khi
người dùng thay lựa chọn tại một câu hỏi đang chờ, UI dừng stream cũ, đợi khóa
gửi được giải phóng rồi gửi lượt mới trong cùng hội thoại. Một lần gửi bị chặn
bởi validation, upload hoặc cấu hình model phải giữ nội dung tiếp tục và cho
phép thử lại; UI không tự lặp vô hạn hoặc coi một early return là đã gửi.

## Chuyển hội thoại

Registry trong tab giữ controller, câu hỏi, approval, tiến độ model và tham
chiếu cấu hình đã gửi theo conversation ID. Event chỉ cập nhật UI của hội
thoại đang hiển thị và controller đang sở hữu lượt đó. Event đóng câu hỏi phải
khớp request ID. Khi quay lại một chat đang chạy, UI nối lại controller Dừng
và giữ ID của message đang nhận stream, kể cả khi server đã lưu checkpoint.

## Khôi phục checkpoint

`GET /api/v1/chat/run-presence/{conv_id}` xác nhận stream còn tồn tại trong
process hiện tại và trả các câu hỏi chưa giải quyết của chủ hội thoại. Endpoint
yêu cầu đăng nhập và kiểm tra quyền sở hữu; không cung cấp khả năng chạy lại
hoặc tiếp tục job. Phạm vi này phù hợp webserver một process hiện hành, không
phải cơ chế lease dùng chung cho triển khai nhiều worker/replica.

Nếu checkpoint còn `running` nhưng process không ghi nhận lượt chạy, UI ngừng
poll và thông báo chưa xác minh hoàn thành. Không tự chuyển dữ liệu lịch sử
thành thành công và không tự gọi lại model. Lịch sử của người khác mà Admin
được xem ở chế độ chỉ đọc không dùng endpoint điều khiển của chủ hội thoại.

## Lưu tác vụ theo lịch

Lượt ReAct mới lưu các tham chiếu replay được allowlist trong
`resource_context.replay_ext_info`. Sau reload, tác vụ theo lịch dùng cấu hình
đã lưu cùng lượt đó, thay vì suy ra file/connector từ composer hiện tại. Quyền
và phạm vi file vẫn được backend tác vụ theo lịch kiểm tra. Tham chiếu replay
không được xuất ra lịch sử chia sẻ công khai.

Lượt flow đang mở giữ đúng `chat_flow` và flow UID trong snapshot gửi. Với lịch
sử cũ hoặc flow sau reload chưa có snapshot đầy đủ, UI yêu cầu gửi lại với tài
nguyên cần thiết trước khi lưu lịch; không âm thầm thay thành một chat ReAct
thiếu tài nguyên. Không có migration tự suy diễn các binding lịch sử bị thiếu.

Frontend và backend chứa endpoint presence phải được triển khai cùng nhau.
