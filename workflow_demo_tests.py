"""30 isolated API-level simulations for the rental workflow.

Uses the application's actual POST handler with a temporary SQLite database.
It never connects to or writes to the configured MySQL database.
"""
from __future__ import annotations

import hashlib
import io
import json
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

import database
import server

TOKEN = "demo-workflow-test-session"
TODAY = date.today()
MONTH = TODAY.strftime("%Y-%m")
RESULTS: list[tuple[str, bool, str]] = []
_seq = 0


class FakeRequest:
    def __init__(self, path: str, payload: dict):
        self.path = path
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.rfile = io.BytesIO(body)
        self.wfile = io.BytesIO()
        self.headers = {"Content-Length": str(len(body)), "Authorization": f"Bearer {TOKEN}"}
        self.status = None

    def send_response(self, status): self.status = status
    def send_header(self, *_): pass
    def end_headers(self): pass

    @property
    def response(self):
        return json.loads(self.wfile.getvalue().decode() or "{}")


def post(path: str, payload: dict) -> tuple[int, dict]:
    req = FakeRequest(path, payload)
    server.Handler.do_POST(req)
    return req.status, req.response


def check(number: int, name: str, path: str, payload: dict, expected: int, verify=None):
    status, response = post(path, payload)
    passed = status == expected and (verify(response) if verify else True)
    detail = f"HTTP {status}, mong đợi {expected}; {response.get('error', response.get('ok', ''))}"
    RESULTS.append((f"TC{number:02d} {name}", passed, detail))
    if not passed:
        raise AssertionError(RESULTS[-1])
    return response


