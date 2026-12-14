# Giao diện mobile Funnelmetry / DB-GPT

Ở viewport dưới 768px, sidebar được thay bằng nút mở ngăn kéo. Menu dùng cùng
component và quyền của desktop, luôn mở rộng bên trong ngăn kéo; đóng khi đổi
route, dùng nút đóng/mask hoặc Escape theo hành vi Drawer của Ant Design.
Chỉ một sidebar được mount theo breakpoint, tránh nhân đôi request lịch sử.

Khung ứng dụng dùng `100dvh`; sidebar lấy chiều cao từ vùng chứa. Thao tác đổi
module vẫn dùng cơ chế giữ chat hiện hành, không tạo lại luồng Agent.

Các thay đổi hiển thị:

- Card Ứng dụng/KB: một cột trên điện thoại, hai trên màn hình nhỏ, ba từ 1024px.
- Model provider: danh sách và chi tiết xếp dọc trên điện thoại.
- Thanh tìm kiếm/nút thao tác xuống dòng; form, popup và modal giới hạn theo viewport.
- Bảng cuộn ngang trong vùng bảng. Canvas workflow và nội dung SQL vẫn giữ chiều
  rộng cần thiết để đọc/thao tác; không thu nhỏ toàn bộ nội dung bằng scale.
- Chat giảm padding, giới hạn tên tài nguyên/popover và cho phép zoom trình duyệt.
- Các panel kết quả/trace dùng toàn bộ chiều rộng trên màn hình hẹp, có nút về chat.

## Kiểm định bản sửa ngày 14/12/2026

- TypeScript `tsc --noEmit --incremental false`: đạt.
- 24 test navigation/sidebar/Construct: đạt. Node local cần truyền
  `NODE_OPTIONS=--no-experimental-webstorage` tới Vitest worker để dùng localStorage
  của jsdom, tránh Web Storage thử nghiệm của Node thay thế global này.
- CSS parse và `git diff --check`: đạt.
- Firefox đo layout fixture dùng CSS bản sửa ở 320/390/768/1440px: scrollWidth
  toàn trang bằng viewport; bảng 560px cuộn trong vùng 296px/366px ở hai cỡ mobile.
  Screenshot ở workspace `output/playwright/responsive-20261214/`.

Fixture chỉ xác nhận bố cục/CSS, không phải E2E với dữ liệu backend thật.
Next dev local đã thử mở nhưng các API datasource/connector không có backend
tương ứng, nên chưa xác nhận toàn bộ màn hình sau đăng nhập hoặc nghiệp vụ LLM.
Chưa commit, push hoặc deploy trong bước sửa này.

## Phạm vi rà soát các module

| Module | Cách hiển thị trên màn hình hẹp |
| --- | --- |
| Chat / kết quả / trace | Menu dạng Drawer; panel sản phẩm chiếm vùng nội dung, có nút trở về chat; code cuộn riêng. |
| Ứng dụng | Card một cột; cấu hình multi-agent một cột trên điện thoại, hai cột trên màn hình nhỏ và bốn cột từ 1280px; danh sách tài nguyên nằm trên form. |
| AWEL / Luồng công việc | Chọn giữa hội thoại, danh sách node, canvas và thuộc tính; các panel vẫn được mount để giữ bản nháp. Desktop giữ bố cục nhiều panel. Thanh thao tác xuống dòng và cuộn nếu quá cao. |
| Bảng tổng quan | Thanh thao tác xuống dòng thay vì ẩn nút theo vị trí; giới hạn panel cấu hình theo viewport, bộ lọc xếp dọc. |
| Tác vụ theo lịch | Danh sách và lịch sử chạy có vùng cuộn ngang riêng, hỗ trợ focus bằng bàn phím; tên/ID dài được xuống dòng. |
| Kho tri thức | Form nguồn Git/Wiki/chunk xếp dọc; tài liệu và đoạn trích xếp dọc; phần tham chiếu chat và cây Wiki nằm trên nội dung. |
| Kỹ năng | Thanh tìm kiếm xuống dòng; cây tệp và nội dung trong modal xếp dọc. |
| Plugin / Kết nối | Thanh tìm kiếm/thao tác xuống dòng; bộ lọc kết nối cuộn riêng. |
| Nguồn dữ liệu / Ngữ nghĩa | Giữ các breakpoint card/form sẵn có; bổ sung vùng cuộn bảng, bộ lọc và form dùng chung. |
| Nhà cung cấp mô hình | Danh sách provider nằm trên phần chi tiết; form/modal giới hạn theo viewport. |
| Đánh giá / Quan sát / Prompt / Cài đặt | Bộ dữ liệu đánh giá chia cây nguồn và dữ liệu thành hai vùng dọc; thanh tìm kiếm trace và Prompt xuống dòng; cài đặt dài được cuộn. |

Các route AWEL cũ `/construct/flow/*` hiện chuyển hướng đến TaskFlow; không dựng thêm
một giao diện canvas thứ hai. Các bảng rộng giữ đầy đủ cột trong vùng cuộn, không
thu nhỏ chữ hoặc ẩn chức năng để vừa màn hình.

## Kiểm định bổ sung ngày 14/12/2026

- TypeScript `tsc --noEmit --incremental false`: đạt.
- 28 test ở 8 file: navigation, workbench, form Kho tri thức, quản lý/lưu tác vụ
  theo lịch, DebugDrawer AWEL, persistence Dashboard và trang Evaluation: đạt.
- Firefox: 44 phép đo CSS/layout fixture cho 11 nhóm màn hình ở
  320/390/768/1440px, không phát hiện tràn ngang toàn trang. Danh sách lịch chạy,
  lịch sử và preview dữ liệu vẫn cuộn trong vùng chứa khi rộng hơn viewport.
- Artifact cục bộ: `output/playwright/responsive-modules-20261214/`, gồm script,
  kết quả đo và 22 ảnh fixture ở 390px/1440px.

Giới hạn: markup/dữ liệu của fixture là mô phỏng, dùng stylesheet của source đang
sửa; đây không phải ảnh chụp toàn bộ ứng dụng thật. Chưa chạy production build hoặc
E2E mobile trên VPS cho bản sửa này, chưa xác nhận thao tác cảm ứng canvas và mọi
modal với dữ liệu thật. Cần kiểm tra lại bản build sau triển khai trước khi coi là
nghiệm thu toàn bộ mobile. Không gọi model LLM trong lượt rà soát này.

## Khung nhập trong khi Agent chạy

Trên điện thoại, khi đang sinh câu trả lời, dock nhập thu gọn thành thanh mở ô nhập
và nút dừng. Các control vẫn được mount để giữ draft/tài nguyên; desktop giữ khung
nhập đầy đủ. Khi có câu hỏi xác nhận hoặc yêu cầu duyệt thao tác, dock không tự ẩn.
Khi lượt chạy kết thúc, dock mở lại. Vùng control trên mobile giới hạn 40dvh và
cuộn riêng để không chiếm hết màn hình.

Hai test component xác nhận giữ draft, mở/thu control, gọi stop và khôi phục sau
lượt chạy. Bản sửa dock này cần build/deploy mới để có hiệu lực trên VPS.
