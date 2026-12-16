#!/usr/bin/env python3
"""Rebuild and relaunch the tenant app on the booted iOS Simulator after source changes."""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "ios" / "TroNhaTenant.xcodeproj"
SCHEME = "TroNhaTenant"
DERIVED = Path("/private/tmp/tronha-ios-simulator")
BUNDLE_ID = "vn.tronha.tenant.ios"
WATCH = [ROOT / "ios" / "TronhaTenant", PROJECT, ROOT / "ios" / "project.yml"]


def files():
    result = []
    for item in WATCH:
        if item.is_file():
            result.append(item)
        elif item.is_dir():
            result.extend(path for path in item.rglob("*") if path.is_file())
    return sorted(set(result))


def signature():
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in files())


def run(args, check=True):
    return subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=check)


def simulator_id():
    data = json.loads(run(["xcrun", "simctl", "list", "devices", "booted", "-j"]).stdout)
    for devices in data.get("devices", {}).values():
        for device in devices:
            if device.get("state") == "Booted":
                return device["udid"]
    available = json.loads(run(["xcrun", "simctl", "list", "devices", "available", "-j"]).stdout)
    for devices in available.get("devices", {}).values():
        for device in devices:
            if device.get("isAvailable") and device.get("name", "").startswith("iPhone"):
                run(["xcrun", "simctl", "boot", device["udid"]])
                run(["xcrun", "simctl", "bootstatus", device["udid"], "-b"])
                return device["udid"]
    raise RuntimeError("Không tìm thấy iPhone Simulator khả dụng.")


def build_and_install():
    device = simulator_id()
    print(f"\n[{time.strftime('%H:%M:%S')}] Build iOS cho Simulator {device}…", flush=True)
    result = run([
        "xcodebuild", "-quiet", "-jobs", "1", "-project", str(PROJECT),
        "-scheme", SCHEME, "-configuration", "Debug",
        "-destination", f"platform=iOS Simulator,id={device}",
        "-derivedDataPath", str(DERIVED), "CODE_SIGNING_ALLOWED=NO", "build",
    ], check=False)
    if result.stdout.strip():
        print(result.stdout.strip(), flush=True)
    if result.returncode:
        print("Build thất bại; watcher sẽ thử lại khi mã nguồn thay đổi tiếp.", flush=True)
        return
    app = DERIVED / "Build" / "Products" / "Debug-iphonesimulator" / "TroNhaTenant.app"
    run(["xcrun", "simctl", "install", device, str(app)])
    run(["xcrun", "simctl", "terminate", device, BUNDLE_ID], check=False)
    run(["xcrun", "simctl", "launch", device, BUNDLE_ID])
    print("Đã cài và mở lại app trên máy ảo.", flush=True)


def main():
    previous = None
    print("Đang theo dõi thay đổi mã iOS. Nhấn Ctrl+C để dừng.", flush=True)
    while True:
        current = signature()
        if current != previous:
            previous = current
            time.sleep(0.8)  # debounce editor save / atomic file replacement
            current = signature()
            previous = current
            try:
                build_and_install()
            except Exception as exc:
                print(f"Không thể build/cài app: {exc}", flush=True)
        time.sleep(0.8)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Đã dừng theo dõi mã iOS.", flush=True)
        sys.exit(0)
