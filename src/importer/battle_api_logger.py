# -*- coding: utf-8 -*-
"""Passive background Battle API logger for BOTH Johren Chrome (CDP) and Erolabs PC (read-only RAM).

When enabled by the user:
  1. Johren Chrome: listens read-only on Chrome CDP targets (port 19222) for battle/quest/
     simulation API responses.
  2. Erolabs PC: scans `muv_luv_girlsgardenx_cl.exe` strictly read-only (`PROCESS_VM_READ`)
     for newly arrived `HTTP/1.1 200` `application/vnd.msgpack` responses (zero install,
     zero proxy, zero game file modification).
  3. Account Snapshot: writes a sanitized `account_config_snapshot.json` into the log folder
     containing Link Level, School Levels, Equipment, Character Levels/Rarities/Skills/Modules,
     and Owned Memories so bug reports are 100% reproducible.

Privacy: NEVER records Authorization headers, cookies, X-Client-Key, or query strings.
"""
from __future__ import annotations

import base64
import ctypes
import gzip
import hashlib
import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import websocket

from src.importer import erolabs_mem, johren_cdp, wire

# API path keywords that contain battle / simulation / stage / formation payloads
_BATTLE_PATH_KEYWORDS = (
    "/api/battle",
    "/api/quest",
    "/api/simulation",
    "/api/tactical",
    "/api/exercise",
    "/api/circle",
    "/api/composite",
    "/api/arena",
    "/api/raid",
    "/api/tower",
    "/api/stage",
    "/api/guild",
    "/api/pvp",
    "/api/maze",
    "/api/deck",
    "/api/party",
)

_SKIP_PATH_KEYWORDS = (
    "/api/ping",
    "/api/notice",
    "/api/gacha",
    "/api/shop",
    "/api/present",
    "/api/mission",
    "/api/chat",
    "/api/login",
    "/api/auth",
    "/api/trace",
)


def _should_capture_url(url: str) -> bool:
    low = (url or "").lower()
    if "/api/" not in low:
        return False
    for skip in _SKIP_PATH_KEYWORDS:
        if skip in low:
            return False
    for kw in _BATTLE_PATH_KEYWORDS:
        if kw in low:
            return True
    return False


