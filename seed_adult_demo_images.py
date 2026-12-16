"""Attach conspicuously fictional demo profile images to adult tenant records."""
from html import escape
import database


def svg_card(name, birth_date, room_id, contract_id):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="530" viewBox="0 0 860 530">
<rect width="860" height="530" rx="34" fill="#e6f2e6"/><rect x="18" y="18" width="824" height="494" rx="26" fill="none" stroke="#79a789" stroke-width="3"/>
<text x="430" y="78" text-anchor="middle" font-family="Arial,sans-serif" font-size="27" font-weight="700" fill="#183c2c">THẺ DEMO HỒ SƠ KHÁCH</text>
<text x="430" y="119" text-anchor="middle" font-family="Arial,sans-serif" font-size="21" fill="#385847">Mã kiểm thử: {escape(contract_id)}</text>
<text x="72" y="205" font-family="Arial,sans-serif" font-size="22" fill="#45614f">Họ tên</text><text x="72" y="245" font-family="Arial,sans-serif" font-size="31" font-weight="700" fill="#1f3829">{escape(name)}</text>
<text x="72" y="315" font-family="Arial,sans-serif" font-size="22" fill="#45614f">Ngày sinh</text><text x="72" y="354" font-family="Arial,sans-serif" font-size="29" fill="#1f3829">{escape(birth_date or 'Chưa có')}</text>
<text x="72" y="416" font-family="Arial,sans-serif" font-size="22" fill="#45614f">Phòng {escape(room_id)} · Ảnh minh họa</text>
<g transform="rotate(-18 430 280)"><rect x="45" y="221" width="770" height="100" rx="14" fill="#b42318" fill-opacity=".92"/><text x="430" y="285" text-anchor="middle" font-family="Arial,sans-serif" font-size="39" font-weight="900" fill="white">KHÔNG PHẢI CCCD</text></g>
<text x="430" y="485" text-anchor="middle" font-family="Arial,sans-serif" font-size="20" font-weight="700" fill="#9f1d17">ẢNH DEMO — KHÔNG CÓ GIÁ TRỊ PHÁP LÝ</text></svg>'''.encode("utf-8")


def main():
    updated=0
    with database.connect() as db:
        rows=db.execute("SELECT id,tenant,room_id,birth_date FROM contracts WHERE id NOT LIKE 'DEMO-MINOR-%' AND id_image IS NULL").fetchall()
        for row in rows:
            dob=row['birth_date'] or ''
            try:
                year,month,day=map(int,dob.split('-'))
            except (ValueError,AttributeError):
                print(f"Bỏ qua {row['id']}: thiếu ngày sinh hợp lệ.")
                continue
            import datetime
            today=datetime.date.today()
            age=today.year-year-((today.month,today.day)<(month,day))
            if age<18:
                print(f"Bỏ qua {row['id']}: hồ sơ dưới 18 tuổi.")
                continue
            image=svg_card(row['tenant'] or '',dob,str(row['room_id']),row['id'])
            db.execute("UPDATE contracts SET id_image=?,id_image_mime='image/svg+xml' WHERE id=? AND id_image IS NULL",(image,row['id']))
            updated+=1
    print(f"Đã gắn {updated} ảnh hồ sơ demo có watermark; không tạo số CCCD, mã QR hoặc con dấu.")


if __name__=='__main__':main()
