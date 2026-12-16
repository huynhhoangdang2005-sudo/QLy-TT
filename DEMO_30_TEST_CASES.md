# Bộ demo 30 phòng và 30 tình huống kiểm thử

## Phạm vi

Các phòng demo dùng mã `D30-01` đến `D30-30`, thuộc dãy `Dãy demo D30`, trạng thái ban đầu `Trống`. Chạy `seed_demo_30_rooms.sql` trong MySQL Workbench; lệnh `INSERT IGNORE` chỉ thêm mã còn thiếu, không sửa phòng khác. Phòng demo không tạo hợp đồng hay tài khoản khách thật.

Bộ tình huống bên dưới mô phỏng thao tác quản lý qua API quy trình hiện có. Các test tự động chạy trên SQLite tạm riêng, không ghi vào MySQL thật. Mỗi tình huống có trạng thái mong đợi.

## 30 test case

| # | Mô phỏng thao tác quản lý | Kết quả mong đợi |
|---:|---|---|
| 1 | Nhận cọc cho phòng trống, ngày/số tiền hợp lệ | 200; phòng chuyển `Đã đặt cọc`, lưu phiếu và khoản thu |
| 2 | Nhận cọc với số tiền 0 | 400; không tạo phiếu |
| 3 | Nhận cọc cho phòng không trống | 409; không thu tiền |
| 4 | Hủy phiếu cọc đang giữ | 200; hoàn khoản cọc, phòng trống lại nếu không còn phiếu giữ |
| 5 | Hủy lại phiếu cọc đã hủy | 409; không hoàn lần hai |
| 6 | Thêm tài sản số lượng và giá trị hợp lệ | 200; tài sản được lưu |
| 7 | Thêm tài sản số lượng 0 | 400; không lưu |
| 8 | Thêm trùng tên tài sản trong cùng phòng | 409; giữ bản ghi gốc |
| 9 | Khai báo dịch vụ cho hợp đồng chờ bàn giao | 200; dịch vụ được lưu |
| 10 | Dịch vụ có cách tính ngoài danh sách | 400; không lưu |
| 11 | Cập nhật lại dịch vụ cùng tên | 200; cập nhật một bản ghi, không nhân đôi |
| 12 | Bàn giao với chỉ số điện/nước không âm | 200; lưu biên bản/mốc chỉ số, hợp đồng và phòng chuyển `Đang thuê` |
| 13 | Bàn giao thiếu một chỉ số | 400; không chuyển trạng thái |
| 14 | Bàn giao chỉ số âm | 400; không chuyển trạng thái |
| 15 | Ghi phí tài sản khi phân loại `Bình thường` | 400; không tính phí |
| 16 | Ghi biên bản bàn giao lần hai | 409; không tạo biên bản trùng |
| 17 | Lập hóa đơn kỳ đầu trước khi bàn giao | 404; không tạo hóa đơn |
| 18 | Lập hóa đơn kỳ đầu sau bàn giao | 200; có tiền thuê theo ngày và phần cọc còn thiếu (nếu có) |
| 19 | Khách báo trả với ngày dự kiến hợp lệ | 200; tạo yêu cầu chờ đến ngày trả |
| 20 | Ngày dự kiến trả trước ngày báo | 409; không tạo yêu cầu |
| 21 | Tạo yêu cầu trả phòng đang chờ lần hai | 409; chỉ có một yêu cầu đang chờ |
| 22 | Kiểm kê trước ngày trả đã xác nhận | 409; chưa được lập quyết toán |
| 23 | Số ngày ở tháng cuối vượt số ngày trong tháng | 400; không lập quyết toán |
| 24 | Chỉ số cuối thấp hơn chỉ số đã ghi | 400; không chốt âm lượng tiêu thụ |
| 25 | Phân loại hao mòn tự nhiên nhưng nhập phí | 400; không tính phí khách |
| 26 | Trả phòng đúng hạn, chỉ số hợp lệ, tài sản hư do khách | 200; hóa đơn quyết toán cộng đúng phí hư hỏng đã khai |
| 27 | Thanh lý khi chưa xác nhận nhận chìa khóa | 409; hợp đồng vẫn hoạt động |
| 28 | Thanh lý khi hóa đơn còn dư nợ sau khi trừ cọc | 409; phòng chưa được trả về trống |
| 29 | Thanh lý đủ điều kiện và đã tất toán | 200; ghi thanh lý, hoàn cọc dư và giải phóng phòng |
| 30 | Xem trước chốt tháng khi thiếu chỉ số điện/nước đã duyệt | 200; phòng xuất hiện trong `missing_rooms`, chưa phát hành hóa đơn |

## Chạy mô phỏng API

```bash
.venv/bin/python workflow_demo_tests.py
```

Runner tạo database tạm và gọi trực tiếp cùng handler/API nghiệp vụ của ứng dụng. Kết quả không tác động MySQL đang dùng.

## Kết quả lần chạy

`workflow_demo_tests.py`: **30/30 đạt**. Các kiểm thử gọi cùng handler nghiệp vụ nhưng chạy trên SQLite tạm; chưa kiểm thử tương thích riêng của từng câu SQL trên MySQL. MySQL thật hiện có 30 phòng demo, 0 hợp đồng demo và 0 tài khoản khách demo.
