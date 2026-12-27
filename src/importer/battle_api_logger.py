# -*- coding: utf-8 -*-
"""Passive background Battle API logger for Johren Global (via Chrome CDP).

When enabled by the user, listens read-only on the open Johren Chrome CDP
targets (default port 19222) and saves decoded battle/quest/simulation API
response payloads as JSON files into `<APP_DATA_ROOT>/battle_api_logs/`.

Privacy: NEVER records Authorization headers, cookies, X-Client-Key, or query
strings — only the sanitized URL path, timestamp, and decoded response body.
"""
from __future__ import annotations

import base64
import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import websocket

from src.importer import johren_cdp, wire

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
        # Try nested msgpack/KMS unpack if it looks non-ASCII, otherwise base64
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


def _slug_from_path(path: str) -> str:
    clean = path.strip("/").replace("/", "_")
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", clean)
    return (clean or "api")[:64]


class BattleApiLogger:
    """Background CDP listener that saves battle API responses to `log_dir`."""

    def __init__(
        self,
        log_dir: Path,
        port: int = 19222,
        on_update: Optional[Callable[[int, str], None]] = None,
    ) -> None:
        self.log_dir = Path(log_dir)
        self.port = int(port)
        self._on_update = on_update
        self._stop_ev = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._watched_ws: set[str] = set()
        self.capture_count: int = 0

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and not self._stop_ev.is_set()

    def ensure_dir(self) -> Path:
        self.log_dir.mkdir(parents=True, exist_ok=True)
        readme = self.log_dir / "README.txt"
        if not readme.exists():
            try:
                readme.write_text(
                    "Izanami Lab — Battle API Capture Logs\n"
                    "=====================================\n"
                    "Each .json file in this folder is a decoded battle/quest/simulation API\n"
                    "response captured passively from Johren Chrome (CDP port 19222).\n\n"
                    "Privacy: No login tokens, cookies, or auth headers are stored here.\n"
                    "You can safely share these .json files when reporting a score/damage\n"
                    "difference between the simulator and the live game.\n",
                    encoding="utf-8",
                )
            except Exception:
                pass
        return self.log_dir

    def start(self) -> None:
        if self.is_running:
            return
        self.ensure_dir()
        self._stop_ev.clear()
        self._watched_ws.clear()
        self._thread = threading.Thread(target=self._supervisor_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_ev.set()

    def _notify(self, endpoint: str = "") -> None:
        if self._on_update:
            try:
                self._on_update(self.capture_count, endpoint)
            except Exception:
                pass

    def _save_capture(self, url: str, raw_bytes: bytes) -> None:
        if not raw_bytes:
            return
        parsed = urlparse(url)
        path = parsed.path or "/api/unknown"
        slug = _slug_from_path(path)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        out_path = self.log_dir / f"{ts}_{slug}.json"
        record = {
            "captured_at": datetime.now().isoformat(timespec="seconds"),
            "endpoint": path,
            "size_bytes": len(raw_bytes),
            "payload": decode_api_payload(raw_bytes),
        }
        try:
            out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            with self._lock:
                self.capture_count += 1
            self._notify(path)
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
                            self._save_capture(url, data)
                        except Exception:
                            pass
        finally:
            try:
                ws.close()
            except Exception:
                pass
            with self._lock:
                self._watched_ws.discard(ws_url)

    def _supervisor_loop(self) -> None:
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
