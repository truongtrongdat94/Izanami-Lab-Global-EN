# -*- coding: utf-8 -*-
"""Zero-install, read-only Erolabs PC account sync via running game process memory.

Reads the active HTTP session headers (Authorization + X-Client-Key + Host) strictly
read-only from `muv_luv_girlsgardenx_cl.exe`, then calls `GET /api/data/user` with a
fresh `X-Request-Id` to retrieve the official MessagePack user snapshot.
No game files are modified and no BepInEx/plugins/proxies are required.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime, timezone
import re
import urllib.error
import urllib.request
import uuid
from typing import Callable, Dict, List, Optional

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_READWRITE = 0x04
PAGE_GUARD = 0x100
TH32CS_SNAPPROCESS = 0x00000002

DEFAULT_PROCESS_NAMES = ("muv_luv_girlsgardenx_cl.exe",)
DEFAULT_API_HOST = "www.liminalprotocol.com"


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class _MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("PartitionId", wintypes.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


@dataclass
class ErolabsCapture:
    raw_bytes: bytes
    url: str
    captured_at: str


def _get_kernel32():
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    k32.Process32FirstW.restype = wintypes.BOOL
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    k32.Process32NextW.restype = wintypes.BOOL
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.VirtualQueryEx.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(_MEMORY_BASIC_INFORMATION), ctypes.c_size_t
    ]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    k32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)
    ]
    k32.ReadProcessMemory.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL
    return k32


def find_erolabs_pids(names: tuple[str, ...] = DEFAULT_PROCESS_NAMES) -> List[int]:
    k32 = _get_kernel32()
    targets = {n.lower() for n in names}
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return []
    pids: List[int] = []
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        if k32.Process32FirstW(snap, ctypes.byref(entry)):
            while True:
                if entry.szExeFile.lower() in targets:
                    pids.append(int(entry.th32ProcessID))
                if not k32.Process32NextW(snap, ctypes.byref(entry)):
                    break
    finally:
        k32.CloseHandle(snap)
    return pids


def _scan_session_headers(pid: int) -> List[Dict[str, str]]:
    k32 = _get_kernel32()
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        raise RuntimeError(
            f"Could not read game process (PID={pid}, error={ctypes.get_last_error()}). "
            "Make sure the game is running under the same user (not elevated as a different Admin)."
        )

    blocks: List[Dict[str, str]] = []
    mbi = _MEMORY_BASIC_INFORMATION()
    addr = 0
    max_addr = 0x7FFFFFFFFFFF
    needle = b"Authorization: Bearer "
    hdr_name_re = re.compile(rb"^[A-Za-z0-9-]+$")

    try:
        while addr < max_addr:
            res = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
            if not res:
                break
            size = mbi.RegionSize
            if (
                mbi.State == MEM_COMMIT
                and mbi.Type == MEM_PRIVATE
                and (mbi.Protect & PAGE_READWRITE)
                and not (mbi.Protect & PAGE_GUARD)
                and 0 < size <= 64 * 1024 * 1024
            ):
                buf = ctypes.create_string_buffer(size)
                nread = ctypes.c_size_t(0)
                if k32.ReadProcessMemory(h, ctypes.c_void_p(mbi.BaseAddress), buf, size, ctypes.byref(nread)) and nread.value > 0:
                    data = buf.raw[:nread.value]
                    idx = 0
                    while True:
                        pos = data.find(needle, idx)
                        if pos == -1:
                            break
                        blk = data[max(0, pos - 600):min(len(data), pos + 1200)]
                        parsed: Dict[str, str] = {}
                        for ln in blk.split(b"\r\n"):
                            if b": " in ln and len(ln) < 600:
                                k, _, v = ln.partition(b": ")
                                if hdr_name_re.match(k):
                                    ks = k.decode("ascii")
                                    vs = v.decode("ascii", "ignore").strip()
                                    if vs:
                                        parsed[ks] = vs
                        if "Authorization" in parsed and len(parsed["Authorization"]) > 50:
                            blocks.append(parsed)
                        idx = pos + len(needle)
            addr = (mbi.BaseAddress or addr) + max(size, 4096)
    finally:
        k32.CloseHandle(h)

    # Prefer blocks that include X-Client-Key and X-Platform (most complete game API headers)
    blocks.sort(
        key=lambda d: (
            1 if any(k.lower() == "x-client-key" for k in d) else 0,
            1 if any(k.lower() == "x-platform" for k in d) else 0,
            len(d),
        ),
        reverse=True,
    )
    return blocks


def capture_erolabs_user_data(
    on_status: Optional[Callable[[str], None]] = None,
    timeout_s: float = 20.0,
) -> ErolabsCapture:
    """Capture `/api/data/user` directly from the running Erolabs PC client (read-only)."""
    def _log(msg: str) -> None:
        if on_status:
            on_status(msg)

    _log("Searching for running Erolabs PC game (muv_luv_girlsgardenx_cl.exe)...")
    pids = find_erolabs_pids()
    if not pids:
        raise RuntimeError(
            "Running Erolabs PC game not found (muv_luv_girlsgardenx_cl.exe).\n"
            "Launch Erolabs PC and enter the Home screen first, then click Sync."
        )

    last_err: Optional[Exception] = None
    for pid in pids:
        _log(f"Found game process (PID={pid}), reading active session (read-only, no game files modified)...")
        blocks = _scan_session_headers(pid)
        if not blocks:
            last_err = RuntimeError(
                "No active login session found in game memory yet.\n"
                "Make sure you are logged into the Home screen (or click any menu in-game) and try again."
            )
            continue

        # Try up to 3 best header blocks (newest/richest first)
        seen_auth = set()
        for blk in blocks:
            auth = blk.get("Authorization", "")
            if auth in seen_auth:
                continue
            seen_auth.add(auth)
            host = blk.get("Host") or DEFAULT_API_HOST
            url = f"https://{host}/api/data/user"
            hdrs = {
                k: v for k, v in blk.items()
                if k.lower() not in ("host", "content-length", "connection", "accept-encoding", "keep-alive", "te", "x-request-id")
            }
            hdrs["X-Request-Id"] = str(uuid.uuid4())
            _log(f"Fetching account data from {host}/api/data/user...")
            try:
                req = urllib.request.Request(url, headers=hdrs, method="GET")
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    raw = resp.read()
                if raw and len(raw) > 200:
                    return ErolabsCapture(
                        raw_bytes=raw,
                        url=url,
                        captured_at=datetime.now(timezone.utc).isoformat(),
                    )
            except urllib.error.HTTPError as e:
                last_err = RuntimeError(f"Erolabs server returned HTTP {e.code} (click any menu in-game to refresh session and retry).")
            except Exception as e:
                last_err = e

    raise last_err or RuntimeError("Failed to fetch account data from Erolabs PC.")
