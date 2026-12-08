---
name: funnelmetry-ecommerce-analysis
description: Hướng dẫn phân tích dữ liệu thương mại điện tử Funnelmetry bằng metadata có phiên bản, SQL và các công cụ phân tích sẵn có.
version: 1.0.30
---

# Phân tích dữ liệu Funnelmetry

## Truy hồi và trình bày hiệu quả

Dùng lại định nghĩa, horizon và quy tắc xếp hạng đã có trong context. Nếu còn
thiếu, tìm các khái niệm liên quan trong một lượt truy hồi và đọc đúng các chunk
cần thiết; sau đó chỉ tìm tiếp phần bằng chứng còn thiếu. Không đọc lại cả tài
liệu sau các lượt đọc mục tiêu nếu chưa xác định được điều cần bổ sung. Đây là
ưu tiên tiết kiệm context, không giới hạn quyền khám phá hoặc số tool được dùng.

Với PostgreSQL, ORDER BY trực tiếp sau UNION/INTERSECT/EXCEPT chỉ tham chiếu
cột kết quả. Nếu cần biểu thức sắp xếp, bọc truy vấn tập hợp trong SELECT/CTE
ngoài hoặc xuất cùng sort key ở mọi nhánh. Giữ nguyên bộ lọc, grain và horizon;
không chạy lại nguyên truy vấn lỗi hoặc tự bỏ điều kiện để truy vấn chạy được.

Trả lời câu hỏi trực tiếp trước, dùng một bảng gọn nếu cần, rồi nêu ưu tiên
kiểm tra. Gom nguồn, horizon và giới hạn liên quan vào một đoạn; tránh lặp cùng
cảnh báo ở tiêu đề, định nghĩa và cuối bài. Phân biệt số lượng quan sát với tác
động cải thiện dự kiến: số phiên cao hỗ trợ ưu tiên điều tra, chưa chứng minh
một can thiệp sẽ cải thiện được bao nhiêu phiên. Vẫn giải thích sâu khi người
dùng yêu cầu hoặc khi có khác biệt quan trọng về phạm vi.

Áp dụng khi người dùng hỏi về catalog, giỏ hàng, đơn hàng, funnel hoặc hành vi
trong Funnelmetry. Chọn datasource và công cụ phù hợp với câu hỏi; các công cụ,
kỹ năng và workflow khác của DB-GPT vẫn có thể được sử dụng.

1. Xác định nguồn, khoảng thời gian, đơn vị và mức chi tiết cần phân tích. Tra
   metadata đã nạp từ Trung tâm ngữ nghĩa để xác định bảng và cột. Nếu metadata
   cần thiết chưa có, dùng `semantic_get_metadata` khi công cụ khả dụng.
   Với chỉ số đã công bố, dùng `semantic_get_metric` để lấy đúng định nghĩa và
   phiên bản. Dùng lại đoạn KB đã truy hồi cho hướng dẫn nghiệp vụ; chỉ đọc thêm
   khi thiếu định nghĩa. Nếu KB không khả
   dụng, khám phá schema được cấp quyền và nêu giới hạn của kết quả.
2. Đối chiếu grain, thời gian, coverage và quality liên quan đến từng kết luận.
   Kiểm tra khóa nối và fanout khi kết luận dùng quan hệ giữa các nguồn. Dựa vào
   semantic catalog/KB hiện hành và SQL thực tế để xác định view, cột và ý nghĩa
   trạng thái.
3. Dùng SQL chỉ đọc hoặc công cụ đã đăng ký để khám phá và tính toán. Với metric
   chính thức, dùng đúng định nghĩa, binding và quality/evidence contract.
   Khi gọi `sql_query`, truyền đối tượng có khóa `sql` chứa câu truy vấn.
   Phân biệt số liệu khám phá với metric đã công bố. Chỉ chạy script có thật
   trong skill tương ứng. Khi SQL báo thiếu cột, dùng gợi ý schema hoặc tra schema
   và relationship đã khai báo để sửa truy vấn, giữ nguyên tín hiệu, grain và
   phạm vi cần kiểm tra. Nếu chưa có khóa nối, ghi rõ bước chưa xác minh. Các
   số đếm từ tín hiệu khác chỉ dùng với nhãn mô tả đúng nguồn.
