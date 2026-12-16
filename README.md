# Nhà trọ An Nhiên — quản lý nhà trọ và ứng dụng khách thuê

Nhà trọ An Nhiên tách riêng giao diện theo vai trò: chủ trọ quản lý bằng web React, khách thuê sử dụng app iOS hoặc Android.

## Chạy ứng dụng

1. Cài Python 3.11 trở lên, MySQL 8.0 trở lên và cài các gói trong `requirements.txt`.
2. Tạo database và tài khoản riêng cho ứng dụng trong MySQL, ví dụ:
   ```sql
   CREATE DATABASE tronha CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
   CREATE USER 'tronha_app'@'localhost' IDENTIFIED BY 'thay-bang-mat-khau-manh';
   GRANT ALL PRIVILEGES ON tronha.* TO 'tronha_app'@'localhost';
   ```
3. Sao chép `.env.mysql.example` thành `.env.mysql`, điền thông tin kết nối MySQL ở máy chạy API. File `.env.mysql` được git bỏ qua; không commit mật khẩu.
4. Chạy `python3 web.py`. Ứng dụng dùng MySQL tại `127.0.0.1:3306/tronha`; lần chạy đầu sẽ tự tạo/cập nhật các bảng ứng dụng. Dữ liệu ứng dụng không được đọc từ file SQLite cũ.
5. Mở địa chỉ được in ra để vào web admin. Ứng dụng khách kết nối tới API theo địa chỉ dịch vụ được cấu hình khi đăng nhập.
6. Nếu đây là cài đặt mới, dùng **Tạo admin lần đầu** ở trang `/admin`; nếu đã có admin trong database MySQL, đăng nhập bằng tài khoản đó.
5. Nếu chưa có admin, chọn **Tạo admin lần đầu** ở trang `/admin`; nếu đã có, đăng nhập bằng tài khoản hiện tại.
6. Web admin theo dõi mã nguồn React và tự biên dịch khi lưu thay đổi; trang đang mở tự tải lại sau khoảng một giây. Máy chạy web cần có Node.js và các gói trong `admin_app/react/node_modules`. Cổng khách thuê `/tenant/` dùng HTML/CSS/JavaScript trực tiếp, tự tải lại trang khi các tệp giao diện khách được lưu nên không cần build riêng.
6. Trong trang quản lý web, thêm dãy/phòng rồi lập hợp đồng. Hợp đồng yêu cầu ngày sinh từ đủ 18 tuổi và ảnh CCCD. Ảnh được lưu trong database trên Mac; API ảnh yêu cầu admin đăng nhập. Tài khoản khách thuê được tạo từ số điện thoại, mật khẩu mặc định `tronha`.
7. App iOS và Android không còn tự dò máy chủ trong Wi‑Fi. Nhập URL API do chủ trọ cung cấp một lần; để dùng từ xa, URL đó phải là địa chỉ HTTPS công khai. Khách đăng nhập bằng số điện thoại và mật khẩu mặc định `tronha`.

### Đổi tên bảng MySQL sang tiếng Việt

Để các bảng và cột vật lý trong MySQL Workbench có tên tiếng Việt, sao lưu `tronha` trước rồi chạy `mysql_rename_schema_vietnamese.sql` một lần. Script giữ dữ liệu, đổi tên 22 bảng và 179 cột, sau đó tạo các view tên tiếng Anh để ứng dụng hiện tại tiếp tục truy cập dữ liệu. Khởi động lại `python3 web.py` sau khi migration hoàn tất. Không chạy lại migration lần hai.

Tên cột vật lý dùng chữ thường tiếng Việt không dấu và dấu gạch dưới để dùng ổn định trong SQL. Nếu migration đã đổi tên bảng nhưng dừng giữa chừng ở bảng `yeu_cau_tra_phong`, không chạy lại file chính; chạy `mysql_rename_schema_vietnamese_resume.sql` để hoàn tất các cột cuối và tạo view tương thích cho ứng dụng.

### Dữ liệu demo ngẫu nhiên

