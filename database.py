"""MySQL runtime connection and schema layer for the Trọ Nhà application.

An isolated SQLite adapter remains for the temporary workflow demo harness;
the normal application configuration selects MySQL.
"""
from __future__ import annotations

import importlib.util
import marshal
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SQLITE_FILE = ROOT_DIR / "tronha.sqlite3"


def _load_mysql_env():
    """Load an optional project-local MySQL connection file without overriding shell env."""
    path = ROOT_DIR / ".env.mysql"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


_load_mysql_env()
DB_BACKEND = os.environ.get("DB_BACKEND", "mysql").strip().lower()


def _load_compatible_cache():
    cache = ROOT_DIR / "__pycache__" / f"database_legacy.cpython-{sys.version_info.major}{sys.version_info.minor}.pyc"
    if not cache.is_file():
        return None
    try:
        raw = cache.read_bytes()
        if raw[:4] != importlib.util.MAGIC_NUMBER:
            return None
        code = marshal.loads(raw[16:])
        module = type(sys)("_database_cache")
        module.__file__ = str(ROOT_DIR / "database.py")
        exec(code, module.__dict__)
        return module
    except Exception:
        return None


_cached = _load_compatible_cache()


class DatabaseError(Exception):
    pass


class _HybridRow(dict):
    """Dictionary row supporting both named and positional access."""
    def __init__(self, values, description):
        super().__init__(zip((col[0] for col in description), values))
        self._values = tuple(values)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


class _MySQLCursor:
    def __init__(self, raw): self.raw = raw
    @property
    def lastrowid(self): return self.raw.lastrowid
    @property
    def rowcount(self): return self.raw.rowcount
    def _row(self, row): return _HybridRow(row, self.raw.description) if row is not None else None
    def fetchone(self): return self._row(self.raw.fetchone())
    def fetchall(self): return [self._row(row) for row in self.raw.fetchall()]
    def __iter__(self):
        # Match sqlite3.Cursor, which server.py iterates directly in a few places.
        return iter(self.fetchall())


class MySQLConnection:
    sqlite = False
    mysql = True

    def __init__(self, raw): self.raw = raw
    @staticmethod
    def _statement(statement):
        sql = re.sub(r"\bN'", "'", statement, flags=re.IGNORECASE)
        sql = re.sub(r"\bdbo\.", "", sql, flags=re.IGNORECASE)
        sql = re.sub(r"\[([A-Za-z_][A-Za-z_0-9]*)\]", r"`\1`", sql)
        sql = re.sub(r"(?<!['\w`])condition(?!['\w`])", "`condition`", sql, flags=re.IGNORECASE)
        sql = re.sub(r"(?<!['\w`])lines(?!['\w`])", "`lines`", sql, flags=re.IGNORECASE)
        sql = re.sub(r"(?<!['\w`])usage(?!['\w`])", "`usage`", sql, flags=re.IGNORECASE)
        match = re.match(r"^(\s*SELECT)\s+TOP\s+(\d+)\s+(.*)$", sql, flags=re.IGNORECASE | re.DOTALL)
        if match:
            sql = f"{match.group(1)} {match.group(3).rstrip().rstrip(';')} LIMIT {match.group(2)}"
        # PyMySQL applies Python %-formatting even when arguments are supplied.
        # Escape literal LIKE wildcards before adding %s parameter markers.
        sql = sql.replace("%", "%%")
        sql = re.sub(r"(?<!%)\?", "%s", sql)
        return sql
    def execute(self, statement, parameters=()):
        try:
            cursor = self.raw.cursor()
            cursor.execute(self._statement(statement), parameters or ())
            return _MySQLCursor(cursor)
        except Exception as exc:
            try:
                import pymysql
                if isinstance(exc, pymysql.err.IntegrityError):
                    raise DatabaseError(str(exc)) from exc
            except ImportError:
                pass
            raise
    def executemany(self, statement, rows):
        cursor = self.raw.cursor()
        cursor.executemany(self._statement(statement), rows)
        return _MySQLCursor(cursor)
    def commit(self): self.raw.commit()
    def rollback(self): self.raw.rollback()
    def close(self): self.raw.close()
    def __enter__(self): return self
    def __exit__(self, exc_type, exc, tb):
        self.commit() if exc_type is None else self.rollback()
        self.close()


def _connect_sqlite():
    raw = sqlite3.connect(SQLITE_FILE, timeout=30)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys=ON")
    raw.execute("PRAGMA journal_mode=WAL")
    return Connection(raw)


class Connection:
    """Small SQLite adapter for SQL Server query syntax used by server.py."""
    sqlite = True

    def __init__(self, raw):
        self.raw = raw

    @staticmethod
    def _statement(statement):
        sql = re.sub(r"\bN'", "'", statement, flags=re.IGNORECASE)
        sql = re.sub(r"\bdbo\.", "", sql, flags=re.IGNORECASE)
        match = re.match(r"^(\s*SELECT)\s+TOP\s+(\d+)\s+(.*)$", sql, flags=re.IGNORECASE | re.DOTALL)
        if match:
            sql = f"{match.group(1)} {match.group(3).rstrip().rstrip(';')} LIMIT {match.group(2)}"
        return sql

    def execute(self, statement, parameters=()):
        try:
            return self.raw.execute(self._statement(statement), parameters or ())
        except sqlite3.IntegrityError as exc:
            raise DatabaseError(str(exc)) from exc

    def executemany(self, statement, rows):
        return self.raw.executemany(self._statement(statement), rows)

    def commit(self): self.raw.commit()
    def rollback(self): self.raw.rollback()
    def close(self): self.raw.close()
    def __enter__(self): return self
    def __exit__(self, exc_type, exc, tb):
        self.commit() if exc_type is None else self.rollback()
        self.close()


def connect(config=None):
    backend = (config or {}).get("backend", DB_BACKEND).lower()
    if backend == "mysql":
        try:
            import pymysql
        except ImportError as exc:
            raise DatabaseError("Thiếu PyMySQL. Hãy chạy: pip install -r requirements.txt") from exc
        try:
            raw = pymysql.connect(
                host=(config or {}).get("host", os.environ.get("MYSQL_HOST", "127.0.0.1")),
                port=int((config or {}).get("port", os.environ.get("MYSQL_PORT", "3306"))),
                user=(config or {}).get("user", os.environ.get("MYSQL_USER", "tronha_app")),
                password=(config or {}).get("password", os.environ.get("MYSQL_PASSWORD", "")),
                database=(config or {}).get("database", os.environ.get("MYSQL_DATABASE", "tronha")),
                charset="utf8mb4", autocommit=False,
                connect_timeout=int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "5")),
            )
            return MySQLConnection(raw)
        except Exception as exc:
            raise DatabaseError(f"Không kết nối được MySQL ({os.environ.get('MYSQL_HOST', '127.0.0.1')}:{os.environ.get('MYSQL_PORT', '3306')}/{os.environ.get('MYSQL_DATABASE', 'tronha')}): {exc}") from exc
    if backend != "sqlite":
        raise DatabaseError(f"DB_BACKEND không hợp lệ: {backend!r}; dùng mysql hoặc sqlite.")
    if _cached is not None:
        try:
            return _cached.connect(config)
        except Exception:
            pass
    return _connect_sqlite()


