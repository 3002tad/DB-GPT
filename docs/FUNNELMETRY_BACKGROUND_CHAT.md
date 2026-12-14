# Chat tiếp tục khi đóng trình duyệt

Phạm vi: ReAct chat `/api/v1/chat/react-agent` và Knowledge Agent; hai HTTP endpoint
bật `detach_on_disconnect=True`. Caller nội bộ giữ mặc định owned stream để
timeout/hủy/lease tác vụ theo lịch tiếp tục có hiệu lực. Vòng thực thi,
model, tool, skill và lưu lịch sử hiện có được giữ nguyên. Đây là tác vụ trong
tiến trình DB-GPT hiện tại, không phải hàng đợi bền vững qua restart/deploy.

## Vòng đời

1. Trước khi trả HTTP streaming, đăng ký lượt chạy theo `conv_uid`. Lượt thứ hai
   trong cùng hội thoại nhận `409 conversation_run_active`; không tạo Agent mới.
2. Một coroutine backend tiêu thụ iterator Agent và ghi checkpoint như cũ.
   HTTP chỉ đọc sự kiện qua queue tối đa 256 phần tử. Khi ngắt kết nối, HTTP
   detach, queue được xả và producer tiếp tục đọc/lưu, không tích lũy SSE offline.
3. Mở lại hội thoại dùng API run-presence và lịch sử hiện có. UI cập nhật tiến độ
   mỗi 5 giây khi trang đang hiển thị, đọc ngay khi focus. Không gửi lại prompt.
   Presence còn được kiểm tra lúc mở lịch sử để nhận diện lượt đang chuẩn bị,
   chưa kịp ghi checkpoint đầu tiên.
4. Nút Dừng gọi `POST /api/v1/chat/runs/{conv_id}/stop` trước khi ngắt kết nối
   local. API kiểm tra chủ sở hữu; chờ cleanup tối đa 5 giây và trả `stopped`.
   Nếu chưa xong, UI báo lỗi và không coi là đã dừng. Gọi dừng lần nữa không hủy
   chồng vào coroutine đang cleanup. Tệp đính kèm được giữ đến khi lượt kết thúc.

Đổi tài nguyên lúc trả lời QuestionDock cũng chờ API Dừng xong rồi mới tạo lượt
tiếp theo. Các câu hỏi xác nhận và yêu cầu duyệt được đọc lại khi polling;
không tự động chấp thuận khi người dùng vắng mặt. Timeout/tool budget vẫn áp
dụng như trước. Đóng tab không dừng việc gọi model, nên chi phí vẫn có thể tăng.

## Giới hạn

- Một webserver process hiện hành. Chưa điều phối khóa giữa nhiều process/replica.
- Restart/redeploy/mất máy vẫn làm mất tác vụ đang chạy; checkpoint giữ để đọc
  lại, không hứa tự replay hay tiếp tục chính xác từ bước đang dở.
- Native application/multi-agent và AWEL có vòng đời riêng, không tự được chuyển
  sang chạy nền bởi bản sửa này.
- SQL/Python đang thực thi có đặc tính hủy riêng; xác nhận Dừng không khẳng định
  mọi lời gọi provider hoặc tác vụ ngoài tiến trình đã được thu hồi.

## Kiểm định source

- 19 test backend không gọi model: detach/hoàn tất, queue đầy, detach trước sự
  kiện đầu, Dừng trước/sau khi producer bắt đầu, quyền chủ sở hữu, từ chối trùng
  trước HTTP headers, ngắt HTTP thật qua StreamingResponse, tài nguyên và share,
  hủy caller nội bộ, Dừng trước khi delete/clear lịch sử.
- 33 test frontend: continuation, polling, dock mobile, Dừng đúng hội thoại qua
  navigation, giữ chat khi đổi module. TypeScript được kiểm tra riêng.
- Các regression lifecycle/evaluation cũ được cập nhật để phân biệt disconnect
  và explicit stop; chưa chạy nguyên bộ này trong môi trường Python local thiếu
  dependency DB-GPT. Chưa có E2E trên VPS cho bản sửa.

Chưa commit/push/deploy trong bước triển khai source này.

## Hồi quy đã xử lý khi rà soát

- Queue vừa đầy lúc kết thúc không giữ tác vụ lại; Dừng đánh thức HTTP reader.
- Dừng giữ controller/hội thoại đã chụp trước request, không tác động chat mới
  khi người dùng chuyển trang trong lúc chờ. Continuation đã hủy không tự gửi lại.
- Polling giữ ID message/panel/trích dẫn và lựa chọn skill/suite/model; bước
  running không bị đổi thành failed. Tiếp tục polling cả giai đoạn chuẩn bị chưa
  có checkpoint. Hội thoại chỉ đọc không hiện nút Dừng.
- Delete/clear dừng và cleanup lượt chạy nền trước khi xóa lịch sử; nếu chưa
  dừng được, trả 409 và giữ dữ liệu. Giữ nguyên kiểm tra quyền sở hữu trước stop.