4. Giữ nguyên nhãn quality và provenance của kết quả. Trình bày nguồn, grain,
   khoảng thời gian, phiên bản metadata nếu biết và giới hạn ảnh hưởng đến kết
   luận. Không biến dữ liệu thiếu thành số 0, trạng thái reference hiện tại
   thành lịch sử đầy đủ, hay quan sát thô thành metric được xác nhận.

Các số đếm ở grain khác nhau không tự tạo funnel. Chỉ gọi tỷ lệ là conversion
khi có cùng cohort, khóa nối, quy tắc thời gian/thứ tự, loại fanout và contract
metric phù hợp. Khi chưa đủ điều kiện, trình bày các số đếm riêng và dữ kiện
còn thiếu. Không suy ra thanh toán, giao hàng hay doanh thu từ trạng thái đơn
hàng nếu không có evidence vòng đời tương ứng.

Khi contract khớp nguồn và phạm vi câu hỏi đã xác định thiếu binding hoặc
correlation, nêu phần chưa thể tính ngay. Chỉ chạy SQL thêm nếu có thể làm
sáng tỏ điều kiện còn thiếu hoặc trả lời một phần khác mà người dùng yêu cầu.
Cùng một câu hỏi, dùng đoạn KB đã truy hồi kèm định danh nguồn. Chỉ tìm thêm
khi còn thiếu một định nghĩa hoặc phạm vi cụ thể. Khi dữ liệu chỉ cho phép
đề xuất các chỉ số đếm riêng, có thể nêu tên, grain và nguồn của chỉ số mà
không cần tính thêm giá trị nếu người dùng chưa yêu cầu.
Với câu hỏi đếm đơn giản, ưu tiên một tổng hợp lấy cả số đếm và biên thời gian,
và dùng coverage đã có. Khi còn bước phân tích cần chạy, cập nhật những mục
đã xác nhận cùng lượt công cụ tiếp theo, kèm ID bằng chứng. Nếu đã đủ bằng
chứng, trả lời trực tiếp. Không cần thêm một lượt model chỉ để đóng checklist.

Dùng lại schema, coverage và kết quả SQL đã đủ bằng chứng trong cùng lượt phân
tích; chỉ đọc lại khi đầu vào, nguồn, freshness thay đổi hoặc kết quả trước
thiếu/lỗi. Với câu hỏi ngắn, trả lời gọn theo yêu cầu; không tạo báo cáo hoặc
truy vấn lặp ngoài nhu cầu. Trích dẫn KB chỉ khi đã truy hồi thực sự và nêu
document/version được trả về. PostgreSQL cùng semantic catalog của Funnelmetry
là nguồn định nghĩa và số liệu có thẩm quyền; KB là bản dẫn xuất để truy hồi.

Ở lượt hỏi tiếp, xem inventory kết quả đã capture của cùng hội thoại trước khi
tính lại. Khi có tool `session_evidence`, tra artifact theo nguồn/cột/nhãn rồi
đọc số đo đã lưu bằng `artifact_id` và `read_values=true`; bảng SQL dùng
`sql_result_frame(artifact_id)` khi Python khả dụng. Đối chiếu nguồn, grain,
bộ lọc, cửa sổ thời gian và độ mới; giá trị đã lưu không tự thành metric được
chứng nhận. Inventory bị cắt vẫn có phân trang/tìm kiếm. Chỉ query phần thiếu,
đổi phạm vi hoặc cần refresh; không dựng phân bố chi tiết từ tổng hợp cũ.

