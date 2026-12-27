# -*- coding: utf-8 -*-
"""1-Click passive CDP capture for Johren Global (/api/data/user) using websocket-client."""
from __future__ import annotations

import base64
import json
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import requests
import websocket


@dataclass
class CaptureResult:
    raw_bytes: bytes
    url: str
    captured_at: str


def list_cdp_targets(port: int = 19222) -> list[dict]:
    resp = requests.get(f"http://127.0.0.1:{port}/json", timeout=3.0)
    resp.raise_for_status()
    return resp.json()


def find_johren_targets(port: int = 19222) -> tuple[Optional[dict], list[dict]]:
    """Return (page_target, network_targets) for the open Johren Muv-Luv tab."""
    targets = list_cdp_targets(port)
    page_target = None
    net_targets: list[dict] = []
    for t in targets:
        url = (t.get("url") or "").lower()
        ttype = (t.get("type") or "").lower()
        ws_url = t.get("webSocketDebuggerUrl")
        if not ws_url:
            continue
        if ttype == "page" and "johren.games/games/muvluv-ggx" in url:
            page_target = t
            net_targets.append(t)
        elif ttype == "iframe" and "muvluv-girls-garden.com" in url:
            net_targets.append(t)
    return page_target, net_targets


def _reload_page_target(page_target: dict) -> None:
    ws = websocket.create_connection(page_target["webSocketDebuggerUrl"], timeout=5.0)
    try:
        ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        ws.send(json.dumps({"id": 2, "method": "Page.reload", "params": {"ignoreCache": False}}))
        time.sleep(0.2)
    finally:
        ws.close()


def capture_johren_user_data(
    port: int = 19222,
    timeout_s: float = 90.0,
    auto_reload: bool = False,
    stop_event: Optional[threading.Event] = None,
    on_status: Optional[Callable[[str], None]] = None,
) -> CaptureResult:
    """Passively listen on open Johren Chrome CDP targets until /api/data/user arrives."""
    def _log(msg: str) -> None:
        if on_status:
            on_status(msg)

    page_target, net_targets = find_johren_targets(port)
    if not net_targets:
        raise RuntimeError(
            f"Không tìm thấy tab game Johren trên cổng CDP {port}.\n"
            "Hãy mở game bằng Open-Johren-Chrome.cmd trước."
        )

    result_box: dict = {}
    done_ev = threading.Event()
    err_lock = threading.Lock()
    watched_ws_urls: set[str] = set()

    def _listen_target(target: dict) -> None:
        ws_url = target["webSocketDebuggerUrl"]
        label = (target.get("type") or "?") + ":" + (target.get("url") or "")[:45]
        try:
            ws = websocket.create_connection(ws_url, timeout=1.0)
        except Exception:
            return
        try:
            req_id = 10
            ws.send(json.dumps({"id": 1, "method": "Network.enable"}))
            pending_reqs: dict[str, str] = {}
            body_req_ids: dict[int, str] = {}
            deadline = time.monotonic() + timeout_s
            while not done_ev.is_set() and time.monotonic() < deadline:
                if stop_event and stop_event.is_set():
                    break
                try:
                    raw_msg = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                except Exception:
                    break
                if not raw_msg:
                    continue
                msg = json.loads(raw_msg)
                method = msg.get("method")
                if method == "Network.responseReceived":
                    params = msg.get("params") or {}
                    resp_obj = params.get("response") or {}
                    url = resp_obj.get("url") or ""
                    if "/api/data/user" in url.lower() and resp_obj.get("status") == 200:
                        rid = params.get("requestId")
                        if rid:
                            pending_reqs[rid] = url
                            _log(f"Phát hiện /api/data/user trên {label}, đang chờ tải xong...")
                elif method == "Network.loadingFinished":
                    rid = (msg.get("params") or {}).get("requestId")
                    if rid and rid in pending_reqs:
                        url = pending_reqs.pop(rid)
                        req_id += 1
                        body_req_ids[req_id] = url
                        ws.send(
                            json.dumps(
                                {
                                    "id": req_id,
                                    "method": "Network.getResponseBody",
                                    "params": {"requestId": rid},
                                }
                            )
                        )
                elif "id" in msg and msg["id"] in body_req_ids:
                    url = body_req_ids.pop(msg["id"])
                    res = msg.get("result") or {}
                    body = res.get("body")
                    if body is not None:
                        data = base64.b64decode(body) if res.get("base64Encoded") else body.encode("utf-8")
                        with err_lock:
                            if not done_ev.is_set():
                                result_box["res"] = CaptureResult(
                                    raw_bytes=data,
                                    url=url,
                                    captured_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
                                )
                                done_ev.set()
                                _log(f"Đã bắt thành công /api/data/user ({len(data):,} bytes)!")
                                break
        finally:
            try:
                ws.close()
            except Exception:
                pass

    def _attach_new_targets() -> None:
        try:
            _, cur_targets = find_johren_targets(port)
        except Exception:
            return
        for t in cur_targets:
            ws_url = t.get("webSocketDebuggerUrl")
            if ws_url and ws_url not in watched_ws_urls:
                watched_ws_urls.add(ws_url)
                th = threading.Thread(target=_listen_target, args=(t,), daemon=True)
                th.start()

    _attach_new_targets()
    if auto_reload and page_target:
        _log("Đang tải lại (F5) tab game Johren để lấy dữ liệu tài khoản mới nhất...")
        _reload_page_target(page_target)
    else:
        _log("Đang lắng nghe /api/data/user... Hãy bấm F5 (tải lại) tab game Johren và bấm vào màn hình chính.")

    deadline = time.monotonic() + timeout_s
    last_scan = 0.0
    while not done_ev.is_set() and time.monotonic() < deadline:
        if stop_event and stop_event.is_set():
            raise RuntimeError("Người dùng đã hủy đồng bộ.")
        now = time.monotonic()
        if now - last_scan >= 1.5:
            last_scan = now
            _attach_new_targets()
        done_ev.wait(0.25)

    if "res" not in result_box:
        raise TimeoutError(
            f"Hết thời gian chờ ({int(timeout_s)}s) mà chưa thấy /api/data/user.\n"
            "Hãy bấm F5 tab game Johren và chạm vào màn hình Title để game tải dữ liệu."
        )
    return result_box["res"]
