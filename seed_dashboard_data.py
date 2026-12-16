"""Add sample room/tenant/contract rows matching the Troly dashboard.

Safe to rerun: existing room IDs, contract IDs and usernames are left untouched.
All generated tenant accounts use the requested initial password: tronha.
"""
from datetime import date, datetime, timedelta

import database
from server import hash_password

BUILDING = "Nhà trọ An Nhiên"
NAMES = [
    "Nguyễn Minh Anh", "Trần Quốc Bảo", "Lê Hoàng Nam", "Phạm Thị Ngọc",
    "Vũ Đức Huy", "Đặng Thu Hà", "Bùi Thanh Tùng", "Nguyễn Khánh Linh",
]
EMPTY = {103, 108, 302, 307}
OLD_SEED_ROOMS = {
    "TD-A01": "Một góc bình yên giữa Thảo Điền. Không gian thoáng, thuận tiện sinh hoạt.",
    "BT-A02": "Studio ngập nắng, ban công xanh. Phòng sáng và có ban công.",
    "Q3-A03": "Phòng xinh, đầy đủ tiện nghi cơ bản.",
    "BT-A04": "Căn gác nhỏ dành cho hai người.",
}
TODAY = date.today()


def main():
    added_rooms = added_contracts = added_accounts = removed_seed_rooms = 0
    conflicts = []
    with database.connect() as db:
        # Replace only the four known, unoccupied demo rows from seed_rooms.sql.
        # Any room linked to a contract is retained.
        for old_id, old_note in OLD_SEED_ROOMS.items():
            old = db.execute("SELECT note FROM rooms WHERE id=?", (old_id,)).fetchone()
            linked = db.execute("SELECT 1 FROM contracts WHERE room_id=?", (old_id,)).fetchone()
            if old and old["note"] == old_note and not linked:
                db.execute("DELETE FROM rooms WHERE id=?", (old_id,))
                removed_seed_rooms += 1
        for i in range(24):
            room_no = (i // 8 + 1) * 100 + i % 8 + 1
            room_id = str(room_no)
            floor = str(i // 8 + 1)
            rent = (3_500_000, 3_200_000, 3_000_000)[i % 3]
            size = (25, 22, 22)[i % 3]
            occupied = room_no not in EMPTY
            if not db.execute("SELECT 1 FROM rooms WHERE id=?", (room_id,)).fetchone():
                db.execute(
                    "INSERT INTO rooms(id,building,floor,size,rent,status,note,electric_rate,water_rate,internet_fee,service_fee,parking_fee) "
                    "VALUES(?,?,?,?,?,?,?,3500,20000,0,0,0)",
                    (room_id, BUILDING, floor, size, rent,
                     "Đang thuê" if occupied else "Trống", ""),
                )
                added_rooms += 1
            if not occupied:
                continue

            tenant_index = i if i < 2 else i - sum(1 for empty in EMPTY if empty < room_no)
            tenant = NAMES[tenant_index % len(NAMES)]
            phone = f"0900000{100 + tenant_index + 1:03d}"
            contract_id = f"HD-2026-{room_id}"
            if db.execute("SELECT 1 FROM contracts WHERE id=?", (contract_id,)).fetchone():
                continue
            if db.execute("SELECT 1 FROM contracts WHERE room_id=? AND status=?", (room_id, "Đang thuê")).fetchone():
                conflicts.append(f"Phòng {room_id} đã có hợp đồng đang thuê")
                continue
            if db.execute("SELECT 1 FROM users WHERE username=?", (phone,)).fetchone():
                conflicts.append(f"Số điện thoại {phone} đã có tài khoản")
                continue

            start = date(TODAY.year, 1, 1) + timedelta(days=tenant_index * 11)
            end = start.replace(year=start.year + 1)
            birth = date(1990 + tenant_index % 12, 1 + tenant_index % 12, 1 + tenant_index % 27)
            db.execute(
                "INSERT INTO contracts(id,tenant,phone,email,room_id,start_date,end_date,rent,deposit,due_day,status,birth_date,id_image,id_image_mime) "
                "VALUES(?,?,?,?,?,?,?,?,?,5,?,?,NULL,NULL)",
                (contract_id, tenant, phone, "", room_id, start.isoformat(), end.isoformat(),
                 rent, rent, "Đang thuê", birth.isoformat()),
            )
            added_contracts += 1
            db.execute(
                "INSERT INTO users(username,display_name,password_hash,role,contract_id,active,created_at) "
                "VALUES(?,?,?,?,?,1,?)",
                (phone, tenant, hash_password("tronha"), "tenant", contract_id,
                 datetime.now().isoformat(timespec="minutes")),
            )
            added_accounts += 1
        print(f"Đã thêm {added_rooms} phòng, {added_contracts} hợp đồng đang thuê, {added_accounts} tài khoản khách.")
        if removed_seed_rooms:
            print(f"Đã thay {removed_seed_rooms} phòng minh họa cũ chưa có hợp đồng.")
        print("Tài khoản khách: tên đăng nhập là số điện thoại; mật khẩu mặc định: tronha.")
        if conflicts:
            print("Bỏ qua các mục bị trùng để không ghi đè dữ liệu hiện có:")
            for conflict in conflicts:
                print(f"- {conflict}")
        print("Bốn phòng để trống trong bộ dữ liệu: 103, 108, 302, 307.")


if __name__ == "__main__":
    main()
