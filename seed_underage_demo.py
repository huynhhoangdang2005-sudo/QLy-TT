"""Create clearly fictional, non-official underage applicant demo records."""
from datetime import date, datetime
from html import escape

import database
from server import hash_password

APPLICANTS = [
    ("DEMO-MINOR-103", "103", "Đặng Ngọc Bảo", "0900000201", "2012-04-16"),
    ("DEMO-MINOR-108", "108", "Lê Bảo Châu", "0900000202", "2010-09-03"),
    ("DEMO-MINOR-302", "302", "Nguyễn Gia Huy", "0900000203", "2009-12-21"),
]


def demo_card(name: str, birth_date: str, code: str) -> bytes:
    # This is deliberately not formatted as a government ID and carries a
    # prominent invalidity watermark, with no ID number, seal, portrait, or QR.
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="530" viewBox="0 0 860 530">
<rect width="860" height="530" rx="34" fill="#e6f2e6"/><rect x="18" y="18" width="824" height="494" rx="26" fill="none" stroke="#79a789" stroke-width="3"/>
<text x="430" y="78" text-anchor="middle" font-family="Arial,sans-serif" font-size="27" font-weight="700" fill="#183c2c">THẺ DEMO HỒ SƠ KHÁCH</text>
<text x="430" y="119" text-anchor="middle" font-family="Arial,sans-serif" font-size="21" fill="#385847">Mã kiểm thử: {escape(code)}</text>
<text x="72" y="205" font-family="Arial,sans-serif" font-size="22" fill="#45614f">Họ tên</text><text x="72" y="245" font-family="Arial,sans-serif" font-size="31" font-weight="700" fill="#1f3829">{escape(name)}</text>
<text x="72" y="315" font-family="Arial,sans-serif" font-size="22" fill="#45614f">Ngày sinh</text><text x="72" y="354" font-family="Arial,sans-serif" font-size="29" fill="#1f3829">{escape(birth_date)}</text>
<text x="72" y="416" font-family="Arial,sans-serif" font-size="22" fill="#45614f">Hồ sơ mô phỏng để kiểm tra xác minh độ tuổi</text>
<g transform="rotate(-18 430 280)"><rect x="45" y="221" width="770" height="100" rx="14" fill="#b42318" fill-opacity=".9"/><text x="430" y="285" text-anchor="middle" font-family="Arial,sans-serif" font-size="39" font-weight="900" fill="white">KHÔNG PHẢI CCCD</text></g>
<text x="430" y="485" text-anchor="middle" font-family="Arial,sans-serif" font-size="20" font-weight="700" fill="#9f1d17">ẢNH DEMO — KHÔNG CÓ GIÁ TRỊ PHÁP LÝ</text></svg>'''.encode("utf-8")


def main():
    created = 0
    with database.connect() as db:
        for contract_id, room_id, name, phone, birth in APPLICANTS:
            if db.execute("SELECT 1 FROM contracts WHERE id=?", (contract_id,)).fetchone():
                continue
            room = db.execute("SELECT rent,status FROM rooms WHERE id=?", (room_id,)).fetchone()
            if not room or room["status"] != "Trống":
                print(f"Bỏ qua phòng {room_id}: phòng không còn trống.")
                continue
            if db.execute("SELECT 1 FROM users WHERE username=?", (phone,)).fetchone():
                print(f"Bỏ qua {phone}: số điện thoại đã có tài khoản.")
                continue
            image = demo_card(name, birth, contract_id)
            db.execute(
                "INSERT INTO contracts(id,tenant,phone,email,room_id,start_date,end_date,rent,deposit,due_day,status,birth_date,id_image,id_image_mime) "
                "VALUES(?,?,?,?,?,?,?,?,?,5,?,?,?,?)",
                (contract_id, name, phone, "", room_id, date.today().isoformat(), "",
                 room["rent"], 0, "Chờ xác minh", birth, image, "image/svg+xml"),
            )
            db.execute(
                "INSERT INTO users(username,display_name,password_hash,role,contract_id,active,created_at) "
                "VALUES(?,?,?,?,?,1,?)",
                (phone, name, hash_password("tronha"), "tenant", contract_id,
                 datetime.now().isoformat(timespec="minutes")),
            )
            created += 1
    print(f"Đã tạo {created} hồ sơ mô phỏng dưới 18 tuổi và tài khoản đăng nhập thử.")
    print("Mật khẩu mặc định: tronha. Phòng vẫn để trống cho đến khi có hợp đồng hợp lệ.")
    print("Ảnh gắn hồ sơ ghi rõ KHÔNG PHẢI CCCD và KHÔNG CÓ GIÁ TRỊ PHÁP LÝ.")


if __name__ == "__main__":
    main()