SQLITE_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY,area TEXT,floor TEXT,size REAL,rent REAL,status TEXT,note TEXT,photo_path TEXT NOT NULL DEFAULT '',electric_rate REAL NOT NULL DEFAULT 0,water_rate REAL NOT NULL DEFAULT 0,internet_fee REAL NOT NULL DEFAULT 0,service_fee REAL NOT NULL DEFAULT 0,parking_fee REAL NOT NULL DEFAULT 0,photo_data BLOB,photo_mime TEXT,building TEXT NOT NULL DEFAULT 'Dãy 1')",
    "CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,phone TEXT,email TEXT,room_id TEXT,contact_date TEXT,status TEXT,source TEXT,note TEXT)",
    "CREATE TABLE IF NOT EXISTS contracts(id TEXT PRIMARY KEY,tenant TEXT,phone TEXT,email TEXT,room_id TEXT,start_date TEXT,end_date TEXT,rent REAL,deposit REAL,due_day INTEGER,status TEXT,birth_date TEXT,id_image BLOB,id_image_mime TEXT)",
    "CREATE TABLE IF NOT EXISTS contract_identity_records(contract_id TEXT PRIMARY KEY,back_image BLOB,back_image_mime TEXT,consent_at TEXT NOT NULL,confirmed_at TEXT NOT NULL,extraction_method TEXT NOT NULL,delete_after TEXT)",
    "CREATE TABLE IF NOT EXISTS contract_identity_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,actor_user_id INTEGER,action TEXT NOT NULL,details_json TEXT NOT NULL,ip TEXT NOT NULL,user_agent TEXT NOT NULL,created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS contract_signing_otps(contract_id TEXT PRIMARY KEY,code_hash TEXT NOT NULL,salt TEXT NOT NULL,issued_at TEXT NOT NULL,expires_at TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,used_at TEXT)",
    "CREATE TABLE IF NOT EXISTS contract_final_pdfs(contract_id TEXT PRIMARY KEY,pdf_data BLOB NOT NULL,pdf_hash TEXT NOT NULL,created_at TEXT NOT NULL,created_by INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS contract_documents(contract_id TEXT PRIMARY KEY,document_json TEXT NOT NULL,document_hash TEXT NOT NULL,status TEXT NOT NULL,landlord_signature BLOB,landlord_signed_at TEXT,tenant_signature BLOB,tenant_signed_at TEXT,landlord_consent TEXT,tenant_consent TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS contract_signing_invites(token_hash TEXT PRIMARY KEY,contract_id TEXT NOT NULL,document_hash TEXT NOT NULL,email TEXT NOT NULL,expires_at TEXT NOT NULL,used_at TEXT,identity_confirmed_by TEXT NOT NULL,identity_confirmed_at TEXT NOT NULL,created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS charges(contract_id TEXT NOT NULL,month TEXT NOT NULL,electric REAL,electric_rate REAL,water REAL,water_rate REAL,internet REAL,service REAL,parking REAL,other_name TEXT,other REAL,PRIMARY KEY(contract_id,month))",
    "CREATE TABLE IF NOT EXISTS invoices(id TEXT PRIMARY KEY,contract_id TEXT NOT NULL,month TEXT NOT NULL,due TEXT,status TEXT,email_sent TEXT NOT NULL DEFAULT '',email_error TEXT NOT NULL DEFAULT '',UNIQUE(contract_id,month))",
    "CREATE TABLE IF NOT EXISTS lines(id INTEGER PRIMARY KEY AUTOINCREMENT,invoice_id TEXT,name TEXT,qty REAL,unit TEXT,rate REAL,amount REAL)",
    "CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY AUTOINCREMENT,date TEXT,tenant TEXT,room TEXT,description TEXT,amount REAL,note TEXT)",
    "CREATE TABLE IF NOT EXISTS settings([key] TEXT PRIMARY KEY,value TEXT)",
    "CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,username TEXT NOT NULL UNIQUE,display_name TEXT NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL,contract_id TEXT UNIQUE,active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL,expires INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS meter_readings(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,month TEXT NOT NULL,utility TEXT NOT NULL,reading REAL NOT NULL,previous_reading REAL,usage REAL,ocr_reading REAL,image_path TEXT NOT NULL DEFAULT '',image_data BLOB,image_mime TEXT,status TEXT NOT NULL DEFAULT 'Chờ duyệt',created_at TEXT NOT NULL,reviewed_at TEXT,UNIQUE(contract_id,month,utility))",
    "CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,created_at TEXT NOT NULL,read_at TEXT)",
    "CREATE TABLE IF NOT EXISTS legacy_imports(source_name TEXT PRIMARY KEY,imported_at TEXT NOT NULL,rows_imported INTEGER NOT NULL)",
)