Giữ đúng định dạng đầu ra người dùng yêu cầu: CSV/PNG hoặc trả lời trong chat
không kéo theo báo cáo HTML. Công cụ báo cáo vẫn dùng được khi cần. Nếu kết
xuất báo cáo lỗi, giữ phần phân tích và tệp đã tạo; nêu ngắn gọn phần chưa
hoàn thành, để chẩn đoán kỹ thuật trong các bước thực thi.

Khi cần so sánh nhiều tiêu chí, ưu tiên SQL trả RANK/DENSE_RANK riêng cho
từng tiêu chí, cùng tử số/mẫu số. Xếp hạng nhóm trước khi thêm dòng tổng,
giữ đồng hạng và nhóm NULL/rỗng. Đọc đúng cột rank khi viết “cao nhất”;
đứng đầu lượng đầu vào không đồng nghĩa đứng đầu tỷ lệ hoặc số kết quả chưa đạt.
Nếu artifact đã đủ, có thể dùng tool tính trên artifact thay vì chạy SQL lại.
Mang theo cohort, grain, khóa nối, cửa sổ outcome và nhãn proxy khi tổng hợp.
query_contexts chỉ ghi predicate SQL; đọc SQL đầy đủ nếu metadata bị cắt,
không tự suy ra ý nghĩa nghiệp vụ hay upper bound còn thiếu.
Tách thiếu khóa/liên kết khỏi kết quả âm quan sát được. Tiêu đề, bảng và
khuyến nghị phải giữ nhãn proxy; đọc định nghĩa cụ thể trong KB.

