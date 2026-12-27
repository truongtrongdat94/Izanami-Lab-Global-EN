# -*- coding: utf-8 -*-
"""Hộp thoại lấy dữ liệu tài khoản Johren trực tiếp từ Chrome (đơn giản, dễ hiểu)."""
from __future__ import annotations

import hashlib
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from gui.constants import _BASE_PATH
from src.importer import apply as apply_mod
from src.importer import erolabs_mem, johren_cdp, lut, map_user, snapshot as snapshot_mod, wire


class JohrenSyncDialog(tk.Toplevel):
    """Lấy tự động thông tin acc (nhân vật, cấp, sao, skill, trang bị, module) từ Johren Chrome hoặc Erolabs PC."""

    def __init__(self, parent, app, auto_erolabs: bool = False) -> None:
        super().__init__(parent)
        self.app = app
        self.title("Đồng bộ dữ liệu game (Johren / Erolabs PC)")
        self.geometry("560x410")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None

        self._port_var = tk.StringVar(value="19222")
        self._auto_reload_var = tk.BooleanVar(value=True)
        self._overwrite_locked_var = tk.BooleanVar(value=True)
        self._adv_open = False

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        if auto_erolabs:
            self.after(150, self._start_erolabs_sync)

    def _build_ui(self) -> None:
        info = ttk.Label(
            self,
            text=(
                "Tự động đọc toàn bộ thông tin tài khoản (nhân vật, cấp, độ hiếm, skill,\n"
                "trang bị, học viện, module) trực tiếp từ cửa sổ Chrome đang mở game.\n"
                "Bạn chỉ cần mở sẵn game trên Chrome rồi bấm nút bên dưới."
            ),
            justify="left",
        )
        info.pack(fill=tk.X, padx=14, pady=(12, 8))

        # Tùy chọn đơn giản nhất
        opt_row = ttk.Frame(self)
        opt_row.pack(fill=tk.X, padx=14, pady=(0, 8))
        ttk.Checkbutton(
            opt_row,
            text="Tự tải lại trang game để lấy dữ liệu mới nhất (nên để tích sẵn)",
            variable=self._auto_reload_var,
        ).pack(anchor="w")

        # Nút hành động chính
        btns = ttk.Frame(self)
        btns.pack(fill=tk.X, padx=14, pady=(2, 6))
        self._btn_sync = ttk.Button(
            btns,
            text="▶ Đồng bộ Johren (Chrome)",
            style="Accent.TButton",
            command=self._start_cdp_sync,
        )
        self._btn_sync.pack(side=tk.LEFT, padx=(0, 6))

        self._btn_erolabs = ttk.Button(
            btns,
            text="▶ Đồng bộ Erolabs PC",
            style="Accent.TButton",
            command=self._start_erolabs_sync,
        )
        self._btn_erolabs.pack(side=tk.LEFT, padx=(0, 6))

        self._btn_adv = ttk.Button(
            btns,
            text="Nâng cao ▾",
            command=self._toggle_advanced,
        )
        self._btn_adv.pack(side=tk.LEFT)

        self._btn_cancel = ttk.Button(btns, text="Đóng", command=self._on_close)
        self._btn_cancel.pack(side=tk.RIGHT)

        # Khung tùy chọn nâng cao (mặc định ẩn cho gọn)
        self._adv_frame = ttk.LabelFrame(self, text="Tùy chọn nâng cao (thường không cần chỉnh)")
        adv_r1 = ttk.Frame(self._adv_frame)
        adv_r1.pack(fill=tk.X, padx=8, pady=(4, 2))
        ttk.Label(adv_r1, text="Cổng kết nối Chrome:").pack(side=tk.LEFT)
        ttk.Entry(adv_r1, textvariable=self._port_var, width=8).pack(side=tk.LEFT, padx=(6, 12))
        self._btn_file = ttk.Button(adv_r1, text="Nhập từ file lưu sẵn...", command=self._import_from_file)
        self._btn_file.pack(side=tk.RIGHT)

        adv_r2 = ttk.Frame(self._adv_frame)
        adv_r2.pack(fill=tk.X, padx=8, pady=(2, 6))
        ttk.Checkbutton(
            adv_r2,
            text="Cập nhật lại cả những nhân vật bạn từng tự sửa tay trước đó",
            variable=self._overwrite_locked_var,
        ).pack(anchor="w")

        # Nhật ký tiến trình
        log_frame = ttk.LabelFrame(self, text="Tiến trình")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 12))
        self._log_text = tk.Text(log_frame, height=10, wrap="word", state="disabled", font=("Segoe UI", 9))
        self._log_text.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self._append_log("Sẵn sàng. Hãy mở game Johren trên Chrome rồi bấm '▶ Lấy dữ liệu ngay'.")

    def _toggle_advanced(self) -> None:
        self._adv_open = not self._adv_open
        if self._adv_open:
            self._btn_adv.configure(text="Tùy chọn nâng cao ▴")
            self._adv_frame.pack(fill=tk.X, padx=14, pady=(2, 4), before=self._log_text.master)
            self.geometry("540x480")
        else:
            self._btn_adv.configure(text="Tùy chọn nâng cao ▾")
            self._adv_frame.pack_forget()
            self.geometry("540x400")

    def _append_log(self, text: str) -> None:
        def _do() -> None:
            if not self.winfo_exists():
                return
            self._log_text.configure(state="normal")
            self._log_text.insert(tk.END, text + "\n")
            self._log_text.see(tk.END)
            self._log_text.configure(state="disabled")

        self.after(0, _do)

    def _set_busy(self, busy: bool) -> None:
        def _do() -> None:
            if not self.winfo_exists():
                return
            st = "disabled" if busy else "normal"
            self._btn_sync.configure(state=st)
            if hasattr(self, "_btn_erolabs"):
                self._btn_erolabs.configure(state=st)
            self._btn_file.configure(state=st)

        self.after(0, _do)

    def _apply_rows_to_current_account(
        self,
        rows,
        source_name: str,
        source_sha: str,
        source_url: str,
        captured_at: str,
    ) -> None:
        data_dir = Path(_BASE_PATH) / "data"
        index = lut.DataIndex.load(data_dir)
        payload = map_user.build_payload(
            rows,
            index,
            captured_at=captured_at,
            source_url=source_url,
        )
        acc_name = self.app.account_registry.get_current_name()
        acc_dir = self.app.account_registry.get_account_dir(acc_name)
        options = apply_mod.ApplyOptions(
            school=True,
            equipment=True,
            characters=True,
            modules=True,
            gears=True,
            overwrite_locked=self._overwrite_locked_var.get(),
            backup=True,
        )
        apply_mod.apply_payload(
            acc_dir,
            payload,
            options,
            source_name=source_name,
            source_sha256=source_sha,
            dry_run=False,
            data_dir=data_dir,
        )
        # Lưu danh sách thẻ Memory đang sở hữu (typeId=38, col 1 = MMemoryId) để vét cạn Memory
        owned_mem_ids = sorted({
            int(r[1])
            for r in wire.rows_by_type(rows).get(38, [])
            if isinstance(r, (list, tuple)) and len(r) > 1 and isinstance(r[1], int)
        })
        try:
            (Path(acc_dir) / "owned_memories.json").write_text(
                json.dumps(owned_mem_ids, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

        acc = payload.account or {}
        sl = payload.school_levels or {}
        self._append_log(
            f"✓ ĐÃ LẤY DỮ LIỆU THÀNH CÔNG!\n"
            f"• Tài khoản: {acc.get('name', '?')} (Rank {acc.get('player_rank', '?')})\n"
            f"• Học viện: {'Đã cập nhật (' + str(len(sl)) + ' nhánh)' if sl else 'Chưa mở'}\n"
            f"• Nhân vật: {len(payload.characters)} nhân vật (đủ cấp, sao, skill, module, trang bị)\n"
            f"• Thẻ Memory đang có: {len(owned_mem_ids)} thẻ"
        )

        def _prompt_reload() -> None:
            # Nạp lại char_config vừa ghi vào RAM ngay lập tức để không bao giờ bị ghi đè mất khi đóng app
            try:
                self.app._load_char_config()
                if hasattr(self.app, "global_tab"):
                    self.app.global_tab.refresh_import_status()
                if hasattr(self.app, "brute_force_tab"):
                    self.app.brute_force_tab._select_owned_characters()
                    self.app.brute_force_tab._select_owned_memories()
            except Exception:
                pass
            if not self.winfo_exists():
                return
            if messagebox.askyesno(
                "Đã lấy dữ liệu xong",
                f"Đã cập nhật {len(payload.characters)} nhân vật (Rank {acc.get('player_rank', '?')}, "
                f"{len(owned_mem_ids)} thẻ Memory).\n\n"
                f"Khởi động lại ứng dụng ngay để hiển thị toàn bộ dữ liệu mới?",
                parent=self,
            ):
                self.destroy()
                self.app._switch_account_and_restart(acc_name, save_current=False)

        self.after(0, _prompt_reload)

    def _start_cdp_sync(self) -> None:
        try:
            port = int(self._port_var.get().strip())
        except ValueError:
            messagebox.showerror("Sai cổng", "Cổng kết nối phải là số (mặc định 19222).", parent=self)
            return

        self._stop_event.clear()
        self._set_busy(True)
        auto_reload = self._auto_reload_var.get()

        def _run() -> None:
            try:
                self._append_log("Đang kết nối tới cửa sổ Chrome đang mở game...")
                cap = johren_cdp.capture_johren_user_data(
                    port=port,
                    timeout_s=90.0,
                    auto_reload=auto_reload,
                    stop_event=self._stop_event,
                    on_status=self._append_log,
                )
                self._append_log("Đã bắt được dữ liệu tài khoản, đang đọc và lưu...")
                rows = wire.extract_rows(cap.raw_bytes)
                sha = hashlib.sha256(cap.raw_bytes).hexdigest()
                self._apply_rows_to_current_account(
                    rows,
                    source_name=f"johren-cdp-{port}",
                    source_sha=sha,
                    source_url=cap.url,
                    captured_at=cap.captured_at,
                )
            except Exception as exc:
                self._append_log(f"[LỖI] {exc}")
            finally:
                self._set_busy(False)

        self._worker = threading.Thread(target=_run, daemon=True)
        self._worker.start()

    def _start_erolabs_sync(self) -> None:
        self._stop_event.clear()
        self._set_busy(True)

        def _run() -> None:
            try:
                cap = erolabs_mem.capture_erolabs_user_data(on_status=self._append_log)
                self._append_log("Đã lấy được dữ liệu Erolabs PC, đang phân tích và lưu...")
                rows = wire.extract_rows(cap.raw_bytes)
                sha = hashlib.sha256(cap.raw_bytes).hexdigest()
                self._apply_rows_to_current_account(
                    rows,
                    source_name="erolabs-pc-mem",
                    source_sha=sha,
                    source_url=cap.url,
                    captured_at=cap.captured_at,
                )
            except Exception as exc:
                self._append_log(f"[LỖI] {exc}")
            finally:
                self._set_busy(False)

        self._worker = threading.Thread(target=_run, daemon=True)
        self._worker.start()

    def _import_from_file(self) -> None:
        fpath = filedialog.askopenfilename(
            parent=self,
            title="Chọn file dữ liệu đã lưu (.bin hoặc .har)",
            filetypes=[("File dữ liệu", "*.bin *.har *.json"), ("Tất cả file", "*.*")],
        )
        if not fpath:
            return
        self._set_busy(True)

        def _run() -> None:
            try:
                p = Path(fpath)
                self._append_log(f"Đang đọc file: {p.name}...")
                if p.suffix.lower() == ".bin":
                    raw = p.read_bytes()
                    rows = wire.extract_rows(raw)
                    sha = hashlib.sha256(raw).hexdigest()
                    self._apply_rows_to_current_account(rows, p.name, sha, str(p), "")
                else:
                    loaded = snapshot_mod.load(p)
                    self._apply_rows_to_current_account(
                        loaded.rows,
                        loaded.source_name,
                        loaded.sha256,
                        loaded.source_url or str(p),
                        loaded.captured_at or "",
                    )
            except Exception as exc:
                self._append_log(f"[LỖI] {exc}")
            finally:
                self._set_busy(False)

        self._worker = threading.Thread(target=_run, daemon=True)
        self._worker.start()

    def _on_close(self) -> None:
        self._stop_event.set()
        self.destroy()
