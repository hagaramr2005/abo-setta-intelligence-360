"""Local Windows-first launch, refresh, scheduler, and test commands."""

import argparse
import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

from backend.source_adapters import TABULAR

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_json(path, value):
    pending = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    pending.write_text(json.dumps(value, indent=2), encoding="utf-8")
    pending.replace(path)


def local_path(value):
    return (ROOT / value).expanduser().resolve()


def configuration():
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key.startswith("ABO_"):
                os.environ.setdefault(key, value.strip().strip("\"'"))
    demo = os.environ.get("ABO_DEMO") == "1"
    if demo:
        from scripts.demo_data import generate
        runtime = ROOT / "runtime" / "demo"
        db = runtime / "warehouse.sqlite3"
        os.environ["ABO_SOURCE"] = str(generate(runtime / "DEMO_ONLY.json"))
        os.environ["ABO_SCHEDULE_MINUTES"] = "0"
    else:
        runtime = local_path(os.environ.get("ABO_RUNTIME", "runtime"))
        db = local_path(os.environ.get("ABO_DB", str(runtime / "warehouse.sqlite3")))
    runtime.mkdir(parents=True, exist_ok=True)
    db.parent.mkdir(parents=True, exist_ok=True)
    os.environ["ABO_RUNTIME"] = str(runtime)
    os.environ["ABO_DB"] = str(db)
    port = int(os.environ.get("ABO_PORT", "8765"))
    if not 1024 <= port <= 65535:
        raise ValueError("ABO_PORT must be between 1024 and 65535.")
    return runtime, db, port


def set_source(required=False):
    configured = os.environ.get("ABO_SOURCE")
    if configured:
        supplied = local_path(configured)
        if not supplied.is_file():
            raise ValueError("ABO_SOURCE does not point to an accessible file.")
    else:
        available = sorted(p for folder in (ROOT / "data", ROOT / "data" / "source") for p in folder.glob("*") if p.is_file() and p.suffix.lower() in {".json", ".zip"} | TABULAR)
        if len(available) > 1:
            raise ValueError("Multiple backups are present. Set ABO_SOURCE to the intended file.")
        adjacent = ROOT.parent / "abosetta_project.zip"
        supplied = available[0] if available else adjacent if adjacent.is_file() else None
    if supplied is None:
        if required:
            raise ValueError("Place the authorized backup in data/ or pass -Source to SETUP.ps1.")
        return None
    if supplied.suffix.lower() not in {".json", ".zip"} | TABULAR:
        raise ValueError("Provide a supported JSON, ZIP, CSV, XLSX or SQLite snapshot.")
    os.environ["ABO_SOURCE"] = str(supplied)
    return supplied


if os.name == "nt":
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.TerminateProcess.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD


def windows_identity(handle):
    if not handle or kernel.WaitForSingleObject(handle, 0) != 258:
        return None
    created, exited, system, user = (wintypes.FILETIME() for _ in range(4))
    if kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in (created, exited, system, user))):
        return (created.dwHighDateTime << 32) | created.dwLowDateTime
    return None


def identity(pid):
    if os.name == "nt":
        handle = kernel.OpenProcess(0x1000 | 0x100000, False, pid)
        try:
            return windows_identity(handle)
        finally:
            if handle:
                kernel.CloseHandle(handle)
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[-1].split()
        return int(fields[19]) if fields[0] != "Z" else None
    except (OSError, ValueError, IndexError):
        return None


def managed_process(entry):
    return bool(entry.get("pid") and entry.get("identity") and identity(entry["pid"]) == entry["identity"])


def terminate(entry):
    if not managed_process(entry):
        return
    pid = entry["pid"]
    if os.name != "nt":
        os.kill(pid, signal.SIGTERM)
        return
    handle = kernel.OpenProcess(0x0001 | 0x1000 | 0x100000, False, pid)
    if not handle:
        raise OSError(f"Unable to stop managed process {pid}.")
    try:
        if windows_identity(handle) == entry["identity"]:
            if not kernel.TerminateProcess(handle, 0):
                raise OSError(f"Unable to stop managed process {pid}.")
            kernel.WaitForSingleObject(handle, 5000)
    finally:
        kernel.CloseHandle(handle)


def launch(runtime, name, arguments):
    opts = {"start_new_session": True}
    if os.name == "nt":
        opts = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    with (runtime / f"{name}.log").open("ab") as log:
        process = subprocess.Popen(
            [sys.executable, "-u", *arguments], cwd=ROOT, stdin=subprocess.DEVNULL,
            stdout=log, stderr=subprocess.STDOUT, **opts,
        )
    signature = identity(process.pid)
    if signature is None:
        process.terminate()
        raise RuntimeError(f"The {name} process failed to start. See {name}.log in the runtime directory.")
    return {"pid": process.pid, "identity": signature}