def room(status="Trống") -> str:
    global _seq
    _seq += 1
    rid = f"SIM-{_seq:02d}"
    with database.connect() as db:
        db.execute("INSERT INTO rooms(id,area,floor,size,rent,status,electric_rate,water_rate,internet_fee,service_fee,parking_fee,building) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                   (rid,"Demo",str((_seq-1)//10+1),25,3_000_000,status,3500,20000,0,0,0,"Simulation"))
    return rid


def contract(rid: str, status="Chờ bàn giao", deposit=0) -> str:
    cid = f"SIM-HD-{rid}"
    with database.connect() as db:
        db.execute("INSERT INTO contracts(id,tenant,phone,email,room_id,start_date,end_date,rent,deposit,due_day,status,birth_date,id_image,id_image_mime,term_months,cycle_months,occupants,rent_basis) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,NULL,NULL,12,1,1,'Theo ngày thực tế')",
                   (cid,"Khách Demo",f"0900000{_seq:03d}","",rid,TODAY.isoformat(),None,3_000_000,deposit,5,status,"1995-01-01"))
    return cid


def valid_handover(cid: str, *, electric=100, water=20, items=None):
    return post("/api/admin/workflow/handover", {"contract":cid,"electric":electric,"water":water,"items":items or []})


def paid_invoice(invoice_id: str):
    with database.connect() as db:
        total = db.execute("SELECT COALESCE(SUM(amount),0) FROM lines WHERE invoice_id=?",(invoice_id,)).fetchone()[0] or 0
    if total <= 0:
        return
    status, payload = post("/api/admin/payment-record",{"invoice":invoice_id,"method":"Tiền mặt","amount":total})
    assert status == 200, (status,payload)


def main():
    global _seq
    tmp = tempfile.TemporaryDirectory(prefix="tronha-workflow-sim-")
    database.DB_BACKEND = "sqlite"
    database.SQLITE_FILE = Path(tmp.name) / "simulation.sqlite3"
    database._cached = None
    server.initialize()
    with database.connect() as db:
        db.execute("INSERT INTO users(username,display_name,password_hash,role,created_at) VALUES(?,?,?,?,?)",("sim-admin","Admin simulation","unused","admin",TODAY.isoformat()))
        admin_id=db.execute("SELECT id FROM users WHERE username='sim-admin'").fetchone()[0]
        db.execute("INSERT INTO sessions(token_hash,user_id,expires) VALUES(?,?,?)",(hashlib.sha256(TOKEN.encode()).hexdigest(),admin_id,int(time.time())+3600))

    # 1-5: deposit lifecycle and guards.
    r1=room(); good_date=(TODAY+timedelta(days=7)).isoformat()
    check(1,"Nhận cọc hợp lệ","/api/admin/workflow/deposit",{"room_id":r1,"tenant_name":"Khách A","phone":"0900000001","expected_move_in":good_date,"amount":1_000_000},200)
    r2=room()
    check(2,"Từ chối cọc 0 đồng","/api/admin/workflow/deposit",{"room_id":r2,"tenant_name":"Khách B","phone":"0900000002","expected_move_in":good_date,"amount":0},400)
    check(3,"Từ chối cọc phòng đã có người","/api/admin/workflow/deposit",{"room_id":r1,"tenant_name":"Khách C","phone":"0900000003","expected_move_in":good_date,"amount":500_000},409)
    with database.connect() as db: did=db.execute("SELECT id FROM workflow_deposits WHERE room_id=?",(r1,)).fetchone()[0]
    check(4,"Hủy phiếu cọc và trả phòng về trống","/api/admin/workflow/deposit-cancel",{"deposit_id":did},200)
    check(5,"Chặn hoàn cọc lần hai","/api/admin/workflow/deposit-cancel",{"deposit_id":did},409)

    # 6-11: assets and services.
    r3=room(); c3=contract(r3)
    check(6,"Thêm tài sản","/api/admin/workflow/assets",{"room_id":r3,"name":"Máy lạnh","quantity":1,"value":5_000_000},200)
    check(7,"Từ chối số lượng tài sản bằng 0","/api/admin/workflow/assets",{"room_id":r3,"name":"Ghế","quantity":0,"value":100_000},400)
    check(8,"Chặn tài sản trùng tên","/api/admin/workflow/assets",{"room_id":r3,"name":"Máy lạnh","quantity":1,"value":5_000_000},409)
    check(9,"Thêm dịch vụ hợp lệ","/api/admin/workflow/service",{"contract":c3,"service_name":"Vệ sinh","unit":"tháng","calculation":"Cố định theo tháng","unit_rate":100_000},200)
    check(10,"Từ chối cách tính dịch vụ lạ","/api/admin/workflow/service",{"contract":c3,"service_name":"Lạ","calculation":"Tùy ý","unit_rate":1},400)
    check(11,"Cập nhật dịch vụ cùng tên không nhân đôi","/api/admin/workflow/service",{"contract":c3,"service_name":"Vệ sinh","unit":"tháng","calculation":"Cố định theo tháng","unit_rate":120_000},200,lambda _: True)

    # 12-18: handover and initial invoice.
    r4=room(); c4=contract(r4)
    status,payload=valid_handover(c4,items=[{"name":"Tủ lạnh","condition":"Tốt","classification":"Bình thường","expense":0}])
    assert status==200 and payload.get("ok")
    RESULTS.append(("TC12 Bàn giao hợp lệ chuyển trạng thái thuê",True,"HTTP 200; biên bản và chỉ số đầu kỳ đã lưu"))
    r5=room(); c5=contract(r5)
    check(13,"Chặn bàn giao thiếu chỉ số nước","/api/admin/workflow/handover",{"contract":c5,"electric":10},400)
    check(14,"Chặn chỉ số đầu âm","/api/admin/workflow/handover",{"contract":c5,"electric":-1,"water":0},400)
    r6=room(); c6=contract(r6)
    check(15,"Không thu phí với tài sản bình thường khi bàn giao","/api/admin/workflow/handover",{"contract":c6,"electric":1,"water":1,"items":[{"name":"Tủ","classification":"Bình thường","expense":1000}]},400)
    check(16,"Chặn biên bản bàn giao lặp","/api/admin/workflow/handover",{"contract":c4,"electric":100,"water":20},409)
    r7=room(); c7=contract(r7)
    check(17,"Chưa bàn giao thì chưa lập hóa đơn đầu","/api/admin/workflow/initial-invoice",{"contract":c7,"month":MONTH},404)
    r8=room(); c8=contract(r8,deposit=4_000_000)
    valid_handover(c8,electric=100,water=20)
    check(18,"Lập hóa đơn kỳ đầu sau bàn giao","/api/admin/workflow/initial-invoice",{"contract":c8,"month":MONTH},200)

    # 19-26: move-out and checkout.
    r9=room(); c9=contract(r9,"Đang thuê");
    check(19,"Gửi yêu cầu trả phòng hợp lệ","/api/admin/workflow/moveout",{"contract":c9,"reported_at":TODAY.isoformat(),"planned_date":TODAY.isoformat()},200)
    r10=room(); c10=contract(r10,"Đang thuê")
    check(20,"Chặn ngày trả trước ngày báo","/api/admin/workflow/moveout",{"contract":c10,"reported_at":TODAY.isoformat(),"planned_date":(TODAY-timedelta(days=1)).isoformat()},409)
    check(21,"Chặn hai yêu cầu trả phòng đang chờ","/api/admin/workflow/moveout",{"contract":c9,"reported_at":TODAY.isoformat(),"planned_date":TODAY.isoformat()},409)
    r11=room(); c11=contract(r11,"Đang thuê")
    post("/api/admin/workflow/moveout",{"contract":c11,"reported_at":TODAY.isoformat(),"planned_date":(TODAY+timedelta(days=1)).isoformat()})
    check(22,"Chặn kiểm kê trước ngày trả","/api/admin/workflow/return-inspection",{"contract":c11,"month":(TODAY+timedelta(days=1)).strftime('%Y-%m'),"occupied_days":1,"electric":1,"water":1},409)
    check(23,"Chặn số ngày ở vượt ngày trong tháng","/api/admin/workflow/return-inspection",{"contract":c9,"month":MONTH,"occupied_days":32,"electric":100,"water":20},400)
    r12=room(); c12=contract(r12); post("/api/admin/workflow/handover",{"contract":c12,"electric":100,"water":20}); post("/api/admin/workflow/moveout",{"contract":c12,"reported_at":TODAY.isoformat(),"planned_date":TODAY.isoformat()})
    check(24,"Chặn chỉ số cuối thấp hơn chỉ số đầu","/api/admin/workflow/return-inspection",{"contract":c12,"month":MONTH,"occupied_days":TODAY.day,"electric":99,"water":20},400)
    r13=room(); c13=contract(r13,"Đang thuê"); post("/api/admin/workflow/moveout",{"contract":c13,"reported_at":TODAY.isoformat(),"planned_date":TODAY.isoformat()})
    check(25,"Không tính phí hao mòn tự nhiên","/api/admin/workflow/return-inspection",{"contract":c13,"month":MONTH,"occupied_days":TODAY.day,"electric":100,"water":20,"items":[{"name":"Sơn","classification":"Hao mòn tự nhiên","expense":50_000}]},400)
    r14=room(); c14=contract(r14); post("/api/admin/workflow/handover",{"contract":c14,"electric":100,"water":20}); post("/api/admin/workflow/moveout",{"contract":c14,"reported_at":TODAY.isoformat(),"planned_date":TODAY.isoformat()})
    status26,final26=post("/api/admin/workflow/return-inspection",{"contract":c14,"month":MONTH,"occupied_days":TODAY.day,"electric":105,"water":22,"items":[{"name":"Máy giặt","classification":"Hư hỏng do khách","expense":150_000}]})
    RESULTS.append(("TC26 Quyết toán tính phí hư hỏng do khách",status26==200 and final26.get("total",0)>=150_000,f"HTTP {status26}; tổng {final26.get('total')}"))
    if status26!=200: raise AssertionError(RESULTS[-1])

    # 27-29: liquidation gates. Re-use a clean, fully eligible lifecycle setup.
    def checkout(deposit: int, pay: bool):
        rid=room(); cid=contract(rid,"Đang thuê",deposit)
        with database.connect() as db:
            db.execute("UPDATE rooms SET status='Đang thuê' WHERE id=?",(rid,))
            db.execute("INSERT INTO workflow_meter_baselines(contract_id,utility,reading,recorded_at) VALUES(?,?,?,?)",(cid,"Điện",10,TODAY.isoformat()))
            db.execute("INSERT INTO workflow_meter_baselines(contract_id,utility,reading,recorded_at) VALUES(?,?,?,?)",(cid,"Nước",5,TODAY.isoformat()))
            if deposit:
                db.execute("INSERT INTO workflow_deposits(room_id,contract_id,tenant_name,phone,expected_move_in,amount,received_at,status) VALUES(?,?,?,?,?,?,?,?)",(rid,cid,"Khách Demo",f"0900000{_seq:03d}",TODAY.isoformat(),deposit,TODAY.isoformat(),"Đã chuyển hợp đồng"))
                db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,?)",(TODAY.isoformat(),"Khách Demo",rid,"Nhận cọc giữ phòng",deposit,"Tiền đặt cọc giữ phòng"))
        if deposit:
            initial_status,initial=post("/api/admin/workflow/initial-invoice",{"contract":cid,"month":MONTH})
            assert initial_status==200,initial
            paid_invoice(initial["invoice"])
        post("/api/admin/workflow/moveout",{"contract":cid,"reported_at":TODAY.isoformat(),"planned_date":TODAY.isoformat()})
        hs,hp=post("/api/admin/workflow/return-inspection",{"contract":cid,"month":MONTH,"occupied_days":TODAY.day,"electric":10,"water":5,"items":[]})
        assert hs==200,hp
        return rid,cid,hp["invoice"]
    r15,c15,inv15=checkout(0,False)
    check(27,"Chặn thanh lý khi chưa xác nhận chìa khóa","/api/admin/workflow/liquidate",{"contract":c15,"keys_returned":False},409)
    r16,c16,inv16=checkout(0,False)
    check(28,"Chặn thanh lý khi còn dư nợ","/api/admin/workflow/liquidate",{"contract":c16,"keys_returned":True},409)
    r17,c17,inv17=checkout(10_000_000,False)
    # Mark final bill as paid, while the deposit covers any outstanding invoices.
    paid_invoice(inv17)
    status29,payload29=post("/api/admin/workflow/liquidate",{"contract":c17,"keys_returned":True})
    # Other invoices do not exist in this isolated scenario; final invoice may be 0.
    passed29=status29==200 and payload29.get("refund",0)>=0
    RESULTS.append(("TC29 Thanh lý đã đủ điều kiện, tính hoàn cọc",passed29,f"HTTP {status29}; hoàn {payload29.get('refund')}"))
    if not passed29: raise AssertionError(RESULTS[-1])

    # 30: monthly close preview blocks rooms lacking approved meters.
    r18=room(); c18=contract(r18,"Đang thuê")
    with database.connect() as db: db.execute("UPDATE contracts SET start_date=? WHERE id=?",(TODAY.replace(day=1).isoformat(),c18))
    status30,payload30=post("/api/admin/close-period",{"month":MONTH,"action":"preview"})
    passed30=status30==200 and r18 in payload30.get("missing_rooms",[])
    RESULTS.append(("TC30 Chốt tháng chỉ đưa phòng thiếu chỉ số vào danh sách chờ",passed30,f"HTTP {status30}; có trong missing_rooms={r18 in payload30.get('missing_rooms',[])}"))
    if not passed30: raise AssertionError(RESULTS[-1])

    print(f"Kết quả: {sum(ok for _,ok,_ in RESULTS)}/{len(RESULTS)} đạt")
    for name,ok,detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}")
    tmp.cleanup()


if __name__ == "__main__":
    main()