Chạy `seed_random_30_rooms_vietnamese.sql` để tạo/cập nhật bộ D30: 30 phòng với trạng thái trống/đang thuê, 24 hợp đồng giả lập và 48 chỉ số điện/nước đã duyệt khác 0 cho kỳ 2026-12. Có thể chạy lại để cập nhật bộ demo này. Tên và số điện thoại trong bộ dữ liệu là giả, không phải khách hàng thật.

Web quản lý admin được xây bằng React 18 và tải thư viện React từ unpkg CDN; máy mở web cần truy cập Internet để tải React. API và xử lý dữ liệu chạy bằng Python. Hai app khách thuê iOS/Android lấy danh sách phòng trống từ API đọc database; đăng nhập, hóa đơn, chỉ số và thông báo cũng dùng API Python. Mã nguồn app iOS SwiftUI nằm trong `ios/TronhaTenant`; app Android nằm trong `android-tenant`.

Máy chủ web và MySQL cần chạy liên tục để chủ trọ và khách thuê truy cập. Điện thoại chỉ gọi API HTTP, không kết nối trực tiếp vào MySQL. Có thể đặt MySQL trên máy riêng bằng cách thay `MYSQL_HOST`, nhưng chỉ cho phép máy API truy cập cổng MySQL.

Có thể đóng trình duyệt quản lý mà không dừng máy chủ.

## Phân quyền và quy trình điện nước

- Chủ trọ đăng nhập tại `/` hoặc `/admin` để quản lý dãy, phòng và hợp đồng trên web React.
- Khi chốt hợp đồng, hệ thống tự tạo tài khoản khách: tên đăng nhập là số điện thoại (chỉ gồm chữ số), mật khẩu mặc định `tronha`. Khách nên đổi mật khẩu sau lần đăng nhập đầu tiên.
- Khách dùng app iOS hoặc Android để xem hóa đơn và thông báo, gửi ảnh điện/nước, theo dõi trạng thái duyệt chỉ số và đổi mật khẩu. Tab đầu là **Trang chủ**, tiếp theo là **Gửi chỉ số**.
- App khách thuê dùng OCR trên thiết bị để gợi ý số từ ảnh. Chỉ số và ảnh được lưu trong database ở trạng thái **Chờ duyệt**; admin xem ảnh ở mục **Điện nước** rồi duyệt hoặc từ chối.
- Chỉ số mới chỉ được ghi vào chi phí và tính lại hóa đơn sau khi admin duyệt. Nếu chưa có kỳ trước, hệ thống lấy chỉ số trước là 0. Điện nước và hóa đơn có mục quản lý riêng.

## Thanh toán QR BIDV tự động

