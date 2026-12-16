"""Start the Trọ Nhà web portals without opening the desktop manager."""
from __future__ import annotations

import os
import socket
import database
import server


def main():
    address = server.start_server()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            host = sock.getsockname()[0]
        except OSError:
            host = "127.0.0.1"
        finally:
            sock.close()
        print(f"Trọ Nhà quản lý đang chạy tại http://{host}:{address[1]}/")
        print("Ứng dụng khách thuê kết nối tới máy chủ tại %s:%s" % (host, address[1]))
        if database.DB_BACKEND == "mysql":
            print("Database: MySQL %s:%s/%s" % (
                os.environ.get("MYSQL_HOST", "127.0.0.1"),
                os.environ.get("MYSQL_PORT", "3306"),
                os.environ.get("MYSQL_DATABASE", "tronha"),
            ))
        else:
            print(f"Database SQLite (compatibility mode): {database.SQLITE_FILE}")
        print("Nhấn Ctrl+C để dừng máy chủ.")
        import threading
        threading.Event().wait()
    except KeyboardInterrupt:
        server.stop_server()


if __name__ == "__main__":
    main()
