"""LAN API and web portals for Trọ Nhà.

Run app.py on the property manager's computer, then open the displayed address.
"""
from __future__ import annotations

import base64
import email.message
import hashlib
import hmac
import json
import mimetypes
import os
import secrets
import smtplib
import ssl
import subprocess
import threading
import time
import traceback
from datetime import datetime, timedelta
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import database as sqlstore

ROOT = Path(__file__).resolve().parent
MAX_BODY = 20 * 1024 * 1024
_server = None
_thread = None
_lock = threading.Lock()
_write_lock = threading.Lock()
_admin_build_lock = threading.Lock()
_admin_build_signature = None
PAYMENT_BANK_BIN = "970418"  # BIDV, read from the QR supplied by the property owner.
PAYMENT_ACCOUNT = "6910923779"
PAYMENT_ACCOUNT_NAME = "NGUYEN DAI PHAT"


def _admin_sources_signature():
    files = [ROOT / "admin_app/react/src/App.tsx", ROOT / "admin_app/react/src/main.tsx",
             ROOT / "admin_app/react/src/react-bridge.js", ROOT / "admin_app/react/src/react-dom-bridge.js",
             ROOT / "admin_app/react/src/index.css",
             ROOT / "admin_app/react/src/tailwind.js", ROOT / "admin_app/react/index.html",
             ROOT / "admin_app/react/build.mjs"]
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in files)


def _tenant_sources_signature():
    files = [ROOT / "tenant_app/index.html", ROOT / "tenant_app/app.js", ROOT / "tenant_app/styles.css",
             ROOT / "tenant_app/sw.js", ROOT / "tenant_app/manifest.webmanifest",
             ROOT / "tenant_app/live-reload.js"]
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in files)


def _ensure_admin_build():
    """Transpile the admin source on demand so saved code changes need no manual build."""
    global _admin_build_signature
    signature = _admin_sources_signature()
    if signature == _admin_build_signature:
        return signature
    with _admin_build_lock:
        signature = _admin_sources_signature()
        if signature == _admin_build_signature:
            return signature
        result = subprocess.run(["node", "build.mjs"], cwd=ROOT / "admin_app/react",
                                capture_output=True, text=True, timeout=30)
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout or "Admin UI build failed.").strip())
        _admin_build_signature = signature
        return signature


def _payment_qr_url(amount: int, reference: str) -> str:
    query = urlencode({"acc": PAYMENT_ACCOUNT, "bank": PAYMENT_BANK_BIN, "amount": amount, "des": reference,
                       "template": "compact", "showinfo": "true", "fullacc": "true", "holder": PAYMENT_ACCOUNT_NAME})
    return f"https://vietqr.app/img?{query}"


def connect():
    return sqlstore.connect()


def _normalize_vietnam_phone(value: object) -> str:
    digits = "".join(ch for ch in str(value or "") if ch in "0123456789")
    if digits.startswith("0084") and len(digits) == 13:
        digits = digits[2:]
    if digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    if len(digits) != 10 or not digits.startswith("0"):
        raise ValueError("Số điện thoại khách thuê phải đủ 10 chữ số và bắt đầu bằng 0.")
    return digits


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return base64.urlsafe_b64encode(salt + digest).decode()


def check_password(password: str, encoded: str) -> bool:
    try:
        raw = base64.urlsafe_b64decode(encoded.encode())
        return hmac.compare_digest(raw[16:], hashlib.pbkdf2_hmac("sha256", password.encode(), raw[:16], 240_000))
    except (ValueError, TypeError):
        return False


def _contract_signature(data):
    value = str(data.get("signature", ""))
    prefix = "data:image/png;base64,"
    if not value.startswith(prefix):
        raise ValueError("Chữ ký không hợp lệ. Vui lòng ký lại.")
    try:
        raw = base64.b64decode(value[len(prefix):], validate=True)
    except (ValueError, base64.binascii.Error):
        raise ValueError("Không đọc được ảnh chữ ký.")
    if not raw or len(raw) > 512 * 1024:
        raise ValueError("Ảnh chữ ký trống hoặc vượt quá 512 KB.")
    if data.get("consent") is not True:
        raise ValueError("Cần xác nhận đã đọc và đồng ý nội dung hợp đồng.")
    return raw


def _issue_demo_contract_otp(db, contract_id):
    if os.environ.get("SMS_OTP_MODE", "disabled").lower() != "demo":
        return None, "Chưa cấu hình nhà cung cấp OTP SMS. Chế độ demo không gửi tin nhắn thật."
    document=db.execute("SELECT status FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone()
    identity=db.execute("SELECT consent_at FROM contract_identity_records WHERE contract_id=?",(contract_id,)).fetchone()
    if not document or document["status"]!="Chờ khách ký" or not identity:
        return None, "Hợp đồng chưa sẵn sàng để gửi OTP."
    now=datetime.now();stamp=now.isoformat(timespec="seconds")
    old=db.execute("SELECT issued_at,used_at FROM contract_signing_otps WHERE contract_id=?",(contract_id,)).fetchone()
    if old and not old["used_at"] and old["issued_at"]>(now-timedelta(seconds=60)).isoformat(timespec="seconds"):
        return None, "Vui lòng chờ 60 giây trước khi yêu cầu mã mới."
    code=f"{secrets.randbelow(1_000_000):06d}";salt=secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",code.encode(),bytes.fromhex(salt),120_000).hex()
    if old:
        db.execute("UPDATE contract_signing_otps SET code_hash=?,salt=?,issued_at=?,expires_at=?,attempts=0,used_at=NULL WHERE contract_id=?",(digest,salt,stamp,(now+timedelta(minutes=5)).isoformat(timespec="seconds"),contract_id))
    else:
        db.execute("INSERT INTO contract_signing_otps(contract_id,code_hash,salt,issued_at,expires_at,attempts,used_at) VALUES(?,?,?,?,?,0,NULL)",(contract_id,digest,salt,stamp,(now+timedelta(minutes=5)).isoformat(timespec="seconds")))
    return code,None


def _consume_contract_otp(db, contract_id, value):
    row=db.execute("SELECT * FROM contract_signing_otps WHERE contract_id=?",(contract_id,)).fetchone()
    now=datetime.now();stamp=now.isoformat(timespec="seconds")
    if not row or row["used_at"] or row["expires_at"]<stamp:
        return "Mã OTP chưa được cấp, đã hết hạn hoặc đã sử dụng."
    if int(row["attempts"] or 0)>=5:
        return "Bạn đã nhập sai OTP quá số lần cho phép; hãy yêu cầu mã mới."
    code=str(value or "").strip()
    digest=hashlib.pbkdf2_hmac("sha256",code.encode(),bytes.fromhex(row["salt"]),120_000).hex() if len(code)==6 and code.isdigit() else ""
    if not hmac.compare_digest(digest,row["code_hash"]):
        db.execute("UPDATE contract_signing_otps SET attempts=attempts+1 WHERE contract_id=?",(contract_id,))
        return "Mã OTP không đúng. Kiểm tra lại mã demo rồi thử lại."
    db.execute("UPDATE contract_signing_otps SET used_at=? WHERE contract_id=? AND used_at IS NULL",(stamp,contract_id))
    return None


def _contract_audit(db, handler, contract_id, actor_id, action, details):
    stamp=datetime.now().isoformat(timespec="seconds")
    ip=str(handler.client_address[0] if handler.client_address else "")[:100]
    agent=str(handler.headers.get("User-Agent",""))[:500]
    db.execute("INSERT INTO contract_identity_audit(contract_id,actor_user_id,action,details_json,ip,user_agent,created_at) VALUES(?,?,?,?,?,?,?)",(contract_id,actor_id,action,json.dumps(details,ensure_ascii=False,separators=(",",":")),ip,agent,stamp))


def _contract_document_json(value):
    result = dict(value)
    result["document_json"] = json.loads(result["document_json"])
    for role in ("landlord", "tenant"):
        signature = result.get(f"{role}_signature")
        result[f"{role}_signature"] = base64.b64encode(signature).decode() if signature else ""
    return result


LANDLORD_PROFILE_FIELDS = (
    "landlord_name", "landlord_birth_date", "landlord_address",
    "landlord_id_number", "landlord_id_issue_date", "landlord_id_issue_place",
    "landlord_phone", "rental_address",
)


def _read_landlord_profile(db):
    row = db.execute("SELECT value FROM settings WHERE [key]=?", ("landlord_profile",)).fetchone()
    if not row:
        return {}
    try:
        value = json.loads(row["value"])
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError):
        return {}


def _save_landlord_profile(db, agreement):
    profile = {field: str(agreement.get(field, "")).strip() for field in LANDLORD_PROFILE_FIELDS}
    old = _read_landlord_profile(db)
    old.update({key: value for key, value in profile.items() if value})
    serialized = json.dumps(old, ensure_ascii=False, sort_keys=True)
    if db.execute("SELECT 1 FROM settings WHERE [key]=?", ("landlord_profile",)).fetchone():
        db.execute("UPDATE settings SET value=? WHERE [key]=?", (serialized, "landlord_profile"))
    else:
        db.execute("INSERT INTO settings([key],value) VALUES(?,?)", ("landlord_profile", serialized))


def _lease_document(contract, room, agreement, admin_name):
    if not isinstance(agreement, dict):
        raise ValueError("Thông tin hai bên và địa chỉ cần được nhập đầy đủ.")
    def required(key, label):
        value = str(agreement.get(key, "")).strip()
        if not value:
            raise ValueError(f"Cần nhập {label} để tạo hợp đồng điện tử.")
        return value
    landlord = {
        "name": required("landlord_name", "họ tên bên cho thuê"),
        "birth_date": required("landlord_birth_date", "ngày sinh bên cho thuê"),
        "address": required("landlord_address", "địa chỉ bên cho thuê"),
        "identity_number": required("landlord_id_number", "số CCCD bên cho thuê"),
        "identity_issue_date": required("landlord_id_issue_date", "ngày cấp CCCD bên cho thuê"),
        "identity_issue_place": required("landlord_id_issue_place", "nơi cấp CCCD bên cho thuê"),
        "phone": _normalize_vietnam_phone(required("landlord_phone", "điện thoại bên cho thuê")),
    }
    tenant = {
        "name": contract["tenant"], "birth_date": contract["birth_date"],
        "gender": str(agreement.get("tenant_gender", "")).strip(),
        "nationality": str(agreement.get("tenant_nationality", "")).strip(),
        "address": required("tenant_address", "nơi thường trú của khách thuê"),
        "identity_number": required("tenant_id_number", "số CCCD khách thuê"),
        "identity_issue_date": required("tenant_id_issue_date", "ngày cấp CCCD khách thuê"),
        "identity_issue_place": required("tenant_id_issue_place", "nơi cấp CCCD khách thuê"),
        "phone": _normalize_vietnam_phone(contract["phone"]),
    }
    return {
        "title": "HỢP ĐỒNG THUÊ PHÒNG TRỌ", "contract_id": contract["id"],
        "made_at": datetime.now().date().isoformat(),
        "landlord": landlord, "tenant": tenant,
        "property": {"address": required("rental_address", "địa chỉ nhà trọ"),
                     "building": room["building"], "room_id": contract["room_id"]},
        "terms": {
            "rent_monthly": float(contract["rent"]), "deposit": float(contract["deposit"]),
            "payment_method": required("payment_method", "phương thức thanh toán"),
            "due_day": int(contract["due_day"]), "start_date": contract["start_date"],
            "end_date": contract["end_date"], "term_months": int(contract["term_months"]),
            "occupants": int(contract["occupants"]), "rent_basis": contract["rent_basis"],
            "electric_rate": float(room["electric_rate"] or 0),
            "water_rate": float(room["water_rate"] or 0),
            "water_unit": "m³ theo đơn giá phòng",
            "internet_fee": float(room["internet_fee"] or 0),
            "service_fee": float(room["service_fee"] or 0),
            "parking_fee": float(room["parking_fee"] or 0),
        },
        "responsibilities": {
            "landlord": ["Tạo điều kiện thuận lợi để khách thuê thực hiện hợp đồng.",
                         "Cung cấp điện, nước và các dịch vụ đã thỏa thuận."],
            "tenant": ["Thanh toán đầy đủ, đúng hạn các khoản đã thỏa thuận.",
                       "Bảo quản tài sản; bồi thường khi làm hỏng hoặc mất do lỗi của mình.",
                       "Không tự ý sửa chữa, cải tạo phòng khi chưa được đồng ý.",
                       "Giữ vệ sinh và chấp hành quy định pháp luật, địa phương và nội quy nhà trọ.",
                       "Thông báo và xin phép chủ nhà khi có khách ở qua đêm."],
            "common": ["Hai bên phối hợp thực hiện hợp đồng và bồi thường thiệt hại do vi phạm.",
                       "Bên muốn chấm dứt trước hạn báo trước ít nhất 30 ngày và thống nhất với bên kia.",
                       "Hai bên lập và lưu bản điện tử hợp đồng cùng chữ ký điện tử."],
        },
        "prepared_by": admin_name,
    }


def init_schema(db):
    sqlstore.ensure_schema(db)


def initialize():
    with connect() as db:
        init_schema(db)


def _json_value(value):
    """Convert MySQL numeric values into JSON numbers."""
    if isinstance(value, Decimal):
        if value == value.to_integral_value():
            return int(value)
        return float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _json(handler, status=200, payload=None):
    data = json.dumps(payload or {}, ensure_ascii=False, default=_json_value).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.end_headers()
    handler.wfile.write(data)


def _body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > MAX_BODY:
        raise ValueError("Ảnh hoặc dữ liệu vượt quá giới hạn 20 MB.")
    return json.loads(handler.rfile.read(length))


def _token(handler):
    value = handler.headers.get("Authorization", "")
    return value[7:] if value.startswith("Bearer ") else ""


def _user(db, handler):
    token = _token(handler)
    if not token:
        return None
    row = db.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>? AND u.active=1",
                     (hashlib.sha256(token.encode()).hexdigest(), int(time.time()))).fetchone()
    return row


def _notify(db, user_id, title, body):
    db.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",
               (user_id, title, body, datetime.now().isoformat(timespec="minutes")))


def _invoice_json(db, contract_id):
    rows = db.execute("SELECT i.*,c.room_id,c.tenant FROM invoices i JOIN contracts c ON c.id=i.contract_id WHERE i.contract_id=? ORDER BY i.month DESC", (contract_id,)).fetchall()
    transfers=db.execute("SELECT from_room_id,to_room_id,transferred_at FROM workflow_room_transfers WHERE contract_id=? ORDER BY transferred_at,id",(contract_id,)).fetchall()
    output = []
    for inv in rows:
        lines = db.execute("SELECT name,qty,unit,rate,amount FROM lines WHERE invoice_id=? ORDER BY id", (inv["id"],)).fetchall()
        room=transfers[0]["from_room_id"] if transfers else inv["room_id"]
        for transfer in transfers:
            if str(transfer["transferred_at"])[:7]<=str(inv["month"]): room=transfer["to_room_id"]
        output.append({"id": inv["id"], "month": inv["month"], "due": inv["due"], "status": inv["status"],
                       "room": room, "total": sum(x["amount"] or 0 for x in lines),
                       "lines": [dict(x) for x in lines], "email_sent": bool(inv["email_sent"]),
                       "meter_status": {r["utility"]: r["status"] for r in db.execute("SELECT utility,status FROM meter_readings WHERE contract_id=? AND month=?", (contract_id, inv["month"])).fetchall()} })
    return output


def _ensure_invoice(db, contract_id, month, invoice_type="Định kỳ"):
    contract=db.execute("SELECT * FROM contracts WHERE id=?",(contract_id,)).fetchone()
    if not contract:return None
    inv=db.execute("SELECT * FROM invoices WHERE contract_id=? AND month=? AND invoice_type=?",(contract_id,month,invoice_type)).fetchone()
    if inv:return inv
    room=db.execute("SELECT * FROM rooms WHERE id=?",(contract["room_id"],)).fetchone()
    if not room:return None
    due_day=max(1,min(28,int(contract["due_day"] or 5)))
    suffix={"Định kỳ":"","Kỳ đầu":"-KD","Quyết toán":"-QT"}.get(invoice_type,"-PH")
    invoice_id=f"HD-{month.replace('-','')}-{contract['room_id']}-{contract['id'][-4:]}{suffix}"
    due=f"{month}-{due_day:02d}"
    db.execute("INSERT INTO invoices(id,contract_id,month,due,status,email_sent,email_error,invoice_type) VALUES(?,?,?,?,N'Thiếu chỉ số',N'',N'',?)",(invoice_id,contract_id,month,due,invoice_type))
    existing_charges=db.execute("SELECT 1 FROM charges WHERE contract_id=? AND month=?",(contract_id,month)).fetchone()
    if not existing_charges:
        db.execute("INSERT INTO charges(contract_id,month,electric,electric_rate,water,water_rate,internet,service,parking,other_name,other) VALUES(?,?,0,?,0,?,?,?,?,N'Phí khác',0)",
                   (contract_id,month,room["electric_rate"] or 0,room["water_rate"] or 0,room["internet_fee"] or 0,room["service_fee"] or 0,room["parking_fee"] or 0))
    return db.execute("SELECT * FROM invoices WHERE id=?",(invoice_id,)).fetchone()


def _recalculate_invoice(db, invoice_id, occupied_days=None):
    inv=db.execute("SELECT * FROM invoices WHERE id=?",(invoice_id,)).fetchone()
    if not inv or inv["status"]=="Đã thanh toán":return None
    contract=db.execute("SELECT * FROM contracts WHERE id=?",(inv["contract_id"],)).fetchone()
    charges=db.execute("SELECT * FROM charges WHERE contract_id=? AND month=?",(inv["contract_id"],inv["month"])).fetchone()
    if not contract or not charges:return None
    month_start=datetime.strptime(inv["month"]+"-01","%Y-%m-%d").date()
    next_month=(month_start.replace(day=28)+timedelta(days=4)).replace(day=1)
    month_end=next_month-timedelta(days=1)
    start=datetime.strptime(contract["start_date"],"%Y-%m-%d").date() if contract["start_date"] else month_start
    end=datetime.strptime(contract["end_date"],"%Y-%m-%d").date() if contract["end_date"] else month_end
    bill_days=max(0,(min(month_end,end)-max(month_start,start)).days+1) if occupied_days is None else max(0,int(occupied_days))
    denominator=30 if contract["rent_basis"]=="Chia 30 ngày" else month_end.day
    day_factor=bill_days/denominator
    rent_amount=(contract["rent"] or 0)*day_factor
    lines=[("Tiền thuê phòng",day_factor,"tháng",contract["rent"],rent_amount),
           ("Điện",charges["electric"] or 0,"kWh",charges["electric_rate"] or 0,(charges["electric"] or 0)*(charges["electric_rate"] or 0)),
           ("Nước",charges["water"] or 0,"m³",charges["water_rate"] or 0,(charges["water"] or 0)*(charges["water_rate"] or 0))]
    services=db.execute("SELECT service_name,unit,calculation,unit_rate FROM workflow_services WHERE contract_id=?",(inv["contract_id"],)).fetchall()
    for service in services:
        if service["service_name"] in ("Internet","Phí dịch vụ/quản lý","Phí gửi xe") or service["calculation"]=="Theo chỉ số": continue
        qty=day_factor*(int(contract["occupants"] or 1) if service["calculation"]=="Theo đầu người" else 1)
        rate=float(service["unit_rate"] or 0)
        lines.append((service["service_name"],qty,service["unit"] or "tháng",rate,qty*rate))
    for name,amount in (("Internet",charges["internet"]),("Phí dịch vụ/quản lý",(charges["service"] or 0)*day_factor),("Phí gửi xe",charges["parking"]),(charges["other_name"] or "Phí khác",charges["other"])):
        if amount and amount>0:lines.append((name,1,"khoản",amount,amount))
    adjustments=db.execute("SELECT name,qty,unit,rate,amount FROM lines WHERE invoice_id=? AND (name LIKE ? OR name LIKE ? OR name LIKE ? OR name LIKE ?)",
                           (invoice_id,"Điều chỉnh:%","Tiền cọc%","Phát sinh%","%quyết toán")).fetchall()
    lines.extend([tuple(row) for row in adjustments])
    db.execute("DELETE FROM lines WHERE invoice_id=?",(invoice_id,))
    db.executemany("INSERT INTO lines(invoice_id,name,qty,unit,rate,amount) VALUES(?,?,?,?,?,?)",[(invoice_id,*line) for line in lines])
    total=sum(line[4] for line in lines)
    db.execute("UPDATE invoices SET snapshot_total=? WHERE id=?",(total,invoice_id))
    return total