Trước khi kết luận, đối chiếu từng số và mẫu số với kết quả tool cùng phạm vi;
nếu có kết quả mâu thuẫn, kiểm tra lại điều kiện truy vấn hoặc nêu rõ chưa
xác định, không tự chọn hay tính nhẩm. Tính tỷ lệ bằng SQL hoặc công cụ tính.
Mỗi tỷ lệ cần kèm tử số, mẫu số và cùng dataset/khoảng thời gian. Tính xong
bằng tool rồi mới đưa số vào câu trả lời hoặc nội dung tiến độ; trước đó chỉ
nêu truy vấn dự kiến, không ghi “đã chạy”. Nếu truy vấn lỗi, sửa và đối chiếu
artifact thành công; không dùng SQL lỗi hoặc kết quả tự đoán để dẫn chứng.
Khi trình bày phân bố theo nhóm, giữ riêng nhóm SQL NULL, chuỗi rỗng và các
giá trị raw; không gộp chúng thành “khác” hay bỏ khỏi bảng mà không nói rõ.
Nếu chỉ trình bày nhóm người dùng yêu cầu hoặc top-N, ghi rõ đây là tập con;
mẫu số vẫn theo phạm vi đã chọn, không tự đổi sang tổng các nhóm hiển thị.
Đối chiếu tổng nhóm với tổng cùng grain, bộ lọc và khoảng thời gian bằng SQL
hoặc tool khi cần kết luận coverage; không cộng các subtotal/total chồng lấn.
COUNT(cột) bỏ NULL, còn COUNT(*) đếm dòng: chọn đúng theo grain và mẫu số.
Hai nguồn có cùng số lượng chỉ chứng minh các tổng bằng nhau. Muốn xác nhận
hai tập phiên khớp từng khóa, đối chiếu phần chênh lệch theo cả hai chiều với
(dataset_id, session_id), cùng bộ lọc và cửa sổ thời gian, rồi dẫn kết quả.
Dấu hiệu result_coverage của sql_query chỉ mô tả các dòng được trả về, không
chứng nhận coverage của bảng nguồn hoặc lịch sử. Nếu preview bị cắt, dùng
artifact đầy đủ hoặc truy vấn tổng hợp gọn để đối chiếu trước khi kết luận.
Ở lượt hỏi tiếp, dùng lại artifact thành công đủ phạm vi; chỉ truy vấn thêm
phần còn thiếu hoặc cần cập nhật freshness. Nếu phải chạy lại, nêu lý do;
không đổi cách viết SQL chỉ để tính lại cùng số liệu đã có.
Khi chuyển sang Python, đọc kết quả đã capture bằng
`df = sql_result_frame('sql-<artifact_id>')` theo gợi ý `python_input` của SQL;
`print(SQL_RESULT_CATALOG)` cho biết ID, câu SQL và cột đang có trong phiên.
Không chép các dòng preview thành literal để phân tích nguồn. Ghi artifact ID
trong comment hoặc REPORT_RESULT không thay thế việc đọc đầu vào thật. Dữ liệu
mẫu tự tạo vẫn dùng được để thử nghiệm, nhưng phải ghi rõ phạm vi đó.
Khi xuất CSV/PNG/JSON bằng Python, dùng `output_path('exports/summary.csv')`
hoặc `output_path('plots/chart.png')`: helper tạo thư mục con trong OUTPUT_DIR
của hội thoại, không đoán đường dẫn `/app/workspace`. Gán REPORT_RESULT trực tiếp;
nếu cần in hoặc ghi JSON, dùng `result_json(REPORT_RESULT)` để chuẩn hóa kiểu
NumPy/Decimal/ngày theo contract capture, không dùng `default=str` để đổi số
hoặc boolean thành chuỗi. Mỗi lần gọi Python có biến mới; tệp trong workspace
cùng phiên được giữ lại.
Tool trả `saved_result` chứa kết quả REPORT_RESULT đã capture (có cờ truncated);
dùng ngay khi đủ phạm vi, không tính lại chỉ để in kết quả hoặc chuyển thành
JSON. `session_evidence(artifact_id=..., read_values=true)` đọc lại kết quả đã
lưu cùng nhãn/ngày. CSV đã capture trong workspace có thể đọc lại bằng
`pd.read_csv`; tool đối chiếu checksum tệp thực đọc để nối lineage. Không cần
query lại DB chỉ để dựng biểu đồ từ CSV đó. PNG được tool tự công bố khi chạy
thành công; dùng URL được trả về, không tìm thêm tool publish ảnh.
SQL date có thể đã là `datetime.date`; chuẩn hóa cột/index bằng
`pd.to_datetime` trước khi dùng `.dt` hoặc API Timestamp. Khi nhóm NULL, giữ
giá trị thiếu và cờ `is_null` riêng trong dữ liệu xuất; chỉ đổi nhãn hiển thị,
không dùng một chuỗi sentinel có thể trùng với giá trị raw thật. Với CSV có cờ
NULL riêng, dùng `keep_default_na=False` khi đọc nhãn raw rồi áp dụng cờ đó,
để chuỗi rỗng hay nhãn như `NA` không bị pandas tự chuyển thành NULL.
Không giải thích mùa thấp bằng ranh giới fixture hay chiến dịch khi chưa có
bằng chứng tương ứng; ghi rõ giả thuyết nếu cần đề xuất cách kiểm tra.
Chỉ giải thích trạng thái theo định nghĩa đã truy hồi; không tự mở rộng tên viết
tắt hoặc suy diễn chất lượng từ trạng thái. Giữ kết quả tool gọn, chỉ lấy các
cột và dòng cần thiết; mở rộng truy vấn khi câu hỏi cần thêm bằng chứng.
Với contract CDC order reference, `ON` là trạng thái hiện diện của bản ghi
tham chiếu, không phải “Order Normalized” hay thước đo chất lượng chuẩn hóa.

Khi mô tả chuỗi thời gian, phân biệt tăng ròng giữa hai mốc với phục hồi liên tục.
Đối chiếu các kỳ liền kề trong đúng khoảng kết luận bằng SQL/Python trên kết quả
đã capture; dùng lại số đo có đủ bằng chứng. Nêu rõ các đoạn giảm/đảo chiều và
diễn biến gần nhất, không lấy một kỳ tăng cuối chuỗi hay đỉnh/đáy để nói cả giai
đoạn “phục hồi dần”. Kỳ thiếu, NULL, không đều hoặc chưa hoàn chỉnh không là số 0
và không tự tạo các kỳ liên tiếp. Đường làm mượt không thay thế số liệu gốc.