MYSQL_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS rooms(id VARCHAR(255) PRIMARY KEY,area VARCHAR(255),floor VARCHAR(100),size DOUBLE,rent DOUBLE,status VARCHAR(100),note TEXT,photo_path VARCHAR(1000) NOT NULL DEFAULT '',electric_rate DOUBLE NOT NULL DEFAULT 0,water_rate DOUBLE NOT NULL DEFAULT 0,internet_fee DOUBLE NOT NULL DEFAULT 0,service_fee DOUBLE NOT NULL DEFAULT 0,parking_fee DOUBLE NOT NULL DEFAULT 0,photo_data LONGBLOB,photo_mime VARCHAR(100),building VARCHAR(255) NOT NULL DEFAULT 'Dãy 1') ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS leads(id BIGINT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(500),phone VARCHAR(100),email VARCHAR(500),room_id VARCHAR(255),contact_date VARCHAR(50),status VARCHAR(100),source VARCHAR(255),note TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contracts(id VARCHAR(255) PRIMARY KEY,tenant VARCHAR(500),phone VARCHAR(100),email VARCHAR(500),room_id VARCHAR(255),start_date VARCHAR(20),end_date VARCHAR(20),rent DOUBLE,deposit DOUBLE,due_day INT,status VARCHAR(100),birth_date VARCHAR(20),id_image LONGBLOB,id_image_mime VARCHAR(100),term_months INT NOT NULL DEFAULT 12,cycle_months INT NOT NULL DEFAULT 1,occupants INT NOT NULL DEFAULT 1,rent_basis VARCHAR(100) NOT NULL DEFAULT 'Theo ngày thực tế',INDEX ix_contract_room_status(room_id,status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contract_identity_records(contract_id VARCHAR(255) PRIMARY KEY,back_image LONGBLOB NULL,back_image_mime VARCHAR(100) NULL,consent_at VARCHAR(50) NOT NULL,confirmed_at VARCHAR(50) NOT NULL,extraction_method VARCHAR(20) NOT NULL,delete_after VARCHAR(50) NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contract_identity_audit(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,actor_user_id BIGINT NULL,action VARCHAR(100) NOT NULL,details_json TEXT NOT NULL,ip VARCHAR(100) NOT NULL,user_agent VARCHAR(500) NOT NULL,created_at VARCHAR(50) NOT NULL,INDEX ix_identity_audit_contract(contract_id,id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contract_signing_otps(contract_id VARCHAR(255) PRIMARY KEY,code_hash CHAR(64) NOT NULL,salt CHAR(32) NOT NULL,issued_at VARCHAR(50) NOT NULL,expires_at VARCHAR(50) NOT NULL,attempts INT NOT NULL DEFAULT 0,used_at VARCHAR(50) NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contract_final_pdfs(contract_id VARCHAR(255) PRIMARY KEY,pdf_data LONGBLOB NOT NULL,pdf_hash CHAR(64) NOT NULL,created_at VARCHAR(50) NOT NULL,created_by BIGINT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contract_documents(contract_id VARCHAR(255) PRIMARY KEY,document_json LONGTEXT NOT NULL,document_hash CHAR(64) NOT NULL,status VARCHAR(50) NOT NULL,landlord_signature LONGBLOB NULL,landlord_signed_at VARCHAR(50) NULL,tenant_signature LONGBLOB NULL,tenant_signed_at VARCHAR(50) NULL,landlord_consent TEXT NULL,tenant_consent TEXT NULL,created_at VARCHAR(50) NOT NULL,updated_at VARCHAR(50) NOT NULL,INDEX ix_contract_documents_status(status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS contract_signing_invites(token_hash CHAR(64) PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,document_hash CHAR(64) NOT NULL,email VARCHAR(500) NOT NULL,expires_at VARCHAR(50) NOT NULL,used_at VARCHAR(50) NULL,identity_confirmed_by VARCHAR(500) NOT NULL,identity_confirmed_at VARCHAR(50) NOT NULL,created_at VARCHAR(50) NOT NULL,INDEX ix_contract_invite_contract(contract_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS charges(contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,electric DOUBLE,electric_rate DOUBLE,water DOUBLE,water_rate DOUBLE,internet DOUBLE,service DOUBLE,parking DOUBLE,other_name VARCHAR(255),other DOUBLE,PRIMARY KEY(contract_id,month)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS invoices(id VARCHAR(255) PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,due VARCHAR(20),status VARCHAR(100),email_sent VARCHAR(20) NOT NULL DEFAULT '',email_error TEXT NOT NULL,invoice_type VARCHAR(50) NOT NULL DEFAULT 'Định kỳ',period_start VARCHAR(20),period_end VARCHAR(20),occupied_days INT,snapshot_total DOUBLE,UNIQUE KEY uq_invoices_contract_month_type(contract_id,month,invoice_type),INDEX ix_invoices_contract_month(contract_id,month)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS `lines`(id BIGINT AUTO_INCREMENT PRIMARY KEY,invoice_id VARCHAR(255),name VARCHAR(500),qty DOUBLE,unit VARCHAR(100),rate DOUBLE,amount DOUBLE,INDEX ix_lines_invoice(invoice_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS payments(id BIGINT AUTO_INCREMENT PRIMARY KEY,date VARCHAR(50),tenant VARCHAR(500),room VARCHAR(255),description VARCHAR(1000),amount DOUBLE,note VARCHAR(1000),INDEX ix_payments_note(note(191))) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS settings(`key` VARCHAR(255) PRIMARY KEY,value TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS users(id BIGINT AUTO_INCREMENT PRIMARY KEY,username VARCHAR(255) NOT NULL UNIQUE,display_name VARCHAR(500) NOT NULL,password_hash VARCHAR(500) NOT NULL,role VARCHAR(50) NOT NULL,contract_id VARCHAR(255) UNIQUE,active TINYINT NOT NULL DEFAULT 1,created_at VARCHAR(50) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS sessions(token_hash VARCHAR(255) PRIMARY KEY,user_id BIGINT NOT NULL,expires BIGINT NOT NULL,INDEX ix_sessions_expiry(expires)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS meter_readings(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,utility VARCHAR(50) NOT NULL,reading DOUBLE NOT NULL,previous_reading DOUBLE,`usage` DOUBLE,ocr_reading DOUBLE,image_path VARCHAR(1000) NOT NULL DEFAULT '',image_data LONGBLOB,image_mime VARCHAR(100),status VARCHAR(100) NOT NULL DEFAULT 'Chờ duyệt',created_at VARCHAR(50) NOT NULL,reviewed_at VARCHAR(50),UNIQUE KEY uq_meter_reading(contract_id,month,utility)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS notifications(id BIGINT AUTO_INCREMENT PRIMARY KEY,user_id BIGINT NOT NULL,title VARCHAR(500) NOT NULL,body TEXT NOT NULL,created_at VARCHAR(50) NOT NULL,read_at VARCHAR(50),INDEX ix_notifications_user(user_id,id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS legacy_imports(source_name VARCHAR(255) PRIMARY KEY,imported_at VARCHAR(50) NOT NULL,rows_imported BIGINT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_deposits(id BIGINT AUTO_INCREMENT PRIMARY KEY,room_id VARCHAR(255) NOT NULL,contract_id VARCHAR(255),tenant_name VARCHAR(500) NOT NULL,phone VARCHAR(100) NOT NULL,expected_move_in VARCHAR(20) NOT NULL,amount DOUBLE NOT NULL,received_at VARCHAR(50) NOT NULL,status VARCHAR(50) NOT NULL DEFAULT 'Đang giữ',UNIQUE KEY uq_workflow_deposit_contract(contract_id),INDEX ix_workflow_deposit_room_status(room_id,status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_services(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,service_name VARCHAR(255) NOT NULL,unit VARCHAR(100) NOT NULL DEFAULT '',calculation VARCHAR(100) NOT NULL DEFAULT 'Cố định theo tháng',unit_rate DOUBLE NOT NULL DEFAULT 0,UNIQUE KEY uq_workflow_service(contract_id,service_name)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_assets(id BIGINT AUTO_INCREMENT PRIMARY KEY,room_id VARCHAR(255) NOT NULL,name VARCHAR(255) NOT NULL,quantity INT NOT NULL DEFAULT 1,value DOUBLE NOT NULL DEFAULT 0,UNIQUE KEY uq_workflow_asset(room_id,name)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_handover(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,type VARCHAR(30) NOT NULL,created_at VARCHAR(50) NOT NULL,note TEXT NOT NULL,signed TINYINT NOT NULL DEFAULT 0,UNIQUE KEY uq_workflow_handover(contract_id,type)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_handover_items(id BIGINT AUTO_INCREMENT PRIMARY KEY,record_id BIGINT NOT NULL,asset_id BIGINT,name VARCHAR(255) NOT NULL,`condition` TEXT NOT NULL,classification VARCHAR(100) NOT NULL,expense DOUBLE NOT NULL DEFAULT 0,photo_data LONGBLOB,photo_mime VARCHAR(100),UNIQUE KEY uq_workflow_handover_item(record_id,name)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_meter_baselines(contract_id VARCHAR(255) NOT NULL,utility VARCHAR(50) NOT NULL,reading DOUBLE NOT NULL,recorded_at VARCHAR(50) NOT NULL,PRIMARY KEY(contract_id,utility)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_close_readings(contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,utility VARCHAR(50) NOT NULL,reading DOUBLE NOT NULL,previous_reading DOUBLE NOT NULL,usage DOUBLE NOT NULL,PRIMARY KEY(contract_id,month,utility)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_moveouts(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,reported_at VARCHAR(20) NOT NULL,planned_date VARCHAR(20) NOT NULL,status VARCHAR(50) NOT NULL DEFAULT 'Chờ đến ngày',note TEXT NOT NULL,pending_contract_id VARCHAR(255) GENERATED ALWAYS AS (CASE WHEN status='Chờ đến ngày' THEN contract_id ELSE NULL END) STORED,UNIQUE KEY uq_workflow_moveout_pending(pending_contract_id),INDEX ix_workflow_moveout(contract_id,status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
    "CREATE TABLE IF NOT EXISTS workflow_liquidations(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL UNIQUE,invoice_id VARCHAR(255) NOT NULL UNIQUE,closed_at VARCHAR(50) NOT NULL,occupied_days INT NOT NULL,deposit DOUBLE NOT NULL,debt DOUBLE NOT NULL,deposit_applied DOUBLE NOT NULL,refund DOUBLE NOT NULL,amount_due DOUBLE NOT NULL,keys_returned TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
)

# After `mysql_rename_schema_vietnamese.sql`, these are the physical MySQL
# tables. English compatibility views keep the application's existing SQL API.
MYSQL_VI_TABLE_MAP = {
    "rooms": "phong", "leads": "khach_quan_tam", "contracts": "hop_dong",
    "charges": "chi_phi_thang", "invoices": "hoa_don", "lines": "chi_tiet_hoa_don",
    "payments": "thu_chi", "settings": "cau_hinh", "users": "tai_khoan",
    "sessions": "phien_dang_nhap", "meter_readings": "chi_so_dien_nuoc",
    "notifications": "thong_bao", "legacy_imports": "du_lieu_nhap_cu",
    "workflow_deposits": "phieu_dat_coc", "workflow_services": "dich_vu_hop_dong",
    "workflow_assets": "tai_san_phong", "workflow_handover": "bien_ban",
    "workflow_handover_items": "chi_tiet_bien_ban", "workflow_meter_baselines": "moc_chi_so",
    "workflow_close_readings": "chi_so_quyet_toan", "workflow_moveouts": "yeu_cau_tra_phong",
    "workflow_liquidations": "thanh_ly_hop_dong", "contract_documents": "ho_so_hop_dong_dien_tu",
}


def _add_column(db, table, column, definition):
    cols = {r[1] for r in db.execute(f"PRAGMA table_info([{table}])").fetchall()}
    if column not in cols:
        db.execute(f"ALTER TABLE [{table}] ADD COLUMN [{column}] {definition}")


def ensure_schema(db):
    if getattr(db, "mysql", False):
        db.execute("CREATE TABLE IF NOT EXISTS workflow_room_transfers(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,from_room_id VARCHAR(255) NOT NULL,to_room_id VARCHAR(255) NOT NULL,transferred_at VARCHAR(20) NOT NULL,old_electric DOUBLE NOT NULL,old_water DOUBLE NOT NULL,new_electric DOUBLE NOT NULL,new_water DOUBLE NOT NULL,note TEXT NOT NULL,created_at VARCHAR(50) NOT NULL,INDEX ix_room_transfer_contract(contract_id,id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
        db.execute("CREATE TABLE IF NOT EXISTS workflow_renewals(id VARCHAR(255) PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,old_end_date VARCHAR(20) NOT NULL,new_end_date VARCHAR(20) NOT NULL,rent DOUBLE NOT NULL,deposit DOUBLE NOT NULL,due_day INT NOT NULL,document_json LONGTEXT NOT NULL,document_hash CHAR(64) NOT NULL,status VARCHAR(50) NOT NULL,landlord_signature LONGBLOB NOT NULL,landlord_signed_at VARCHAR(50) NOT NULL,tenant_signature LONGBLOB NULL,tenant_signed_at VARCHAR(50) NULL,created_at VARCHAR(50) NOT NULL,updated_at VARCHAR(50) NOT NULL,INDEX ix_renewal_contract(contract_id,created_at)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
        layout = db.execute(
            "SELECT TABLE_NAME,TABLE_TYPE FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('phong','rooms')"
        ).fetchall()
        layout_types = {row["TABLE_NAME"]: row["TABLE_TYPE"] for row in layout}
        if layout_types.get("phong") == "BASE TABLE" and layout_types.get("rooms") == "VIEW":
            db.execute("CREATE TABLE IF NOT EXISTS contract_identity_records(contract_id VARCHAR(255) PRIMARY KEY,back_image LONGBLOB NULL,back_image_mime VARCHAR(100) NULL,consent_at VARCHAR(50) NOT NULL,confirmed_at VARCHAR(50) NOT NULL,extraction_method VARCHAR(20) NOT NULL,delete_after VARCHAR(50) NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
            db.execute("CREATE TABLE IF NOT EXISTS contract_identity_audit(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,actor_user_id BIGINT NULL,action VARCHAR(100) NOT NULL,details_json TEXT NOT NULL,ip VARCHAR(100) NOT NULL,user_agent VARCHAR(500) NOT NULL,created_at VARCHAR(50) NOT NULL,INDEX ix_identity_audit_contract(contract_id,id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
            db.execute("CREATE TABLE IF NOT EXISTS contract_signing_otps(contract_id VARCHAR(255) PRIMARY KEY,code_hash CHAR(64) NOT NULL,salt CHAR(32) NOT NULL,issued_at VARCHAR(50) NOT NULL,expires_at VARCHAR(50) NOT NULL,attempts INT NOT NULL DEFAULT 0,used_at VARCHAR(50) NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
            db.execute("CREATE TABLE IF NOT EXISTS contract_final_pdfs(contract_id VARCHAR(255) PRIMARY KEY,pdf_data LONGBLOB NOT NULL,pdf_hash CHAR(64) NOT NULL,created_at VARCHAR(50) NOT NULL,created_by BIGINT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
            db.execute("CREATE TABLE IF NOT EXISTS contract_signing_invites(token_hash CHAR(64) PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,document_hash CHAR(64) NOT NULL,email VARCHAR(500) NOT NULL,expires_at VARCHAR(50) NOT NULL,used_at VARCHAR(50) NULL,identity_confirmed_by VARCHAR(500) NOT NULL,identity_confirmed_at VARCHAR(50) NOT NULL,created_at VARCHAR(50) NOT NULL,INDEX ix_contract_invite_contract(contract_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
            db.execute("CREATE TABLE IF NOT EXISTS `ho_so_hop_dong_dien_tu`(ma_hop_dong VARCHAR(255) PRIMARY KEY,noi_dung_json LONGTEXT NOT NULL,ma_ban_hop_dong CHAR(64) NOT NULL,trang_thai VARCHAR(50) NOT NULL,chu_ky_ben_cho_thue LONGBLOB NULL,thoi_diem_ky_ben_cho_thue VARCHAR(50) NULL,chu_ky_ben_thue LONGBLOB NULL,thoi_diem_ky_ben_thue VARCHAR(50) NULL,xac_nhan_ben_cho_thue TEXT NULL,xac_nhan_ben_thue TEXT NULL,ngay_tao VARCHAR(50) NOT NULL,ngay_cap_nhat VARCHAR(50) NOT NULL,INDEX ix_ho_so_hop_dong_trang_thai(trang_thai)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
            document_views = db.execute(
                "SELECT TABLE_TYPE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='contract_documents'"
            ).fetchone()
            if not document_views:
                db.execute("CREATE VIEW contract_documents AS SELECT ma_hop_dong AS contract_id,noi_dung_json AS document_json,ma_ban_hop_dong AS document_hash,trang_thai AS status,chu_ky_ben_cho_thue AS landlord_signature,thoi_diem_ky_ben_cho_thue AS landlord_signed_at,chu_ky_ben_thue AS tenant_signature,thoi_diem_ky_ben_thue AS tenant_signed_at,xac_nhan_ben_cho_thue AS landlord_consent,xac_nhan_ben_thue AS tenant_consent,ngay_tao AS created_at,ngay_cap_nhat AS updated_at FROM ho_so_hop_dong_dien_tu")
        names = list(MYSQL_VI_TABLE_MAP) + list(MYSQL_VI_TABLE_MAP.values())
        rows = db.execute(
            "SELECT TABLE_NAME,TABLE_TYPE FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN (" + ",".join("?" for _ in names) + ")",
            names,
        ).fetchall()
        objects = {row["TABLE_NAME"]: row["TABLE_TYPE"] for row in rows}
        vi_layout = objects.get("phong") == "BASE TABLE" and objects.get("rooms") == "VIEW"
        if vi_layout:
            missing_views = [name for name in MYSQL_VI_TABLE_MAP if objects.get(name) != "VIEW"]
            missing_tables = [name for name in MYSQL_VI_TABLE_MAP.values() if objects.get(name) != "BASE TABLE"]
            if missing_views or missing_tables:
                raise DatabaseError(
                    "Lược đồ MySQL tiếng Việt chưa hoàn tất; thiếu view: "
                    + ", ".join(missing_views)
                    + "; thiếu bảng: " + ", ".join(missing_tables)
                    + ". Nếu các bảng đã đổi sang tiếng Việt, chạy mysql_rename_schema_vietnamese_resume.sql; nếu chưa, chạy migration chính một lần."
                )
            db.commit()
            return
        for statement in MYSQL_SCHEMA:
            db.execute(statement)
        columns = {
            "invoices": {
                "invoice_type": "VARCHAR(50) NOT NULL DEFAULT 'Định kỳ'",
                "period_start": "VARCHAR(20) NULL", "period_end": "VARCHAR(20) NULL",
                "occupied_days": "INT NULL", "snapshot_total": "DOUBLE NULL",
            },
        }
        for table, fields in columns.items():
            present = {row[0] for row in db.execute(
                "SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=?", (table,)
            ).fetchall()}
            for name, definition in fields.items():
                if name not in present:
                    db.execute(f"ALTER TABLE `{table}` ADD COLUMN `{name}` {definition}")
        indexes = db.execute(
            "SELECT INDEX_NAME,GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS indexed_columns,MIN(NON_UNIQUE) AS non_unique "
            "FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='invoices' GROUP BY INDEX_NAME"
        ).fetchall()
        for index in indexes:
            if index["non_unique"] == 0 and index["indexed_columns"] == "contract_id,month":
                db.execute(f"ALTER TABLE invoices DROP INDEX `{index['INDEX_NAME']}`")
        if not any(i["non_unique"] == 0 and i["indexed_columns"] == "contract_id,month,invoice_type" for i in indexes):
            db.execute("ALTER TABLE invoices ADD UNIQUE KEY uq_invoices_contract_month_type(contract_id,month,invoice_type)")
        db.commit()
        return
    if _cached is not None:
        _cached.ensure_schema(db)
    else:
        for statement in SQLITE_SCHEMA:
            db.execute(statement)
    if getattr(db, "sqlite", False):
        db.execute("CREATE TABLE IF NOT EXISTS contract_signing_invites(token_hash TEXT PRIMARY KEY,contract_id TEXT NOT NULL,document_hash TEXT NOT NULL,email TEXT NOT NULL,expires_at TEXT NOT NULL,used_at TEXT,identity_confirmed_by TEXT NOT NULL,identity_confirmed_at TEXT NOT NULL,created_at TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS contract_identity_records(contract_id TEXT PRIMARY KEY,back_image BLOB,back_image_mime TEXT,consent_at TEXT NOT NULL,confirmed_at TEXT NOT NULL,extraction_method TEXT NOT NULL,delete_after TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS contract_identity_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,actor_user_id INTEGER,action TEXT NOT NULL,details_json TEXT NOT NULL,ip TEXT NOT NULL,user_agent TEXT NOT NULL,created_at TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS contract_signing_otps(contract_id TEXT PRIMARY KEY,code_hash TEXT NOT NULL,salt TEXT NOT NULL,issued_at TEXT NOT NULL,expires_at TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,used_at TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS contract_final_pdfs(contract_id TEXT PRIMARY KEY,pdf_data BLOB NOT NULL,pdf_hash TEXT NOT NULL,created_at TEXT NOT NULL,created_by INTEGER NOT NULL)")
    if not getattr(db, "sqlite", False):
        for table, column, definition in (
            ("contracts", "term_months", "INT NOT NULL CONSTRAINT DF_contracts_term DEFAULT 12"),
            ("contracts", "cycle_months", "INT NOT NULL CONSTRAINT DF_contracts_cycle DEFAULT 1"),
            ("contracts", "occupants", "INT NOT NULL CONSTRAINT DF_contracts_occupants DEFAULT 1"),
            ("contracts", "rent_basis", "NVARCHAR(100) NOT NULL CONSTRAINT DF_contracts_rent_basis DEFAULT N'Theo ngày thực tế'"),
            ("invoices", "invoice_type", "NVARCHAR(50) NOT NULL CONSTRAINT DF_invoices_type DEFAULT N'Định kỳ'"),
            ("invoices", "period_start", "NVARCHAR(20) NULL"),
            ("invoices", "period_end", "NVARCHAR(20) NULL"),
            ("invoices", "occupied_days", "INT NULL"),
            ("invoices", "snapshot_total", "FLOAT NULL"),
        ):
            db.execute(f"IF COL_LENGTH(N'dbo.{table}',N'{column}') IS NULL ALTER TABLE dbo.{table} ADD [{column}] {definition}")
        for statement in (
            "IF OBJECT_ID(N'dbo.contract_identity_records',N'U') IS NULL CREATE TABLE dbo.contract_identity_records(contract_id NVARCHAR(255) PRIMARY KEY,back_image VARBINARY(MAX) NULL,back_image_mime NVARCHAR(100) NULL,consent_at NVARCHAR(50) NOT NULL,confirmed_at NVARCHAR(50) NOT NULL,extraction_method NVARCHAR(20) NOT NULL,delete_after NVARCHAR(50) NULL)",
            "IF OBJECT_ID(N'dbo.contract_identity_audit',N'U') IS NULL CREATE TABLE dbo.contract_identity_audit(id INT IDENTITY(1,1) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,actor_user_id INT NULL,action NVARCHAR(100) NOT NULL,details_json NVARCHAR(MAX) NOT NULL,ip NVARCHAR(100) NOT NULL,user_agent NVARCHAR(500) NOT NULL,created_at NVARCHAR(50) NOT NULL)",
            "IF OBJECT_ID(N'dbo.contract_signing_otps',N'U') IS NULL CREATE TABLE dbo.contract_signing_otps(contract_id NVARCHAR(255) PRIMARY KEY,code_hash NVARCHAR(64) NOT NULL,salt NVARCHAR(32) NOT NULL,issued_at NVARCHAR(50) NOT NULL,expires_at NVARCHAR(50) NOT NULL,attempts INT NOT NULL DEFAULT 0,used_at NVARCHAR(50) NULL)",
            "IF OBJECT_ID(N'dbo.contract_final_pdfs',N'U') IS NULL CREATE TABLE dbo.contract_final_pdfs(contract_id NVARCHAR(255) PRIMARY KEY,pdf_data VARBINARY(MAX) NOT NULL,pdf_hash NVARCHAR(64) NOT NULL,created_at NVARCHAR(50) NOT NULL,created_by INT NOT NULL)",
            "IF OBJECT_ID(N'dbo.contract_signing_invites',N'U') IS NULL CREATE TABLE dbo.contract_signing_invites(token_hash NVARCHAR(64) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,document_hash NVARCHAR(64) NOT NULL,email NVARCHAR(500) NOT NULL,expires_at NVARCHAR(50) NOT NULL,used_at NVARCHAR(50) NULL,identity_confirmed_by NVARCHAR(500) NOT NULL,identity_confirmed_at NVARCHAR(50) NOT NULL,created_at NVARCHAR(50) NOT NULL)",
            "IF OBJECT_ID(N'dbo.workflow_room_transfers',N'U') IS NULL CREATE TABLE dbo.workflow_room_transfers(id INT IDENTITY(1,1) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,from_room_id NVARCHAR(255) NOT NULL,to_room_id NVARCHAR(255) NOT NULL,transferred_at NVARCHAR(20) NOT NULL,old_electric FLOAT NOT NULL,old_water FLOAT NOT NULL,new_electric FLOAT NOT NULL,new_water FLOAT NOT NULL,note NVARCHAR(MAX) NOT NULL DEFAULT N'',created_at NVARCHAR(50) NOT NULL)",
            "IF OBJECT_ID(N'dbo.workflow_renewals',N'U') IS NULL CREATE TABLE dbo.workflow_renewals(id NVARCHAR(255) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,old_end_date NVARCHAR(20) NOT NULL,new_end_date NVARCHAR(20) NOT NULL,rent FLOAT NOT NULL,deposit FLOAT NOT NULL,due_day INT NOT NULL,document_json NVARCHAR(MAX) NOT NULL,document_hash NVARCHAR(64) NOT NULL,status NVARCHAR(50) NOT NULL,landlord_signature VARBINARY(MAX) NOT NULL,landlord_signed_at NVARCHAR(50) NOT NULL,tenant_signature VARBINARY(MAX) NULL,tenant_signed_at NVARCHAR(50) NULL,created_at NVARCHAR(50) NOT NULL,updated_at NVARCHAR(50) NOT NULL)",
            "IF OBJECT_ID(N'dbo.workflow_deposits',N'U') IS NULL CREATE TABLE dbo.workflow_deposits(id INT IDENTITY(1,1) PRIMARY KEY,room_id NVARCHAR(255) NOT NULL,contract_id NVARCHAR(255) NULL,tenant_name NVARCHAR(500) NOT NULL,phone NVARCHAR(100) NOT NULL,expected_move_in NVARCHAR(20) NOT NULL,amount FLOAT NOT NULL CHECK(amount>0),received_at NVARCHAR(50) NOT NULL,status NVARCHAR(50) NOT NULL DEFAULT N'Đang giữ')",
            "IF NOT EXISTS(SELECT 1 FROM sys.indexes WHERE name=N'uq_workflow_deposit_contract') CREATE UNIQUE INDEX uq_workflow_deposit_contract ON dbo.workflow_deposits(contract_id) WHERE contract_id IS NOT NULL",
            "IF OBJECT_ID(N'dbo.workflow_services',N'U') IS NULL CREATE TABLE dbo.workflow_services(id INT IDENTITY(1,1) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,service_name NVARCHAR(255) NOT NULL,unit NVARCHAR(100) NOT NULL DEFAULT N'',calculation NVARCHAR(100) NOT NULL DEFAULT N'Cố định theo tháng',unit_rate FLOAT NOT NULL DEFAULT 0,CONSTRAINT UQ_workflow_services UNIQUE(contract_id,service_name))",
            "IF OBJECT_ID(N'dbo.workflow_assets',N'U') IS NULL CREATE TABLE dbo.workflow_assets(id INT IDENTITY(1,1) PRIMARY KEY,room_id NVARCHAR(255) NOT NULL,name NVARCHAR(255) NOT NULL,quantity INT NOT NULL DEFAULT 1 CHECK(quantity>0),value FLOAT NOT NULL DEFAULT 0,CONSTRAINT UQ_workflow_assets UNIQUE(room_id,name))",
            "IF OBJECT_ID(N'dbo.workflow_handover',N'U') IS NULL CREATE TABLE dbo.workflow_handover(id INT IDENTITY(1,1) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,type NVARCHAR(30) NOT NULL,created_at NVARCHAR(50) NOT NULL,note NVARCHAR(MAX) NOT NULL DEFAULT N'',signed BIT NOT NULL DEFAULT 0,CONSTRAINT UQ_workflow_handover UNIQUE(contract_id,type))",
            "IF OBJECT_ID(N'dbo.workflow_handover_items',N'U') IS NULL CREATE TABLE dbo.workflow_handover_items(id INT IDENTITY(1,1) PRIMARY KEY,record_id INT NOT NULL,asset_id INT NULL,name NVARCHAR(255) NOT NULL,condition NVARCHAR(MAX) NOT NULL DEFAULT N'',classification NVARCHAR(100) NOT NULL DEFAULT N'Bình thường',expense FLOAT NOT NULL DEFAULT 0 CHECK(expense>=0),photo_data VARBINARY(MAX) NULL,photo_mime NVARCHAR(100) NULL,CONSTRAINT UQ_workflow_handover_item UNIQUE(record_id,name))",
            "IF OBJECT_ID(N'dbo.workflow_meter_baselines',N'U') IS NULL CREATE TABLE dbo.workflow_meter_baselines(contract_id NVARCHAR(255) NOT NULL,utility NVARCHAR(50) NOT NULL,reading FLOAT NOT NULL,recorded_at NVARCHAR(50) NOT NULL,CONSTRAINT PK_workflow_baselines PRIMARY KEY(contract_id,utility))",
            "IF OBJECT_ID(N'dbo.workflow_close_readings',N'U') IS NULL CREATE TABLE dbo.workflow_close_readings(contract_id NVARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,utility NVARCHAR(50) NOT NULL,reading FLOAT NOT NULL,previous_reading FLOAT NOT NULL,usage FLOAT NOT NULL,CONSTRAINT PK_workflow_close_readings PRIMARY KEY(contract_id,month,utility))",
            "IF OBJECT_ID(N'dbo.workflow_moveouts',N'U') IS NULL CREATE TABLE dbo.workflow_moveouts(id INT IDENTITY(1,1) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL,reported_at NVARCHAR(20) NOT NULL,planned_date NVARCHAR(20) NOT NULL,status NVARCHAR(50) NOT NULL DEFAULT N'Chờ đến ngày',note NVARCHAR(MAX) NOT NULL DEFAULT N'')",
            "IF NOT EXISTS(SELECT 1 FROM sys.indexes WHERE name=N'uq_workflow_moveout_pending') CREATE UNIQUE INDEX uq_workflow_moveout_pending ON dbo.workflow_moveouts(contract_id) WHERE status=N'Chờ đến ngày'",
            "IF OBJECT_ID(N'dbo.workflow_liquidations',N'U') IS NULL CREATE TABLE dbo.workflow_liquidations(id INT IDENTITY(1,1) PRIMARY KEY,contract_id NVARCHAR(255) NOT NULL UNIQUE,invoice_id NVARCHAR(255) NOT NULL UNIQUE,closed_at NVARCHAR(50) NOT NULL,occupied_days INT NOT NULL,deposit FLOAT NOT NULL,debt FLOAT NOT NULL,deposit_applied FLOAT NOT NULL,refund FLOAT NOT NULL,amount_due FLOAT NOT NULL,keys_returned BIT NOT NULL DEFAULT 0)",
        ):
            db.execute(statement)
        db.execute("IF EXISTS(SELECT 1 FROM sys.key_constraints WHERE name=N'UQ_invoices_contract_month') ALTER TABLE dbo.invoices DROP CONSTRAINT UQ_invoices_contract_month")
        db.execute("IF NOT EXISTS(SELECT 1 FROM sys.key_constraints WHERE name=N'UQ_invoices_contract_month_type') ALTER TABLE dbo.invoices ADD CONSTRAINT UQ_invoices_contract_month_type UNIQUE(contract_id,month,invoice_type)")
        db.commit()
        return
    for name, definition in {
        "term_months": "INTEGER NOT NULL DEFAULT 12",
        "cycle_months": "INTEGER NOT NULL DEFAULT 1",
        "occupants": "INTEGER NOT NULL DEFAULT 1",
        "rent_basis": "TEXT NOT NULL DEFAULT 'Theo ngày thực tế'",
    }.items():
        _add_column(db, "contracts", name, definition)
    _add_column(db, "invoices", "invoice_type", "TEXT NOT NULL DEFAULT 'Định kỳ'")
    _add_column(db, "invoices", "period_start", "TEXT")
    _add_column(db, "invoices", "period_end", "TEXT")
    _add_column(db, "invoices", "occupied_days", "INTEGER")
    _add_column(db, "invoices", "snapshot_total", "REAL")
    invoice_sql=db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='invoices'").fetchone()
    normalized=(invoice_sql[0] or "").replace(" ","").replace("\n","").lower() if invoice_sql else ""
    if "unique(contract_id,month)" in normalized and "unique(contract_id,month,invoice_type)" not in normalized:
        db.execute("CREATE TABLE invoices_lifecycle(id TEXT PRIMARY KEY,contract_id TEXT NOT NULL,month TEXT NOT NULL,due TEXT,status TEXT,email_sent TEXT NOT NULL DEFAULT '',email_error TEXT NOT NULL DEFAULT '',invoice_type TEXT NOT NULL DEFAULT 'Định kỳ',period_start TEXT,period_end TEXT,occupied_days INTEGER,snapshot_total REAL,UNIQUE(contract_id,month,invoice_type))")
        columns=[r[1] for r in db.execute("PRAGMA table_info([invoices])").fetchall()]
        names=", ".join(f"[{x}]" for x in columns)
        db.execute(f"INSERT INTO invoices_lifecycle({names}) SELECT {names} FROM invoices")
        db.execute("DROP TABLE invoices")
        db.execute("ALTER TABLE invoices_lifecycle RENAME TO invoices")
    statements = (
        "CREATE TABLE IF NOT EXISTS contract_identity_records(contract_id TEXT PRIMARY KEY,back_image BLOB,back_image_mime TEXT,consent_at TEXT NOT NULL,confirmed_at TEXT NOT NULL,extraction_method TEXT NOT NULL,delete_after TEXT)",
        "CREATE TABLE IF NOT EXISTS contract_identity_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,actor_user_id INTEGER,action TEXT NOT NULL,details_json TEXT NOT NULL,ip TEXT NOT NULL,user_agent TEXT NOT NULL,created_at TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS contract_signing_otps(contract_id TEXT PRIMARY KEY,code_hash TEXT NOT NULL,salt TEXT NOT NULL,issued_at TEXT NOT NULL,expires_at TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,used_at TEXT)",
        "CREATE TABLE IF NOT EXISTS contract_final_pdfs(contract_id TEXT PRIMARY KEY,pdf_data BLOB NOT NULL,pdf_hash TEXT NOT NULL,created_at TEXT NOT NULL,created_by INTEGER NOT NULL)",
        "CREATE TABLE IF NOT EXISTS contract_signing_invites(token_hash TEXT PRIMARY KEY,contract_id TEXT NOT NULL,document_hash TEXT NOT NULL,email TEXT NOT NULL,expires_at TEXT NOT NULL,used_at TEXT,identity_confirmed_by TEXT NOT NULL,identity_confirmed_at TEXT NOT NULL,created_at TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS workflow_room_transfers(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,from_room_id TEXT NOT NULL,to_room_id TEXT NOT NULL,transferred_at TEXT NOT NULL,old_electric REAL NOT NULL,old_water REAL NOT NULL,new_electric REAL NOT NULL,new_water REAL NOT NULL,note TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL)",
        "CREATE INDEX IF NOT EXISTS ix_room_transfer_contract ON workflow_room_transfers(contract_id,id)",
        "CREATE TABLE IF NOT EXISTS workflow_renewals(id TEXT PRIMARY KEY,contract_id TEXT NOT NULL,old_end_date TEXT NOT NULL,new_end_date TEXT NOT NULL,rent REAL NOT NULL,deposit REAL NOT NULL,due_day INTEGER NOT NULL,document_json TEXT NOT NULL,document_hash TEXT NOT NULL,status TEXT NOT NULL,landlord_signature BLOB NOT NULL,landlord_signed_at TEXT NOT NULL,tenant_signature BLOB,tenant_signed_at TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)",
        "CREATE INDEX IF NOT EXISTS ix_renewal_contract ON workflow_renewals(contract_id,created_at)",
        "CREATE TABLE IF NOT EXISTS workflow_deposits(id INTEGER PRIMARY KEY AUTOINCREMENT,room_id TEXT NOT NULL,contract_id TEXT,tenant_name TEXT NOT NULL,phone TEXT NOT NULL,expected_move_in TEXT NOT NULL,amount REAL NOT NULL CHECK(amount>0),received_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Đang giữ')",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_workflow_deposit_contract ON workflow_deposits(contract_id) WHERE contract_id IS NOT NULL",
        "CREATE TABLE IF NOT EXISTS workflow_services(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,service_name TEXT NOT NULL,unit TEXT NOT NULL DEFAULT '',calculation TEXT NOT NULL DEFAULT 'Cố định theo tháng',unit_rate REAL NOT NULL DEFAULT 0,UNIQUE(contract_id,service_name))",
        "CREATE TABLE IF NOT EXISTS workflow_assets(id INTEGER PRIMARY KEY AUTOINCREMENT,room_id TEXT NOT NULL,name TEXT NOT NULL,quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity>0),value REAL NOT NULL DEFAULT 0,UNIQUE(room_id,name))",
        "CREATE TABLE IF NOT EXISTS workflow_handover(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,type TEXT NOT NULL CHECK(type IN ('Bàn giao','Trả phòng')),created_at TEXT NOT NULL,note TEXT NOT NULL DEFAULT '',signed INTEGER NOT NULL DEFAULT 0,UNIQUE(contract_id,type))",
        "CREATE TABLE IF NOT EXISTS workflow_handover_items(id INTEGER PRIMARY KEY AUTOINCREMENT,record_id INTEGER NOT NULL,asset_id INTEGER,name TEXT NOT NULL,condition TEXT NOT NULL DEFAULT '',classification TEXT NOT NULL DEFAULT 'Bình thường',expense REAL NOT NULL DEFAULT 0 CHECK(expense>=0),photo_data BLOB,photo_mime TEXT,UNIQUE(record_id,name))",
        "CREATE TABLE IF NOT EXISTS workflow_meter_baselines(contract_id TEXT NOT NULL,utility TEXT NOT NULL,reading REAL NOT NULL,recorded_at TEXT NOT NULL,PRIMARY KEY(contract_id,utility))",
        "CREATE TABLE IF NOT EXISTS workflow_close_readings(contract_id TEXT NOT NULL,month TEXT NOT NULL,utility TEXT NOT NULL,reading REAL NOT NULL,previous_reading REAL NOT NULL,usage REAL NOT NULL,PRIMARY KEY(contract_id,month,utility))",
        "CREATE TABLE IF NOT EXISTS workflow_moveouts(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL,reported_at TEXT NOT NULL,planned_date TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Chờ đến ngày',note TEXT NOT NULL DEFAULT '')",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_workflow_moveout_pending ON workflow_moveouts(contract_id) WHERE status='Chờ đến ngày'",
        "CREATE TABLE IF NOT EXISTS workflow_liquidations(id INTEGER PRIMARY KEY AUTOINCREMENT,contract_id TEXT NOT NULL UNIQUE,invoice_id TEXT NOT NULL UNIQUE,closed_at TEXT NOT NULL,occupied_days INTEGER NOT NULL,deposit REAL NOT NULL,debt REAL NOT NULL,deposit_applied REAL NOT NULL,refund REAL NOT NULL,amount_due REAL NOT NULL,keys_returned INTEGER NOT NULL DEFAULT 0)",
        "CREATE INDEX IF NOT EXISTS ix_workflow_deposits_room_status ON workflow_deposits(room_id,status)",
        "CREATE INDEX IF NOT EXISTS ix_workflow_assets_room ON workflow_assets(room_id)",
    )
    for statement in statements:
        db.execute(statement)
    db.commit()


def migrate_legacy(db):
    if _cached is not None and hasattr(_cached, "migrate_legacy"):
        return _cached.migrate_legacy(db)