def _delete_rejected_application(db, contract_id, room_id):
    """Permanently remove a rejected applicant and records tied to the application."""
    users = db.execute("SELECT id FROM users WHERE contract_id=?", (contract_id,)).fetchall()
    for user in users:
        db.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        db.execute("DELETE FROM notifications WHERE user_id=?", (user["id"],))
    db.execute("DELETE FROM users WHERE contract_id=?", (contract_id,))
    invoices = db.execute("SELECT id FROM invoices WHERE contract_id=?", (contract_id,)).fetchall()
    for invoice in invoices:
        db.execute("DELETE FROM lines WHERE invoice_id=?", (invoice["id"],))
    db.execute("DELETE FROM invoices WHERE contract_id=?", (contract_id,))
    db.execute("DELETE FROM charges WHERE contract_id=?", (contract_id,))
    db.execute("DELETE FROM meter_readings WHERE contract_id=?", (contract_id,))
    db.execute("DELETE FROM contracts WHERE id=?", (contract_id,))
    db.execute("UPDATE rooms SET status=N'Trống' WHERE id=? AND NOT EXISTS (SELECT 1 FROM contracts WHERE room_id=? AND status=N'Đang thuê')", (room_id, room_id))


def _apply_sepay_transaction(data):
    tx_id = str(data.get("id", "")).strip()
    if not tx_id:
        return "ignored"
    tx_note = f"SEPAY:{tx_id}"
    mismatch_note = f"SEPAY_MISMATCH:{tx_id}"
    with _write_lock, connect() as db:
        if db.execute("SELECT 1 FROM payments WHERE note IN (?,?)", (tx_note, mismatch_note)).fetchone():
            return "duplicate"
        if str(data.get("transferType", "")).lower() != "in" or str(data.get("accountNumber", "")).strip() != PAYMENT_ACCOUNT:
            return "ignored"
        text = " ".join(str(data.get(k, "") or "") for k in ("content", "description", "code")).upper()
        match = __import__("re").search(r"TRONHA[0-9A-F]{8}", text)
        if not match:
            return "ignored"
        reference = match.group(0)
        request = db.execute("SELECT id,description,amount FROM payments WHERE note IN (N'QR_PENDING',N'QR_REPORTED')").fetchall()
        payment = next((row for row in request if row["description"].startswith(f"QR:{reference}:")), None)
        if not payment:
            return "ignored"
        invoice_id = payment["description"].split(":", 2)[2]
        invoice = db.execute("SELECT status,contract_id FROM invoices WHERE id=?", (invoice_id,)).fetchone()
        try:
            received = int(round(float(data.get("transferAmount", 0))))
            expected = int(round(float(payment["amount"] or 0)))
        except (TypeError, ValueError):
            return "ignored"
        if not invoice or invoice["status"] not in ("Chờ thanh toán", "Chờ xác nhận thanh toán") or received != expected:
            db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,?)",
                       (datetime.now().isoformat(timespec="minutes"), "", "", f"Giao dịch QR không khớp {tx_id}", received,
                        f"Mã {reference}; hóa đơn {invoice_id}; cần đối soát {expected} ₫"))
            return "mismatch"
        db.execute("UPDATE invoices SET status=N'Đã thanh toán' WHERE id=?", (invoice_id,))
        db.execute("UPDATE payments SET note=? WHERE id=?", (tx_note, payment["id"]))
        tenants = db.execute("SELECT id FROM users WHERE contract_id=? AND active=1", (invoice["contract_id"],)).fetchall()
        for tenant in tenants:
            _notify(db, tenant["id"], "Đã nhận thanh toán", f"Hóa đơn {invoice_id} đã được ngân hàng xác nhận thanh toán thành công.")
        return "paid"


