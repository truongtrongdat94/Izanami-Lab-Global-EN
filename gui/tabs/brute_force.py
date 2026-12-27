# -*- coding: utf-8 -*-
"""Tab Vét cạn tối ưu đội hình & thẻ Memory (Brute-Force) cho Diễn tập chiến thuật & Co-op Tactic."""
from __future__ import annotations

import json
import os
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional, Set

from gui.constants import (
    _BASE_PATH,
    _USER_DATA,
    CHAR_TYPE_NAMES,
    ELEMENT_NAMES,
    MEM_RARITY_MAP,
    RARITY_NAMES,
)
from src.optimizer.brute_force import (
    BruteForceConfig,
    count_combinations,
    run_brute_force,
)
from src.optimizer.model import panel_to_dict
from src.optimizer.smart_search import SmartSearchConfig, run_smart_search


_IS_EN = os.environ.get("IZANAMI_LANG", "en").strip().lower() == "en"

MEM_MODE_CHOICES = [
    ("Smart Optimizer (Full Acc + Positions + Memories)", "smart"),
    ("2-Stage Brute Force (Top Teams x All Memories)", "two_stage"),
    ("Full Brute Force (All Teams x All Memories)", "brute_all"),
    ("Characters Only (Fixed Memories)", "fixed"),
] if _IS_EN else [
    ("Tìm tối ưu thông minh (Toàn bộ Acc + Vị trí + Memory)", "smart"),
    ("Vét cạn 2 pha (Top đội × toàn bộ Memory)", "two_stage"),
    ("Vét cạn toàn phần (Tất cả đội × tất cả Memory)", "brute_all"),
    ("Chỉ vét cạn nhân vật (không vét Memory)", "fixed"),
]
MEM_MODE_LABEL_TO_KEY = {label: key for label, key in MEM_MODE_CHOICES}

SLOT_LABELS = (
    ["1:Front-L", "2:Front-C", "3:Front-R", "4:Back-L", "5:Back-C", "6:Back-R"]
    if _IS_EN else
    ["1:Trái-T", "2:Giữa-T", "3:Phải-T", "4:Trái-S", "5:Giữa-S", "6:Phải-S"]
)