- App tạo VietQR theo đúng số tiền hóa đơn và mã chuyển khoản riêng `TRONHA` kèm 8 ký tự cho từng hóa đơn. Tài khoản nhận tiền lấy từ mã QR chủ trọ cung cấp: BIDV, số tài khoản `6910923779`, chủ tài khoản `NGUYEN DAI PHAT`.
- Khách thuê vẫn tạo được QR và gửi thông báo đã chuyển khoản khi chưa cấu hình SePay; hóa đơn chuyển sang **Chờ xác nhận thanh toán** để chủ trọ kiểm tra và xác nhận trong giao diện quản lý. Chỉ xác nhận sau khi kiểm tra tiền đã vào tài khoản.
- Để tự động ghi nhận giao dịch, cần có tài khoản SePay đã kết nối tài khoản BIDV và cấu hình webhook nhận tiền vào (`In_only`) trỏ tới `https://<tên-miền-công-khai>/api/webhooks/sepay`. Chọn xác thực **API Key**, bật bỏ qua giao dịch không có mã thanh toán, và dùng cùng khóa với biến môi trường `TRONHA_SEPAY_API_KEY` trên máy chủ.
- Máy chủ cần có HTTPS và truy cập được từ Internet; địa chỉ LAN `192.168.x.x` không nhận được webhook từ SePay. Chỉ giao dịch đúng số tiền, đúng tài khoản nhận, đúng mã hóa đơn mới tự chuyển trạng thái sang **Đã thanh toán**. Thử webhook và một khoản chuyển nhỏ trước khi dùng thật.
- QR trong ảnh là QR chuyển khoản tĩnh; app tạo QR động có sẵn số tiền và nội dung. Ảnh QR tự nó không gửi thông báo tiền vào. SePay cần được kết nối với tài khoản và cấu hình webhook riêng. [Hướng dẫn QR của SePay](https://docs.sepay.vn/tao-qr-code-vietqr-dong.html), [Hướng dẫn webhook SePay](https://docs.sepay.vn/tich-hop-webhooks.html).
- Khi hóa đơn được tính lại sau khi duyệt chỉ số hoặc admin cập nhật phí, ứng dụng lưu thông báo kèm tổng tiền/hạn thanh toán; hóa đơn chi tiết tự xuất hiện trong mục **Hóa đơn** của khách.
- App khách thuê làm mới hóa đơn định kỳ khi đang mở; nếu khách đóng app, hóa đơn sẽ hiện khi họ mở lại.
- Email hóa đơn là kênh tùy chọn: cấu hình SMTP trong **Hóa đơn tháng → Cấu hình email** và bật tự gửi nếu muốn tự gửi email sau khi chốt số liệu.

## Kết nối ngoài mạng nội bộ

Cấu hình mặc định chỉ phù hợp để dùng trong mạng Wi‑Fi riêng: API dùng HTTP, chưa bật HTTPS và máy chủ chạy trên máy đang mở ứng dụng. Không chuyển tiếp cổng này ra Internet. Muốn khách truy cập từ mạng di động hoặc bên ngoài cần triển khai máy chủ có HTTPS và tên miền, rồi mới sử dụng dữ liệu thật qua Internet.

Ảnh CCCD, ảnh công tơ, thông tin tài khoản và dữ liệu vận hành nằm trong MySQL. Hãy giới hạn quyền truy cập MySQL và sao lưu database thường xuyên. Thông tin SMTP cũng được lưu trong database.

## Các chức năng hiện có

- Quản lý phòng, khách quan tâm, lịch xem, hợp đồng thuê, trả phòng và thu chi.
- Tự tạo hóa đơn tháng, tính tiền phòng, điện, nước, Internet, dịch vụ, gửi xe và khoản phí khác.
- Theo dõi thanh toán, sao chép hóa đơn và gửi email SMTP thủ công hoặc tự động.
- Cổng di động hiển thị hóa đơn, trạng thái chỉ số, lịch sử gửi, thông báo và đổi mật khẩu.

## Quy trình thuê phòng 9 bước

Mở **Quy trình thuê** trong web quản trị để xử lý các bước theo thiết kế nghiệp vụ:

1. Nhận tiền cọc giữ phòng; hệ thống đánh dấu phòng đã đặt cọc và ghi nhận thu tiền.
2. Lập hợp đồng, thời hạn, chu kỳ thu, số người ở và cách tính kỳ lẻ. Hợp đồng được giữ ở trạng thái **Chờ bàn giao**.
3. Khai báo dịch vụ và tài sản; ghi chỉ số điện nước ban đầu, hiện trạng và ảnh trong biên bản bàn giao. Ký biên bản mới chuyển hợp đồng sang **Đang thuê**.
4. Tạo hóa đơn kỳ đầu gồm tiền phòng tính theo ngày và phần tiền cọc còn phải thu. Khoản cọc đã nhận được trừ khỏi hóa đơn.
5. Duyệt chỉ số, chốt kỳ, phát hành hóa đơn và ghi nhận thanh toán qua các mục **Điện nước** và **Hóa đơn**.
6. Ghi ngày khách báo và ngày dự kiến trả phòng. Hợp đồng vẫn hoạt động đến ngày trả.
7–8. Đến ngày trả, ghi chỉ số cuối, số ngày ở tháng cuối, kiểm tra từng tài sản và lập hóa đơn quyết toán. Chỉ hư hỏng do khách hoặc tài sản mất mới được tính chi phí.
9. Ghi nhận đủ khoản khách còn nợ, hoàn phần cọc dư, xác nhận nhận chìa khóa rồi thanh lý. Phòng chỉ chuyển về trống sau bước này.

Các bản ghi đặt cọc, dịch vụ, tài sản, biên bản, yêu cầu trả phòng và thanh lý được lưu trong MySQL cùng dữ liệu ứng dụng hiện có. Hãy khởi động lại máy chủ sau khi cập nhật để máy chủ tự tạo các bảng bổ sung.