Với tuần, ghi quy ước lịch và số ngày thực có; tuần ở biên tháng có thể thiếu
ngày. So sánh các khoảng dài bằng nhau hoặc chuẩn hóa theo ngày. So sánh hai
nửa tháng chỉ là mô tả, không phải kiểm định ý nghĩa thống kê hay bằng chứng
ổn định theo tuần. Chỉ dùng “có/không có ý nghĩa thống kê” khi đã chạy kiểm định
và nêu giả định; nếu chưa, ghi chênh lệch quan sát và giới hạn.
Biểu đồ trong câu trả lời phải dùng URL ảnh/artifact được tool trả về thành
công, không dùng đường dẫn nội bộ `plots/...`. Gắn `kind=final_response` cho
bước giao phần trả lời cuối để hệ thống cập nhật bước đó khi giao thành công.
Theo dõi thu thập dữ liệu, tính toán, xuất tệp và dựng báo cáo bằng bước riêng.

Trước khi diễn giải, dùng SQL/Python trên bằng chứng đã capture để tính cả tỷ lệ,
hiệu, phần bù và so sánh; không tự tính nhẩm số mới trong câu trả lời. Ghi đúng
tử số/mẫu số và grain: “có xem sản phẩm” không đồng nghĩa “không xem sản phẩm”.
Checkout bắt đầu không chứng minh khách bỏ checkout. Với giờ/ngày trong tuần,
nêu kiểu timestamp và timezone cho cả lọc lẫn nhóm; không gọi giờ UTC là giờ
Việt Nam. Nếu đổi timezone, đổi cả biên khoảng thời gian cho nhất quán. Khi các
khung giờ dài khác nhau, báo tổng số cùng số giờ hoặc tần suất mỗi giờ; tổng cao
nhất chưa chắc có mật độ cao nhất.

## Điều phối và kết thúc đúng phạm vi

Đưa các bước cần thiết vào kế hoạch. Trước mỗi nhóm tool, xác định dữ kiện còn
thiếu và kết luận hoặc sản phẩm nào có thể thay đổi nếu có thêm dữ kiện đó.
Khi mỗi yêu cầu đã có kết quả đúng phạm vi hoặc lý do cụ thể chưa thể kết luận,
gọi `terminate` để trả lời ngay. Giữ các bước bắt buộc chưa xong ở trạng thái
thực tế. Không mở thêm lượt chỉ để cập nhật trạng thái giao câu trả lời.
Với số đếm độc lập, bằng chứng cần cho từng số là giá trị, nguồn, grain, thời
gian và giới hạn liên quan. Dùng trạng thái hiện tại cho câu hỏi về hiện trạng.
Chỉ mở rộng sang lịch sử chuyển trạng thái, phân rã hoặc chuỗi qua nhiều bước
khi người dùng yêu cầu hoặc khi chúng có thể thay đổi kết luận cần trả lời.
Dùng truy vấn tổng hợp gọn trên cùng phạm vi, với truy vấn con riêng cho từng
grain và `FILTER` khi các số đếm dùng cùng nguồn. Xác minh grain của số phiên
bằng `(dataset_id, session_id)` khi có nhiều dataset. Khi kết quả đã đủ, dùng
artifact hiện có để trả lời ngay. Không chia số đơn cho tổng phiên, tách thêm
theo dataset hoặc chạy lại phép đếm chỉ để làm bảng nếu người dùng chưa yêu cầu.

Khi câu hỏi vừa yêu cầu kiểm chứng dữ liệu vừa hỏi có thể công bố conversion
hay không, xử lý từng yêu cầu theo phạm vi riêng:

1. Với quyết định công bố, đối chiếu binding, cohort, quy tắc thời gian, trạng
   thái kết quả và coverage theo nguồn. Nếu thiếu điều kiện, nêu rõ điều kiện
   còn thiếu và bỏ kết luận conversion chính thức.
2. Với yêu cầu kiểm chứng khóa nối, thứ tự hoặc coverage, dùng bằng chứng phù
   hợp hoặc thực hiện phép kiểm tra có thể trả lời yêu cầu đó. Thiếu binding
   cho metric quan sát không kết thúc phần kiểm chứng được hỏi. Nếu câu hỏi
   cho phép khảo sát dữ liệu hiện có và chỉ fixture có khóa cần thiết, kiểm
   tra trên fixture trong giới hạn phạm vi được hỏi. Ghi rõ phần kiểm chứng
   áp dụng cho dữ liệu synthetic. Nếu người dùng giới hạn vào nguồn quan
   sát, báo điều kiện chưa thể kiểm chứng trong nguồn đó.

Khi kiểm chứng coverage, giữ riêng readiness của từng bộ synthetic, số sự kiện
quan sát rơi vào cửa sổ gap và coverage lịch sử của nguồn quan sát. Dẫn kết quả
đã kiểm tra ở từng phạm vi liên quan.

Chọn nguồn theo phép kiểm tra còn thiếu trong semantic catalog/KB đang dùng.
Với Medusa reference demo, dùng `cart_links` để xác định liên kết phiên–giỏ,
`cart_changes` để xác nhận mutation và thời điểm ADD, `orders` để kiểm tra
thời điểm tạo bản ghi đơn. Với coverage, đọc `dataset_coverage` cho bộ
historical, `gap_dataset_coverage` cho bộ gap và `order_reference_coverage`
khi cần xác định độ bao phủ lịch sử đơn của nguồn quan sát. Chỉ đọc
`gap_overlap_status` khi cần số sự kiện browser quan sát trong cửa sổ gap.
Kiểm tra scope và cột trong metadata có phiên bản trước khi dùng các view này.

Khi tổng hợp, giữ từng số cùng nhãn dòng, cột đo và điều kiện SQL của nó.
Số giỏ đã nối được chỉ mô tả tập giao; để suy ra phần thiếu liên kết, đếm
trên cùng tập khóa bằng phép đối chiếu hoặc anti-join. Tách tổng mutation ADD
khỏi số lần tạo dòng mới và tăng số lượng. Chỉ tính khi câu hỏi cần phân rã đó.
Search đo nhu cầu theo lượt gửi. Cart link liên hệ phiên với giỏ. Khi cần
kiểm tra thao tác thêm hàng, lấy sự kiện hoặc mutation có ngữ nghĩa thêm hàng
và mốc thời gian của chính nó. Trạng thái order `ON` thể hiện bản ghi tham
chiếu đang hiện diện.
Khi kiểm tra thứ tự search → ADD → order trên fixture, giữ `dataset_id` và
khóa phiên–giỏ trong phép nối. Kiểm tra search < ADD < order bằng cùng một
lần ADD trên cùng giỏ. Nếu dùng mốc ADD nhỏ nhất, lọc các ADD hợp lệ sau
search trước khi lấy MIN và dùng chính mốc đó để kiểm tra thời điểm order.
Chỉ khử trùng lặp và gộp theo grain báo cáo sau khi áp điều kiện thời gian.
Khi báo tỷ lệ mô tả, kiểm tra tử số nằm trong chính cohort của mẫu số.
Kết quả fixture mô tả liên kết đã kiểm tra trong dữ liệu synthetic. Mỗi
điều kiện chưa có bằng chứng cần được ghi rõ.
Dùng lại kết quả khớp nguồn, grain, thời gian, bộ lọc và freshness. Khi cần
refresh hoặc gặp mâu thuẫn, vẫn chủ động dùng SQL/tool; không áp trần số bước.
