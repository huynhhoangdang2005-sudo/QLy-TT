# Trọ Nhà — app iOS khách thuê

Ứng dụng SwiftUI iOS 17+ dùng bố cục khám phá phòng, chi tiết phòng và thanh bốn tab theo giao diện tham khảo `Rental Housing App`. Các màn hình hóa đơn, chỉ số, thông báo và tài khoản vẫn kết nối API Python của dự án này. Android dùng cùng phong cách giao diện.

## Tạo project Xcode

Trên macOS cài Xcode 15 trở lên. Mở project đã có sẵn:

```sh
open TroNhaTenant.xcodeproj
```

Chọn Team ký ứng dụng rồi chạy trên iPhone hoặc Simulator. Máy chạy API cần cho phép thiết bị dùng chung Wi‑Fi truy cập cổng 8765.

## Đăng nhập

App không tự dò máy chủ trong Wi‑Fi. Nhập URL API do chủ trọ cung cấp ở màn hình đăng nhập; URL HTTPS công khai cho phép dùng ứng dụng qua Internet khi không cùng mạng. Khách đăng nhập bằng số điện thoại và mật khẩu được cấp khi admin lập hợp đồng.

App có màn hình khám phá phòng trống lấy từ API/database của chủ trọ, cùng các màn hình gửi ảnh/chỉ số điện nước (có gợi ý OCR), hóa đơn, thông báo và đổi mật khẩu. Session token được giữ trong iOS Keychain; danh sách phòng, hóa đơn và chỉ số đều lấy qua API Python.

Ứng dụng khách thuê gửi mọi dữ liệu qua API Python; API lưu và đọc dữ liệu trong MySQL. Điện thoại không kết nối trực tiếp đến MySQL. Khi truy cập từ xa, triển khai API qua HTTPS; khi dùng cùng Wi-Fi, nhập IP LAN hiện tại của máy chạy API và cổng 8765.