class BruteForceTab(ttk.Frame):
    """Vét cạn mọi tổ hợp Nhân vật + Thẻ Memory, xếp hạng theo sát thương trung bình (Mean)."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

        self._mode_var = tk.StringVar(value="tactical")
        self._boss_var = tk.StringVar(value="")
        self._tower_floor_var = tk.IntVar(value=1)
        self._hard_stage_var = tk.StringVar(value="")
        self._hard_stages_by_ch: Dict[int, List[Dict[str, Any]]] = {}
        self._hard_stage_map: Dict[str, Dict[str, Any]] = {}
        self._mem_mode_var = tk.StringVar(value=MEM_MODE_CHOICES[0][0])
        self._team_size_var = tk.IntVar(value=5)
        self._mem_slots_var = tk.IntVar(value=6)
        self._stage1_top_var = tk.IntVar(value=10)
        self._runs_var = tk.IntVar(value=20)
        self._workers_var = tk.IntVar(value=max(1, min(6, os.cpu_count() or 4)))
        self._apply_link_lv_var = tk.BooleanVar(value=True)
        self._opt_link_lv_var = tk.BooleanVar(value=True)
        self._early_stop_wr_var = tk.IntVar(value=50)
        self._coop_3teams_var = tk.BooleanVar(value=True)
        self._last_orig_levels: Dict[int, int] = {}
        self._last_link_lv: int = 120

        self._char_search_var = tk.StringVar(value="")
        self._mem_search_var = tk.StringVar(value="")

        self._selected_pool: Set[int] = set()
        self._fixed_chars: Set[int] = set()

        self._owned_memories: Set[int] = self._load_owned_memories()
        self._selected_mem_pool: Set[int] = set()
        self._fixed_mems: Set[int] = set()

        self._boss_map: Dict[str, Dict[str, Any]] = {}
        self._results: List[Dict[str, Any]] = []
        self._coop_3team_results: List[Dict[str, Any]] = []

        self._running = False
        self._stop_event = threading.Event()
        self._start_ts = 0.0

        self._build_ui()
        self._populate_bosses()
        self._select_owned_characters()
        self._select_owned_memories()

    def _load_owned_memories(self) -> Set[int]:
        p = Path(_USER_DATA) / "owned_memories.json"
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                return {int(x) for x in data}
            except Exception:
                pass
        return set()

    # ─────────────────── UI Construction ───────────────────

    def _build_ui(self):
        top = ttk.LabelFrame(self, text="Thiết lập vét cạn (tự thử toàn bộ tổ hợp Nhân vật & Thẻ Memory)")
        top.pack(fill=tk.X, padx=8, pady=(6, 4))

        row1 = ttk.Frame(top)
        row1.pack(fill=tk.X, padx=8, pady=4)

        ttk.Label(row1, text="Chế độ:").pack(side=tk.LEFT)
        ttk.Radiobutton(
            row1,
            text="Diễn tập (Tactical)",
            variable=self._mode_var,
            value="tactical",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=(4, 10))
        ttk.Radiobutton(
            row1,
            text="Co-op Tactic",
            variable=self._mode_var,
            value="composite",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(
            row1,
            text="Tháp mô phỏng (Tower)",
            variable=self._mode_var,
            value="tower",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(
            row1,
            text="Cốt truyện Hard",
            variable=self._mode_var,
            value="hard_story",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(row1, text="Boss / Màn:").pack(side=tk.LEFT)
        self._boss_combo = ttk.Combobox(row1, textvariable=self._boss_var, state="readonly", width=32)
        self._boss_combo.pack(side=tk.LEFT, padx=(4, 6))
        self._boss_combo.bind("<<ComboboxSelected>>", lambda *_: self._on_boss_selected())

        self._floor_lbl = ttk.Label(row1, text="Tầng:")
        self._floor_spin = ttk.Spinbox(row1, from_=1, to=550, textvariable=self._tower_floor_var, width=5)

        self._hard_stage_lbl = ttk.Label(row1, text="Màn:")
        self._hard_stage_combo = ttk.Combobox(row1, textvariable=self._hard_stage_var, state="readonly", width=22)

        ttk.Label(row1, text="Cách vét Memory:").pack(side=tk.LEFT, padx=(6, 0))
        mem_cb = ttk.Combobox(
            row1,
            textvariable=self._mem_mode_var,
            values=[label for label, _ in MEM_MODE_CHOICES],
            state="readonly",
            width=36,
        )
        mem_cb.pack(side=tk.LEFT, padx=(4, 0))
        mem_cb.bind("<<ComboboxSelected>>", lambda *_: self._update_combo_summary())

        row2 = ttk.Frame(top)
        row2.pack(fill=tk.X, padx=8, pady=(0, 6))

        ttk.Label(row2, text="Số NV:").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=1, to=6, textvariable=self._team_size_var, width=3).pack(side=tk.LEFT, padx=(3, 10))
        self._team_size_var.trace_add("write", lambda *_: self._update_combo_summary())

        ttk.Label(row2, text="Số Memory:").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=0, to=6, textvariable=self._mem_slots_var, width=3).pack(side=tk.LEFT, padx=(3, 10))
        self._mem_slots_var.trace_add("write", lambda *_: self._update_combo_summary())

        ttk.Label(row2, text="Top đội (Pha 1):").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=1, to=50, textvariable=self._stage1_top_var, width=4).pack(side=tk.LEFT, padx=(3, 10))
        self._stage1_top_var.trace_add("write", lambda *_: self._update_combo_summary())

        ttk.Label(row2, text="Số trận / tổ hợp:").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=1, to=200, textvariable=self._runs_var, width=4).pack(side=tk.LEFT, padx=(3, 10))
        self._runs_var.trace_add("write", lambda *_: self._update_combo_summary())

        ttk.Label(row2, text="CPU:").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=1, to=max(1, os.cpu_count() or 8), textvariable=self._workers_var, width=3).pack(side=tk.LEFT, padx=(3, 10))

        ttk.Checkbutton(
            row2,
            text="Tự áp Link Level cho NV Lv 1",
            variable=self._apply_link_lv_var,
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Checkbutton(
            row2,
            text="Tối ưu Link Lv (Lv.1/Link)",
            variable=self._opt_link_lv_var,
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Label(row2, text="Dừng khi thắng ≥").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=0, to=100, increment=10, textvariable=self._early_stop_wr_var, width=3).pack(side=tk.LEFT, padx=(2, 1))
        ttk.Label(row2, text="%").pack(side=tk.LEFT, padx=(0, 8))

        ttk.Checkbutton(
            row2,
            text="Co-op: tìm đủ 3 đội",
            variable=self._coop_3teams_var,
        ).pack(side=tk.LEFT, padx=(0, 8))

        self._summary_lbl = ttk.Label(row2, text="", font=("Segoe UI", 9, "bold"))
        self._summary_lbl.pack(side=tk.LEFT, padx=(4, 0))

        # Main PanedWindow
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 8))

        # Left pane: 2 sub-tabs (Nhân vật | Thẻ Memory)
        left_nb = ttk.Notebook(paned)
        paned.add(left_nb, weight=2)

        # Sub-tab 1: Characters
        char_frame = ttk.Frame(left_nb)
        left_nb.add(char_frame, text="Nhân vật ứng viên")

        cf_bar = ttk.Frame(char_frame)
        cf_bar.pack(fill=tk.X, padx=6, pady=4)
        ttk.Label(cf_bar, text="Tìm:").pack(side=tk.LEFT)
        ttk.Entry(cf_bar, textvariable=self._char_search_var, width=18).pack(side=tk.LEFT, padx=(4, 6))
        self._char_search_var.trace_add("write", lambda *_: self._refresh_char_tree())
        ttk.Label(cf_bar, text="(Click: Chọn | Click phải: Cố định ★)").pack(side=tk.LEFT)

        cb_bar = ttk.Frame(char_frame)
        cb_bar.pack(fill=tk.X, padx=6, pady=(0, 4))
        ttk.Button(cb_bar, text="Chọn NV đã có", command=self._select_owned_characters).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(cb_bar, text="Chọn hết", command=self._select_all_characters).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(cb_bar, text="Bỏ chọn", command=self._clear_char_selection).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(cb_bar, text="Cố định ★", command=self._toggle_selected_char_fixed).pack(side=tk.LEFT)

        ct_frame = ttk.Frame(char_frame)
        ct_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))
        self._char_tree = ttk.Treeview(ct_frame, columns=("pick", "fixed", "name", "info"), show="headings", selectmode="browse")
        self._char_tree.heading("pick", text="Chọn")
        self._char_tree.heading("fixed", text="Cố định")
        self._char_tree.heading("name", text="Nhân vật")
        self._char_tree.heading("info", text="Lv / Hiếm")
        self._char_tree.column("pick", width=44, anchor="center", stretch=False)
        self._char_tree.column("fixed", width=56, anchor="center", stretch=False)
        self._char_tree.column("name", width=210, anchor="w")
        self._char_tree.column("info", width=95, anchor="center", stretch=False)
        cscroll = ttk.Scrollbar(ct_frame, orient="vertical", command=self._char_tree.yview)
        self._char_tree.configure(yscrollcommand=cscroll.set)
        self._char_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        cscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._char_tree.bind("<Button-1>", self._on_char_left_click)
        self._char_tree.bind("<Button-3>", self._on_char_right_click)
        self._char_tree.bind("<Double-1>", self._on_char_right_click)

        # Sub-tab 2: Memory cards
        mem_frame = ttk.Frame(left_nb)
        left_nb.add(mem_frame, text="Thẻ Memory ứng viên")

        mf_bar = ttk.Frame(mem_frame)
        mf_bar.pack(fill=tk.X, padx=6, pady=4)
        ttk.Label(mf_bar, text="Tìm:").pack(side=tk.LEFT)
        ttk.Entry(mf_bar, textvariable=self._mem_search_var, width=18).pack(side=tk.LEFT, padx=(4, 6))
        self._mem_search_var.trace_add("write", lambda *_: self._refresh_mem_tree())
        ttk.Label(mf_bar, text="(Click: Chọn | Click phải: Cố định ★)").pack(side=tk.LEFT)

        mb_bar = ttk.Frame(mem_frame)
        mb_bar.pack(fill=tk.X, padx=6, pady=(0, 4))
        ttk.Button(mb_bar, text="Memory đã có", command=self._select_owned_memories).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(mb_bar, text="Chọn LR+UR", command=self._select_high_rarity_memories).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(mb_bar, text="Bỏ chọn", command=self._clear_mem_selection).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(mb_bar, text="Cố định ★", command=self._toggle_selected_mem_fixed).pack(side=tk.LEFT)

        mt_frame = ttk.Frame(mem_frame)
        mt_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))
        self._mem_tree = ttk.Treeview(mt_frame, columns=("pick", "fixed", "name", "rarity"), show="headings", selectmode="browse")
        self._mem_tree.heading("pick", text="Chọn")
        self._mem_tree.heading("fixed", text="Cố định")
        self._mem_tree.heading("name", text="Thẻ Memory")
        self._mem_tree.heading("rarity", text="Độ hiếm")
        self._mem_tree.column("pick", width=44, anchor="center", stretch=False)
        self._mem_tree.column("fixed", width=56, anchor="center", stretch=False)
        self._mem_tree.column("name", width=230, anchor="w")
        self._mem_tree.column("rarity", width=75, anchor="center", stretch=False)
        mscroll = ttk.Scrollbar(mt_frame, orient="vertical", command=self._mem_tree.yview)
        self._mem_tree.configure(yscrollcommand=mscroll.set)
        self._mem_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        mscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._mem_tree.bind("<Button-1>", self._on_mem_left_click)
        self._mem_tree.bind("<Button-3>", self._on_mem_right_click)
        self._mem_tree.bind("<Double-1>", self._on_mem_right_click)

        # Right pane: Results
        right = ttk.LabelFrame(paned, text="Xếp hạng đội hình & Memory tối ưu (Sát thương TB cao nhất)")
        paned.add(right, weight=3)

        act_bar = ttk.Frame(right)
        act_bar.pack(fill=tk.X, padx=6, pady=4)

        self._start_btn = ttk.Button(act_bar, text="▶ Bắt đầu vét cạn", style="Accent.TButton", command=self._start_brute_force)
        self._start_btn.pack(side=tk.LEFT, padx=(0, 6))

        self._stop_btn = ttk.Button(act_bar, text="■ Dừng", command=self._stop_brute_force, state="disabled")
        self._stop_btn.pack(side=tk.LEFT, padx=(0, 12))

        self._apply_btn = ttk.Button(act_bar, text="Áp dụng Đội & Memory vào tab Diễn tập", command=self._apply_selected_team)
        self._apply_btn.pack(side=tk.RIGHT)

        prog_bar = ttk.Frame(right)
        prog_bar.pack(fill=tk.X, padx=6, pady=(0, 4))
        self._progress = ttk.Progressbar(prog_bar, mode="determinate", maximum=100)
        self._progress.pack(fill=tk.X, side=tk.TOP)
        self._status_lbl = ttk.Label(prog_bar, text="Sẵn sàng. Chọn Nhân vật + Thẻ Memory rồi bấm '▶ Bắt đầu vét cạn'.")
        self._status_lbl.pack(anchor="w", pady=(3, 0))

        res_frame = ttk.Frame(right)
        res_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        self._res_tree = ttk.Treeview(
            res_frame,
            columns=("rank", "mean", "min", "max", "team", "memories"),
            show="headings",
            selectmode="browse",
        )
        self._res_tree.heading("rank", text="#")
        self._res_tree.heading("mean", text="Sát thương TB")
        self._res_tree.heading("min", text="Min")
        self._res_tree.heading("max", text="Max")
        self._res_tree.heading("team", text="Đội hình")
        self._res_tree.heading("memories", text="Bộ thẻ Memory")

        self._res_tree.column("rank", width=32, anchor="center", stretch=False)
        self._res_tree.column("mean", width=105, anchor="e", stretch=False)
        self._res_tree.column("min", width=95, anchor="e", stretch=False)
        self._res_tree.column("max", width=95, anchor="e", stretch=False)
        self._res_tree.column("team", width=260, anchor="w")
        self._res_tree.column("memories", width=240, anchor="w")

        rscroll = ttk.Scrollbar(res_frame, orient="vertical", command=self._res_tree.yview)
        self._res_tree.configure(yscrollcommand=rscroll.set)
        self._res_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        rscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._res_tree.bind("<<TreeviewSelect>>", self._on_result_select)

        # Khung xem đầy đủ đội hình & 6 thẻ Memory của dòng đang chọn
        detail_frame = ttk.LabelFrame(right, text="Chi tiết dòng đang chọn (Đầy đủ 6 ô vị trí & 6 Thẻ Memory)")
        detail_frame.pack(fill=tk.X, padx=6, pady=(0, 6))
        self._detail_text = tk.Text(detail_frame, height=4, wrap="word", state="disabled", font=("Segoe UI", 9))
        self._detail_text.pack(fill=tk.X, padx=6, pady=4)

    # ─────────────────── Data Population ───────────────────

    def _on_mode_changed(self):
        mode = self._mode_var.get()
        self._floor_lbl.pack_forget()
        self._floor_spin.pack_forget()
        self._hard_stage_lbl.pack_forget()
        self._hard_stage_combo.pack_forget()

        if mode in ("tower", "hard_story"):
            if mode == "tower":
                self._floor_lbl.pack(side=tk.LEFT, padx=(4, 2), after=self._boss_combo)
                self._floor_spin.pack(side=tk.LEFT, padx=(0, 8), after=self._floor_lbl)
                self._apply_btn.config(text="Áp dụng Đội & Memory vào tab Tháp")
            else:
                self._hard_stage_lbl.pack(side=tk.LEFT, padx=(4, 2), after=self._boss_combo)
                self._hard_stage_combo.pack(side=tk.LEFT, padx=(0, 8), after=self._hard_stage_lbl)
                self._apply_btn.config(text="Áp dụng Đội & Memory vào tab Đội hình")
            self._res_tree.heading("mean", text="Tỉ lệ thắng")
            self._res_tree.heading("min", text="Diệt HP TB")
            self._res_tree.heading("max", text="Điểm tối ưu")
        else:
            self._res_tree.heading("mean", text="Sát thương TB")
            self._res_tree.heading("min", text="Min")
            self._res_tree.heading("max", text="Max")
            lbl = "Áp dụng Đội & Memory vào tab Co-op Tactic" if mode == "composite" else "Áp dụng Đội & Memory vào tab Diễn tập"
            self._apply_btn.config(text=lbl)
        self._populate_bosses()
        self._on_boss_selected()

    def _load_hard_story_data(self):
        if self._hard_stages_by_ch:
            return
        p = Path(_BASE_PATH) / "data" / "main_story_hard.json"
        if not p.exists():
            return
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            for st in raw.get("stages") or []:
                ch = int(st.get("chapter", 1))
                self._hard_stages_by_ch.setdefault(ch, []).append(st)
        except Exception:
            pass

    def _on_boss_selected(self):
        mode = self._mode_var.get()
        if mode == "hard_story":
            info = self._boss_map.get(self._boss_var.get()) or {}
            ch = info.get("chapter")
            st_list = self._hard_stages_by_ch.get(ch, []) if ch is not None else []
            self._hard_stage_map.clear()
            s_labels = []
            for st in st_list:
                ens = st.get("enemies") or []
                max_lv = max((int(e.get("level", 1)) for e in ens), default=1)
                lbl = (f"Hard {st['stage_code']} (Lv.{max_lv}, {len(ens)} enemies)" if _IS_EN else f"Hard {st['stage_code']} (Lv.{max_lv}, {len(ens)} địch)")
                self._hard_stage_map[lbl] = st
                s_labels.append(lbl)
            self._hard_stage_combo["values"] = s_labels
            if s_labels:
                self._hard_stage_var.set(s_labels[-1])
            else:
                self._hard_stage_var.set("")
            return
        if mode != "tower":
            return
        info = self._boss_map.get(self._boss_var.get()) or {}
        req_attr = info.get("declared_attribute")
        max_fl = int(info.get("floor_count") or 550)
        self._floor_spin.config(to=max_fl)
        if req_attr is not None:
            self._select_owned_characters()
        else:
            self._select_owned_characters()

    def _populate_bosses(self):
        self._boss_map.clear()
        labels: List[str] = []
        mode = self._mode_var.get()

        if mode == "hard_story":
            self._load_hard_story_data()
            for ch in sorted(self._hard_stages_by_ch.keys()):
                st_list = self._hard_stages_by_ch[ch]
                if not st_list:
                    continue
                first_c = st_list[0]["stage_code"]
                last_c = st_list[-1]["stage_code"]
                label = (f"Chapter {ch} (Hard {first_c} ~ {last_c})" if _IS_EN else f"Chương {ch} (Hard {first_c} ~ {last_c})")
                self._boss_map[label] = {
                    "mode": "hard_story",
                    "chapter": ch,
                }
                labels.append(label)
        elif mode == "tower":
            tower_names = {
                1: "Main Tower (All Elements)",
                2: "Aggressive Tower [Red / Fire]",
                3: "Smart Tower [Blue / Water]",
                4: "Shy Tower [Green / Wind]",
                5: "Cute Tower [Yellow / Earth]",
            } if _IS_EN else {
                1: "Tháp Tổng hợp (Mọi hệ)",
                2: "Tháp Aggressive [Đỏ / Hỏa]",
                3: "Tháp Smart [Xanh dương / Thủy]",
                4: "Tháp Shy [Xanh lá / Phong]",
                5: "Tháp Cute [Vàng / Thổ]",
            }
            towers = self.app.data_loader.get_simulation_tower_list() or []
            for t in towers:
                tid = int(t.get("tower_id", 0))
                fc = int(t.get("floor_count") or 550)
                tname = tower_names.get(tid, str(t.get("name") or (f"Tower #{tid}" if _IS_EN else f"Tháp #{tid}")))
                label = f"{tname} ({fc} floors)" if _IS_EN else f"{tname} ({fc} tầng)"
                self._boss_map[label] = {
                    "mode": "tower",
                    "tower_id": tid,
                    "tower": t,
                    "floor_count": fc,
                    "declared_attribute": t.get("declared_attribute"),
                    "max_turns": int(t.get("max_turn") or 10),
                }
                labels.append(label)
        elif mode == "composite":
            seasons = self.app.data_loader.get_composite_tactic_seasons() or []
            for entry in seasons:
                snum = int(entry.get("season", 0))
                raw_label = str(entry.get("label") or (f"Season {snum}" if _IS_EN else f"Mùa {snum}"))
                if _IS_EN:
                    raw_label = raw_label.replace("Mùa ", "Season ")
                data = self.app.data_loader.get_composite_tactic_enemies(snum) or {}
                endless = data.get("endless", {})
                enemies = endless.get("enemies", [])
                max_turn = int(endless.get("max_turn", 5))
                self._boss_map[raw_label] = {
                    "mode": "composite",
                    "season": snum,
                    "enemies": enemies,
                    "max_turns": max_turn,
                    "exhaustion_debuff": float(endless.get("exhaustion_debuff", 0.5)),
                    "is_endless": bool(endless.get("is_endless", True)),
                }
                labels.append(raw_label)
        else:
            enemies_dict = self.app.data_loader.get_tactical_exercise_enemies() or {}
            pos_short = (
                {1: "Front-L", 2: "Front-C", 3: "Front-R", 4: "Back-L", 5: "Back-C", 6: "Back-R"}
                if _IS_EN else
                {1: "Trái-T", 2: "Giữa-T", 3: "Phải-T", 4: "Trái-S", 5: "Giữa-S", 6: "Phải-S"}
            )
            for eid, edata in sorted(enemies_dict.items()):
                name = edata.get("character_name") or edata.get("name") or f"Boss {eid}"
                attr = ELEMENT_NAMES.get(int(edata.get("attribute", 0)), "?")
                ctype = CHAR_TYPE_NAMES.get(int(edata.get("type", 0)), "?")
                pos = pos_short.get(int(edata.get("position", 2)), "")
                hp = int(edata.get("hp", 0))
                # Look up English variant title via asset_id (matches character_id)
                variant = ""
                aid = str(edata.get("asset_id") or "")
                if aid.isdigit():
                    ch = self.app.data_loader.get_character_by_id(int(aid))
                    if ch and getattr(ch, "name", ""):
                        variant = f" [{ch.name}]"
                label = f"{name}{variant} — {attr}/{ctype} • {pos} • HP {hp:,} (#{eid})"
                self._boss_map[label] = {
                    "mode": "tactical",
                    "enemy_id": eid,
                    "enemies": [edata],
                    "max_turns": 5,
                }
                labels.append(label)

        self._boss_combo["values"] = labels
        if labels:
            self._boss_var.set(labels[-1] if mode == "composite" else labels[0])
        else:
            self._boss_var.set("")

    def _valid_char_ids(self) -> List[int]:
        supported = getattr(self.app, "supported_ally_ids", None)
        cids = []
        for cid in self.app.char_ids:
            if cid <= 0:
                continue
            if supported and not self.app.is_developer_mode() and cid not in supported:
                continue
            cids.append(cid)
        return cids

    def _all_memory_ids(self) -> List[int]:
        mems = self.app.data_loader.load_memories() or {}
        return sorted(int(k) for k in mems.keys())

    # ── Character selection ──

    def _current_required_attribute(self) -> Optional[int]:
        if self._mode_var.get() != "tower":
            return None
        info = self._boss_map.get(self._boss_var.get()) or {}
        req = info.get("declared_attribute")
        return int(req) if req is not None else None

    def _matches_tower_attr(self, cid: int, req_attr: Optional[int]) -> bool:
        if req_attr is None:
            return True
        ch = self.app.data_loader.get_character_by_id(cid)
        if not ch:
            return False
        return int(getattr(ch, "attribute", 0)) == req_attr or int(getattr(ch, "sub_attribute", 0)) == req_attr

    def _select_owned_characters(self):
        self._selected_pool.clear()
        self._fixed_chars.clear()
        req_attr = self._current_required_attribute()
        eligible = [cid for cid in self._valid_char_ids() if self._matches_tower_attr(cid, req_attr)]
        for cid in eligible:
            if self.app.char_config.get(cid, {}).get("override"):
                self._selected_pool.add(cid)
        # Only fall back to unowned eligible chars if the user has synced 0 owned chars for this filter
        if not self._selected_pool:
            for cid in eligible[:8]:
                self._selected_pool.add(cid)
        self._refresh_char_tree()

    def _select_all_characters(self):
        req_attr = self._current_required_attribute()
        self._selected_pool = {cid for cid in self._valid_char_ids() if self._matches_tower_attr(cid, req_attr)}
        self._fixed_chars &= self._selected_pool
        self._refresh_char_tree()

    def _clear_char_selection(self):
        self._selected_pool.clear()
        self._fixed_chars.clear()
        self._refresh_char_tree()

    def _toggle_selected_char_fixed(self):
        sel = self._char_tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        if cid in self._fixed_chars:
            self._fixed_chars.remove(cid)
        else:
            self._fixed_chars.add(cid)
            self._selected_pool.add(cid)
        self._refresh_char_tree()

    def _refresh_char_tree(self):
        q = self._char_search_var.get().strip().lower()
        for item in self._char_tree.get_children():
            self._char_tree.delete(item)

        cids = self._valid_char_ids()
        cids.sort(
            key=lambda c: (
                0 if c in self._fixed_chars else (1 if c in self._selected_pool else 2),
                0 if self.app.char_config.get(c, {}).get("override") else 1,
                c,
            )
        )
        for cid in cids:
            char = self.app.data_loader.get_character_by_id(cid)
            if not char:
                continue
            disp_name = self.app.format_char_name(char)
            if q and q not in disp_name.lower() and q not in str(cid):
                continue
            info_dict = self.app.get_effective_char_card_info(cid) or {}
            lv = info_dict.get("level", "?")
            rar = RARITY_NAMES.get(info_dict.get("rarity", 0), str(info_dict.get("rarity", "")))
            owned_mark = "" if self.app.char_config.get(cid, {}).get("override") else " (mặc định)"
            pick_str = "☑" if cid in self._selected_pool else "☐"
            fix_str = "★" if cid in self._fixed_chars else ""
            self._char_tree.insert("", tk.END, iid=str(cid), values=(pick_str, fix_str, disp_name, f"Lv{lv} {rar}{owned_mark}"))
        self._update_combo_summary()

    def _on_char_left_click(self, event):
        row = self._char_tree.identify_row(event.y)
        col = self._char_tree.identify_column(event.x)
        if not row:
            return
        cid = int(row)
        if col == "#2":
            if cid in self._fixed_chars:
                self._fixed_chars.remove(cid)
            else:
                self._fixed_chars.add(cid)
                self._selected_pool.add(cid)
        else:
            if cid in self._selected_pool:
                self._selected_pool.remove(cid)
                self._fixed_chars.discard(cid)
            else:
                self._selected_pool.add(cid)
        self._refresh_char_tree()

    def _on_char_right_click(self, event):
        row = self._char_tree.identify_row(event.y)
        if not row:
            return
        cid = int(row)
        if cid in self._fixed_chars:
            self._fixed_chars.remove(cid)
        else:
            self._fixed_chars.add(cid)
            self._selected_pool.add(cid)
        self._refresh_char_tree()

    # ── Memory selection ──

    def _select_owned_memories(self):
        self._owned_memories = self._load_owned_memories()
        self._selected_mem_pool.clear()
        self._fixed_mems.clear()
        all_mids = self._all_memory_ids()
        if self._owned_memories:
            self._selected_mem_pool = {m for m in all_mids if m in self._owned_memories}
        else:
            # Fallback: pick top 10 highest-rarity memories until user syncs
            ranked = sorted(
                all_mids,
                key=lambda m: (getattr(self.app.data_loader.get_memory(m), "rarity", 0), m),
                reverse=True,
            )
            self._selected_mem_pool = set(ranked[:10])
        self._refresh_mem_tree()

    def _select_high_rarity_memories(self):
        self._selected_mem_pool.clear()
        self._fixed_mems.clear()
        for mid in self._all_memory_ids():
            m = self.app.data_loader.get_memory(mid)
            if m and getattr(m, "rarity", 0) >= 3:
                if not self._owned_memories or mid in self._owned_memories:
                    self._selected_mem_pool.add(mid)
        self._refresh_mem_tree()

    def _clear_mem_selection(self):
        self._selected_mem_pool.clear()
        self._fixed_mems.clear()
        self._refresh_mem_tree()

    def _toggle_selected_mem_fixed(self):
        sel = self._mem_tree.selection()
        if not sel:
            return
        mid = int(sel[0])
        if mid in self._fixed_mems:
            self._fixed_mems.remove(mid)
        else:
            self._fixed_mems.add(mid)
            self._selected_mem_pool.add(mid)
        self._refresh_mem_tree()

    def _refresh_mem_tree(self):
        q = self._mem_search_var.get().strip().lower()
        for item in self._mem_tree.get_children():
            self._mem_tree.delete(item)

        mids = self._all_memory_ids()
        mids.sort(
            key=lambda m: (
                0 if m in self._fixed_mems else (1 if m in self._selected_mem_pool else 2),
                0 if m in self._owned_memories else 1,
                -getattr(self.app.data_loader.get_memory(m), "rarity", 0),
                m,
            )
        )
        for mid in mids:
            m = self.app.data_loader.get_memory(mid)
            if not m:
                continue
            name = getattr(m, "name", f"Memory {mid}")
            if q and q not in name.lower() and q not in str(mid):
                continue
            rar_num = getattr(m, "rarity", 0)
            rar_lbl = MEM_RARITY_MAP.get(rar_num, (str(rar_num), ""))[0]
            own_lbl = " ✓" if mid in self._owned_memories else ""
            pick_str = "☑" if mid in self._selected_mem_pool else "☐"
            fix_str = "★" if mid in self._fixed_mems else ""
            self._mem_tree.insert("", tk.END, iid=str(mid), values=(pick_str, fix_str, name, f"{rar_lbl}{own_lbl}"))
        self._update_combo_summary()

    def _on_mem_left_click(self, event):
        row = self._mem_tree.identify_row(event.y)
        col = self._mem_tree.identify_column(event.x)
        if not row:
            return
        mid = int(row)
        if col == "#2":
            if mid in self._fixed_mems:
                self._fixed_mems.remove(mid)
            else:
                self._fixed_mems.add(mid)
                self._selected_mem_pool.add(mid)
        else:
            if mid in self._selected_mem_pool:
                self._selected_mem_pool.remove(mid)
                self._fixed_mems.discard(mid)
            else:
                self._selected_mem_pool.add(mid)
        self._refresh_mem_tree()

    def _on_mem_right_click(self, event):
        row = self._mem_tree.identify_row(event.y)
        if not row:
            return
        mid = int(row)
        if mid in self._fixed_mems:
            self._fixed_mems.remove(mid)
        else:
            self._fixed_mems.add(mid)
            self._selected_mem_pool.add(mid)
        self._refresh_mem_tree()

    # ── Combination count ──

    def _calc_plan_counts(self):
        team_size = int(self._team_size_var.get())
        mem_slots = int(self._mem_slots_var.get())
        top_n = max(1, int(self._stage1_top_var.get()))
        runs = max(1, int(self._runs_var.get()))
        mem_mode = MEM_MODE_LABEL_TO_KEY.get(self._mem_mode_var.get(), "two_stage")

        pool_c = [c for c in self._selected_pool if c not in self._fixed_chars]
        n_char = count_combinations(len(pool_c), len(self._fixed_chars), team_size)

        if mem_mode == "fixed" or mem_slots <= 0:
            n_mem = 1
            total_evals = n_char
        else:
            pool_m = [m for m in self._selected_mem_pool if m not in self._fixed_mems]
            target_m = min(mem_slots, len(self._fixed_mems) + len(pool_m))
            n_mem = count_combinations(len(pool_m), len(self._fixed_mems), target_m)
            if mem_mode == "brute_all":
                total_evals = n_char * n_mem
            else:
                eff_top = min(top_n, n_char)
                total_evals = n_char + (eff_top * n_mem if n_mem > 1 else 0)
        return n_char, n_mem, total_evals, total_evals * runs

    def _update_combo_summary(self):
        try:
            mem_mode = MEM_MODE_LABEL_TO_KEY.get(self._mem_mode_var.get(), "smart")
            if mem_mode == "smart":
                n_c = len(self._selected_pool)
                n_m = len(self._selected_mem_pool)
                mode_txt = "3 đội Co-op" if (self._mode_var.get() == "composite" and self._coop_3teams_var.get()) else "1 đội"
                self._summary_lbl.config(
                    text=f"Thông minh ({mode_txt}): {n_c} NV × {n_m} Memory + Đảo 6 ô vị trí"
                )
                return
            n_char, n_mem, total_evals, total_battles = self._calc_plan_counts()
        except Exception:
            return
        self._summary_lbl.config(
            text=f"Tổ hợp NV: {n_char:,}  |  Memory: {n_mem:,}  |  Tổng đánh giá: {total_evals:,} ({total_battles:,} trận)"
        )

    # ─────────────────── Execution ───────────────────

    def _collect_tab_memory_ids(self, mode: str) -> List[int]:
        if mode == "composite":
            tab = self.app.composite_tab
        elif mode == "tower":
            tab = self.app.tower_tab
        elif mode == "hard_story":
            tab = self.app.team_tab
        else:
            tab = self.app.tactical_tab
        try:
            mem_slots = tab._get_mem_slots()
            return [s["mid"] for s in mem_slots if s.get("mid") is not None]
        except Exception:
            return []

    def _effective_link_overrides(self, r: Dict[str, Any]) -> Dict[int, int]:
        """Combine explicit Optimize Link Lv overrides with Auto Link Lv boosts for Lv.1 chars."""
        ov: Dict[int, int] = dict(r.get("level_overrides") or {})
        if getattr(self, "_last_apply_link_lv", False) and self._last_link_lv > 1:
            cids = [c for c in (r.get("slots") or r.get("combo") or []) if c is not None]
            for cid in cids:
                if cid not in ov:
                    orig = self._last_orig_levels.get(cid)
                    if orig is not None and int(orig) < self._last_link_lv:
                        ov[cid] = self._last_link_lv
        return ov

    def _format_combo_names(
        self,
        combo: List[int],
        slots: Optional[List[Optional[int]]] = None,
        level_overrides: Optional[Dict[int, int]] = None,
    ) -> str:
        ov = level_overrides or {}
        def _lv_tag(cid: int) -> str:
            if cid not in ov:
                return ""
            lv = int(ov[cid])
            orig = self._last_orig_levels.get(cid)
            changed = (orig is not None and int(orig) != lv)
            if lv == 1:
                if _IS_EN:
                    return " [Keep Lv.1 ★]" if changed else " [Lv.1]"
                return " [Để Lv.1 ★]" if changed else " [Lv.1]"
            return f" [Link Lv.{lv} ★]" if changed else f" [Lv.{lv}]"

        if slots and len(slots) == 6:
            parts = []
            for i, cid in enumerate(slots):
                if cid is not None:
                    ch = self.app.data_loader.get_character_by_id(cid)
                    nm = self.app.format_char_name(ch) if ch else str(cid)
                    parts.append(f"[{SLOT_LABELS[i]}] {nm}{_lv_tag(cid)}")
            return " | ".join(parts)
        names = []
        for cid in combo:
            ch = self.app.data_loader.get_character_by_id(cid)
            nm = self.app.format_char_name(ch) if ch else str(cid)
            names.append(f"{nm}{_lv_tag(cid)}")
        return " | ".join(names)

    def _format_link_changes(self, level_overrides: Optional[Dict[int, int]]) -> str:
        if not level_overrides:
            return ""
        notes = []
        for cid, lv in level_overrides.items():
            orig = self._last_orig_levels.get(cid)
            if orig is not None and int(orig) != int(lv):
                ch = self.app.data_loader.get_character_by_id(cid)
                nm = self.app.format_char_name(ch) if ch else str(cid)
                if int(lv) == 1:
                    if _IS_EN:
                        notes.append(f"Remove {nm} to Lv.1 (was Lv.{orig})")
                    else:
                        notes.append(f"Rút {nm} về Lv.1 (đang Lv.{orig})")
                else:
                    if _IS_EN:
                        notes.append(f"Put {nm} into Link Lv.{lv} (was Lv.{orig})")
                    else:
                        notes.append(f"Bỏ {nm} vào Link Lv.{lv} (đang Lv.{orig})")
        return " | ".join(notes)

    def _format_mem_names(self, mem_ids: List[int]) -> str:
        if not mem_ids:
            return "(Không dùng)"
        names = []
        for mid in mem_ids:
            m = self.app.data_loader.get_memory(mid)
            names.append(getattr(m, "name", str(mid)) if m else str(mid))
        return " | ".join(names)

    def _start_brute_force(self):
        if self._running:
            return
        boss_label = self._boss_var.get()
        boss_info = dict(self._boss_map.get(boss_label) or {})
        if boss_info.get("mode") == "tower":
            tid = boss_info.get("tower_id")
            fl = max(1, min(int(boss_info.get("floor_count") or 550), int(self._tower_floor_var.get() or 1)))
            self._tower_floor_var.set(fl)
            fl_data = self.app.data_loader.get_simulation_floor(tid, fl) or {}
            boss_info["floor"] = fl
            boss_info["enemies"] = fl_data.get("enemies") or []
            boss_info["max_turns"] = int(fl_data.get("max_turn") or boss_info.get("max_turns") or 10)
        elif boss_info.get("mode") == "hard_story":
            st = self._hard_stage_map.get(self._hard_stage_var.get()) or {}
            boss_info["stage_code"] = st.get("stage_code", "")
            boss_info["enemies"] = st.get("enemies") or []
            boss_info["max_turns"] = int(st.get("max_turn") or 10)
        if not boss_info or not boss_info.get("enemies"):
            messagebox.showwarning("Chưa chọn Boss / Màn", "Vui lòng chọn Boss / Màn / Tầng Tháp hợp lệ.")
            return

        team_size = int(self._team_size_var.get())
        mem_slots = int(self._mem_slots_var.get())
        top_n = max(1, int(self._stage1_top_var.get()))
        runs = max(1, int(self._runs_var.get()))
        workers = max(1, int(self._workers_var.get()))
        mem_mode = MEM_MODE_LABEL_TO_KEY.get(self._mem_mode_var.get(), "two_stage")

        fixed_c = sorted(self._fixed_chars)
        pool_c = sorted(c for c in self._selected_pool if c not in self._fixed_chars)
        fixed_m = sorted(self._fixed_mems)
        pool_m = sorted(m for m in self._selected_mem_pool if m not in self._fixed_mems)

        n_char, n_mem, total_evals, total_battles = self._calc_plan_counts()
        global_vals = self.app.global_tab.get_values()
        panel = self.app._build_panel_config_from_gui(global_vals)
        link_lv = int(global_vals.get("character_level", 1))
        orig_levels = {cid: int(panel.character_levels.get(cid, link_lv)) for cid in (pool_c + fixed_c)}
        self._last_orig_levels = orig_levels
        self._last_link_lv = link_lv
        if self._apply_link_lv_var.get():
            for cid in (pool_c + fixed_c):
                cur_lv = panel.character_levels.get(cid, link_lv)
                if cur_lv < link_lv:
                    panel.character_levels[cid] = link_lv
        panel_dict = panel_to_dict(panel)
        mode = boss_info["mode"]
        fallback_mems = self._collect_tab_memory_ids(mode)

        self._running = True
        self._last_apply_link_lv = bool(self._apply_link_lv_var.get())
        self._stop_event.clear()
        self._start_ts = time.time()
        self._results = []
        self._coop_3team_results = []
        for item in self._res_tree.get_children():
            self._res_tree.delete(item)

        self._start_btn.config(state="disabled")
        self._stop_btn.config(state="normal")

        if mem_mode == "smart":
            if len(pool_c) + len(fixed_c) < team_size:
                self._running = False
                self._start_btn.config(state="normal")
                self._stop_btn.config(state="disabled")
                messagebox.showwarning("Chưa đủ nhân vật", f"Cần chọn ít nhất {team_size} nhân vật.")
                return
            smart_cfg = SmartSearchConfig(
                base_path=str(_BASE_PATH),
                user_data_dir=str(_USER_DATA),
                panel_dict=panel_dict,
                mode=mode,
                enemies=boss_info["enemies"],
                max_turns=int(boss_info.get("max_turns", 5)),
                pool_ids=pool_c,
                fixed_ids=fixed_c,
                team_size=team_size,
                memory_pool_ids=pool_m,
                memory_fixed_ids=fixed_m,
                memory_slots=mem_slots,
                fast_runs=4,
                final_runs=max(5, runs),
                beam_width=8,
                max_rounds=4,
                workers=workers,
                exhaustion_debuff=float(boss_info.get("exhaustion_debuff", 0.5)),
                is_endless=bool(boss_info.get("is_endless", True)),
                coop_3teams=(mode == "composite" and self._coop_3teams_var.get()),
                full_720_pos=True,
                enable_2swap=True,
                optimize_link_level=bool(self._opt_link_lv_var.get()),
                link_level=link_lv,
                orig_levels=orig_levels,
                early_stop_win_rate=(float(self._early_stop_wr_var.get()) if mode in ("tower", "hard_story") else 0.0),
            )
            self._progress.config(mode="indeterminate")
            self._progress.start(15)
            self._status_lbl.config(text=f"Đang chạy Tìm tối ưu thông minh với {workers} luồng CPU...")
            threading.Thread(target=self._smart_worker_thread, args=(smart_cfg,), daemon=True).start()
            return

        if n_char <= 0:
            self._running = False
            self._start_btn.config(state="normal")
            self._stop_btn.config(state="disabled")
            messagebox.showwarning("Chưa đủ nhân vật", f"Cần chọn ít nhất {team_size} nhân vật (và số cố định ≤ {team_size}).")
            return
        if mem_mode in ("two_stage", "brute_all") and mem_slots > 0 and n_mem <= 0:
            self._running = False
            self._start_btn.config(state="normal")
            self._stop_btn.config(state="disabled")
            messagebox.showwarning("Chưa đủ thẻ Memory", f"Hãy chọn thẻ Memory ở tab 'Thẻ Memory ứng viên' (số cố định ≤ {mem_slots}).")
            return
        if total_evals > 8000:
            ok = messagebox.askyesno(
                "Số tổ hợp rất lớn",
                f"Tổng số tổ hợp cần thử: {total_evals:,} ({total_battles:,} trận).\n"
                f"Quá trình này có thể mất nhiều thời gian (bạn có thể bấm Dừng bất cứ lúc nào).\n\n"
                f"Gợi ý: hãy chọn chế độ 'Tìm tối ưu thông minh' để chạy trên toàn bộ acc chỉ mất 1-3 phút.\n"
                f"Bạn vẫn muốn tiếp tục?",
            )
            if not ok:
                self._running = False
                self._start_btn.config(state="normal")
                self._stop_btn.config(state="disabled")
                return

        cfg = BruteForceConfig(
            base_path=str(_BASE_PATH),
            user_data_dir=str(_USER_DATA),
            panel_dict=panel_dict,
            mode=mode,
            enemies=boss_info["enemies"],
            max_turns=int(boss_info.get("max_turns", 5)),
            pool_ids=pool_c,
            fixed_ids=fixed_c,
            team_size=team_size,
            memory_ids=fallback_mems,
            runs_per_combo=runs,
            workers=workers,
            exhaustion_debuff=float(boss_info.get("exhaustion_debuff", 0.5)),
            is_endless=bool(boss_info.get("is_endless", True)),
            memory_mode=mem_mode,
            memory_pool_ids=pool_m,
            memory_fixed_ids=fixed_m,
            memory_slots=mem_slots,
            stage1_top_n=top_n,
        )

        self._progress.config(mode="determinate", value=0, maximum=max(1, total_evals))
        self._status_lbl.config(text=f"Đang khởi tạo {workers} luồng CPU cho {total_evals:,} tổ hợp...")

        threading.Thread(target=self._worker_thread, args=(cfg,), daemon=True).start()

    def _stop_brute_force(self):
        if self._running:
            self._stop_event.set()
            self._status_lbl.config(text="Đang dừng vét cạn...")

    def _smart_worker_thread(self, cfg: SmartSearchConfig):
        try:
            def on_st(phase: str, evals: int, best: Optional[Dict[str, Any]]):
                elapsed = time.time() - self._start_ts
                if best and cfg.mode in ("tower", "hard_story"):
                    best_txt = f"Thắng {best.get('win_rate', 0):.0f}% (Diệt {best.get('enemy_hp_pct', 0):.1f}% HP)"
                else:
                    best_txt = f"{best['mean']:,.0f}" if best else "-"
                msg = f"{phase}  |  Đã thử: {evals:,}  |  Tốt nhất: {best_txt}  |  {elapsed:.0f}s"
                self.after(0, lambda m=msg: self._status_lbl.config(text=m))

            res_pkg = run_smart_search(cfg, stop_check=self._stop_event.is_set, on_status=on_st)
            self.after(0, self._on_smart_finished_ui, res_pkg, None)
        except Exception as e:
            self.after(0, self._on_smart_finished_ui, None, str(e))

    def _on_smart_finished_ui(self, res_pkg: Optional[Dict[str, Any]], err: Optional[str]):
        self._progress.stop()
        self._progress.config(mode="determinate", value=100, maximum=100)
        if err or not res_pkg:
            self._on_finished_ui([], err or "Không có kết quả.")
            return
        if res_pkg.get("is_3team") and res_pkg.get("coop_teams"):
            self._running = False
            self._start_btn.config(state="normal")
            self._stop_btn.config(state="disabled")
            self._coop_3team_results = res_pkg["coop_teams"]
            self._results = res_pkg["coop_teams"]
            for item in self._res_tree.get_children():
                self._res_tree.delete(item)
            for idx, r in enumerate(self._coop_3team_results, start=1):
                team_str = self._format_combo_names(r["combo"], r.get("slots"), self._effective_link_overrides(r))
                mem_str = self._format_mem_names(r.get("memory_ids") or [])
                self._res_tree.insert(
                    "",
                    tk.END,
                    iid=str(idx - 1),
                    values=(
                        f"Team {idx}" if _IS_EN else f"Đội {idx}",
                        f"{r['mean']:,.0f}",
                        f"{r['min']:,.0f}",
                        f"{r['max']:,.0f}",
                        team_str,
                        mem_str,
                    ),
                )
            elapsed = time.time() - self._start_ts
            last_r = self._coop_3team_results[-1]
            total_mean = last_r.get("total_3team_mean", sum(r["mean"] for r in self._coop_3team_results))
            self._status_lbl.config(
                text=f"Hoàn tất tối ưu & tinh chỉnh chéo 3 đội Co-op sau {elapsed:.1f}s! Tổng sát thương TB cả 3 đội: {total_mean:,.0f}. "
                     f"(Bấm 'Áp dụng' để điền luôn cả 3 đội + 3 bộ Memory!)"
            )
            return
        self._on_finished_ui(res_pkg.get("results") or [], None)

    def _worker_thread(self, cfg: BruteForceConfig):
        try:
            def on_prog(done: int, total: int, best: Optional[Dict[str, Any]]):
                elapsed = max(0.01, time.time() - self._start_ts)
                rate = done / elapsed
                eta = (total - done) / rate if rate > 0 else 0
                best_txt = f"{best['mean']:,.0f}" if best else "-"
                msg = (
                    f"Đã thử {done:,}/{total:,} tổ hợp ({done * 100 / max(1, total):.1f}%)  |  "
                    f"Tốt nhất: {best_txt}  |  Còn lại ~{eta:.0f}s"
                )
                self.after(0, self._on_progress_ui, done, total, msg)

            results = run_brute_force(
                cfg,
                stop_check=self._stop_event.is_set,
                on_progress=on_prog,
                top_k=30,
            )
            self.after(0, self._on_finished_ui, results, None)
        except Exception as e:
            self.after(0, self._on_finished_ui, [], str(e))

    def _on_progress_ui(self, done: int, total: int, msg: str):
        self._progress.config(maximum=max(1, total), value=done)
        self._status_lbl.config(text=msg)

    def _on_finished_ui(self, results: List[Dict[str, Any]], err: Optional[str]):
        self._running = False
        self._start_btn.config(state="normal")
        self._stop_btn.config(state="disabled")

        if err:
            self._status_lbl.config(text=f"Lỗi: {err}")
            messagebox.showerror("Lỗi vét cạn", err)
            return

        self._results = results
        for item in self._res_tree.get_children():
            self._res_tree.delete(item)

        is_tower = (self._mode_var.get() in ("tower", "hard_story"))
        for idx, r in enumerate(results, start=1):
            team_str = self._format_combo_names(r["combo"], r.get("slots"), self._effective_link_overrides(r))
            mem_str = self._format_mem_names(r.get("memory_ids") or [])
            if is_tower:
                v1 = f"{r.get('win_rate', 0.0):.1f}%"
                v2 = f"{r.get('enemy_hp_pct', 0.0):.1f}%"
                v3 = f"{r['mean']:.2f}"
            else:
                v1 = f"{r['mean']:,.0f}"
                v2 = f"{r['min']:,.0f}"
                v3 = f"{r['max']:,.0f}"
            self._res_tree.insert(
                "",
                tk.END,
                iid=str(idx - 1),
                values=(idx, v1, v2, v3, team_str, mem_str),
            )

        elapsed = time.time() - self._start_ts
        stopped_note = " (đã dừng sớm)" if self._stop_event.is_set() else ""
        if results:
            if is_tower:
                top_r = results[0]
                self._status_lbl.config(
                    text=f"Hoàn tất{stopped_note} sau {elapsed:.1f}s! "
                         f"Tốt nhất: Thắng {top_r.get('win_rate', 0.0):.1f}% (Diệt TB {top_r.get('enemy_hp_pct', 0.0):.1f}% HP địch)."
                )
            else:
                self._status_lbl.config(
                    text=f"Hoàn tất{stopped_note} sau {elapsed:.1f}s! "
                         f"Tốt nhất đạt TB {results[0]['mean']:,.0f} sát thương."
                )
        else:
            self._status_lbl.config(text=f"Không có kết quả{stopped_note}.")

    # ─────────────────── Result Detail & Apply Selected Team + Memories ───────────────────

    def _on_result_select(self, _event=None):
        sel = self._res_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self._results):
            return
        r = self._results[idx]
        ov = self._effective_link_overrides(r)
        team_str = self._format_combo_names(r["combo"], r.get("slots"), ov)
        mem_str = self._format_mem_names(r.get("memory_ids") or [])
        link_note = self._format_link_changes(ov)
        if _IS_EN:
            extra_line = f"\nLink Level adjustments in-game: {link_note}" if link_note else ""
        else:
            extra_line = f"\nChỉnh Link Level trong game: {link_note}" if link_note else ""
        if self._mode_var.get() in ("tower", "hard_story"):
            txt = (
                f"Tỉ lệ thắng: {r.get('win_rate', 0.0):.1f}%  |  Diệt HP địch TB: {r.get('enemy_hp_pct', 0.0):.1f}%  |  Điểm: {r['mean']:.2f}\n"
                f"Đội hình: {team_str}\n"
                f"Thẻ Memory (6 ô): {mem_str}{extra_line}"
            )
        else:
            txt = (
                f"Sát thương TB: {r['mean']:,.0f}  (Min: {r['min']:,.0f} | Max: {r['max']:,.0f})\n"
                f"Đội hình: {team_str}\n"
                f"Thẻ Memory (6 ô): {mem_str}{extra_line}"
            )
        self._detail_text.configure(state="normal")
        self._detail_text.delete("1.0", tk.END)
        self._detail_text.insert(tk.END, txt)
        self._detail_text.configure(state="disabled")

    def _apply_selected_team(self):
        mode = self._mode_var.get()
        boss_info = self._boss_map.get(self._boss_var.get()) or {}

        if mode == "composite" and self._coop_3team_results:
            target_tab = self.app.composite_tab
            # Đồng bộ màn Co-op đang chọn
            snum = boss_info.get("season")
            if snum is not None and hasattr(target_tab, "_season_num_to_label") and snum in target_tab._season_num_to_label:
                target_tab._season_var.set(target_tab._season_num_to_label[snum])
                if hasattr(target_tab, "_on_season_change"):
                    target_tab._on_season_change()
            all_ov: Dict[int, int] = {}
            for t_idx, r in enumerate(self._coop_3team_results[:3]):
                all_ov.update(self._effective_link_overrides(r))
                target_tab._select_team(t_idx)
                slots_6 = r.get("slots") or (r["combo"] + [None] * (6 - len(r["combo"])))
                mems = r.get("memory_ids") or []
                for i, slot in enumerate(target_tab._get_char_slots()):
                    cid = slots_6[i] if i < len(slots_6) else None
                    slot["cid"] = cid
                    target_tab._update_slot_display(slot, cid)
                for i in range(len(target_tab._get_mem_slots())):
                    mid = mems[i] if i < len(mems) else None
                    if mid is not None:
                        target_tab._set_mem_slot(i, mid)
                    else:
                        target_tab._clear_mem_slot(i)
            target_tab._select_team(0)
            target_tab._refresh_team_list()
            self.app.notebook.select(target_tab)
            link_note = self._format_link_changes(all_ov)
            msg = (
                "Applied all 3 Teams (6 slots) + 3 Memory decks to the Co-op Tactic tab!"
                if _IS_EN else
                "Đã điền đầy đủ cả 3 Đội (đúng 6 ô vị trí) + 3 bộ 6 Thẻ Memory vào tab Co-op Tactic!"
            )
            if link_note:
                hdr = "★ Remember to adjust Link Level in-game to match:" if _IS_EN else "★ Lưu ý chỉnh Link Level trong game cho khớp:"
                msg += f"\n\n{hdr}\n{link_note}"
            messagebox.showinfo("Applied" if _IS_EN else "Đã áp dụng", msg)
            return

        sel = self._res_tree.selection()
        if not sel:
            messagebox.showinfo("Chưa chọn kết quả", "Hãy chọn 1 dòng trong bảng xếp hạng.")
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self._results):
            return
        r = self._results[idx]
        slots_6 = r.get("slots") or (r["combo"] + [None] * (6 - len(r["combo"])))
        mems: List[int] = r.get("memory_ids") or []

        if mode == "composite":
            target_tab = self.app.composite_tab
        elif mode == "tower":
            target_tab = self.app.tower_tab
        elif mode == "hard_story":
            target_tab = self.app.team_tab
        else:
            target_tab = self.app.tactical_tab

        # Đồng bộ Boss / Màn / Tầng sang tab đích
        if mode == "tactical":
            eid = boss_info.get("enemy_id")
            if eid is not None and hasattr(target_tab, "_on_enemy_select"):
                try:
                    target_tab._on_enemy_select(eid)
                except Exception:
                    pass
        elif mode == "composite":
            snum = boss_info.get("season")
            if snum is not None and hasattr(target_tab, "_season_num_to_label") and snum in target_tab._season_num_to_label:
                target_tab._season_var.set(target_tab._season_num_to_label[snum])
                if hasattr(target_tab, "_on_season_change"):
                    target_tab._on_season_change()
        elif mode == "tower":
            tid = boss_info.get("tower_id")
            fl = int(self._tower_floor_var.get() or 1)
            if tid is not None and hasattr(target_tab, "_tower_list"):
                for tw in target_tab._tower_list:
                    if int(tw.get("tower_id", -1)) == int(tid):
                        target_tab._var_tower.set(target_tab._tower_label(tw))
                        target_tab._on_tower_change()
                        break
            if hasattr(target_tab, "_var_floor"):
                target_tab._var_floor.set(fl)
                target_tab._on_floor_change()

        ov = self._effective_link_overrides(r)

        slots = target_tab._get_char_slots()
        for i, slot in enumerate(slots):
            cid = slots_6[i] if i < len(slots_6) else None
            slot["cid"] = cid
            target_tab._update_slot_display(slot, cid)

        mem_slots = target_tab._get_mem_slots()
        for i in range(len(mem_slots)):
            mid = mems[i] if i < len(mems) else None
            if mid is not None:
                target_tab._set_mem_slot(i, mid)
            else:
                target_tab._clear_mem_slot(i)

        target_tab._after_slot_changed()
        self.app.notebook.select(target_tab)
        if _IS_EN:
            tab_name = "Sim Tower" if mode == "tower" else ("Formation" if mode == "hard_story" else ("Co-op Tactic" if mode == "composite" else "Tactical Exercise"))
            msg = f"Applied optimized Team (6 slots) + 6 Memories to the {tab_name} tab!"
            hdr = "★ Remember to adjust Link Level in-game to match:"
        else:
            tab_name = "Tháp" if mode == "tower" else ("Đội hình" if mode == "hard_story" else ("Co-op Tactic" if mode == "composite" else "Diễn tập"))
            msg = f"Đã điền Đội hình (đúng 6 ô vị trí) + 6 Thẻ Memory tối ưu vào tab {tab_name}!"
            hdr = "★ Lưu ý chỉnh Link Level trong game cho khớp:"
        link_note = self._format_link_changes(ov)
        if link_note:
            msg += f"\n\n{hdr}\n{link_note}"
        messagebox.showinfo("Applied" if _IS_EN else "Đã áp dụng", msg)