def _to_json_safe(obj: Any, depth: int = 0) -> Any:
    if depth > 24:
        return repr(obj)
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, bytes):
        if len(obj) <= 128:
            try:
                return obj.decode("utf-8")
            except Exception:
                pass
        return {"_bytes_b64": base64.b64encode(obj).decode("ascii"), "_len": len(obj)}
    if isinstance(obj, wire.Timestamp):
        return {"_timestamp": obj.seconds, "_ns": obj.nanoseconds}
    if isinstance(obj, wire.ExtType):
        return {"_ext": obj.code, "_len": len(obj.data)}
    if isinstance(obj, dict):
        return {str(k): _to_json_safe(v, depth + 1) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        if wire.is_kms_container(obj):
            try:
                decompressed = wire.decompress_container(obj)
                unpacked = list(wire.unpack_stream(decompressed))
                return _to_json_safe(unpacked, depth + 1)
            except Exception:
                pass
        return [_to_json_safe(v, depth + 1) for v in obj]
    return str(obj)


def decode_api_payload(raw_bytes: bytes) -> Any:
    """Decode a raw game API response (JSON or msgpack/KMS stream) into JSON-safe objects."""
    stripped = raw_bytes.lstrip()
    if stripped.startswith((b"{", b"[")):
        try:
            return json.loads(raw_bytes.decode("utf-8"))
        except Exception:
            pass
    try:
        objs = list(wire.unpack_stream(raw_bytes))
        return _to_json_safe(objs)
    except Exception:
        return {
            "_raw_b64": base64.b64encode(raw_bytes).decode("ascii"),
            "_len": len(raw_bytes),
        }


def _decode_chunked_body(buf: bytes) -> Optional[bytes]:
    """Decode an HTTP/1.1 Transfer-Encoding: chunked body from `buf`."""
    out = bytearray()
    pos = 0
    n = len(buf)
    while pos < n:
        crlf = buf.find(b"\r\n", pos, min(n, pos + 20))
        if crlf == -1:
            return None
        size_line = buf[pos:crlf].split(b";", 1)[0].strip()
        try:
            chunk_len = int(size_line, 16)
        except ValueError:
            return None
        pos = crlf + 2
        if chunk_len == 0:
            return bytes(out)
        if pos + chunk_len + 2 > n:
            return None
        out.extend(buf[pos : pos + chunk_len])
        pos += chunk_len + 2
        if len(out) > 16 * 1024 * 1024:
            return None
    return None


_CL_RE = re.compile(rb"Content-Length:\s*(\d+)", re.I)


def _extract_from_buffer(data: bytes, recent_paths: list[str]) -> tuple[bool, list[tuple[str, bytes]]]:
    """Scan a single memory buffer for HTTP/1.1 /api/ paths and msgpack 200 responses.

    Returns (is_hot_region, list_of_(path_hint, raw_body)).
    """
    is_hot = False
    found: list[tuple[str, bytes]] = []

    if b"application/vnd.msgpack" in data:
        is_hot = True

    pidx = 0
    while True:
        ppos = data.find(b" /api/", pidx)
        if ppos == -1:
            break
        pend = data.find(b" HTTP/1.", ppos, ppos + 140)
        if pend != -1:
            path_s = data[ppos + 1 : pend].decode("ascii", "ignore").split("?", 1)[0]
            if _should_capture_url(path_s):
                recent_paths.append(path_s)
        pidx = ppos + 6

    idx = 0
    while True:
        pos = data.find(b"HTTP/1.1 200", idx)
        if pos == -1:
            break
        is_hot = True
        hdr_end = data.find(b"\r\n\r\n", pos, pos + 2048)
        if hdr_end != -1:
            hdr = data[pos:hdr_end]
            hdr_low = hdr.lower()
            if b"application/vnd.msgpack" in hdr_low:
                body_start = hdr_end + 4
                raw_body: Optional[bytes] = None
                if b"chunked" in hdr_low:
                    raw_body = _decode_chunked_body(
                        data[body_start : min(len(data), body_start + 4 * 1024 * 1024)]
                    )
                else:
                    m_cl = _CL_RE.search(hdr)
                    if m_cl:
                        cl = int(m_cl.group(1))
                        if 0 < cl <= 4 * 1024 * 1024 and body_start + cl <= len(data):
                            raw_body = data[body_start : body_start + cl]
                if raw_body and b"content-encoding: gzip" in hdr_low:
                    try:
                        raw_body = gzip.decompress(raw_body)
                    except Exception:
                        pass
                if raw_body and len(raw_body) >= 32:
                    hint = recent_paths[-1] if recent_paths else "/api/erolabs_msgpack"
                    found.append((hint, raw_body))
        idx = pos + 12

    # Also catch contiguous DownloadHandlerBuffer KMS payloads (\x90\x92\xc7 <len> \x62)
    # after libcurl de-chunks multi-packet battle responses!
    kidx = 0
    while True:
        kpos = data.find(b"\x90\x92\xc7", kidx)
        if kpos == -1:
            break
        if kpos + 5 < len(data) and data[kpos + 4] == 0x62:
            is_hot = True
            try:
                chunk = data[kpos + 1 : min(len(data), kpos + 1 + 512 * 1024)]
                r = wire._Reader(chunk)
                obj = r.read()
                if wire.is_kms_container(obj):
                    end_off = r.pos
                    raw_stream = data[kpos : kpos + 1 + end_off]
                    if len(raw_stream) >= 1024:
                        hint = recent_paths[-1] if recent_paths else "/api/erolabs_battle_kms"
                        found.append((hint, raw_stream))
            except Exception:
                pass
        kidx = kpos + 3

    return is_hot, found


class _ErolabsHotRamScanner:
    """Two-tier read-only RAM scanner for Erolabs PC.

    - Cold discovery scan (every ~12s): finds all private RW regions containing HTTP/API buffers.
    - Hot poll scan (every ~0.35s): re-reads ONLY those cached hot regions (~10-30ms) so fast
      battle responses are captured before Unity overwrites/GCs the receive buffer.
    """

    def __init__(self) -> None:
        self._k32 = erolabs_mem._get_kernel32()
        self._pid: Optional[int] = None
        self._handle: Optional[int] = None
        self._hot_regions: dict[int, int] = {}  # base_addr -> size
        self._known_bases: set[int] = set()
        self._recent_paths: list[str] = []
        self._last_cold_ts: float = 0.0

    def close(self) -> None:
        if self._handle:
            try:
                self._k32.CloseHandle(self._handle)
            except Exception:
                pass
        self._handle = None
        self._pid = None
        self._hot_regions.clear()
        self._known_bases.clear()

    def _ensure_handle(self, pid: int) -> bool:
        if self._pid == pid and self._handle:
            return True
        self.close()
        h = self._k32.OpenProcess(
            erolabs_mem.PROCESS_VM_READ | erolabs_mem.PROCESS_QUERY_INFORMATION, False, pid
        )
        if not h:
            return False
        self._pid = pid
        self._handle = h
        self._last_cold_ts = 0.0
        return True

    def cold_scan(self, pid: int) -> list[tuple[str, bytes]]:
        if not self._ensure_handle(pid):
            return []
        found: list[tuple[str, bytes]] = []
        new_hot: dict[int, int] = {}
        seen_bases: set[int] = set()
        mbi = erolabs_mem._MEMORY_BASIC_INFORMATION()
        addr = 0
        max_addr = 0x7FFFFFFFFFFF

        while addr < max_addr:
            if not self._k32.VirtualQueryEx(self._handle, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                break
            size = mbi.RegionSize
            # HTTP/msgpack buffers in Unity IL2CPP live in <= 16 MB slabs; skip >16 MB asset heaps
            if (
                mbi.State == erolabs_mem.MEM_COMMIT
                and mbi.Type == erolabs_mem.MEM_PRIVATE
                and (mbi.Protect & erolabs_mem.PAGE_READWRITE)
                and not (mbi.Protect & erolabs_mem.PAGE_GUARD)
                and 0 < size <= 16 * 1024 * 1024
            ):
                if mbi.BaseAddress:
                    seen_bases.add(int(mbi.BaseAddress))
                buf = ctypes.create_string_buffer(size)
                nread = ctypes.c_size_t(0)
                if (
                    self._k32.ReadProcessMemory(self._handle, ctypes.c_void_p(mbi.BaseAddress), buf, size, ctypes.byref(nread))
                    and nread.value > 0
                ):
                    is_hot, hits = _extract_from_buffer(buf.raw[: nread.value], self._recent_paths)
                    if is_hot and mbi.BaseAddress:
                        new_hot[int(mbi.BaseAddress)] = int(size)
                    if hits:
                        found.extend(hits)
            addr = (mbi.BaseAddress or addr) + max(size, 4096)

        self._hot_regions = new_hot
        self._known_bases = seen_bases
        self._recent_paths = self._recent_paths[-16:]
        self._last_cold_ts = time.monotonic()
        return found

    def _discover_new_slabs(self) -> list[tuple[int, int]]:
        """Fast (<1ms) VirtualQueryEx walk to find any newly allocated <=16MB RW regions."""
        new_slabs: list[tuple[int, int]] = []
        mbi = erolabs_mem._MEMORY_BASIC_INFORMATION()
        addr = 0
        max_addr = 0x7FFFFFFFFFFF
        while addr < max_addr:
            if not self._k32.VirtualQueryEx(self._handle, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                break
            size = mbi.RegionSize
            if (
                mbi.State == erolabs_mem.MEM_COMMIT
                and mbi.Type == erolabs_mem.MEM_PRIVATE
                and (mbi.Protect & erolabs_mem.PAGE_READWRITE)
                and not (mbi.Protect & erolabs_mem.PAGE_GUARD)
                and 64 * 1024 <= size <= 16 * 1024 * 1024
                and mbi.BaseAddress
            ):
                b = int(mbi.BaseAddress)
                if b not in self._known_bases:
                    self._known_bases.add(b)
                    new_slabs.append((b, int(size)))
            addr = (mbi.BaseAddress or addr) + max(size, 4096)
        return new_slabs

    def hot_scan(self, pid: int) -> list[tuple[str, bytes]]:
        if not self._ensure_handle(pid):
            return []
        if not self._hot_regions:
            return self.cold_scan(pid)

        found: list[tuple[str, bytes]] = []
        # Never block hot_scan with a full cold_scan; only scan cached hot regions + newly allocated slabs
        targets = list(self._hot_regions.items()) + self._discover_new_slabs()
        stale: list[int] = []
        for base, size in targets:
            buf = ctypes.create_string_buffer(size)
            nread = ctypes.c_size_t(0)
            ok = self._k32.ReadProcessMemory(self._handle, ctypes.c_void_p(base), buf, size, ctypes.byref(nread))
            if not ok or nread.value <= 0:
                stale.append(base)
                continue
            is_hot, hits = _extract_from_buffer(buf.raw[: nread.value], self._recent_paths)
            if is_hot:
                self._hot_regions[base] = size
            if hits:
                found.extend(hits)
        for base in stale:
            self._hot_regions.pop(base, None)
        self._recent_paths = self._recent_paths[-16:]
        return found


def _scan_erolabs_msgpack_responses(pid: int) -> list[tuple[str, bytes]]:
    """One-shot full read-only scan helper (kept for diagnostics/tests)."""
    sc = _ErolabsHotRamScanner()
    try:
        return sc.cold_scan(pid)
    finally:
        sc.close()


def _slug_from_path(path: str) -> str:
    clean = path.strip("/").replace("/", "_")
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", clean)
    return (clean or "api")[:64]


class BattleApiLogger:
    """Background listener capturing BOTH Johren Chrome (CDP) and Erolabs PC (read-only RAM)."""

    def __init__(
        self,
        log_dir: Path,
        port: int = 19222,
        account_dir_getter: Optional[Callable[[], Optional[Path]]] = None,
        on_update: Optional[Callable[[int, str], None]] = None,
    ) -> None:
        self.log_dir = Path(log_dir)
        self.port = int(port)
        self._account_dir_getter = account_dir_getter
        self._on_update = on_update
        self._stop_ev = threading.Event()
        self._cdp_thread: Optional[threading.Thread] = None
        self._erolabs_thread: Optional[threading.Thread] = None
        self._erolabs_sweep_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._watched_ws: set[str] = set()
        self._seen_hashes: set[str] = set()
        self._shared_hot_regions: dict[int, int] = {}
        self.capture_count: int = 0

    @property
    def is_running(self) -> bool:
        return (
            self._cdp_thread is not None
            and self._cdp_thread.is_alive()
            and not self._stop_ev.is_set()
        )

    def ensure_dir(self) -> Path:
        self.log_dir.mkdir(parents=True, exist_ok=True)
        readme = self.log_dir / "README.txt"
        if not readme.exists():
            try:
                readme.write_text(
                    "Izanami Lab — Battle API Capture Logs (Johren Chrome + Erolabs PC)\n"
                    "===================================================================\n"
                    "• johren_*.json  : Captured passively from Johren Chrome (CDP port 19222)\n"
                    "• erolabs_*.json : Captured read-only from running Erolabs PC RAM\n"
                    "• account_config_snapshot.json : Your synced stats (Lv, Rarity, Skills,\n"
                    "  Modules, Gear, School Levels, Owned Memories) for 1:1 reproduction.\n\n"
                    "Privacy: No login tokens, cookies, or auth headers are stored here.\n"
                    "You can safely share these .json files to report score discrepancies.\n",
                    encoding="utf-8",
                )
            except Exception:
                pass
        return self.log_dir

    def export_account_snapshot(self) -> Optional[Path]:
        """Write a sanitized snapshot of current account stats (levels/skills/modules/school/memories)."""
        if not self._account_dir_getter:
            return None
        try:
            acc_dir = self._account_dir_getter()
            if not acc_dir:
                return None
            acc_path = Path(acc_dir)
            snap: dict[str, Any] = {
                "exported_at": datetime.now().isoformat(timespec="seconds"),
                "account_name": acc_path.name,
            }
            for fname, key in (
                ("global_config.json", "global_config"),
                ("char_config.json", "char_config"),
                ("owned_memories.json", "owned_memories"),
            ):
                p = acc_path / fname
                if p.exists():
                    try:
                        snap[key] = json.loads(p.read_text(encoding="utf-8"))
                    except Exception:
                        pass
            self.ensure_dir()
            out = self.log_dir / "account_config_snapshot.json"
            out.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
            return out
        except Exception:
            return None

    def start(self) -> None:
        if self.is_running:
            return
        self.ensure_dir()
        self.export_account_snapshot()
        self._stop_ev.clear()
        self._watched_ws.clear()
        self._cdp_thread = threading.Thread(target=self._cdp_supervisor_loop, daemon=True)
        self._erolabs_thread = threading.Thread(target=self._erolabs_poll_loop, daemon=True)
        self._erolabs_sweep_thread = threading.Thread(target=self._erolabs_sweep_loop, daemon=True)
        self._cdp_thread.start()
        self._erolabs_thread.start()
        self._erolabs_sweep_thread.start()

    def stop(self) -> None:
        self._stop_ev.set()

    def _notify(self, endpoint: str = "") -> None:
        if self._on_update:
            try:
                self._on_update(self.capture_count, endpoint)
            except Exception:
                pass

    def _save_capture(self, source: str, url: str, raw_bytes: bytes) -> None:
        if not raw_bytes:
            return
        h = hashlib.sha256(raw_bytes).hexdigest()
        with self._lock:
            if h in self._seen_hashes:
                return
            self._seen_hashes.add(h)

        parsed = urlparse(url)
        path = parsed.path or url or "/api/unknown"
        slug = _slug_from_path(path)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        prefix = "johren" if source == "johren_chrome" else "erolabs"
        out_path = self.log_dir / f"{prefix}_{ts}_{slug}.json"
        record = {
            "source": source,
            "captured_at": datetime.now().isoformat(timespec="seconds"),
            "endpoint": path,
            "size_bytes": len(raw_bytes),
            "sha256": h[:16],
            "payload": decode_api_payload(raw_bytes),
        }
        try:
            out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            self.export_account_snapshot()
            with self._lock:
                self.capture_count += 1
            self._notify(f"{prefix}:{path}")
        except Exception:
            pass

    def _listen_target(self, target: dict) -> None:
        ws_url = target.get("webSocketDebuggerUrl")
        if not ws_url:
            return
        try:
            ws = websocket.create_connection(ws_url, timeout=1.0)
        except Exception:
            with self._lock:
                self._watched_ws.discard(ws_url)
            return
        try:
            req_id = 100
            ws.send(json.dumps({"id": 1, "method": "Network.enable"}))
            pending: dict[str, str] = {}
            body_reqs: dict[int, str] = {}
            while not self._stop_ev.is_set():
                try:
                    raw_msg = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                except Exception:
                    break
                if not raw_msg:
                    continue
                try:
                    msg = json.loads(raw_msg)
                except Exception:
                    continue
                method = msg.get("method")
                if method == "Network.responseReceived":
                    params = msg.get("params") or {}
                    resp = params.get("response") or {}
                    url = resp.get("url") or ""
                    if resp.get("status") == 200 and _should_capture_url(url):
                        rid = params.get("requestId")
                        if rid:
                            pending[rid] = url
                elif method == "Network.loadingFinished":
                    rid = (msg.get("params") or {}).get("requestId")
                    if rid and rid in pending:
                        url = pending.pop(rid)
                        req_id += 1
                        body_reqs[req_id] = url
                        try:
                            ws.send(json.dumps({
                                "id": req_id,
                                "method": "Network.getResponseBody",
                                "params": {"requestId": rid},
                            }))
                        except Exception:
                            break
                elif "id" in msg and msg["id"] in body_reqs:
                    url = body_reqs.pop(msg["id"])
                    res = msg.get("result") or {}
                    body = res.get("body")
                    if body is not None:
                        try:
                            data = base64.b64decode(body) if res.get("base64Encoded") else body.encode("utf-8")
                            self._save_capture("johren_chrome", url, data)
                        except Exception:
                            pass
        finally:
            try:
                ws.close()
            except Exception:
                pass
            with self._lock:
                self._watched_ws.discard(ws_url)

    def _cdp_supervisor_loop(self) -> None:
        while not self._stop_ev.is_set():
            try:
                _, targets = johren_cdp.find_johren_targets(self.port)
                for t in targets:
                    ws_url = t.get("webSocketDebuggerUrl")
                    if not ws_url:
                        continue
                    with self._lock:
                        if ws_url in self._watched_ws:
                            continue
                        self._watched_ws.add(ws_url)
                    th = threading.Thread(target=self._listen_target, args=(t,), daemon=True)
                    th.start()
            except Exception:
                pass
            self._stop_ev.wait(2.0)

    def _erolabs_poll_loop(self) -> None:
        """Thread 1: Fast hot-region poller (~0.25s/tick) on known HTTP/msgpack slabs."""
        scanner = _ErolabsHotRamScanner()
        seeded = False
        try:
            while not self._stop_ev.is_set():
                try:
                    pids = erolabs_mem.find_erolabs_pids()
                    if pids:
                        # Merge any hot regions discovered by the background all-slab sweeper
                        with self._lock:
                            if self._shared_hot_regions:
                                scanner._hot_regions.update(self._shared_hot_regions)
                        items = scanner.hot_scan(pids[0])
                        with self._lock:
                            self._shared_hot_regions.update(scanner._hot_regions)
                        if not seeded:
                            with self._lock:
                                for _, raw in items:
                                    self._seen_hashes.add(hashlib.sha256(raw).hexdigest())
                            seeded = True
                        else:
                            for path_hint, raw in items:
                                if len(raw) >= 64:
                                    self._save_capture("erolabs_pc", path_hint, raw)
                    else:
                        scanner.close()
                        with self._lock:
                            self._shared_hot_regions.clear()
                        seeded = False
                except Exception:
                    pass
                self._stop_ev.wait(0.25 if seeded else 1.5)
        finally:
            scanner.close()

    def _erolabs_sweep_loop(self) -> None:
        """Thread 2: Continuous background sweep of ALL <=16MB slabs so pre-existing Unity slabs are never missed."""
        scanner = _ErolabsHotRamScanner()
        first = True
        try:
            while not self._stop_ev.is_set():
                self._stop_ev.wait(1.5 if first else 2.0)
                if self._stop_ev.is_set():
                    break
                try:
                    pids = erolabs_mem.find_erolabs_pids()
                    if not pids:
                        scanner.close()
                        first = True
                        continue
                    items = scanner.cold_scan(pids[0])
                    with self._lock:
                        self._shared_hot_regions.update(scanner._hot_regions)
                    if first:
                        with self._lock:
                            for _, raw in items:
                                self._seen_hashes.add(hashlib.sha256(raw).hexdigest())
                        first = False
                    else:
                        for path_hint, raw in items:
                            if len(raw) >= 64:
                                self._save_capture("erolabs_pc", path_hint, raw)
                except Exception:
                    pass
        finally:
            scanner.close()