class Handler(BaseHTTPRequestHandler):
    server_version = "TroNha/1.0"

    def log_message(self, *_):
        pass

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        query = parse_qs(urlparse(self.path).query)
        if path == "/api/contract/invite":
            raw = str((query.get("token") or [""])[0])
            if len(raw) < 40:
                _json(self, 400, {"error": "Liên kết ký không hợp lệ."}); return
            with connect() as db:
                invite=db.execute("SELECT * FROM contract_signing_invites WHERE token_hash=?",(hashlib.sha256(raw.encode()).hexdigest(),)).fetchone()
                if not invite or invite["used_at"] or invite["expires_at"] < datetime.now().isoformat(timespec="seconds"):
                    _json(self, 410, {"error": "Liên kết đã hết hạn hoặc đã được sử dụng. Hãy liên hệ chủ trọ để gửi liên kết mới."}); return
                doc=db.execute("SELECT * FROM contract_documents WHERE contract_id=?",(invite["contract_id"],)).fetchone()
                if not doc or doc["status"]!="Chờ khách ký" or not hmac.compare_digest(doc["document_hash"],invite["document_hash"]):
                    _json(self, 409, {"error": "Hợp đồng đã thay đổi hoặc không còn chờ ký."}); return
                if not hmac.compare_digest(hashlib.sha256(doc["document_json"].encode()).hexdigest(),doc["document_hash"]):
                    _json(self, 409, {"error": "Không xác minh được nội dung hợp đồng."}); return
                _json(self,payload={"contract_id":doc["contract_id"],"document_json":json.loads(doc["document_json"]),"document_hash":doc["document_hash"],"status":doc["status"],"landlord_signature":base64.b64encode(doc["landlord_signature"]).decode() if doc["landlord_signature"] else None,"landlord_signed_at":doc["landlord_signed_at"]}); return
        if path == "/api/setup-status":
            with connect() as db:
                configured = db.execute("SELECT 1 FROM users WHERE role='admin' AND active=1").fetchone() is not None
            _json(self, payload={"admin_configured": configured}); return
        if path == "/api/dev-build-version":
            try:
                signature = _ensure_admin_build()
                _json(self, payload={"version": hashlib.sha256(repr(signature).encode()).hexdigest()})
            except Exception as exc:
                _json(self, 500, {"error": f"Không thể tự cập nhật giao diện admin: {exc}"})
            return
        if path == "/api/tenant-ui-version":
            signature = _tenant_sources_signature()
            _json(self, payload={"version": hashlib.sha256(repr(signature).encode()).hexdigest()})
            return
        public_files = {"/": ("admin_app/build", "index.html"), "/index.html": ("admin_app/build", "index.html"),
                        "/admin": ("admin_app/build", "index.html"), "/admin/": ("admin_app/build", "index.html"),
                        "/admin-build/index.html": ("admin_app/build", "index.html"),
                        "/admin-build/main.js": ("admin_app/build", "main.js"),
                        "/admin-build/App.js": ("admin_app/build", "App.js"),
                        "/admin-build/react-bridge.js": ("admin_app/react/src", "react-bridge.js"),
                        "/admin-build/react-dom-bridge.js": ("admin_app/react/src", "react-dom-bridge.js"),
                        "/admin-build/tailwind.js": ("admin_app/build", "tailwind.js"),
                        "/admin-live.js": ("admin_app", "live-reload.js"),
                        "/admin.js": ("admin_app", "admin.js"), "/admin.css": ("admin_app", "admin.css"),
                        "/vendor/react.js": ("admin_app/vendor", "react.production.min.js"),
                        "/vendor/react-dom.js": ("admin_app/vendor", "react-dom.production.min.js"),
                        "/tenant": ("tenant_app", "index.html"), "/tenant/": ("tenant_app", "index.html"),
                        "/tenant/index.html": ("tenant_app", "index.html"),
                        "/tenant/app.js": ("tenant_app", "app.js"), "/tenant/styles.css": ("tenant_app", "styles.css"),
                        "/tenant/manifest.webmanifest": ("tenant_app", "manifest.webmanifest"),
                        "/tenant/live-reload.js": ("tenant_app", "live-reload.js"),
                        "/tenant-live.js": ("tenant_app", "live-reload.js"),
                        "/tenant/sw.js": ("tenant_app", "sw.js")}
        if path in public_files:
            if path in ("/", "/index.html", "/admin", "/admin/") or path.startswith("/admin-build/"):
                try:
                    _ensure_admin_build()
                except Exception as exc:
                    _json(self, 500, {"error": f"Không thể tự cập nhật giao diện admin: {exc}"}); return
            folder, name = public_files[path]
            file = ROOT / folder / name
            if not file.is_file():
                self.send_error(404); return
            data = file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(str(file))[0] or "application/octet-stream")
            if path.startswith("/admin") or path.startswith("/tenant") or path in ("/", "/index.html"):
                self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data); return
        with connect() as db:
            if path == "/api/public/rooms":
                rooms = db.execute("SELECT id,building,floor,size,rent,note,electric_rate,water_rate,internet_fee,service_fee,parking_fee FROM rooms WHERE status=N'Trống' ORDER BY building,id").fetchall()
                _json(self, payload={"rooms": [dict(r) for r in rooms]}); return
            user = _user(db, self)
            if not user:
                _json(self, 401, {"error": "Vui lòng đăng nhập lại."}); return
            if path == "/api/me":
                _json(self, payload={"name": user["display_name"], "role": user["role"]}); return
            if path == "/api/contract":
                if user["role"] != "tenant" or not user["contract_id"]:
                    _json(self, 403, {"error": "Chức năng này chỉ dành cho khách thuê."}); return
                document = db.execute("SELECT * FROM contract_documents WHERE contract_id=?", (user["contract_id"],)).fetchone()
                renewal=db.execute("SELECT * FROM workflow_renewals WHERE contract_id=? ORDER BY created_at DESC",(user["contract_id"],)).fetchall()
                renewal_items=[]
                for item in renewal:
                    saved=dict(item); saved["document_json"]=json.loads(saved["document_json"])
                    saved["landlord_signature"]=base64.b64encode(saved["landlord_signature"]).decode() if saved["landlord_signature"] else None
                    saved["tenant_signature"]=base64.b64encode(saved["tenant_signature"]).decode() if saved["tenant_signature"] else None
                    renewal_items.append(saved)
                _json(self, payload={"document":_contract_document_json(document) if document else None,"renewals":renewal_items}); return
            if path == "/api/contract/pdf":
                if user["role"]!="tenant" or not user["contract_id"]: _json(self,403,{"error":"Chức năng này chỉ dành cho khách thuê."}); return
                row=db.execute("SELECT p.pdf_data,p.pdf_hash,c.status FROM contract_final_pdfs p JOIN contracts c ON c.id=p.contract_id WHERE p.contract_id=?",(user["contract_id"],)).fetchone()
                if not row or row["status"]!="Đã ký": _json(self,404,{"error":"Chưa có PDF hợp đồng đã ký."}); return
                raw=bytes(row["pdf_data"])
                if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),row["pdf_hash"]): _json(self,409,{"error":"Không xác minh được bản PDF đã lưu."}); return
                filename="".join(c for c in str(user["contract_id"]) if c.isalnum() or c in "-_")[:80] or "contract"
                self.send_response(200);self.send_header("Content-Type","application/pdf");self.send_header("Content-Disposition",f"attachment; filename=contract-{filename}.pdf");self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(raw);return
            if user["role"]=="admin" and path=="/api/admin/contract-pdf":
                contract_id=parse_qs(urlparse(self.path).query).get("contract",[""])[0]
                row=db.execute("SELECT pdf_data,pdf_hash FROM contract_final_pdfs WHERE contract_id=?",(contract_id,)).fetchone()
                if not row: _json(self,404,{"error":"Hợp đồng chưa có PDF được lưu."});return
                raw=bytes(row["pdf_data"])
                if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),row["pdf_hash"]): _json(self,409,{"error":"Không xác minh được bản PDF đã lưu."});return
                filename="".join(c for c in str(contract_id) if c.isalnum() or c in "-_")[:80] or "contract"
                self.send_response(200);self.send_header("Content-Type","application/pdf");self.send_header("Content-Disposition",f"attachment; filename=contract-{filename}.pdf");self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(raw);return
            if user["role"] == "admin" and path == "/api/admin/contract-document":
                contract_id = parse_qs(urlparse(self.path).query).get("contract", [""])[0]
                document = db.execute("SELECT * FROM contract_documents WHERE contract_id=?", (contract_id,)).fetchone()
                if not document:
                    _json(self, 404, {"error": "Chưa có bản hợp đồng điện tử cho hợp đồng này."}); return
                _json(self, payload=_contract_document_json(document)); return
            if user["role"] == "admin" and path == "/api/admin/overview":
                buildings = db.execute("SELECT building,COUNT(*) AS rooms,SUM(CASE WHEN status=N'Trống' THEN 1 ELSE 0 END) AS vacant FROM rooms GROUP BY building ORDER BY building").fetchall()
                rooms = db.execute("SELECT r.id,r.building,r.floor,r.size,r.rent,r.status,r.note,r.electric_rate,r.water_rate,r.internet_fee,r.service_fee,r.parking_fee,c.tenant,c.phone FROM rooms r LEFT JOIN contracts c ON c.room_id=r.id AND c.status IN (N'Đang thuê',N'Chờ bàn giao',N'Chờ ký chủ trọ',N'Chờ khách ký',N'Chờ chủ trọ xác nhận') ORDER BY r.building,r.id").fetchall()
                contracts = db.execute("SELECT c.id,c.tenant,c.phone,c.email,c.room_id,c.start_date,c.end_date,c.rent,c.deposit,c.due_day,c.status,c.birth_date,c.id_image_mime,CASE WHEN c.id_image IS NULL THEN 0 ELSE 1 END AS has_id,cd.status AS electronic_status,CASE WHEN cd.status=N'Đã ký' AND cd.landlord_signature IS NOT NULL AND cd.tenant_signature IS NOT NULL THEN 1 ELSE 0 END AS electronic_signed FROM contracts c LEFT JOIN contract_documents cd ON cd.contract_id=c.id ORDER BY c.start_date DESC").fetchall()
                invoices = db.execute("SELECT i.id,i.contract_id,i.month,i.due,i.status,c.room_id,c.tenant,COALESCE(SUM(l.amount),0) AS total FROM invoices i JOIN contracts c ON c.id=i.contract_id LEFT JOIN lines l ON l.invoice_id=i.id GROUP BY i.id,i.contract_id,i.month,i.due,i.status,c.room_id,c.tenant ORDER BY i.month DESC,i.due DESC").fetchall()
                invoice_items=[dict(row) for row in invoices]
                transfer_rows=db.execute("SELECT contract_id,from_room_id,to_room_id,transferred_at FROM workflow_room_transfers ORDER BY transferred_at,id").fetchall()
                transfers_by_contract={}
                for transfer in transfer_rows: transfers_by_contract.setdefault(str(transfer["contract_id"]),[]).append(transfer)
                for invoice in invoice_items:
                    history=transfers_by_contract.get(str(invoice["contract_id"]),[])
                    if history:
                        room_at=history[0]["from_room_id"]
                        for transfer in history:
                            if str(transfer["transferred_at"])[:7]<=str(invoice["month"]): room_at=transfer["to_room_id"]
                        invoice["room_id"]=room_at
                readings = db.execute("SELECT m.id,m.contract_id,m.month,m.utility,m.reading,m.previous_reading,m.usage,m.status,m.created_at,c.room_id,c.tenant FROM meter_readings m JOIN contracts c ON c.id=m.contract_id ORDER BY m.month DESC,m.id DESC").fetchall()
                reading_items=[dict(r) for r in readings]
                for item in reading_items:
                    item["alert"]=""
                    if float(item["reading"] or 0)==0:
                        item["alert"]="Chỉ số bằng 0, cần kiểm tra"
                    elif item["status"]=="Đã duyệt":
                        prior=db.execute("SELECT TOP 3 usage FROM meter_readings WHERE contract_id=? AND utility=? AND month<? AND status=N'Đã duyệt' AND usage IS NOT NULL ORDER BY month DESC",(item["contract_id"],item["utility"],item["month"])).fetchall()
                        if prior:
                            average=sum(float(r[0] or 0) for r in prior)/len(prior)
                            usage=float(item["usage"] or 0)
                            if usage>max(average*2,average+10): item["alert"]="Tiêu thụ tăng bất thường so với các kỳ trước"
                payments = db.execute("SELECT TOP 100 id,date,tenant,room,description,amount,note FROM payments ORDER BY date DESC,id DESC").fetchall()
                leads = db.execute("SELECT id,name,phone,email,room_id,contact_date,status,source,note FROM leads ORDER BY contact_date DESC,id DESC").fetchall()
                stats = {"rooms":len(rooms),"vacant":sum(1 for r in rooms if r["status"]=="Trống"),"occupied":sum(1 for r in rooms if r["status"]=="Đang thuê"),"tenants":sum(1 for c in contracts if c["status"]=="Đang thuê"),"unpaid":sum(1 for i in invoices if i["status"]!="Đã thanh toán"),"unpaid_total":sum(float(i["total"] or 0) for i in invoices if i["status"]!="Đã thanh toán")}
                _json(self, payload={"buildings":[dict(r) for r in buildings],"rooms":[dict(r) for r in rooms],"contracts":[dict(r) for r in contracts],"invoices":invoice_items,"readings":reading_items,"payments":[dict(r) for r in payments],"leads":[dict(r) for r in leads],"stats":stats,"landlord_profile":_read_landlord_profile(db)}); return
            if user["role"] == "admin" and path == "/api/admin/workflow":
                deposits=db.execute("SELECT d.*,r.status AS room_status FROM workflow_deposits d JOIN rooms r ON r.id=d.room_id ORDER BY d.id DESC").fetchall()
                assets=db.execute("SELECT a.*,r.building FROM workflow_assets a JOIN rooms r ON r.id=a.room_id ORDER BY r.building,a.room_id,a.name").fetchall()
                asset_configs={}
                for config in db.execute("SELECT [key],value FROM settings WHERE [key] LIKE ?", ("room_assets:%",)).fetchall():
                    try:
                        room_key=config["key"][len("room_assets:"):]
                        configured=json.loads(config["value"])
                        if isinstance(configured,list): asset_configs[room_key]=set(str(name) for name in configured)
                    except (TypeError,ValueError):
                        continue
                assets=[dict(asset) for asset in assets if str(asset["room_id"]) not in asset_configs or asset["name"] in asset_configs[str(asset["room_id"])]]
                handovers=db.execute("SELECT h.*,c.room_id,c.tenant FROM workflow_handover h JOIN contracts c ON c.id=h.contract_id ORDER BY h.created_at DESC,h.id DESC").fetchall()
                handover_items=[]
                for row in handovers:
                    item=dict(row)
                    item["items"]=[dict(x) for x in db.execute("SELECT id,name,condition,classification,expense,CASE WHEN photo_data IS NULL THEN 0 ELSE 1 END AS has_photo FROM workflow_handover_items WHERE record_id=? ORDER BY name",(item["id"],)).fetchall()]
                    handover_items.append(item)
                services=db.execute("SELECT s.*,c.room_id,c.tenant FROM workflow_services s JOIN contracts c ON c.id=s.contract_id ORDER BY c.room_id,s.service_name").fetchall()
                close_readings=db.execute("SELECT r.*,c.room_id,c.tenant FROM workflow_close_readings r JOIN contracts c ON c.id=r.contract_id ORDER BY r.month DESC,r.contract_id,r.utility").fetchall()
                moveouts=db.execute("SELECT m.*,c.room_id,c.tenant FROM workflow_moveouts m JOIN contracts c ON c.id=m.contract_id ORDER BY m.planned_date DESC,m.id DESC").fetchall()
                liquidations=db.execute("SELECT l.*,c.room_id,c.tenant FROM workflow_liquidations l JOIN contracts c ON c.id=l.contract_id ORDER BY l.closed_at DESC").fetchall()
                transfers=db.execute("SELECT t.*,c.tenant FROM workflow_room_transfers t JOIN contracts c ON c.id=t.contract_id ORDER BY t.transferred_at DESC,t.id DESC").fetchall()
                renewal_rows=db.execute("SELECT * FROM workflow_renewals ORDER BY created_at DESC").fetchall()
                renewals=[]
                for row in renewal_rows:
                    item=dict(row);item["document_json"]=json.loads(item["document_json"])
                    item["landlord_signature"]=base64.b64encode(item["landlord_signature"]).decode() if item["landlord_signature"] else None
                    item["tenant_signature"]=base64.b64encode(item["tenant_signature"]).decode() if item["tenant_signature"] else None
                    renewals.append(item)
                _json(self,payload={"deposits":[dict(x) for x in deposits],"assets":[dict(x) for x in assets],"handovers":handover_items,"services":[dict(x) for x in services],"close_readings":[dict(x) for x in close_readings],"moveouts":[dict(x) for x in moveouts],"liquidations":[dict(x) for x in liquidations],"transfers":[dict(x) for x in transfers],"renewals":renewals}); return
            if user["role"] == "admin" and path == "/api/admin/invoice-details":
                invoice_id = parse_qs(urlparse(self.path).query).get("id", [""])[0]
                invoice = db.execute("SELECT i.id,i.month,i.due,i.status,c.room_id,c.tenant FROM invoices i JOIN contracts c ON c.id=i.contract_id WHERE i.id=?", (invoice_id,)).fetchone()
                if not invoice:
                    _json(self, 404, {"error": "Không tìm thấy hóa đơn."}); return
                lines = db.execute("SELECT name,qty,unit,rate,amount FROM lines WHERE invoice_id=? ORDER BY id", (invoice_id,)).fetchall()
                _json(self, payload={"invoice":dict(invoice),"lines":[dict(line) for line in lines]}); return
            if user["role"] == "admin" and path == "/api/admin/workflow-item-image":
                item_id=parse_qs(urlparse(self.path).query).get("id",[""])[0]
                row=db.execute("SELECT photo_data,photo_mime FROM workflow_handover_items WHERE id=?",(item_id,)).fetchone()
                if not row or not row["photo_data"]: self.send_error(404); return
                raw=bytes(row["photo_data"]); mime=row["photo_mime"] or "image/jpeg"
                self.send_response(200); self.send_header("Content-Type",mime); self.send_header("Content-Length",str(len(raw))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(raw); return
            if user["role"] == "admin" and path == "/api/admin/id-image":
                contract_id=parse_qs(urlparse(self.path).query).get("contract",[""])[0]
                side=parse_qs(urlparse(self.path).query).get("side",["front"])[0]
                if side=="back": row=db.execute("SELECT back_image,back_image_mime FROM contract_identity_records WHERE contract_id=?",(contract_id,)).fetchone()
                else: row=db.execute("SELECT id_image,id_image_mime FROM contracts WHERE id=?",(contract_id,)).fetchone()
                image=row["back_image"] if side=="back" and row else row["id_image"] if row else None
                mime=row["back_image_mime"] if side=="back" and row else row["id_image_mime"] if row else None
                if not image: self.send_error(404); return
                raw=bytes(image); mime=mime or "image/jpeg"
                self.send_response(200); self.send_header("Content-Type",mime); self.send_header("Content-Length",str(len(raw))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(raw); return
            if user["role"] == "admin" and path == "/api/admin/meter-image":
                reading_id=parse_qs(urlparse(self.path).query).get("id",[""])[0]
                row=db.execute("SELECT image_data,image_mime FROM meter_readings WHERE id=?",(reading_id,)).fetchone()
                if not row or not row["image_data"]: self.send_error(404); return
                raw=bytes(row["image_data"]); mime=row["image_mime"] or "image/jpeg"
                self.send_response(200); self.send_header("Content-Type",mime); self.send_header("Content-Length",str(len(raw))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(raw); return
            if user["role"] != "tenant" or not user["contract_id"]:
                _json(self, 403, {"error": "Chức năng này dành cho khách thuê."}); return
            if path == "/api/invoices":
                _json(self, payload={"invoices": _invoice_json(db, user["contract_id"])}); return
            if path == "/api/notifications":
                rows = db.execute("SELECT TOP 50 id,title,body,created_at,read_at FROM notifications WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
                _json(self, payload={"notifications": [dict(r) for r in rows]}); return
            if path == "/api/readings":
                rows = db.execute("SELECT id,month,utility,reading,previous_reading,usage,ocr_reading,status,created_at FROM meter_readings WHERE contract_id=? ORDER BY month DESC", (user["contract_id"],)).fetchall()
                _json(self, payload={"readings": [dict(r) for r in rows]}); return
            _json(self, 404, {"error": "Không tìm thấy chức năng."})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/contract/invite/otp":
            try: data=_body(self)
            except (ValueError,json.JSONDecodeError): _json(self,400,{"error":"Dữ liệu gửi lên không hợp lệ."}); return
            raw=str(data.get("token","")); token_hash=hashlib.sha256(raw.encode()).hexdigest()
            with connect() as db:
                invite=db.execute("SELECT * FROM contract_signing_invites WHERE token_hash=?",(token_hash,)).fetchone()
                if not invite or invite["used_at"] or invite["expires_at"]<datetime.now().isoformat(timespec="seconds"):
                    _json(self,410,{"error":"Liên kết mời ký đã hết hạn hoặc đã dùng."}); return
                code,error=_issue_demo_contract_otp(db,invite["contract_id"])
                if error: _json(self,409,{"error":error}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                details=json.dumps({"mode":"demo","expires_in_seconds":300},separators=(",",":"))
                db.execute("INSERT INTO contract_identity_audit(contract_id,actor_user_id,action,details_json,ip,user_agent,created_at) VALUES(?,NULL,?,?,?,?,?)",(invite["contract_id"],"otp_demo_issued",details,str(self.client_address[0] if self.client_address else "")[:100],str(self.headers.get("User-Agent",""))[:500],stamp))
                _json(self,payload={"mode":"demo","demo_code":code,"expires_in_seconds":300,"message":"OTP demo hiển thị tại trang này; chưa gửi SMS thật."}); return
        if path == "/api/contract/invite/sign":
            try: data=_body(self)
            except (ValueError,json.JSONDecodeError): _json(self,400,{"error":"Dữ liệu gửi lên không hợp lệ hoặc quá lớn."}); return
            raw=str(data.get("token",""))
            try: signature=_contract_signature(data)
            except ValueError as exc: _json(self,400,{"error":str(exc)}); return
            if not data.get("consent"): _json(self,400,{"error":"Bạn cần xác nhận đã đọc và đồng ý hợp đồng."}); return
            with connect() as db:
                token_hash=hashlib.sha256(raw.encode()).hexdigest(); invite=db.execute("SELECT * FROM contract_signing_invites WHERE token_hash=?",(token_hash,)).fetchone()
                if not invite or invite["used_at"] or invite["expires_at"] < datetime.now().isoformat(timespec="seconds"):
                    _json(self,410,{"error":"Liên kết đã hết hạn hoặc đã được sử dụng."}); return
                doc=db.execute("SELECT * FROM contract_documents WHERE contract_id=?",(invite["contract_id"],)).fetchone()
                if not doc or doc["status"]!="Chờ khách ký" or not hmac.compare_digest(doc["document_hash"],invite["document_hash"]) or not hmac.compare_digest(hashlib.sha256(doc["document_json"].encode()).hexdigest(),doc["document_hash"]):
                    _json(self,409,{"error":"Hợp đồng đã thay đổi hoặc không còn chờ ký."}); return
                otp_error=_consume_contract_otp(db,invite["contract_id"],data.get("otp"))
                if otp_error: _json(self,400,{"error":otp_error}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                claimed=db.execute("UPDATE contract_signing_invites SET used_at=? WHERE token_hash=? AND used_at IS NULL",(stamp,token_hash))
                if getattr(claimed,"rowcount",1)!=1: _json(self,410,{"error":"Liên kết đã được sử dụng."}); return
                db.execute("UPDATE contract_documents SET tenant_signature=?,tenant_signed_at=?,tenant_consent=?,status=?,updated_at=? WHERE contract_id=? AND status=?",(signature,stamp,"Khách thuê xác nhận đã đọc và đồng ý nội dung hợp đồng điện tử qua liên kết email.","Chờ chủ trọ xác nhận",stamp,invite["contract_id"],"Chờ khách ký"))
                db.execute("UPDATE contracts SET status=N'Chờ chủ trọ xác nhận' WHERE id=?",(invite["contract_id"],))
                _contract_audit(db,self,invite["contract_id"],None,"tenant_contract_signed",{"method":"email_link","otp_mode":"demo"})
                for admin in db.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall(): _notify(db,admin["id"],"Hợp đồng chờ chủ trọ xác nhận",f"Khách thuê đã ký hợp đồng {invite['contract_id']} qua liên kết email.")
                _json(self,payload={"ok":True,"status":"Chờ chủ trọ xác nhận","signed_at":stamp}); return
        try:
            data = _body(self)
        except (ValueError, json.JSONDecodeError):
            _json(self, 400, {"error": "Dữ liệu gửi lên không hợp lệ hoặc quá lớn."}); return
        if path == "/api/webhooks/sepay":
            api_key=os.environ.get("TRONHA_SEPAY_API_KEY", "")
            supplied=self.headers.get("Authorization", "")
            if not api_key:
                _json(self, 503, {"success": False, "error": "SePay chưa được cấu hình trên máy chủ."}); return
            if not hmac.compare_digest(supplied, f"Apikey {api_key}"):
                _json(self, 401, {"success": False, "error": "Webhook key không hợp lệ."}); return
            result=_apply_sepay_transaction(data)
            _json(self, payload={"success": True, "result": result}); return
        if path == "/api/login":
            with connect() as db:
                row = db.execute("SELECT * FROM users WHERE username=? AND active=1", (str(data.get("username", "")).strip().lower(),)).fetchone()
                if not row or not check_password(str(data.get("password", "")), row["password_hash"]):
                    _json(self, 401, {"error": "Tên đăng nhập hoặc mật khẩu không đúng."}); return
                token = secrets.token_urlsafe(32)
                db.execute("INSERT INTO sessions VALUES(?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), row["id"], int(time.time()) + 60 * 60 * 24 * 30))
                _json(self, payload={"token": token, "name": row["display_name"], "role": row["role"]}); return
        if path == "/api/setup-admin":
            username=str(data.get("username","")).strip().lower(); password=str(data.get("password",""))
            if len(username)<3 or len(password)<10: _json(self,400,{"error":"Tên đăng nhập cần ít nhất 3 ký tự, mật khẩu ít nhất 10 ký tự."}); return
            with _write_lock, connect() as db:
                if db.execute("SELECT 1 FROM users WHERE role='admin' AND active=1").fetchone(): _json(self,409,{"error":"Admin đã được thiết lập. Hãy đăng nhập bằng tài khoản hiện có."}); return
                db.execute("INSERT INTO users(username,display_name,password_hash,role,created_at) VALUES(?,?,?,?,?)",(username,"Chủ trọ",hash_password(password),"admin",datetime.now().isoformat(timespec="minutes")))
                _json(self,payload={"ok":True}); return
        if path == "/api/logout":
            with connect() as db:
                token = _token(self)
                db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),)); _json(self); return
        with connect() as db:
            user = _user(db, self)
            if not user:
                _json(self, 401, {"error": "Vui lòng đăng nhập lại."}); return
            if path == "/api/tenant/renewal-otp":
                if user["role"]!="tenant" or not user["contract_id"]: _json(self,403,{"error":"Chức năng này chỉ dành cho khách thuê."}); return
                renewal=db.execute("SELECT id FROM workflow_renewals WHERE contract_id=? AND status=N'Chờ khách ký' ORDER BY created_at DESC",(user["contract_id"],)).fetchone()
                if not renewal: _json(self,409,{"error":"Không có đề nghị gia hạn đang chờ ký."}); return
                if os.environ.get("SMS_OTP_MODE","disabled").lower()!="demo": _json(self,503,{"error":"Chưa cấu hình nhà cung cấp OTP. Bản demo chưa gửi SMS thật."}); return
                now=datetime.now();stamp=now.isoformat(timespec="seconds");old=db.execute("SELECT issued_at,used_at FROM contract_signing_otps WHERE contract_id=?",(renewal["id"],)).fetchone()
                if old and not old["used_at"] and old["issued_at"]>(now-timedelta(seconds=60)).isoformat(timespec="seconds"): _json(self,429,{"error":"Vui lòng chờ 60 giây trước khi yêu cầu mã mới."}); return
                code=f"{secrets.randbelow(1_000_000):06d}";salt=secrets.token_hex(16);digest=hashlib.pbkdf2_hmac("sha256",code.encode(),bytes.fromhex(salt),120_000).hex();expires=(now+timedelta(minutes=5)).isoformat(timespec="seconds")
                if old: db.execute("UPDATE contract_signing_otps SET code_hash=?,salt=?,issued_at=?,expires_at=?,attempts=0,used_at=NULL WHERE contract_id=?",(digest,salt,stamp,expires,renewal["id"]))
                else: db.execute("INSERT INTO contract_signing_otps(contract_id,code_hash,salt,issued_at,expires_at,attempts,used_at) VALUES(?,?,?,?,?,0,NULL)",(renewal["id"],digest,salt,stamp,expires))
                db.execute("INSERT INTO contract_identity_audit(contract_id,actor_user_id,action,details_json,ip,user_agent,created_at) VALUES(?,?,?,?,?,?,?)",(user["contract_id"],user["id"],"renewal_otp_demo_issued",json.dumps({"renewal_id":renewal["id"],"mode":"demo"}),str(self.client_address[0] if self.client_address else "")[:100],str(self.headers.get("User-Agent",""))[:500],stamp))
                _json(self,payload={"mode":"demo","demo_code":code,"expires_in_seconds":300,"message":"OTP demo hiển thị tại đây; chưa gửi SMS thật."}); return
            if path == "/api/tenant/renewal-sign":
                if user["role"]!="tenant" or not user["contract_id"]: _json(self,403,{"error":"Chức năng này chỉ dành cho khách thuê."}); return
                renewal_id=str(data.get("renewal_id",""));row=db.execute("SELECT * FROM workflow_renewals WHERE id=? AND contract_id=?",(renewal_id,user["contract_id"])).fetchone()
                if not row or row["status"]!="Chờ khách ký": _json(self,409,{"error":"Đề nghị gia hạn không còn chờ chữ ký."}); return
                if not hmac.compare_digest(hashlib.sha256(row["document_json"].encode()).hexdigest(),row["document_hash"]): _json(self,409,{"error":"Nội dung đề nghị đã thay đổi; chưa thể ký."}); return
                try: signature=_contract_signature(data)
                except ValueError as exc: _json(self,400,{"error":str(exc)}); return
                otp_error=_consume_contract_otp(db,renewal_id,data.get("otp"))
                if otp_error: _json(self,400,{"error":otp_error}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                db.execute("UPDATE workflow_renewals SET tenant_signature=?,tenant_signed_at=?,status=N'Chờ chủ trọ xác nhận',updated_at=? WHERE id=? AND status=N'Chờ khách ký'",(signature,stamp,stamp,renewal_id))
                _contract_audit(db,self,user["contract_id"],user["id"],"tenant_renewal_signed",{"renewal_id":renewal_id,"document_hash":row["document_hash"]})
                for admin in db.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall(): _notify(db,admin["id"],"Khách đã ký đề nghị gia hạn",f"Khách thuê đã ký đề nghị gia hạn {renewal_id}. Hãy kiểm tra và xác nhận.")
                _json(self,payload={"ok":True,"status":"Chờ chủ trọ xác nhận"}); return
            if path == "/api/contract/otp":
                if user["role"]!="tenant" or not user["contract_id"]: _json(self,403,{"error":"Chức năng này chỉ dành cho khách thuê."}); return
                code,error=_issue_demo_contract_otp(db,user["contract_id"])
                if error: _json(self,409,{"error":error}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                details=json.dumps({"mode":"demo","expires_in_seconds":300},separators=(",",":"))
                db.execute("INSERT INTO contract_identity_audit(contract_id,actor_user_id,action,details_json,ip,user_agent,created_at) VALUES(?,?,?,?,?,?,?)",(user["contract_id"],user["id"],"otp_demo_issued",details,str(self.client_address[0] if self.client_address else "")[:100],str(self.headers.get("User-Agent",""))[:500],stamp))
                _json(self,payload={"mode":"demo","demo_code":code,"expires_in_seconds":300,"message":"OTP demo hiển thị tại trang này; chưa gửi SMS thật."}); return
            if path == "/api/contract/sign":
                if user["role"] != "tenant" or not user["contract_id"]:
                    _json(self,403,{"error":"Chức năng này chỉ dành cho khách thuê."}); return
                document=db.execute("SELECT * FROM contract_documents WHERE contract_id=?",(user["contract_id"],)).fetchone()
                if not document or document["status"]!="Chờ khách ký":
                    _json(self,409,{"error":"Hợp đồng chưa sẵn sàng để khách thuê ký."}); return
                content_hash=hashlib.sha256(document["document_json"].encode()).hexdigest()
                if not hmac.compare_digest(content_hash,document["document_hash"]):
                    _json(self,409,{"error":"Nội dung hợp đồng đã thay đổi. Chưa thể ký bản này."}); return
                try:
                    signature=_contract_signature(data)
                except ValueError as exc:
                    _json(self,400,{"error":str(exc)}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                if not document["landlord_signature"]:
                    _json(self,409,{"error":"Hợp đồng chưa có chữ ký của chủ trọ."}); return
                otp_error=_consume_contract_otp(db,user["contract_id"],data.get("otp"))
                if otp_error: _json(self,400,{"error":otp_error}); return
                db.execute("UPDATE contract_documents SET tenant_signature=?,tenant_signed_at=?,tenant_consent=?,status=?,updated_at=? WHERE contract_id=? AND status=?",
                           (signature,stamp,"Khách thuê xác nhận đã đọc và đồng ý nội dung hợp đồng điện tử.","Chờ chủ trọ xác nhận",stamp,user["contract_id"],"Chờ khách ký"))
                db.execute("UPDATE contracts SET status=N'Chờ chủ trọ xác nhận' WHERE id=?",(user["contract_id"],))
                _contract_audit(db,self,user["contract_id"],user["id"],"tenant_contract_signed",{"method":"tenant_portal","otp_mode":"demo"})
                admins=db.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall()
                for admin in admins:
                    _notify(db,admin["id"],"Hợp đồng chờ chủ trọ xác nhận",f"Khách thuê đã ký hợp đồng {user['contract_id']}. Vui lòng mở hợp đồng để duyệt và xác nhận.")
                _json(self,payload={"ok":True,"status":"Chờ chủ trọ xác nhận","signed_at":stamp}); return
            if user["role"] == "admin" and path == "/api/admin/leads":
                action=str(data.get("action","create")); name=str(data.get("name","" )).strip(); email_value=str(data.get("email","")).strip(); room_id=str(data.get("room_id","")).strip() or None; contact_date=str(data.get("contact_date","")).strip(); note=str(data.get("note","")).strip()
                statuses=("Mới tiếp nhận","Đã liên hệ","Đã hẹn xem","Đã xem phòng","Chờ đặt cọc","Không thuê")
                if action=="create":
                    try: phone=_normalize_vietnam_phone(data.get("phone"))
                    except ValueError as exc: _json(self,400,{"error":str(exc)}); return
                    if not name: _json(self,400,{"error":"Cần nhập họ tên khách quan tâm."}); return
                    if room_id and not db.execute("SELECT 1 FROM rooms WHERE id=?",(room_id,)).fetchone(): _json(self,400,{"error":"Phòng quan tâm không tồn tại."}); return
                    if contact_date:
                        try: datetime.strptime(contact_date,"%Y-%m-%dT%H:%M")
                        except ValueError: _json(self,400,{"error":"Lịch hẹn không hợp lệ."}); return
                    db.execute("INSERT INTO leads(name,phone,email,room_id,contact_date,status,source,note) VALUES(?,?,?,?,?,N'Mới tiếp nhận',N'Khách hỏi thuê',?)",(name,phone,email_value,room_id,contact_date,note))
                    _json(self,payload={"ok":True}); return
                try: lead_id=int(data.get("id",0))
                except (TypeError,ValueError): _json(self,400,{"error":"Hồ sơ khách không hợp lệ."}); return
                if action=="incident_status":
                    status=str(data.get("status",""));allowed=("Mới","Đang xử lý","Chờ khách xác nhận","Đã xử lý")
                    if status not in allowed or not db.execute("SELECT 1 FROM leads WHERE id=? AND source=N'Báo cáo sự cố'",(lead_id,)).fetchone(): _json(self,400,{"error":"Báo cáo sự cố hoặc trạng thái không hợp lệ."}); return
                    db.execute("UPDATE leads SET status=? WHERE id=?",(status,lead_id));_json(self,payload={"ok":True});return
                if action in ("status","assign_room","update"):
                    lead=db.execute("SELECT id FROM leads WHERE id=? AND (source IS NULL OR source<>N'Báo cáo sự cố')",(lead_id,)).fetchone()
                    if not lead: _json(self,404,{"error":"Không tìm thấy khách hỏi thuê."}); return
                    if action=="status":
                        status=str(data.get("status",""))
                        if status not in statuses: _json(self,400,{"error":"Trạng thái khách không hợp lệ."}); return
                        db.execute("UPDATE leads SET status=? WHERE id=?",(status,lead_id))
                    elif action=="assign_room":
                        room_id=str(data.get("room_id","")).strip()
                        room=db.execute("SELECT status FROM rooms WHERE id=?",(room_id,)).fetchone() if room_id else None
                        current=db.execute("SELECT room_id FROM leads WHERE id=?",(lead_id,)).fetchone()
                        if room_id and (not room or (room["status"]!="Trống" and str(current["room_id"] or "")!=room_id)): _json(self,400,{"error":"Chỉ gán phòng đang trống cho khách quan tâm."}); return
                        db.execute("UPDATE leads SET room_id=? WHERE id=?",(room_id or None,lead_id))
                    else:
                        contact_date=str(data.get("contact_date","")).strip();note=str(data.get("note","")).strip()
                        if contact_date:
                            try: datetime.strptime(contact_date,"%Y-%m-%dT%H:%M")
                            except ValueError: _json(self,400,{"error":"Lịch hẹn không hợp lệ."}); return
                        db.execute("UPDATE leads SET contact_date=?,note=? WHERE id=?",(contact_date,note,lead_id))
                    _json(self,payload={"ok":True}); return
                _json(self,400,{"error":"Thao tác khách quan tâm không được hỗ trợ."}); return
            if user["role"] == "admin" and path.startswith("/api/admin/workflow/"):
                now=datetime.now().date()
                stamp=datetime.now().isoformat(timespec="minutes")
                if path == "/api/admin/workflow/deposit":
                    room_id=str(data.get("room_id","")).strip(); name=str(data.get("tenant_name","")).strip(); phone=str(data.get("phone","")).strip(); planned=str(data.get("expected_move_in","")).strip()
                    try:
                        phone=_normalize_vietnam_phone(phone)
                        amount=float(data.get("amount")); datetime.strptime(planned,"%Y-%m-%d")
                        if not room_id or not name or not phone or amount<=0: raise ValueError()
                    except (TypeError,ValueError) as exc: _json(self,400,{"error":str(exc) or "Nhập phòng, người đặt, số điện thoại, ngày dự kiến và tiền cọc hợp lệ."}); return
                    room=db.execute("SELECT status FROM rooms WHERE id=?",(room_id,)).fetchone()
                    if not room or room["status"]!="Trống": _json(self,409,{"error":"Chỉ nhận cọc cho phòng đang trống."}); return
                    lead_id=data.get("lead_id")
                    if lead_id:
                        lead=db.execute("SELECT id,name,phone,room_id,status,source FROM leads WHERE id=?",(int(lead_id),)).fetchone()
                        if not lead or lead["source"]=="Báo cáo sự cố" or lead["status"] in ("Đã chốt","Không thuê") or (lead["room_id"] and str(lead["room_id"])!=room_id):
                            _json(self,409,{"error":"Hồ sơ khách không còn phù hợp với phòng đang đặt cọc."}); return
                        if name!=lead["name"] or phone!=lead["phone"]: _json(self,400,{"error":"Tên và số điện thoại đặt cọc phải khớp hồ sơ khách quan tâm."}); return
                    db.execute("INSERT INTO workflow_deposits(room_id,tenant_name,phone,expected_move_in,amount,received_at,status) VALUES(?,?,?,?,?,?,N'Đang giữ')",(room_id,name,phone,planned,amount,stamp))
                    if lead_id: db.execute("UPDATE leads SET room_id=?,status=N'Đã đặt cọc' WHERE id=?",(room_id,int(lead_id)))
                    db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,N'Tiền đặt cọc giữ phòng')",(stamp,name,room_id,"Nhận cọc giữ phòng",amount))
                    db.execute("UPDATE rooms SET status=N'Đã đặt cọc' WHERE id=?",(room_id,))
                    _json(self,payload={"ok":True}); return
                if path == "/api/admin/workflow/deposit-cancel":
                    deposit_id=int(data.get("deposit_id",0)); row=db.execute("SELECT room_id,status,amount,tenant_name,phone FROM workflow_deposits WHERE id=?",(deposit_id,)).fetchone()
                    if not row or row["status"]!="Đang giữ": _json(self,409,{"error":"Phiếu cọc không còn ở trạng thái đang giữ."}); return
                    db.execute("UPDATE workflow_deposits SET status=N'Đã hủy' WHERE id=?",(deposit_id,))
                    db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,N'Hoàn cọc phiếu đã hủy')",(datetime.now().isoformat(timespec="minutes"),row["tenant_name"],row["room_id"],f"Hoàn cọc phiếu {deposit_id}",-float(row["amount"] or 0)))
                    db.execute("UPDATE leads SET status=N'Chờ đặt cọc' WHERE room_id=? AND phone=? AND status=N'Đã đặt cọc'",(row["room_id"],row["phone"]))
                    if not db.execute("SELECT 1 FROM workflow_deposits WHERE room_id=? AND status=N'Đang giữ'",(row["room_id"],)).fetchone(): db.execute("UPDATE rooms SET status=N'Trống' WHERE id=?",(row["room_id"],))
                    _json(self,payload={"ok":True}); return
                if path == "/api/admin/workflow/assets":
                    room_id=str(data.get("room_id","")).strip(); name=str(data.get("name","")).strip()
                    try: quantity=int(data.get("quantity",1)); value=float(data.get("value",0));
                    except (TypeError,ValueError): _json(self,400,{"error":"Số lượng và giá trị tài sản chưa hợp lệ."}); return
                    if not room_id or not name or quantity<1 or value<0 or not db.execute("SELECT 1 FROM rooms WHERE id=?",(room_id,)).fetchone(): _json(self,400,{"error":"Chọn phòng hợp lệ, nhập tên tài sản, số lượng dương và giá trị không âm."}); return
                    try: db.execute("INSERT INTO workflow_assets(room_id,name,quantity,value) VALUES(?,?,?,?)",(room_id,name,quantity,value))
                    except Exception: _json(self,409,{"error":"Tên tài sản đã tồn tại trong phòng hoặc phòng không hợp lệ."}); return
                    _json(self,payload={"ok":True}); return
                if path == "/api/admin/workflow/assets/room":
                    room_id=str(data.get("room_id", "")).strip()
                    assets=data.get("assets")
                    if not room_id or not isinstance(assets, list) or not db.execute("SELECT 1 FROM rooms WHERE id=?", (room_id,)).fetchone():
                        _json(self,400,{"error":"Chọn phòng và danh sách nội thất hợp lệ."}); return
                    names=[]; seen_names=set()
                    for item in assets:
                        name=str(item).strip()
                        if not name or len(name)>255:
                            _json(self,400,{"error":"Tên nội thất không hợp lệ."}); return
                        normalized=name.casefold()
                        if normalized not in seen_names:
                            seen_names.add(normalized); names.append(name)
                    if len(names)>30:
                        _json(self,400,{"error":"Mỗi phòng chỉ lưu tối đa 30 loại nội thất."}); return
                    for name in names:
                        # Compare through the database collation: MySQL's
                        # utf8mb4_0900_ai_ci treats casing/accent variants as equal.
                        if not db.execute("SELECT 1 FROM workflow_assets WHERE room_id=? AND name=?", (room_id,name)).fetchone():
                            db.execute("INSERT INTO workflow_assets(room_id,name,quantity,value) VALUES(?,?,1,0)", (room_id,name))
                    config_key=f"room_assets:{room_id}"
                    serialized=json.dumps(names,ensure_ascii=False)
                    if db.execute("SELECT 1 FROM settings WHERE [key]=?", (config_key,)).fetchone():
                        db.execute("UPDATE settings SET value=? WHERE [key]=?", (serialized,config_key))
                    else:
                        db.execute("INSERT INTO settings([key],value) VALUES(?,?)", (config_key,serialized))
                    _json(self,payload={"ok":True,"count":len(names)}); return
                if path == "/api/admin/workflow/service":
                    contract_id=str(data.get("contract","")).strip(); name=str(data.get("service_name","")).strip(); unit=str(data.get("unit","tháng")).strip(); calculation=str(data.get("calculation","Cố định theo tháng"))
                    try: rate=float(data.get("unit_rate",0))
                    except (TypeError,ValueError): _json(self,400,{"error":"Đơn giá dịch vụ không hợp lệ."}); return
                    document=db.execute("SELECT status,landlord_signature,tenant_signature FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone()
                    if not db.execute("SELECT 1 FROM contracts WHERE id=? AND status=N'Chờ bàn giao'",(contract_id,)).fetchone() or not document or document["status"]!="Đã ký" or not document["landlord_signature"] or not document["tenant_signature"]: _json(self,409,{"error":"Chưa thể thêm dịch vụ: hợp đồng điện tử cần đủ chữ ký của chủ trọ và khách thuê."}); return
                    if not name or rate<0 or calculation not in ("Cố định theo tháng","Theo đầu người","Theo chỉ số"): _json(self,400,{"error":"Tên dịch vụ, đơn giá hoặc cách tính không hợp lệ."}); return
                    existing=db.execute("SELECT id FROM workflow_services WHERE contract_id=? AND service_name=?",(contract_id,name)).fetchone()
                    if existing: db.execute("UPDATE workflow_services SET unit=?,calculation=?,unit_rate=? WHERE id=?",(unit,calculation,rate,existing["id"]))
                    else: db.execute("INSERT INTO workflow_services(contract_id,service_name,unit,calculation,unit_rate) VALUES(?,?,?,?,?)",(contract_id,name,unit,calculation,rate))
                    _json(self,payload={"ok":True}); return
                if path == "/api/admin/workflow/handover":
                    contract_id=str(data.get("contract","")).strip(); c=db.execute("SELECT * FROM contracts WHERE id=?",(contract_id,)).fetchone()
                    if not c or c["status"]!="Chờ bàn giao": _json(self,409,{"error":"Hợp đồng không ở trạng thái chờ bàn giao."}); return
                    document=db.execute("SELECT status,landlord_signature,tenant_signature FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone()
                    if not document or document["status"]!="Đã ký" or not document["landlord_signature"] or not document["tenant_signature"]: _json(self,409,{"error":"Chưa thể bàn giao: hợp đồng điện tử cần đủ chữ ký của chủ trọ và khách thuê."}); return
                    items=data.get("items") or []
                    try: initial={"Điện":float(data.get("electric")),"Nước":float(data.get("water"))}
                    except (TypeError,ValueError): _json(self,400,{"error":"Cần ghi chỉ số đầu kỳ cho cả điện và nước."}); return
                    if min(initial.values())<0: _json(self,400,{"error":"Chỉ số đầu kỳ không thể âm."}); return
                    try:
                        clean_items=[]
                        for item in items:
                            name=str(item.get("name","")).strip(); condition=str(item.get("condition","")); kind=str(item.get("classification","Bình thường")); expense=float(item.get("expense",0) or 0); photo=str(item.get("photo","")); raw=None; mime=None
                            if not name or kind not in ("Bình thường","Hao mòn tự nhiên","Hư hỏng do khách","Mất") or expense<0 or (expense>0 and kind not in ("Hư hỏng do khách","Mất")): raise ValueError()
                            if photo:
                                if not photo.startswith("data:image/") or ";base64," not in photo: raise ValueError()
                                mime,encoded=photo[5:].split(";base64,",1); raw=base64.b64decode(encoded,validate=True)
                                if mime not in ("image/jpeg","image/png","image/webp") or len(raw)>5*1024*1024: raise ValueError()
                            clean_items.append((name,condition,kind,expense,raw,mime))
                    except (AttributeError,TypeError,ValueError,base64.binascii.Error): _json(self,400,{"error":"Tình trạng tài sản hoặc chi phí không hợp lệ."}); return
                    try:
                        db.execute("INSERT INTO workflow_handover(contract_id,type,created_at,note,signed) VALUES(?,N'Bàn giao',?,?,1)",(contract_id,stamp,str(data.get("note",""))))
                        record=db.execute("SELECT id FROM workflow_handover WHERE contract_id=? AND type=N'Bàn giao'",(contract_id,)).fetchone()
                    except Exception: _json(self,409,{"error":"Biên bản bàn giao cho hợp đồng này đã được ghi."}); return
                    for asset_name,condition,classification,expense,photo_raw,photo_mime in clean_items:
                        asset=db.execute("SELECT id FROM workflow_assets WHERE room_id=? AND name=?",(c["room_id"],asset_name)).fetchone()
                        db.execute("INSERT INTO workflow_handover_items(record_id,asset_id,name,condition,classification,expense,photo_data,photo_mime) VALUES(?,?,?,?,?,?,?,?)",(record["id"],asset["id"] if asset else None,asset_name,condition,classification,expense,photo_raw,photo_mime))
                    for utility,reading in initial.items():
                        baseline=db.execute("SELECT 1 FROM workflow_meter_baselines WHERE contract_id=? AND utility=?",(contract_id,utility)).fetchone()
                        if baseline: db.execute("UPDATE workflow_meter_baselines SET reading=?,recorded_at=? WHERE contract_id=? AND utility=?",(reading,stamp,contract_id,utility))
                        else: db.execute("INSERT INTO workflow_meter_baselines(contract_id,utility,reading,recorded_at) VALUES(?,?,?,?)",(contract_id,utility,reading,stamp))
                    db.execute("UPDATE contracts SET status=N'Đang thuê' WHERE id=?",(contract_id,)); db.execute("UPDATE rooms SET status=N'Đang thuê' WHERE id=?",(c["room_id"],))
                    _json(self,payload={"ok":True}); return
                if path == "/api/admin/workflow/initial-invoice":
                    contract_id=str(data.get("contract","")).strip(); month=str(data.get("month",datetime.now().strftime("%Y-%m")))
                    c=db.execute("SELECT * FROM contracts WHERE id=? AND status=N'Đang thuê'",(contract_id,)).fetchone()
                    if not c: _json(self,404,{"error":"Cần hoàn thành bàn giao trước khi lập hóa đơn kỳ đầu."}); return
                    try: month_start=datetime.strptime(month+"-01","%Y-%m-%d").date()
                    except ValueError: _json(self,400,{"error":"Kỳ phải theo định dạng YYYY-MM."}); return
                    inv=_ensure_invoice(db,contract_id,month,"Kỳ đầu"); total=_recalculate_invoice(db,inv["id"])
                    start=datetime.strptime(c["start_date"],"%Y-%m-%d").date(); next_month=(month_start.replace(day=28)+timedelta(days=4)).replace(day=1); end=next_month-timedelta(days=1); days=max(0,(end-max(start,month_start)).days+1)
                    db.execute("UPDATE invoices SET invoice_type=N'Kỳ đầu',period_start=?,period_end=?,occupied_days=?,snapshot_total=? WHERE id=?",(max(start,month_start).isoformat(),end.isoformat(),days,total,inv["id"]))
                    deposit_paid=db.execute("SELECT COALESCE(SUM(amount),0) FROM workflow_deposits WHERE contract_id=? AND status=N'Đã chuyển hợp đồng'",(contract_id,)).fetchone()[0] or 0
                    deposit_due=max(0,float(c["deposit"] or 0)-float(deposit_paid))
                    if deposit_due and not db.execute("SELECT 1 FROM lines WHERE invoice_id=? AND name LIKE ?",(inv["id"],"Tiền cọc%")).fetchone(): db.execute("INSERT INTO lines(invoice_id,name,qty,unit,rate,amount) VALUES(?,N'Tiền cọc hợp đồng',1,N'khoản',?,?)",(inv["id"],deposit_due,deposit_due))
                    total=db.execute("SELECT COALESCE(SUM(amount),0) FROM lines WHERE invoice_id=?",(inv["id"],)).fetchone()[0] or 0
                    db.execute("UPDATE invoices SET snapshot_total=?,status=N'Chưa thanh toán' WHERE id=?",(total,inv["id"]))
                    tenant_user=db.execute("SELECT id FROM users WHERE contract_id=? AND active=1",(contract_id,)).fetchone()
                    if tenant_user: _notify(db,tenant_user["id"],"Hóa đơn kỳ đầu đã lập",f"Hóa đơn {inv['id']} phòng {c['room_id']} đã có trong mục Hóa đơn.")
                    _json(self,payload={"ok":True,"invoice":inv["id"],"total":total}); return
                if path == "/api/admin/workflow/moveout":
                    contract_id=str(data.get("contract","")).strip(); reported=str(data.get("reported_at",now.isoformat())); planned=str(data.get("planned_date","")).strip()
                    try: report_date=datetime.strptime(reported,"%Y-%m-%d").date(); planned_date=datetime.strptime(planned,"%Y-%m-%d").date()
                    except ValueError: _json(self,400,{"error":"Ngày báo và ngày dự kiến trả phải theo YYYY-MM-DD."}); return
                    c=db.execute("SELECT status FROM contracts WHERE id=?",(contract_id,)).fetchone()
                    if not c or c["status"]!="Đang thuê" or planned_date<report_date or report_date>now: _json(self,409,{"error":"Hợp đồng không hoạt động hoặc ngày báo/ngày trả chưa hợp lệ."}); return
                    try: db.execute("INSERT INTO workflow_moveouts(contract_id,reported_at,planned_date,note) VALUES(?,?,?,?)",(contract_id,reported,planned,str(data.get("note",""))))
                    except Exception: _json(self,409,{"error":"Hợp đồng đã có yêu cầu trả phòng đang chờ."}); return
                    _json(self,payload={"ok":True}); return
                if path == "/api/admin/workflow/return-inspection":
                    contract_id=str(data.get("contract","")).strip(); moveout=db.execute("SELECT * FROM workflow_moveouts WHERE contract_id=? AND status=N'Chờ đến ngày' ORDER BY id DESC",(contract_id,)).fetchone()
                    if not moveout or datetime.strptime(moveout["planned_date"],"%Y-%m-%d").date()>now: _json(self,409,{"error":"Chỉ kiểm tra trả phòng từ ngày trả đã xác nhận."}); return
                    month=str(data.get("month",now.strftime("%Y-%m"))); c=db.execute("SELECT * FROM contracts WHERE id=?",(contract_id,)).fetchone()
                    try: month_start=datetime.strptime(month,"%Y-%m").date().replace(day=1)
                    except ValueError: _json(self,400,{"error":"Kỳ chốt phải theo YYYY-MM."}); return
                    month_end=(month_start.replace(day=28)+timedelta(days=4)).replace(day=1)-timedelta(days=1)
                    items=data.get("items") or []
                    try: occupied_days=int(data.get("occupied_days"));
                    except (TypeError,ValueError): _json(self,400,{"error":"Số ngày ở tháng cuối không hợp lệ."}); return
                    if occupied_days<1 or occupied_days>month_end.day or moveout["planned_date"][:7]!=month: _json(self,400,{"error":"Số ngày ở phải hợp lệ với kỳ trả phòng đã chọn."}); return
                    try: final_readings={"Điện":float(data.get("electric")),"Nước":float(data.get("water"))}
                    except (TypeError,ValueError): _json(self,400,{"error":"Nhập chỉ số cuối cho cả điện và nước."}); return
                    if min(final_readings.values())<0: _json(self,400,{"error":"Chỉ số cuối không thể âm."}); return
                    final_usage={}
                    for utility,reading in final_readings.items():
                        current=db.execute("SELECT reading FROM meter_readings WHERE contract_id=? AND utility=? AND month=? AND status=N'Đã duyệt'",(contract_id,utility,month)).fetchone()
                        prior=db.execute("SELECT TOP 1 reading FROM meter_readings WHERE contract_id=? AND utility=? AND status=N'Đã duyệt' AND month<? ORDER BY month DESC",(contract_id,utility,month)).fetchone()
                        baseline=db.execute("SELECT reading FROM workflow_meter_baselines WHERE contract_id=? AND utility=?",(contract_id,utility)).fetchone()
                        previous=float(current[0]) if current else (float(prior[0]) if prior else (float(baseline[0]) if baseline else 0))
                        if reading<previous: _json(self,400,{"error":f"Chỉ số cuối {utility.lower()} nhỏ hơn lần ghi trước."}); return
                        final_usage[utility]=(previous,reading,reading-previous)
                    try:
                        clean_items=[]
                        for item in items:
                            name=str(item.get("name","")).strip(); condition=str(item.get("condition","")); kind=str(item.get("classification","Bình thường")); expense=float(item.get("expense",0) or 0); photo=str(item.get("photo","")); raw=None; mime=None
                            if not name or kind not in ("Bình thường","Hao mòn tự nhiên","Hư hỏng do khách","Mất") or expense<0 or (expense>0 and kind not in ("Hư hỏng do khách","Mất")): raise ValueError()
                            if photo:
                                if not photo.startswith("data:image/") or ";base64," not in photo: raise ValueError()
                                mime,encoded=photo[5:].split(";base64,",1); raw=base64.b64decode(encoded,validate=True)
                                if mime not in ("image/jpeg","image/png","image/webp") or len(raw)>5*1024*1024: raise ValueError()
                            clean_items.append((name,condition,kind,expense,raw,mime))
                    except (AttributeError,TypeError,ValueError,base64.binascii.Error): _json(self,400,{"error":"Chỉ hư hỏng do khách hoặc mất mới được tính phí."}); return
                    try:
                        db.execute("INSERT INTO workflow_handover(contract_id,type,created_at,note,signed) VALUES(?,N'Trả phòng',?,?,1)",(contract_id,stamp,str(data.get("note",""))))
                        record=db.execute("SELECT id FROM workflow_handover WHERE contract_id=? AND type=N'Trả phòng'",(contract_id,)).fetchone()
                    except Exception: _json(self,409,{"error":"Đã có biên bản trả phòng cho hợp đồng này."}); return
                    inv=_ensure_invoice(db,contract_id,month,"Quyết toán"); db.execute("UPDATE contracts SET end_date=? WHERE id=?",(moveout["planned_date"],contract_id)); _recalculate_invoice(db,inv["id"],occupied_days)
                    db.execute("DELETE FROM lines WHERE invoice_id=? AND name IN (N'Điện',N'Nước')",(inv["id"],))
                    room=db.execute("SELECT electric_rate,water_rate FROM rooms WHERE id=?",(c["room_id"],)).fetchone()
                    for utility,reading in final_readings.items():
                        previous,reading,usage=final_usage[utility]
                        db.execute("INSERT INTO workflow_close_readings(contract_id,month,utility,reading,previous_reading,usage) VALUES(?,?,?,?,?,?)",(contract_id,month,utility,reading,previous,usage))
                        rate=float((room["electric_rate"] if utility=="Điện" else room["water_rate"]) or 0)
                        db.execute("INSERT INTO lines(invoice_id,name,qty,unit,rate,amount) VALUES(?,?,?,?,?,?)",(inv["id"],f"{utility} quyết toán",usage,"kWh" if utility=="Điện" else "m³",rate,usage*rate))
                    amount=0
                    for name,condition,classification,expense,photo_raw,photo_mime in clean_items:
                        asset=db.execute("SELECT id FROM workflow_assets WHERE room_id=? AND name=?",(c["room_id"],name)).fetchone()
                        db.execute("INSERT INTO workflow_handover_items(record_id,asset_id,name,condition,classification,expense,photo_data,photo_mime) VALUES(?,?,?,?,?,?,?,?)",(record["id"],asset["id"] if asset else None,name,condition,classification,expense,photo_raw,photo_mime)); amount+=expense
                    if amount>0: db.execute("INSERT INTO lines(invoice_id,name,qty,unit,rate,amount) VALUES(?,N'Phát sinh hư hỏng / mất tài sản',1,N'khoản',?,?)",(inv["id"],amount,amount))
                    total=db.execute("SELECT COALESCE(SUM(amount),0) FROM lines WHERE invoice_id=?",(inv["id"],)).fetchone()[0] or 0
                    db.execute("UPDATE invoices SET invoice_type=N'Quyết toán',occupied_days=?,snapshot_total=?,status=N'Chưa thanh toán' WHERE id=?",(occupied_days,total,inv["id"]))
                    tenant_user=db.execute("SELECT id FROM users WHERE contract_id=? AND active=1",(contract_id,)).fetchone()
                    if tenant_user: _notify(db,tenant_user["id"],"Hóa đơn quyết toán đã lập",f"Hóa đơn cuối kỳ {inv['id']} phòng {c['room_id']} đã có trong mục Hóa đơn.")
                    _json(self,payload={"ok":True,"invoice":inv["id"],"total":total}); return
                if path == "/api/admin/workflow/liquidate":
                    contract_id=str(data.get("contract","")).strip(); keys_returned=bool(data.get("keys_returned")); c=db.execute("SELECT * FROM contracts WHERE id=? AND status=N'Đang thuê'",(contract_id,)).fetchone()
                    inspection=db.execute("SELECT id FROM workflow_handover WHERE contract_id=? AND type=N'Trả phòng' AND signed=1",(contract_id,)).fetchone()
                    moveout=db.execute("SELECT id FROM workflow_moveouts WHERE contract_id=? AND status=N'Chờ đến ngày' AND planned_date<=?",(contract_id,now.isoformat())).fetchone()
                    inv=db.execute("SELECT id FROM invoices WHERE contract_id=? AND invoice_type=N'Quyết toán' ORDER BY month DESC",(contract_id,)).fetchone()
                    if not c or not inspection or not moveout or not inv or not keys_returned: _json(self,409,{"error":"Cần đủ yêu cầu đã đến hạn, hóa đơn quyết toán, biên bản trả và xác nhận nhận chìa khóa."}); return
                    invoice_rows=db.execute("SELECT i.id,i.status,COALESCE(SUM(l.amount),0) AS total FROM invoices i LEFT JOIN lines l ON l.invoice_id=i.id WHERE i.contract_id=? GROUP BY i.id,i.status",(contract_id,)).fetchall()
                    debt=0
                    for row in invoice_rows:
                        if row["status"]=="Đã thanh toán": continue
                        paid=db.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE note=?",(row["id"],)).fetchone()[0] or 0
                        debt+=max(0,float(row["total"] or 0)-float(paid))
                    deposit=float(c["deposit"] or 0); applied=min(deposit,debt); refund=deposit-applied; due=debt-applied
                    if due>0.009: _json(self,409,{"error":f"Khách còn cần thanh toán {due:,.0f} đ trước khi đóng hợp đồng."}); return
                    days=int(db.execute("SELECT occupied_days FROM invoices WHERE id=?",(inv["id"],)).fetchone()[0] or 0)
                    db.execute("INSERT INTO workflow_liquidations(contract_id,invoice_id,closed_at,occupied_days,deposit,debt,deposit_applied,refund,amount_due,keys_returned) VALUES(?,?,?,?,?,?,?,?,?,1)",(contract_id,inv["id"],now.isoformat(),days,deposit,debt,applied,refund,due))
                    if refund>0: db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,N'Hoàn cọc thanh lý')",(stamp,c["tenant"],c["room_id"],f"Hoàn cọc hợp đồng {contract_id}",refund))
                    db.execute("UPDATE contracts SET status=N'Đã thanh lý' WHERE id=?",(contract_id,)); db.execute("UPDATE rooms SET status=N'Trống' WHERE id=?",(c["room_id"],)); db.execute("UPDATE users SET active=0 WHERE contract_id=?",(contract_id,)); db.execute("UPDATE workflow_moveouts SET status=N'Đã thực hiện' WHERE contract_id=? AND status=N'Chờ đến ngày'",(contract_id,))
                    _json(self,payload={"ok":True,"deposit_applied":applied,"refund":refund,"due":due}); return
            if user["role"] == "admin" and path == "/api/admin/close-period":
                month=str(data.get("month", "")).strip()
                action=str(data.get("action", "preview"))
                try: datetime.strptime(month, "%Y-%m")
                except ValueError: _json(self,400,{"error":"Kỳ phải theo định dạng YYYY-MM."}); return
                contracts=db.execute("SELECT id,room_id,start_date,cycle_months FROM contracts WHERE status=N'Đang thuê'").fetchall()
                missing=[]; issued=[]; previews=[]
                for c in contracts:
                    try:
                        started=datetime.strptime(c["start_date"],"%Y-%m-%d").date()
                        month_start=datetime.strptime(month+"-01","%Y-%m-%d").date()
                        elapsed=(month_start.year-started.year)*12+month_start.month-started.month
                    except (TypeError,ValueError): continue
                    if elapsed<0 or elapsed%max(1,int(c["cycle_months"] or 1))!=0: continue
                    first_invoice=db.execute("SELECT id FROM invoices WHERE contract_id=? AND month=? AND invoice_type=N'Kỳ đầu'",(c["id"],month)).fetchone()
                    if first_invoice: continue
                    approved={r[0]:r[1] for r in db.execute("SELECT utility,usage FROM meter_readings WHERE contract_id=? AND month=? AND status=N'Đã duyệt'",(c["id"],month)).fetchall()}
                    if not {"Điện","Nước"}.issubset(approved):
                        missing.append(c["room_id"]); continue
                    contract=db.execute("SELECT * FROM contracts WHERE id=?",(c["id"],)).fetchone()
                    room=db.execute("SELECT * FROM rooms WHERE id=?",(contract["room_id"],)).fetchone()
                    month_start=datetime.strptime(month+"-01","%Y-%m-%d").date(); month_end=(month_start.replace(day=28)+timedelta(days=4)).replace(day=1)-timedelta(days=1)
                    start=datetime.strptime(contract["start_date"],"%Y-%m-%d").date() if contract["start_date"] else month_start
                    end=datetime.strptime(contract["end_date"],"%Y-%m-%d").date() if contract["end_date"] else month_end
                    denominator=30 if contract["rent_basis"]=="Chia 30 ngày" else month_end.day
                    factor=max(0,(min(month_end,end)-max(month_start,start)).days+1)/denominator
                    previews.append({"room":c["room_id"],"tenant":contract["tenant"],"total":float(contract["rent"] or 0)*factor+float(approved["Điện"] or 0)*float(room["electric_rate"] or 0)+float(approved["Nước"] or 0)*float(room["water_rate"] or 0)+float(room["internet_fee"] or 0)+float(room["service_fee"] or 0)*factor+float(room["parking_fee"] or 0)})
                    if action=="preview": continue
                    if action!="issue": _json(self,400,{"error":"Thao tác chốt kỳ không hợp lệ."}); return
                    inv=_ensure_invoice(db,c["id"],month)
                    if not inv: continue
                    if inv["status"] in ("Đã thanh toán","Chờ thanh toán","Chờ xác nhận thanh toán","Chưa thanh toán"):
                        continue
                    _recalculate_invoice(db,inv["id"])
                    db.execute("UPDATE invoices SET status=N'Chưa thanh toán' WHERE id=? AND status IN (N'Thiếu chỉ số',N'Chờ duyệt chỉ số')",(inv["id"],))
                    issued.append(inv["id"])
                if action=="preview":
                    _json(self,payload={"preview":previews,"missing_rooms":missing,"count":len(previews)}); return
                _json(self,payload={"ok":True,"issued":issued,"missing_rooms":missing}); return
            if user["role"] == "admin" and path == "/api/admin/remind":
                invoice_id=str(data.get("invoice", ""))
                inv=db.execute("SELECT i.status,c.room_id,u.id AS user_id FROM invoices i JOIN contracts c ON c.id=i.contract_id LEFT JOIN users u ON u.contract_id=c.id AND u.active=1 WHERE i.id=?",(invoice_id,)).fetchone()
                if not inv or inv["status"]=="Đã thanh toán" or not inv["user_id"]: _json(self,409,{"error":"Không tìm thấy hóa đơn đang nợ hoặc tài khoản khách thuê."}); return
                _notify(db,inv["user_id"],"Nhắc thanh toán hóa đơn",f"Hóa đơn {invoice_id} phòng {inv['room_id']} đang chưa được thanh toán. Vui lòng kiểm tra mục Hóa đơn.")
                _json(self,payload={"ok":True,"channel":"app"}); return
            if user["role"] == "admin" and path == "/api/admin/reading-entry":
                contract_id=str(data.get("contract", "")); month=str(data.get("month", "")); utility=str(data.get("utility", ""))
                try:
                    datetime.strptime(month,"%Y-%m"); reading=float(data.get("reading"));
                    if utility not in ("Điện","Nước") or reading<0: raise ValueError()
                except (TypeError,ValueError): _json(self,400,{"error":"Kỳ, loại công-tơ hoặc chỉ số chưa hợp lệ."}); return
                contract=db.execute("SELECT status FROM contracts WHERE id=?",(contract_id,)).fetchone()
                if not contract or contract["status"]!="Đang thuê": _json(self,404,{"error":"Không tìm thấy hợp đồng đang thuê."}); return
                prior=db.execute("SELECT TOP 1 reading FROM meter_readings WHERE contract_id=? AND utility=? AND status=N'Đã duyệt' AND month<? ORDER BY month DESC",(contract_id,utility,month)).fetchone()
                baseline=db.execute("SELECT reading FROM workflow_meter_baselines WHERE contract_id=? AND utility=?",(contract_id,utility)).fetchone()
                previous=float(prior[0]) if prior else (float(baseline[0]) if baseline else 0)
                if reading<previous: _json(self,400,{"error":"Chỉ số mới nhỏ hơn kỳ trước."}); return
                existing=db.execute("SELECT id FROM meter_readings WHERE contract_id=? AND month=? AND utility=?",(contract_id,month,utility)).fetchone()
                now=datetime.now().isoformat(timespec="minutes")
                if existing: db.execute("UPDATE meter_readings SET reading=?,previous_reading=?,usage=?,status=N'Đã duyệt',created_at=?,reviewed_at=? WHERE id=?",(reading,previous,reading-previous,now,now,existing["id"]))
                else: db.execute("INSERT INTO meter_readings(contract_id,month,utility,reading,previous_reading,usage,status,created_at,reviewed_at) VALUES(?,?,?,?,?,?,N'Đã duyệt',?,?)",(contract_id,month,utility,reading,previous,reading-previous,now,now))
                inv=_ensure_invoice(db,contract_id,month)
                if utility=="Điện": db.execute("UPDATE charges SET electric=? WHERE contract_id=? AND month=?",(reading-previous,contract_id,month))
                else: db.execute("UPDATE charges SET water=? WHERE contract_id=? AND month=?",(reading-previous,contract_id,month))
                _recalculate_invoice(db,inv["id"])
                _json(self,payload={"ok":True,"previous":previous,"usage":reading-previous}); return
            if user["role"] == "admin" and path == "/api/admin/checkout":
                contract_id=str(data.get("contract", "")); planned=str(data.get("date", ""))
                try: datetime.strptime(planned,"%Y-%m-%d")
                except ValueError: _json(self,400,{"error":"Ngày dự kiến trả phải theo YYYY-MM-DD."}); return
                c=db.execute("SELECT status FROM contracts WHERE id=?",(contract_id,)).fetchone()
                if not c or c["status"]!="Đang thuê": _json(self,404,{"error":"Không tìm thấy hợp đồng đang thuê."}); return
                try: db.execute("INSERT INTO workflow_moveouts(contract_id,reported_at,planned_date,note) VALUES(?,?,?,N'Yêu cầu tạo từ màn hình hợp đồng')",(contract_id,datetime.now().date().isoformat(),planned))
                except Exception: _json(self,409,{"error":"Hợp đồng đã có yêu cầu trả phòng đang chờ."}); return
                _json(self,payload={"ok":True,"status":"Chờ đến ngày"}); return
            if user["role"]=="admin" and path=="/api/admin/renewals":
                action=str(data.get("action","create"));stamp=datetime.now().isoformat(timespec="seconds")
                if action=="create":
                    contract_id=str(data.get("contract","")).strip();contract=db.execute("SELECT * FROM contracts WHERE id=? AND status=N'Đang thuê'",(contract_id,)).fetchone()
                    if not contract: _json(self,409,{"error":"Chỉ gia hạn hợp đồng đang thuê."}); return
                    try:
                        new_end=str(data.get("new_end_date",""));datetime.strptime(new_end,"%Y-%m-%d");old_end=str(contract["end_date"] or "");datetime.strptime(old_end,"%Y-%m-%d")
                        rent=float(data.get("rent"));deposit=float(data.get("deposit"));due=int(data.get("due_day"))
                        if new_end<=old_end or rent<0 or deposit<0 or due<1 or due>28: raise ValueError()
                    except (TypeError,ValueError): _json(self,400,{"error":"Ngày kết thúc mới phải sau ngày cũ; tiền thuê/cọc không âm và ngày đóng tiền từ 1 đến 28."}); return
                    pending=db.execute("SELECT 1 FROM workflow_renewals WHERE contract_id=? AND status IN (N'Chờ khách ký',N'Chờ chủ trọ xác nhận')",(contract_id,)).fetchone()
                    if pending: _json(self,409,{"error":"Hợp đồng đã có đề nghị gia hạn đang xử lý."}); return
                    try: landlord_signature=_contract_signature(data)
                    except ValueError as exc: _json(self,400,{"error":exc}); return
                    renewal_id=f"RN-{hashlib.sha256(contract_id.encode()).hexdigest()[:8]}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                    document={"title":"PHỤ LỤC GIA HẠN HỢP ĐỒNG THUÊ PHÒNG","renewal_id":renewal_id,"contract_id":contract_id,"tenant":contract["tenant"],"room_id":contract["room_id"],"old_end_date":old_end,"new_end_date":new_end,"rent":rent,"deposit":deposit,"due_day":due,"created_at":stamp,"landlord_name":user["display_name"]}
                    serialized=json.dumps(document,ensure_ascii=False,sort_keys=True,separators=(",",":"));digest=hashlib.sha256(serialized.encode()).hexdigest()
                    db.execute("INSERT INTO workflow_renewals(id,contract_id,old_end_date,new_end_date,rent,deposit,due_day,document_json,document_hash,status,landlord_signature,landlord_signed_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,N'Chờ khách ký',?,?,?,?)",(renewal_id,contract_id,old_end,new_end,rent,deposit,due,serialized,digest,landlord_signature,stamp,stamp,stamp))
                    _contract_audit(db,self,contract_id,user["id"],"renewal_proposed",{"renewal_id":renewal_id,"document_hash":digest})
                    tenant=db.execute("SELECT id FROM users WHERE contract_id=? AND active=1",(contract_id,)).fetchone()
                    if tenant: _notify(db,tenant["id"],"Đề nghị gia hạn hợp đồng",f"Chủ trọ đã gửi phụ lục gia hạn {renewal_id}. Hãy xem và ký trong mục Hợp đồng.")
                    _json(self,payload={"ok":True,"renewal_id":renewal_id,"status":"Chờ khách ký"}); return
                renewal_id=str(data.get("renewal_id",""));row=db.execute("SELECT * FROM workflow_renewals WHERE id=?",(renewal_id,)).fetchone()
                if action=="cancel":
                    if not row or row["status"] not in ("Chờ khách ký","Chờ chủ trọ xác nhận"): _json(self,409,{"error":"Đề nghị gia hạn không thể hủy ở trạng thái hiện tại."}); return
                    db.execute("UPDATE workflow_renewals SET status=N'Đã hủy',updated_at=? WHERE id=?",(stamp,renewal_id));_contract_audit(db,self,row["contract_id"],user["id"],"renewal_cancelled",{"renewal_id":renewal_id});_json(self,payload={"ok":True});return
                if action=="confirm":
                    if not row or row["status"]!="Chờ chủ trọ xác nhận" or not row["tenant_signature"]: _json(self,409,{"error":"Đề nghị chưa có chữ ký khách thuê."}); return
                    if not hmac.compare_digest(hashlib.sha256(row["document_json"].encode()).hexdigest(),row["document_hash"]): _json(self,409,{"error":"Không xác minh được nội dung phụ lục."}); return
                    active=db.execute("SELECT end_date FROM contracts WHERE id=? AND status=N'Đang thuê'",(row["contract_id"],)).fetchone()
                    if not active or str(active["end_date"] or "")!=str(row["old_end_date"]): _json(self,409,{"error":"Hợp đồng đã thay đổi kể từ khi gửi đề nghị gia hạn. Hãy tạo đề nghị mới."}); return
                    db.execute("UPDATE contracts SET end_date=?,rent=?,deposit=?,due_day=? WHERE id=? AND status=N'Đang thuê'",(row["new_end_date"],row["rent"],row["deposit"],row["due_day"],row["contract_id"]))
                    db.execute("UPDATE workflow_renewals SET status=N'Đã gia hạn',updated_at=? WHERE id=?",(stamp,renewal_id));_contract_audit(db,self,row["contract_id"],user["id"],"renewal_confirmed",{"renewal_id":renewal_id,"document_hash":row["document_hash"]})
                    tenant=db.execute("SELECT id FROM users WHERE contract_id=? AND active=1",(row["contract_id"],)).fetchone()
                    if tenant:_notify(db,tenant["id"],"Gia hạn hợp đồng đã hoàn tất",f"Phụ lục {renewal_id} đã được hai bên ký và chủ trọ xác nhận.")
                    _json(self,payload={"ok":True,"status":"Đã gia hạn"});return
                _json(self,400,{"error":"Thao tác gia hạn không hợp lệ."}); return
            if user["role"] == "admin" and path == "/api/admin/transfer":
                contract_id=str(data.get("contract", "")).strip(); room_id=str(data.get("room_id", "")).strip(); transfer_date=str(data.get("transferred_at", "")).strip(); note=str(data.get("note", "")).strip()
                try:
                    datetime.strptime(transfer_date,"%Y-%m-%d")
                    old_electric=float(data.get("old_electric")); old_water=float(data.get("old_water")); new_electric=float(data.get("new_electric")); new_water=float(data.get("new_water"))
                    if min(old_electric,old_water,new_electric,new_water)<0 or transfer_date[8:10]!="01": raise ValueError()
                except (TypeError,ValueError): _json(self,400,{"error":"Nhập đủ chỉ số không âm. Ngày chuyển được chốt vào ngày đầu tháng để hóa đơn không bị chia sai kỳ."}); return
                c=db.execute("SELECT room_id,tenant FROM contracts WHERE id=? AND status=N'Đang thuê'",(contract_id,)).fetchone()
                room=db.execute("SELECT status FROM rooms WHERE id=?",(room_id,)).fetchone()
                if not c or not room or room["status"]!="Trống" or room_id==str(c["room_id"]): _json(self,409,{"error":"Hợp đồng không hoạt động hoặc phòng đích không còn trống."}); return
                pending=db.execute("SELECT 1 FROM workflow_moveouts WHERE contract_id=? AND status=N'Chờ đến ngày'",(contract_id,)).fetchone()
                if pending: _json(self,409,{"error":"Không thể chuyển phòng khi đang có yêu cầu trả phòng chờ xử lý."}); return
                unpaid=db.execute("SELECT i.id FROM invoices i WHERE i.contract_id=? AND i.status<>N'Đã thanh toán' AND i.status<>N'Đã hủy'",(contract_id,)).fetchone()
                if unpaid: _json(self,409,{"error":"Hãy đối soát các hóa đơn còn nợ trước khi chuyển phòng."}); return
                latest=db.execute("SELECT utility,reading FROM workflow_meter_baselines WHERE contract_id=?",(contract_id,)).fetchall()
                baseline={str(x["utility"]):float(x["reading"] or 0) for x in latest}
                for utility in ("Điện","Nước"):
                    readings=db.execute("SELECT reading FROM meter_readings WHERE contract_id=? AND utility=? AND status=N'Đã duyệt' ORDER BY month DESC,id DESC",(contract_id,utility)).fetchall()
                    if readings: baseline[utility]=max(baseline.get(utility,0),float(readings[0]["reading"] or 0))
                if old_electric<baseline.get("Điện",0) or old_water<baseline.get("Nước",0): _json(self,400,{"error":"Chỉ số cuối phòng cũ không được thấp hơn chỉ số bàn giao hoặc chỉ số tháng gần nhất."}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                db.execute("INSERT INTO workflow_room_transfers(contract_id,from_room_id,to_room_id,transferred_at,old_electric,old_water,new_electric,new_water,note,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(contract_id,c["room_id"],room_id,transfer_date,old_electric,old_water,new_electric,new_water,note,stamp))
                db.execute("UPDATE contracts SET room_id=? WHERE id=?",(room_id,contract_id))
                db.execute("UPDATE rooms SET status=N'Trống' WHERE id=?",(c["room_id"],)); db.execute("UPDATE rooms SET status=N'Đang thuê' WHERE id=?",(room_id,))
                for utility,reading in (("Điện",new_electric),("Nước",new_water)):
                    if db.execute("SELECT 1 FROM workflow_meter_baselines WHERE contract_id=? AND utility=?",(contract_id,utility)).fetchone(): db.execute("UPDATE workflow_meter_baselines SET reading=?,recorded_at=? WHERE contract_id=? AND utility=?",(reading,stamp,contract_id,utility))
                    else: db.execute("INSERT INTO workflow_meter_baselines(contract_id,utility,reading,recorded_at) VALUES(?,?,?,?)",(contract_id,utility,reading,stamp))
                _json(self,payload={"ok":True}); return
            if user["role"] == "admin" and path == "/api/admin/adjustment":
                invoice_id=str(data.get("invoice", "")); name=str(data.get("name", "Điều chỉnh")); reason=str(data.get("reason", "")).strip()
                try: amount=float(data.get("amount"))
                except (TypeError,ValueError): _json(self,400,{"error":"Số tiền điều chỉnh không hợp lệ."}); return
                inv=db.execute("SELECT status FROM invoices WHERE id=?",(invoice_id,)).fetchone()
                if not inv or inv["status"]=="Đã thanh toán" or not reason: _json(self,409,{"error":"Hóa đơn không thể điều chỉnh hoặc thiếu lý do."}); return
                db.execute("INSERT INTO lines(invoice_id,name,qty,unit,rate,amount) VALUES(?,?,1,N'khoản',?,?)",(invoice_id,f"{name}: {reason}",amount,amount))
                _json(self,payload={"ok":True}); return
            if user["role"] == "admin" and path == "/api/admin/payment-record":
                invoice_id=str(data.get("invoice", "")); method=str(data.get("method", "Tiền mặt"));
                try: amount=float(data.get("amount"))
                except (TypeError,ValueError): _json(self,400,{"error":"Số tiền thu không hợp lệ."}); return
                inv=db.execute("SELECT i.contract_id,i.status,c.tenant,c.room_id,COALESCE(SUM(l.amount),0) AS total FROM invoices i JOIN contracts c ON c.id=i.contract_id LEFT JOIN lines l ON l.invoice_id=i.id WHERE i.id=? GROUP BY i.id,i.contract_id,i.status,c.tenant,c.room_id",(invoice_id,)).fetchone()
                if not inv or amount<=0 or inv["status"]=="Đã thanh toán": _json(self,409,{"error":"Hóa đơn không hợp lệ hoặc đã thanh toán."}); return
                db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,?)",(datetime.now().isoformat(timespec="minutes"),inv["tenant"],inv["room_id"],f"Thu {method}: {invoice_id}",amount,invoice_id))
                paid=db.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE note=?",(invoice_id,)).fetchone()[0] or 0
                if paid>=float(inv["total"] or 0): db.execute("UPDATE invoices SET status=N'Đã thanh toán' WHERE id=?",(invoice_id,))
                _json(self,payload={"ok":True,"paid":paid,"balance":max(0,float(inv["total"] or 0)-paid)}); return
            if user["role"] == "admin" and path == "/api/admin/reading-review":
                try: reading_id = int(data.get("reading", 0))
                except (TypeError, ValueError): _json(self, 400, {"error": "Chỉ số không hợp lệ."}); return
                action = str(data.get("action", ""))
                if action not in ("approve", "reject"):
                    _json(self, 400, {"error": "Chọn duyệt hoặc từ chối chỉ số."}); return
                try:
                    row = db.execute("SELECT m.*,c.room_id FROM meter_readings m JOIN contracts c ON c.id=m.contract_id WHERE m.id=?", (reading_id,)).fetchone()
                    if not row:
                        _json(self, 404, {"error": "Không tìm thấy chỉ số."}); return
                    if row["status"] != "Chờ duyệt":
                        _json(self, 409, {"error": "Chỉ số này đã được xử lý."}); return
                    if action == "reject":
                        db.execute("UPDATE meter_readings SET status=N'Từ chối',reviewed_at=? WHERE id=?", (datetime.now().isoformat(timespec="minutes"), reading_id))
                        db.commit()
                        _json(self, payload={"ok": True, "status": "Từ chối"}); return
                    db.execute("UPDATE meter_readings SET status=N'Đã duyệt',reviewed_at=? WHERE id=?", (datetime.now().isoformat(timespec="minutes"), reading_id))
                    inv = _ensure_invoice(db, row["contract_id"], row["month"])
                    if not inv:
                        raise RuntimeError("Không tạo hoặc tìm thấy hóa đơn cho hợp đồng này.")
                    if row["utility"] == "Điện": db.execute("UPDATE charges SET electric=? WHERE contract_id=? AND month=?", (row["usage"], row["contract_id"], row["month"]))
                    else: db.execute("UPDATE charges SET water=? WHERE contract_id=? AND month=?", (row["usage"], row["contract_id"], row["month"]))
                    total = _recalculate_invoice(db, inv["id"])
                    approved = {r[0] for r in db.execute("SELECT utility FROM meter_readings WHERE contract_id=? AND month=? AND status IN (N'Đã cập nhật',N'Đã duyệt')", (row["contract_id"], row["month"])).fetchall()}
                    status = "Chưa thanh toán" if {"Điện", "Nước"}.issubset(approved) else "Thiếu chỉ số"
                    db.execute("UPDATE invoices SET status=? WHERE id=? AND status NOT IN (N'Đã thanh toán',N'Chờ thanh toán')", (status, inv["id"]))
                    db.commit()
                    _json(self, payload={"ok": True, "status": "Đã duyệt", "invoice_status": status, "invoice_total": total}); return
                except Exception:
                    traceback.print_exc()
                    try:
                        db.rollback()
                    except Exception:
                        traceback.print_exc()
                    _json(self, 500, {"error": "Không duyệt được chỉ số hoặc cập nhật hóa đơn. Xem lỗi chi tiết trong Terminal chạy server."}); return
            if user["role"] == "admin" and path == "/api/admin/payment-review":
                invoice_id=str(data.get("invoice", "")).strip(); action=str(data.get("action", "")).strip()
                inv=db.execute("SELECT i.status,c.tenant,c.room_id FROM invoices i JOIN contracts c ON c.id=i.contract_id WHERE i.id=?",(invoice_id,)).fetchone()
                if not inv:
                    _json(self,404,{"error":"Không tìm thấy hóa đơn."}); return
                if action=="cancel_qr" and inv["status"]=="Chờ thanh toán":
                    db.execute("UPDATE invoices SET status=N'Chưa thanh toán' WHERE id=?",(invoice_id,))
                    db.execute("UPDATE payments SET note=N'QR_CANCELLED' WHERE note=N'QR_PENDING' AND description LIKE ?",(f"%:{invoice_id}",))
                    _json(self,payload={"ok":True,"status":"Chưa thanh toán"}); return
                if inv["status"]!="Chờ xác nhận thanh toán":
                    _json(self,409,{"error":"Hóa đơn không còn chờ xác nhận thanh toán."}); return
                if action=="approve":
                    db.execute("UPDATE invoices SET status=N'Đã thanh toán' WHERE id=?",(invoice_id,))
                    db.execute("UPDATE payments SET note=N'Chủ trọ đã xác nhận thanh toán' WHERE description LIKE ? AND note IN (N'QR_REPORTED',N'QR_PENDING')",(f"QR:%:{invoice_id}",))
                    tenants=db.execute("SELECT id FROM users WHERE contract_id=(SELECT contract_id FROM invoices WHERE id=?) AND active=1",(invoice_id,)).fetchall()
                    for tenant in tenants: _notify(db,tenant["id"],"Thanh toán đã được xác nhận",f"Hóa đơn {invoice_id} đã được chủ trọ xác nhận đã nhận tiền.")
                elif action=="reject":
                    db.execute("UPDATE invoices SET status=N'Chưa thanh toán' WHERE id=?",(invoice_id,))
                    db.execute("UPDATE payments SET note=N'QR_REJECTED' WHERE description LIKE ? AND note IN (N'QR_REPORTED',N'QR_PENDING')",(f"QR:%:{invoice_id}",))
                    tenants=db.execute("SELECT id FROM users WHERE contract_id=(SELECT contract_id FROM invoices WHERE id=?) AND active=1",(invoice_id,)).fetchall()
                    for tenant in tenants: _notify(db,tenant["id"],"Cần kiểm tra thanh toán",f"Chủ trọ chưa xác nhận nhận tiền cho hóa đơn {invoice_id}. Vui lòng liên hệ chủ trọ.")
                else:
                    _json(self,400,{"error":"Chọn xác nhận hoặc từ chối thanh toán."}); return
                _json(self,payload={"ok":True,"status":"Đã thanh toán" if action=="approve" else "Chưa thanh toán"}); return
            if user["role"] == "tenant" and path == "/api/invoices/pay":
                invoice_id=str(data.get("invoice", "")).strip()
                inv=db.execute("SELECT i.id,i.month,i.status,c.tenant,c.room_id,COALESCE(SUM(l.amount),0) AS total FROM invoices i JOIN contracts c ON c.id=i.contract_id LEFT JOIN lines l ON l.invoice_id=i.id WHERE i.id=? AND i.contract_id=? GROUP BY i.id,i.month,i.status,c.tenant,c.room_id",(invoice_id,user["contract_id"])).fetchone()
                if not inv:
                    _json(self,404,{"error":"Không tìm thấy hóa đơn."}); return
                if inv["status"] not in ("Chưa thanh toán", "Chờ thanh toán"):
                    _json(self,409,{"error":"Hóa đơn hiện không ở trạng thái có thể gửi yêu cầu thanh toán."}); return
                pending=db.execute("SELECT description,amount FROM payments WHERE note IN (N'QR_PENDING',N'QR_REPORTED')").fetchall()
                existing=next((row for row in pending if row["description"].endswith(f":{invoice_id}")),None)
                if inv["status"]=="Chưa thanh toán":
                    reference="TRONHA"+secrets.token_hex(4).upper()
                    amount=int(round(float(inv["total"] or 0)))
                    if amount<=0:
                        _json(self,409,{"error":"Hóa đơn chưa có số tiền cần thanh toán."}); return
                    description=f"QR:{reference}:{invoice_id}"
                    db.execute("INSERT INTO payments(date,tenant,room,description,amount,note) VALUES(?,?,?,?,?,N'QR_PENDING')",
                               (datetime.now().isoformat(timespec="minutes"),inv["tenant"],inv["room_id"],description,amount))
                    db.execute("UPDATE invoices SET status=N'Chờ thanh toán' WHERE id=?",(invoice_id,))
                else:
                    if not existing:
                        _json(self,409,{"error":"Không tìm thấy yêu cầu QR đang chờ. Hãy tải lại hóa đơn."}); return
                    reference=existing["description"].split(":",2)[1]
                    amount=int(round(float(existing["amount"] or inv["total"] or 0)))
                _json(self,payload={"ok":True,"status":"Chờ thanh toán","invoice":invoice_id,"amount":amount,"reference":reference,
                                    "qr_url":_payment_qr_url(amount,reference),"bank":"BIDV","account":PAYMENT_ACCOUNT,"account_name":PAYMENT_ACCOUNT_NAME,
                                    "auto_confirmation":bool(os.environ.get("TRONHA_SEPAY_API_KEY", ""))}); return
            if user["role"] == "tenant" and path == "/api/invoices/payment-report":
                invoice_id=str(data.get("invoice", "")).strip()
                inv=db.execute("SELECT id,status,contract_id FROM invoices WHERE id=? AND contract_id=?",(invoice_id,user["contract_id"])).fetchone()
                if not inv:
                    _json(self,404,{"error":"Không tìm thấy hóa đơn."}); return
                if inv["status"]=="Đã thanh toán":
                    _json(self,payload={"ok":True,"status":"Đã thanh toán"}); return
                if inv["status"]=="Chờ xác nhận thanh toán":
                    _json(self,payload={"ok":True,"status":"Chờ xác nhận thanh toán"}); return
                if inv["status"]!="Chờ thanh toán":
                    _json(self,409,{"error":"Hóa đơn chưa có yêu cầu thanh toán QR đang chờ."}); return
                payment=db.execute("SELECT id FROM payments WHERE description LIKE ? AND note=N'QR_PENDING'",(f"QR:%:{invoice_id}",)).fetchone()
                if not payment:
                    _json(self,409,{"error":"Không tìm thấy mã QR đang chờ. Hãy mở lại hóa đơn."}); return
                db.execute("UPDATE payments SET note=N'QR_REPORTED' WHERE id=?",(payment["id"],))
                db.execute("UPDATE invoices SET status=N'Chờ xác nhận thanh toán' WHERE id=?",(invoice_id,))
                _notify(db,user["id"],"Đã gửi xác nhận chuyển khoản",f"Thông báo thanh toán hóa đơn {invoice_id} đã được gửi cho chủ trọ.")
                admins=db.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall()
                for admin in admins: _notify(db,admin["id"],"Khách báo đã chuyển khoản",f"Hóa đơn {invoice_id} đang chờ bạn xác nhận đã nhận tiền.")
                _json(self,payload={"ok":True,"status":"Chờ xác nhận thanh toán"}); return
            if user["role"] == "admin" and path == "/api/admin/kyc-review":
                contract_id = str(data.get("contract", "")).strip()
                action = str(data.get("action", "")).strip()
                contract = db.execute("SELECT id,room_id,status,birth_date,id_image,id_image_mime FROM contracts WHERE id=?", (contract_id,)).fetchone()
                if not contract:
                    _json(self, 404, {"error": "Không tìm thấy hồ sơ."}); return
                if contract["status"] != "Chờ xác minh":
                    _json(self, 409, {"error": "Hồ sơ không còn ở trạng thái chờ xác minh."}); return
                if action == "reject":
                    _delete_rejected_application(db, contract_id, contract["room_id"])
                    _json(self, payload={"ok": True, "status": "Đã xóa hồ sơ"}); return
                if action != "approve":
                    _json(self, 400, {"error": "Chọn duyệt hoặc từ chối hồ sơ."}); return
                try:
                    born = datetime.strptime(contract["birth_date"], "%Y-%m-%d").date()
                    today = datetime.now().date()
                    age = today.year-born.year-((today.month,today.day)<(born.month,born.day))
                except (TypeError, ValueError):
                    _json(self, 400, {"error": "Hồ sơ thiếu ngày sinh hợp lệ."}); return
                if age < 18:
                    _json(self, 403, {"error": "Không thể duyệt hồ sơ thuê phòng cho người dưới 18 tuổi."}); return
                if not contract["id_image"] or contract["id_image_mime"] not in ("image/jpeg", "image/png", "image/webp"):
                    _json(self, 400, {"error": "Cần ảnh CCCD thật dạng JPG, PNG hoặc WebP trước khi duyệt."}); return
                room = db.execute("SELECT status FROM rooms WHERE id=?", (contract["room_id"],)).fetchone()
                if not room or room["status"] != "Trống":
                    _json(self, 409, {"error": "Phòng không còn trống."}); return
                db.execute("UPDATE contracts SET status=N'Đang thuê' WHERE id=?", (contract_id,))
                db.execute("UPDATE rooms SET status=N'Đang thuê' WHERE id=?", (contract["room_id"],))
                db.execute("UPDATE users SET active=1 WHERE contract_id=?", (contract_id,))
                _json(self, payload={"ok": True, "status": "Đang thuê"}); return
            if user["role"] == "admin" and path == "/api/admin/rooms":
                try:
                    room_id=str(data.get("id","")).strip(); building=str(data.get("building","")).strip() or "Dãy 1"
                    rent=float(data.get("rent",0)); size=float(data.get("size",0)); floor=str(data.get("floor","")).strip()
                    if not room_id or rent < 0 or size < 0: raise ValueError()
                except (TypeError,ValueError): _json(self,400,{"error":"Mã phòng, diện tích và giá thuê chưa hợp lệ."}); return
                exists=db.execute("SELECT 1 FROM rooms WHERE id=?",(room_id,)).fetchone()
                if exists: db.execute("UPDATE rooms SET building=?,floor=?,size=?,rent=?,note=? WHERE id=?",(building,floor,size,rent,str(data.get("note","")),room_id))
                else: db.execute("INSERT INTO rooms(id,building,floor,size,rent,status,note) VALUES(?,?,?,?,?,N'Trống',?)",(room_id,building,floor,size,rent,str(data.get("note",""))))
                _json(self,payload={"ok":True}); return
            if user["role"] == "admin" and path == "/api/admin/rates":
                try:
                    electric=float(data.get("electric_rate",0)); water=float(data.get("water_rate",0))
                    internet=float(data.get("internet_fee",0)); service=float(data.get("service_fee",0)); parking=float(data.get("parking_fee",0))
                    if any(v<0 or v>100000000 for v in (electric,water,internet,service,parking)): raise ValueError()
                except (TypeError,ValueError):
                    _json(self,400,{"error":"Đơn giá phải là số không âm và không vượt quá 100.000.000."}); return
                room_id=str(data.get("room_id", "")).strip()
                if room_id:
                    rooms=db.execute("SELECT id FROM rooms WHERE id=?",(room_id,)).fetchall()
                    if not rooms: _json(self,404,{"error":"Không tìm thấy phòng."}); return
                    room_filter=" AND c.room_id=?"; params=(room_id,)
                else:
                    rooms=db.execute("SELECT id FROM rooms").fetchall(); room_filter=""; params=()
                for room in rooms:
                    db.execute("UPDATE rooms SET electric_rate=?,water_rate=?,internet_fee=?,service_fee=?,parking_fee=? WHERE id=?",(electric,water,internet,service,parking,room["id"]))
                invoices=db.execute("SELECT i.id,i.contract_id,i.month,c.room_id FROM invoices i JOIN contracts c ON c.id=i.contract_id WHERE i.status IN (N'Chưa thanh toán',N'Thiếu chỉ số')"+room_filter,params).fetchall()
                for inv in invoices:
                    db.execute("UPDATE charges SET electric_rate=?,water_rate=?,internet=?,service=?,parking=? WHERE contract_id=? AND month=?",(electric,water,internet,service,parking,inv["contract_id"],inv["month"]))
                    _recalculate_invoice(db,inv["id"])
                _json(self,payload={"ok":True,"rooms_updated":len(rooms),"invoices_updated":len(invoices)}); return
            if user["role"] == "admin" and path == "/api/admin/contract-document/create":
                contract_id=str(data.get("contract","")).strip()
                contract=db.execute("SELECT * FROM contracts WHERE id=?",(contract_id,)).fetchone()
                if not contract or contract["status"] not in ("Chờ bàn giao","Chờ ký chủ trọ"):
                    _json(self,409,{"error":"Chỉ có thể bổ sung hợp đồng điện tử cho hợp đồng đang chờ bàn giao hoặc chờ chủ trọ ký."}); return
                if db.execute("SELECT 1 FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone():
                    _json(self,409,{"error":"Hợp đồng điện tử đã tồn tại. Hãy mở hồ sơ để tiếp tục ký."}); return
                room=db.execute("SELECT * FROM rooms WHERE id=?",(contract["room_id"],)).fetchone()
                if not room:
                    _json(self,404,{"error":"Không tìm thấy phòng của hợp đồng."}); return
                try:
                    document=_lease_document(contract,room,data.get("agreement") or "",user["display_name"])
                except (TypeError,ValueError) as exc:
                    _json(self,400,{"error":str(exc)}); return
                _save_landlord_profile(db,data.get("agreement") or {})
                stamp=datetime.now().isoformat(timespec="seconds")
                document_json=json.dumps(document,ensure_ascii=False,sort_keys=True,separators=(",",":"))
                document_hash=hashlib.sha256(document_json.encode()).hexdigest()
                db.execute("INSERT INTO contract_documents(contract_id,document_json,document_hash,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                           (contract_id,document_json,document_hash,"Chờ chủ trọ ký",stamp,stamp))
                db.execute("UPDATE contracts SET status=N'Chờ ký chủ trọ' WHERE id=?",(contract_id,))
                db.execute("UPDATE rooms SET status=N'Chờ ký hợp đồng' WHERE id=?",(contract["room_id"],))
                _json(self,payload={"ok":True}); return
            if user["role"] == "admin" and path == "/api/admin/contract-confirm":
                contract_id=str(data.get("contract","")).strip()
                document=db.execute("SELECT * FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone()
                contract=db.execute("SELECT room_id,status FROM contracts WHERE id=?",(contract_id,)).fetchone()
                if not document or not contract or document["status"]!="Chờ chủ trọ xác nhận" or contract["status"]!="Chờ chủ trọ xác nhận" or not document["landlord_signature"] or not document["tenant_signature"]:
                    _json(self,409,{"error":"Chưa thể xác nhận: cần có chữ ký của cả chủ trọ và khách thuê."}); return
                content_hash=hashlib.sha256(document["document_json"].encode()).hexdigest()
                if not hmac.compare_digest(content_hash,document["document_hash"]):
                    _json(self,409,{"error":"Nội dung hợp đồng đã thay đổi. Chưa thể xác nhận bản này."}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                db.execute("UPDATE contract_documents SET status=?,updated_at=? WHERE contract_id=? AND status=?",
                           ("Đã ký",stamp,contract_id,"Chờ chủ trọ xác nhận"))
                db.execute("UPDATE contracts SET status=N'Chờ bàn giao' WHERE id=?",(contract_id,))
                db.execute("UPDATE rooms SET status=N'Chờ bàn giao' WHERE id=? AND status=N'Chờ ký hợp đồng'",(contract["room_id"],))
                _contract_audit(db,self,contract_id,user["id"],"contract_finalized",{"status":"Đã ký"})
                tenant=db.execute("SELECT id FROM users WHERE contract_id=? AND active=1",(contract_id,)).fetchone()
                if tenant: _notify(db,tenant["id"],"Hợp đồng đã được xác nhận",f"Chủ trọ đã xác nhận hợp đồng {contract_id}. Bạn có thể mở lại mục Hợp đồng để xem bản đã hoàn tất.")
                _json(self,payload={"ok":True,"status":"Đã ký","confirmed_at":stamp}); return
            if user["role"]=="admin" and path=="/api/admin/contract-pdf":
                contract_id=str(data.get("contract","")).strip();value=str(data.get("pdf",""))
                host=self.headers.get("Host","").lower().split(":",1)[0]
                secure=isinstance(self.connection,ssl.SSLSocket) or (os.environ.get("TRUSTED_HTTPS_PROXY")=="1" and self.headers.get("X-Forwarded-Proto","").lower()=="https")
                if not secure and host not in ("localhost","127.0.0.1","::1") and os.environ.get("ALLOW_INSECURE_ID_UPLOAD")!="1":
                    _json(self,400,{"error":"Tải PDF có CCCD chỉ được thực hiện qua HTTPS."});return
                if not value.startswith("data:application/pdf;base64,"):
                    _json(self,400,{"error":"Hãy chọn file PDF đã xuất từ màn hình in hợp đồng."});return
                try:pdf=base64.b64decode(value.split(",",1)[1],validate=True)
                except (ValueError,base64.binascii.Error):_json(self,400,{"error":"File PDF không hợp lệ."});return
                if len(pdf)>12*1024*1024 or not pdf.startswith(b"%PDF-") or b"%%EOF" not in pdf[-2048:]:
                    _json(self,400,{"error":"PDF phải hợp lệ và nhỏ hơn 12 MB."});return
                document=db.execute("SELECT status,landlord_signature,tenant_signature FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone()
                contract=db.execute("SELECT email,tenant FROM contracts WHERE id=?",(contract_id,)).fetchone()
                if not document or not contract or document["status"]!="Đã ký" or not document["landlord_signature"] or not document["tenant_signature"]:
                    _json(self,409,{"error":"Chỉ lưu bản PDF sau khi hai bên đã ký và chủ trọ xác nhận hợp đồng."});return
                digest=hashlib.sha256(pdf).hexdigest();old=db.execute("SELECT pdf_hash FROM contract_final_pdfs WHERE contract_id=?",(contract_id,)).fetchone();stamp=datetime.now().isoformat(timespec="seconds")
                if old and not hmac.compare_digest(old["pdf_hash"],digest):
                    _json(self,409,{"error":"PDF đã lưu là bản bất biến. Nội dung khác cần tạo phiên bản hợp đồng mới."});return
                if not old:
                    db.execute("INSERT INTO contract_final_pdfs(contract_id,pdf_data,pdf_hash,created_at,created_by) VALUES(?,?,?,?,?)",(contract_id,pdf,digest,stamp,user["id"]))
                    _contract_audit(db,self,contract_id,user["id"],"final_pdf_saved",{"sha256":digest,"bytes":len(pdf)})
                cfg={k:(db.execute("SELECT value FROM settings WHERE [key]=?",(k,)).fetchone() or [""])[0] for k in ("host","port","user","password","sender","tls")}
                recipients=list(dict.fromkeys(x for x in (str(contract["email"] or "").strip(),str(cfg["sender"] or "").strip()) if x and "@" in x));sent=[];mail_error=""
                if cfg["host"] and cfg["sender"] and recipients:
                    try:
                        with smtplib.SMTP(cfg["host"],int(cfg["port"] or 587),timeout=25) as mail:
                            mail.ehlo()
                            if cfg["tls"]!="0":mail.starttls(context=ssl.create_default_context());mail.ehlo()
                            if cfg["user"]:mail.login(cfg["user"],cfg["password"])
                            for recipient in recipients:
                                message=email.message.EmailMessage();message["Subject"]=f"Bản hợp đồng thuê phòng đã ký {contract_id}";message["From"]=cfg["sender"];message["To"]=recipient
                                message.set_content(f"Chào {contract['tenant']},\n\nĐính kèm là bản PDF hợp đồng đã được hai bên ký và chủ trọ xác nhận. Mã SHA-256: {digest}\n")
                                message.add_attachment(pdf,maintype="application",subtype="pdf",filename=f"hop-dong-{contract_id}.pdf");mail.send_message(message);sent.append(recipient)
                    except Exception as exc:mail_error=str(exc)[:240]
                else:mail_error="Chưa cấu hình SMTP hoặc thiếu email người nhận."
                _json(self,payload={"ok":True,"saved":True,"sha256":digest,"emails_sent":sent,"email_error":mail_error});return
            if user["role"] == "admin" and path == "/api/admin/contract-invite":
                contract_id=str(data.get("contract","")).strip()
                if data.get("identity_confirmed") is not True: _json(self,400,{"error":"Cần đối chiếu ảnh CCCD với bản gốc và xác nhận trước khi gửi lời mời."}); return
                row=db.execute("SELECT c.email,c.tenant,d.document_hash,d.status FROM contracts c JOIN contract_documents d ON d.contract_id=c.id WHERE c.id=?",(contract_id,)).fetchone()
                if not row or row["status"]!="Chờ khách ký": _json(self,409,{"error":"Chủ trọ cần ký hợp đồng trước khi mời khách."}); return
                recipient=str(row["email"] or "").strip()
                if not recipient or "@" not in recipient: _json(self,400,{"error":"Hợp đồng chưa có email hợp lệ của khách thuê."}); return
                cfg={k:(db.execute("SELECT value FROM settings WHERE [key]=?",(k,)).fetchone() or [""])[0] for k in ("host","port","user","password","sender","tls")}
                if not cfg["host"] or not cfg["sender"]: _json(self,400,{"error":"Chưa cấu hình SMTP. Mở Hóa đơn tháng → Cấu hình email và lưu máy chủ gửi thư trước."}); return
                raw=secrets.token_urlsafe(36); token_hash=hashlib.sha256(raw.encode()).hexdigest(); stamp=datetime.now().isoformat(timespec="seconds"); expires=(datetime.now()+timedelta(days=7)).isoformat(timespec="seconds")
                db.execute("UPDATE contract_signing_invites SET used_at=? WHERE contract_id=? AND used_at IS NULL",(stamp,contract_id))
                db.execute("INSERT INTO contract_signing_invites(token_hash,contract_id,document_hash,email,expires_at,used_at,identity_confirmed_by,identity_confirmed_at,created_at) VALUES(?,?,?,?,?,NULL,?,?,?)",(token_hash,contract_id,row["document_hash"],recipient,expires,user["display_name"],stamp,stamp))
                host=self.headers.get("Host","").split("@")[0]
                if not host or any(x in host for x in ("\r","\n")): _json(self,400,{"error":"Không tạo được địa chỉ liên kết ký."}); return
                if host.lower().split(":",1)[0] in ("localhost","127.0.0.1","::1") or host.lower().startswith("[::1]"):
                    db.execute("UPDATE contract_signing_invites SET used_at=? WHERE token_hash=?",(stamp,token_hash))
                    _json(self,400,{"error":"Địa chỉ này chỉ mở được trên máy chủ. Hãy mở trang quản trị bằng địa chỉ mạng của máy chủ mà khách thuê truy cập được rồi gửi email lại."}); return
                scheme="https" if self.headers.get("X-Forwarded-Proto","").lower()=="https" else "http"
                public_base=os.environ.get("PUBLIC_BASE_URL","").strip().rstrip("/")
                if public_base and not public_base.startswith("https://"):
                    db.execute("UPDATE contract_signing_invites SET used_at=? WHERE token_hash=?",(stamp,token_hash))
                    _json(self,400,{"error":"PUBLIC_BASE_URL phải dùng HTTPS."}); return
                base_url=public_base or (scheme+"://"+host)
                link=f"{base_url}/tenant/?sign={raw}"
                message=email.message.EmailMessage();message["Subject"]=f"Mời ký hợp đồng thuê phòng {contract_id}";message["From"]=cfg["sender"];message["To"]=recipient
                message.set_content(f"Chào {row['tenant']},\n\nChủ trọ đã ký trước hợp đồng thuê phòng {contract_id}. Vui lòng mở liên kết bảo mật để đọc và ký trong 7 ngày:\n{link}\n\nEmail này chỉ chứa liên kết ký, không đính kèm ảnh CCCD. Nếu bạn không yêu cầu hợp đồng này, hãy liên hệ chủ trọ.\n")
                try:
                    with smtplib.SMTP(cfg["host"],int(cfg["port"] or 587),timeout=25) as mail:
                        mail.ehlo()
                        if cfg["tls"]!="0": mail.starttls(context=ssl.create_default_context()); mail.ehlo()
                        if cfg["user"]: mail.login(cfg["user"],cfg["password"])
                        mail.send_message(message)
                except Exception as exc:
                    db.execute("UPDATE contract_signing_invites SET used_at=? WHERE token_hash=?",(stamp,token_hash))
                    _json(self,502,{"error":f"Không gửi được email mời ký: {str(exc)[:240]}"}); return
                _json(self,payload={"ok":True,"email":recipient,"expires_at":expires}); return
            if user["role"] == "admin" and path == "/api/admin/contract-sign":
                contract_id=str(data.get("contract","")).strip()
                document=db.execute("SELECT * FROM contract_documents WHERE contract_id=?",(contract_id,)).fetchone()
                if not document or document["status"]!="Chờ chủ trọ ký":
                    _json(self,409,{"error":"Hợp đồng chưa sẵn sàng để chủ trọ ký."}); return
                content_hash=hashlib.sha256(document["document_json"].encode()).hexdigest()
                if not hmac.compare_digest(content_hash,document["document_hash"]):
                    _json(self,409,{"error":"Nội dung hợp đồng đã thay đổi. Chưa thể ký bản này."}); return
                try:
                    signature=_contract_signature(data)
                except ValueError as exc:
                    _json(self,400,{"error":str(exc)}); return
                stamp=datetime.now().isoformat(timespec="seconds")
                db.execute("UPDATE contract_documents SET landlord_signature=?,landlord_signed_at=?,landlord_consent=?,status=?,updated_at=? WHERE contract_id=? AND status=?",
                           (signature,stamp,"Bên cho thuê xác nhận đã đọc và đồng ý nội dung hợp đồng điện tử.","Chờ khách ký",stamp,contract_id,"Chờ chủ trọ ký"))
                db.execute("UPDATE contracts SET status=N'Chờ khách ký' WHERE id=?",(contract_id,))
                _contract_audit(db,self,contract_id,user["id"],"landlord_contract_signed",{"status":"Chờ khách ký"})
                tenant=db.execute("SELECT id FROM users WHERE contract_id=? AND active=1",(contract_id,)).fetchone()
                if tenant:
                    _notify(db,tenant["id"],"Hợp đồng chờ chữ ký của bạn",f"Hợp đồng {contract_id} đã được chủ trọ ký. Đăng nhập cổng khách thuê để xem và ký.")
                _json(self,payload={"ok":True,"status":"Chờ khách ký","signed_at":stamp}); return
            if user["role"] == "admin" and path == "/api/admin/contracts":
                electronic=bool(data.get("electronic"))
                if electronic:
                    confirmed=data.get("identity_confirmed") in (True,"on","true","1")
                    consented=data.get("id_data_consent") in (True,"on","true","1")
                    if not confirmed or not consented:
                        _json(self,400,{"error":"Khách thuê cần xác nhận thông tin CCCD và đồng ý xử lý dữ liệu trước khi tạo hợp đồng."}); return
                    host=self.headers.get("Host","").lower().split(":",1)[0]
                    secure=isinstance(self.connection,ssl.SSLSocket) or (os.environ.get("TRUSTED_HTTPS_PROXY")=="1" and self.headers.get("X-Forwarded-Proto","").lower()=="https")
                    if not secure and host not in ("localhost","127.0.0.1","::1") and os.environ.get("ALLOW_INSECURE_ID_UPLOAD")!="1":
                        _json(self,400,{"error":"Ảnh CCCD chỉ được tải qua HTTPS. Hãy cấu hình HTTPS cho máy chủ trước khi tiếp tục."}); return
                try:
                    contract_id=str(data.get("id","")).strip(); tenant=str(data.get("tenant","")).strip(); phone=str(data.get("phone","")).strip()
                    phone=_normalize_vietnam_phone(phone)
                    room_id=str(data.get("room_id","")).strip(); dob=str(data.get("birth_date","")).strip()
                    born=datetime.strptime(dob,"%Y-%m-%d").date(); today=datetime.now().date(); age=today.year-born.year-((today.month,today.day)<(born.month,born.day))
                    if age < 18: raise ValueError("Người thuê phải đủ 18 tuổi mới được lập hợp đồng.")
                    if born > today: raise ValueError("Ngày sinh không thể ở tương lai.")
                    rent=float(data.get("rent",0)); deposit=float(data.get("deposit",0)); due=int(data.get("due_day",5))
                    if not all((contract_id,tenant,phone,room_id,data.get("start_date"))) or rent < 0 or deposit < 0: raise ValueError("Vui lòng nhập đủ thông tin hợp đồng.")
                    start_date=datetime.strptime(str(data.get("start_date")),"%Y-%m-%d").date()
                    if due<1 or due>28: raise ValueError("Ngày thu tiền phải từ 1 đến 28.")
                except (TypeError,ValueError) as exc: _json(self,400,{"error":str(exc) or "Thông tin hợp đồng chưa hợp lệ."}); return
                image=str(data.get("id_image","")); raw=None; mime=None
                if image:
                    if not image.startswith("data:image/") or ";base64," not in image: _json(self,400,{"error":"Ảnh CCCD không hợp lệ."}); return
                    mime,encoded=image[5:].split(";base64,",1)
                    try: raw=base64.b64decode(encoded,validate=True)
                    except (ValueError,base64.binascii.Error): _json(self,400,{"error":"Không đọc được ảnh CCCD."}); return
                    if mime not in ("image/jpeg","image/png","image/webp") or len(raw)>5*1024*1024: _json(self,400,{"error":"Ảnh CCCD phải là JPG, PNG hoặc WebP tối đa 5 MB."}); return
                back_image=str(data.get("id_image_back","")); back_raw=None; back_mime=None
                if back_image:
                    if not back_image.startswith("data:image/") or ";base64," not in back_image: _json(self,400,{"error":"Ảnh mặt sau CCCD không hợp lệ."}); return
                    back_mime,encoded=back_image[5:].split(";base64,",1)
                    try: back_raw=base64.b64decode(encoded,validate=True)
                    except (ValueError,base64.binascii.Error): _json(self,400,{"error":"Không đọc được ảnh mặt sau CCCD."}); return
                    if back_mime not in ("image/jpeg","image/png","image/webp") or len(back_raw)>5*1024*1024: _json(self,400,{"error":"Ảnh mặt sau CCCD phải là JPG, PNG hoặc WebP tối đa 5 MB."}); return
                if electronic and (not raw or not back_raw): _json(self,400,{"error":"Hợp đồng điện tử cần ảnh cả mặt trước và mặt sau CCCD."}); return
                if not raw and not db.execute("SELECT id_image FROM contracts WHERE id=?",(contract_id,)).fetchone(): _json(self,400,{"error":"Cần tải ảnh CCCD lên trước khi lưu hợp đồng."}); return
                # Electronic lease generation reads building and utility rates too.
                room=db.execute("SELECT * FROM rooms WHERE id=?",(room_id,)).fetchone()
                held_deposit=db.execute("SELECT * FROM workflow_deposits WHERE room_id=? AND status=N'Đang giữ' ORDER BY id DESC",(room_id,)).fetchone()
                workflow=bool(data.get("workflow"))
                allowed_status=("Trống","Đã đặt cọc") if workflow else ("Trống",)
                if not room or room["status"] not in allowed_status or (room["status"]=="Đã đặt cọc" and not held_deposit): _json(self,409,{"error":"Phòng không ở trạng thái có thể lập hợp đồng."}); return
                if workflow and held_deposit and deposit<float(held_deposit["amount"] or 0): _json(self,400,{"error":"Tiền cọc hợp đồng không được thấp hơn khoản đã nhận để giữ phòng."}); return
                username="".join(ch for ch in phone if ch.isdigit())
                if not username: _json(self,400,{"error":"Số điện thoại cần có ít nhất một chữ số để tạo tài khoản khách thuê."}); return
                if db.execute("SELECT 1 FROM users WHERE username=?",(username,)).fetchone(): _json(self,409,{"error":"Số điện thoại này đã được dùng làm tên đăng nhập. Hãy kiểm tra hồ sơ khách trước khi ký."}); return
                try:
                    term_months=int(data.get("term_months",12)); cycle_months=int(data.get("cycle_months",1)); occupants=int(data.get("occupants",1))
                except (TypeError,ValueError): _json(self,400,{"error":"Thời hạn, chu kỳ thu và số người ở phải là số nguyên."}); return
                rent_basis=str(data.get("rent_basis","Theo ngày thực tế"))
                if term_months<1 or cycle_months<1 or occupants<1 or rent_basis not in ("Theo ngày thực tế","Chia 30 ngày"):
                    _json(self,400,{"error":"Thời hạn, chu kỳ, số người ở hoặc cách tính kỳ lẻ chưa hợp lệ."}); return
                end_date=str(data.get("end_date","")).strip()
                if not end_date:
                    end_month=start_date.month-1+term_months; end_year=start_date.year+end_month//12; end_month=end_month%12+1
                    import calendar
                    end_date=start_date.replace(year=end_year,month=end_month,day=min(start_date.day,calendar.monthrange(end_year,end_month)[1])).isoformat()
                else:
                    try:
                        if datetime.strptime(end_date,"%Y-%m-%d").date()<=start_date: raise ValueError()
                    except ValueError: _json(self,400,{"error":"Ngày kết thúc hợp đồng phải sau ngày bắt đầu."}); return
                status="Chờ ký chủ trọ" if electronic else ("Chờ bàn giao" if workflow else "Đang thuê")
                document=None
                if electronic:
                    contract_for_document={"id":contract_id,"tenant":tenant,"phone":phone,"birth_date":dob,
                                           "room_id":room_id,"start_date":start_date.isoformat(),"end_date":end_date,
                                           "rent":rent,"deposit":deposit,"due_day":due,"term_months":term_months,
                                           "occupants":occupants,"rent_basis":rent_basis}
                    try:
                        document=_lease_document(contract_for_document,room,data.get("agreement") or "",user["display_name"])
                    except (TypeError,ValueError) as exc:
                        _json(self,400,{"error":str(exc)}); return
                    _save_landlord_profile(db,data.get("agreement") or {})
                stamp=datetime.now().isoformat(timespec="seconds")
                document_json=json.dumps(document,ensure_ascii=False,sort_keys=True,separators=(",",":")) if document else ""
                document_hash=hashlib.sha256(document_json.encode()).hexdigest() if document else ""
                db.execute("INSERT INTO contracts(id,tenant,phone,email,room_id,start_date,end_date,rent,deposit,due_day,status,birth_date,id_image,id_image_mime,term_months,cycle_months,occupants,rent_basis) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(contract_id,tenant,phone,str(data.get("email","")),room_id,start_date.isoformat(),end_date,rent,deposit,due,status,dob,raw,mime,term_months,cycle_months,occupants,rent_basis))
                if electronic:
                    stamp_identity=datetime.now().isoformat(timespec="seconds")
                    method=str(data.get("identity_source","manual")).lower()
                    if method not in ("qr","mrz","ocr","manual"): method="manual"
                    db.execute("INSERT INTO contract_identity_records(contract_id,back_image,back_image_mime,consent_at,confirmed_at,extraction_method,delete_after) VALUES(?,?,?,?,?,?,?)",(contract_id,back_raw,back_mime,stamp_identity,stamp_identity,method,None))
                    details=json.dumps({"front_saved":True,"back_saved":True,"consent":True,"extraction_method":method},ensure_ascii=False,separators=(",",":"))
                    ip=str(self.client_address[0] if self.client_address else "")[:100]
                    agent=str(self.headers.get("User-Agent",""))[:500]
                    db.execute("INSERT INTO contract_identity_audit(contract_id,actor_user_id,action,details_json,ip,user_agent,created_at) VALUES(?,?,?,?,?,?,?)",(contract_id,user["id"],"cccd_reviewed_and_confirmed",details,ip,agent,stamp_identity))
                if workflow and held_deposit:
                    db.execute("UPDATE workflow_deposits SET contract_id=?,status=N'Đã chuyển hợp đồng' WHERE id=?",(contract_id,held_deposit["id"]))
                    db.execute("UPDATE leads SET status=N'Đã chốt' WHERE room_id=? AND phone=? AND name=? AND status=N'Đã đặt cọc'",(room_id,phone,tenant))
                if electronic: db.execute("UPDATE rooms SET status=N'Chờ ký hợp đồng' WHERE id=?",(room_id,))
                elif workflow: db.execute("UPDATE rooms SET status=N'Chờ bàn giao' WHERE id=?",(room_id,))
                else: db.execute("UPDATE rooms SET status=N'Đang thuê' WHERE id=?",(room_id,))
                db.execute("INSERT INTO users(username,display_name,password_hash,role,contract_id,created_at) VALUES(?,?,?,?,?,?)",(username,tenant,hash_password("troannhien"),"tenant",contract_id,datetime.now().isoformat(timespec="minutes")))
                if electronic:
                    db.execute("INSERT INTO contract_documents(contract_id,document_json,document_hash,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                               (contract_id,document_json,document_hash,"Chờ chủ trọ ký",stamp,stamp))
                _json(self,payload={"ok":True,"tenant_username":username,"tenant_default_password":"troannhien","contract_status":status}); return
            if user["role"] != "tenant" or not user["contract_id"]:
                _json(self, 403, {"error": "Chức năng này chỉ dành cho khách thuê."}); return
            if path == "/api/incidents":
                detail=str(data.get("detail", "")).strip()
                category=str(data.get("category", "Khác")).strip() or "Khác"
                if len(detail)<5 or len(detail)>2000:
                    _json(self,400,{"error":"Mô tả sự cố cần từ 5 đến 2.000 ký tự."}); return
                contract=db.execute("SELECT tenant,phone,room_id,status FROM contracts WHERE id=?",(user["contract_id"],)).fetchone()
                if not contract or contract["status"]!="Đang thuê":
                    _json(self,403,{"error":"Tài khoản không còn hợp đồng thuê đang hoạt động."}); return
                now=datetime.now().isoformat(timespec="minutes")
                db.execute("INSERT INTO leads(name,phone,room_id,contact_date,status,source,note) VALUES(?,?,?,?,N'Mới',N'Báo cáo sự cố',?)",
                           (contract["tenant"],contract["phone"],contract["room_id"],now,f"[{category}] {detail}"))
                admins=db.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall()
                for admin in admins:_notify(db,admin["id"],"Báo cáo sự cố mới",f"Phòng {contract['room_id']} · {contract['tenant']}: {category}")
                _json(self,payload={"ok":True,"message":"Đã gửi báo cáo sự cố cho chủ trọ."}); return
            if path == "/api/readings":
                contract = db.execute("SELECT status,room_id FROM contracts WHERE id=?", (user["contract_id"],)).fetchone()
                if not contract or contract["status"] != "Đang thuê":
                    _json(self, 403, {"error": "Tài khoản không còn hợp đồng thuê đang hoạt động."}); return
                utility = str(data.get("utility", ""))
                if utility not in ("Điện", "Nước"):
                    _json(self, 400, {"error": "Chọn điện hoặc nước."}); return
                try:
                    reading = float(data.get("reading"))
                    ocr = float(data.get("ocr_reading")) if data.get("ocr_reading") not in (None, "") else None
                except (TypeError, ValueError):
                    _json(self, 400, {"error": "Chỉ số phải là số."}); return
                if reading < 0 or (ocr is not None and ocr < 0):
                    _json(self, 400, {"error": "Chỉ số không thể âm."}); return
                image = str(data.get("image", ""))
                if not image.startswith("data:image/") or ";base64," not in image:
                    _json(self, 400, {"error": "Vui lòng chụp hoặc chọn ảnh công tơ."}); return
                mime, encoded = image[5:].split(";base64,", 1)
                if mime not in ("image/jpeg", "image/png", "image/webp"):
                    _json(self, 400, {"error": "Ảnh phải là JPG, PNG hoặc WebP."}); return
                try:
                    raw = base64.b64decode(encoded, validate=True)
                except (ValueError, base64.binascii.Error):
                    _json(self, 400, {"error": "Ảnh không đọc được."}); return
                if len(raw) > 5 * 1024 * 1024:
                    _json(self, 400, {"error": "Ảnh tối đa 5 MB."}); return
                month = datetime.now().strftime("%Y-%m")
                paid=db.execute("SELECT status FROM invoices WHERE contract_id=? AND month=?",(user["contract_id"],month)).fetchone()
                if paid and paid["status"] in ("Đã thanh toán","Chờ thanh toán","Chờ xác nhận thanh toán"):
                    _json(self,409,{"error":"Hóa đơn đã khóa để thanh toán; không thể thay đổi chỉ số hoặc số tiền."});return
                prior = db.execute("SELECT TOP 1 reading FROM meter_readings WHERE contract_id=? AND utility=? AND status IN (N'Đã cập nhật',N'Đã duyệt') AND month<? ORDER BY month DESC", (user["contract_id"], utility, month)).fetchone()
                baseline=db.execute("SELECT reading FROM workflow_meter_baselines WHERE contract_id=? AND utility=?",(user["contract_id"],utility)).fetchone()
                previous = prior[0] if prior else (baseline[0] if baseline else None)
                # First submitted reading starts from zero unless an earlier
                # accepted meter reading exists. This lets the first bill
                # charge its measured usage instead of multiplying by zero.
                previous_reading = previous if previous is not None else 0
                usage = reading - previous_reading
                if usage < 0:
                    _json(self, 400, {"error": "Chỉ số nhỏ hơn lần đã duyệt gần nhất; hãy kiểm tra lại hoặc liên hệ quản lý."}); return
                try:
                    existing=db.execute("SELECT id FROM meter_readings WHERE contract_id=? AND month=? AND utility=?",(user["contract_id"],month,utility)).fetchone()
                    if existing:
                        db.execute("UPDATE meter_readings SET reading=?,previous_reading=?,usage=?,ocr_reading=?,image_data=?,image_mime=?,image_path=N'',status=N'Chờ duyệt',created_at=?,reviewed_at=NULL WHERE id=?",
                                   (reading,previous_reading,usage,ocr,raw,mime,datetime.now().isoformat(timespec="minutes"),existing["id"]))
                    else:
                        db.execute("INSERT INTO meter_readings(contract_id,month,utility,reading,previous_reading,usage,ocr_reading,image_data,image_mime,image_path,status,created_at,reviewed_at) VALUES(?,?,?,?,?,?,?,?,?,N'',N'Chờ duyệt',?,NULL)",
                                   (user["contract_id"],month,utility,reading,previous_reading,usage,ocr,raw,mime,datetime.now().isoformat(timespec="minutes")))
                    current_invoice=db.execute("SELECT i.id,COALESCE(SUM(l.amount),0) AS total FROM invoices i LEFT JOIN lines l ON l.invoice_id=i.id WHERE i.contract_id=? AND i.month=? GROUP BY i.id",(user["contract_id"],month)).fetchone()
                    total=float(current_invoice["total"] or 0) if current_invoice else 0
                    invoice_status="Chờ duyệt chỉ số"
                    complete=False
                except Exception:
                    _json(self, 500, {"error": "Không lưu được chỉ số."}); return
                admin_ids = [r[0] for r in db.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall()]
                for aid in admin_ids:
                    _notify(db, aid, "Chỉ số chờ duyệt", f"Phòng {contract['room_id']}, {utility.lower()} tháng {month}: {reading}. Vui lòng kiểm tra ảnh công tơ và duyệt.")
                tenant_title="Đã gửi chỉ số, chờ duyệt"
                tenant_body=f"Chỉ số {utility.lower()} phòng {contract['room_id']} tháng {month} đã được gửi. Hóa đơn chỉ cập nhật sau khi quản lý phê duyệt."
                _notify(db,user["id"],tenant_title,tenant_body)
                db.commit()
                _json(self, payload={"ok": True, "status": invoice_status, "usage": usage, "invoice_total": total, "complete": complete}); return
            if path == "/api/notifications/read":
                nid = int(data.get("id", 0))
                db.execute("UPDATE notifications SET read_at=? WHERE id=? AND user_id=?", (datetime.now().isoformat(timespec="minutes"), nid, user["id"]))
                _json(self); return
            if path == "/api/password":
                old = str(data.get("old_password", "")); new = str(data.get("new_password", ""))
                if len(new) < 10 or len(new) > 200:
                    _json(self, 400, {"error": "Mật khẩu mới cần có từ 10 đến 200 ký tự."}); return
                if not check_password(old, user["password_hash"]):
                    _json(self, 400, {"error": "Mật khẩu hiện tại không đúng."}); return
                db.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(new), user["id"]))
                db.execute("DELETE FROM sessions WHERE user_id=? AND token_hash!=?", (user["id"], hashlib.sha256(_token(self).encode()).hexdigest()))
                _json(self, payload={"ok": True}); return
            _json(self, 404, {"error": "Không tìm thấy chức năng."})


def start_server(host="0.0.0.0", port=8765):
    global _server, _thread
    with _lock:
        if _server:
            return _server.server_address
        initialize()
        try:
            _server = ThreadingHTTPServer((host, port), Handler)
        except OSError as exc:
            _server = None
            raise RuntimeError(f"Không thể mở cổng {port}: {exc}") from exc
        _server.daemon_threads = True
        _thread = threading.Thread(target=_server.serve_forever, name="TroNhaServer", daemon=True)
        _thread.start()
        return _server.server_address


def stop_server():
    global _server, _thread
    with _lock:
        if _server:
            _server.shutdown(); _server.server_close(); _server = None; _thread = None