def health(port):
    try:
        with urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1) as response:
            return response.status == 200 and json.load(response).get("service") == "Abo Setta Intelligence 360"
    except (URLError, TimeoutError, ConnectionError, ValueError):
        return False


def refresh(source, db):
    from backend.warehouse import run

    before = time.perf_counter()
    result = run(source_path=source, db_path=db)
    print(json.dumps({
        "refresh_seconds": round(time.perf_counter() - before, 3),
        "result": result,
    }, default=str, ensure_ascii=True), flush=True)
    if isinstance(result, dict) and str(result.get("status", "")).lower() in {"failed", "error"}:
        raise RuntimeError("The warehouse refresh failed. Review ETL run history.")


def schedule(db, minutes, server_state):
    source = set_source(required=True)
    heartbeat = db.parent / "scheduler.json"
    deadline = time.monotonic() + 60 * minutes
    def beat(active):
        write_json(heartbeat, {
            "active": active, "last_heartbeat": datetime.now(timezone.utc).isoformat(),
            "interval_minutes": minutes,
        })
    try:
        while managed_process(read_json(server_state).get("server", {})):
            beat(True)
            if time.monotonic() >= deadline:
                try:
                    refresh(source, db)
                except (OSError, RuntimeError, ValueError) as error:
                    print(f"Scheduled refresh failed ({type(error).__name__}).", flush=True)
                deadline = time.monotonic() + 60 * minutes
            time.sleep(min(10, max(1, deadline - time.monotonic())))
    finally:
        beat(False)


def start(runtime, db, port, state_file, browser, initialize):
    url = f"http://127.0.0.1:{port}/"
    existing = read_json(state_file)
    running = managed_process(existing.get("server", {}))
    if running:
        if existing.get("port") != port or not health(port):
            raise RuntimeError("A managed service is already running. Stop it before changing ports.")
    else:
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError("The configured port is already in use. Stop the other service or set ABO_PORT.")
        from backend.warehouse import status
        existing_snapshot = db.exists() and status(db).get("source_loaded")
        source = set_source(required=not existing_snapshot)
        if existing_snapshot and bool(status(db).get("demo_mode")) != (os.environ.get("ABO_DEMO") == "1"):
            raise ValueError("Demo and authorized warehouses must remain separate.")
        minutes = int(os.environ.get("ABO_SCHEDULE_MINUTES", "0"))
        if not 0 <= minutes <= 1440:
            raise ValueError("ABO_SCHEDULE_MINUTES must be between 0 and 1440.")
        if minutes and source is None:
            raise ValueError("Scheduled refresh requires an authorized source file.")
        if source:
            refresh(source, db)
        before = time.perf_counter()
        server = launch(runtime, "server", [
            "-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", str(port),
        ])
        state = {"server": server, "port": port}
        write_json(state_file, state)
        deadline = time.monotonic() + 25
        try:
            while not health(port):
                if time.monotonic() >= deadline or not managed_process(server):
                    raise RuntimeError("The service health check failed. See server.log in the runtime directory.")
                time.sleep(0.2)
            if minutes:
                state["scheduler"] = launch(runtime, "scheduler", [
                    "-m", "scripts.operate", "schedule", "--minutes", str(minutes),
                ])
                write_json(state_file, state)
        except (OSError, RuntimeError):
            terminate(state.get("scheduler", {}))
            terminate(server)
            state_file.unlink(missing_ok=True)
            raise
        print(f"Service healthy in {time.perf_counter() - before:.3f}s.")
    print(url)
    if browser:
        webbrowser.open(url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["setup", "start", "stop", "etl", "test", "parquet", "schedule"])
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--minutes", type=int)
    args = parser.parse_args()
    try:
        runtime, db, port = configuration()
        state_file = runtime / "processes.json"
        if args.command in {"setup", "start"}:
            start(runtime, db, port, state_file, not args.no_browser, args.command == "setup")
        elif args.command == "stop":
            state = read_json(state_file)
            terminate(state.get("scheduler", {}))
            terminate(state.get("server", {}))
            state_file.unlink(missing_ok=True)
            (db.parent / "scheduler.json").unlink(missing_ok=True)
            print("Local Abo Setta services stopped.")
        elif args.command == "etl":
            refresh(set_source(required=True), db)
        elif args.command == "test":
            return subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"], cwd=ROOT)
        elif args.command == "parquet":
            return subprocess.call([
                sys.executable, "-m", "backend.warehouse", "parquet", "--db", str(db),
                "--out", str(runtime / "parquet"),
            ], cwd=ROOT)
        else:
            if args.minutes is None or not 1 <= args.minutes <= 1440:
                parser.error("--minutes must be between 1 and 1440 for schedule.")
            schedule(db, args.minutes, state_file)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Abo Setta: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
