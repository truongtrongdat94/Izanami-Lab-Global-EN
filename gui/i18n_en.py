# -*- coding: utf-8 -*-
"""English UI localization layer for Izanami Lab (Johren Global)."""
from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Tuple

# Exact matches first (both Chinese upstream + Vietnamese custom UI -> English)
EXACT_MAP: Dict[str, str] = {
    # Window & Top bar
    "Izanami Lab — Johren Global (Tiếng Việt)": "Izanami Lab — Johren Global (English)",
    "🔄 Đồng bộ Johren (Chrome)": "🔄 Sync Johren (Chrome)",
    "🔄 Đồng bộ Erolabs PC": "🔄 Sync Erolabs PC",
    "▶ Đồng bộ Johren (Chrome)": "▶ Sync Johren (Chrome)",
    "▶ Đồng bộ Erolabs PC": "▶ Sync Erolabs PC",
    "Nâng cao ▾": "Advanced ▾",
    "Đồng bộ dữ liệu game (Johren / Erolabs PC)": "Sync Game Account (Johren / Erolabs PC)",
    "Giao diện:": "Theme:",
    "Tài khoản:": "Account:",
    "Quản lý TK": "Accounts",
    "Tối": "Dark",
    "Sáng": "Light",
    "Theo hệ thống": "System",
    "深色": "Dark",
    "浅色": "Light",
    "跟随系统": "System",
    "主号": "Main",
    "账号管理": "Accounts",
    # Main Notebook Tabs
    "Tham số chung": "Global Params",
    "Nhân vật": "Characters",
    "Mộc nhân": "Custom Dummy",
    "Đội hình": "Team Battle",
    "Mô phỏng Crit": "Step Crit",
    "Diễn tập": "Tactical Exercise",
    "Circle": "Circle Battle",
    "Tháp": "Sim Tower",
    "Co-op Tactic": "Co-op Tactic",
    "Vét cạn tối ưu": "Auto Optimizer",
    # Global params tab (CN)
    "游戏数据": "Account Data",
    "从游戏导入（自动填写学园/装备/角色/模块/词条）": "Import from game (auto-fill School / Gear / Chars / Modules / Traits)",
    "从游戏导入…": "Import Game Data...",
    "尚未导入过游戏数据": "No game data imported yet",
    "角色等级": "Character Level (Link Level)",
    "等级设置": "Level Settings",
    "角色等级:": "Character Level:",
    "学园等级": "School Levels (Actuator)",
    "类型等级": "Branch Levels",
    "装备数值 (按角色类型填写 HP/ATK/DEF 总值)": "Equipment Stats (Total HP / ATK / DEF by Type)",
    "装备加成 (同类型所有装备总加成)": "Total Equipment Bonus by Type",
    "类型": "Type",
    "HP加成": "HP Bonus",
    "ATK加成": "ATK Bonus",
    "DEF加成": "DEF Bonus",
    "角色默认参数 (一键套用至所有角色)": "Default Character Params (for non-overridden chars)",
    "通用角色设置": "Default Character Settings",
    "稀有度:": "Rarity:",
    "好感度:": "Affection:",
    "技能等级:": "Skill Level:",
    "模块Tier/等级:": "Module Tier / Lv:",
    "等级": "Level",
    "攻击": "ATK",
    "防御": "DEF",
    "模块词条 (每角色共9槽，分3组对应3个模块，同组不可复选相同类型):": "Module Traits (3 groups x 3 slots, no duplicate type per group):",
    "模块1 (HP)": "Module 1 (HP)",
    "模块2 (攻击)": "Module 2 (ATK)",
    "模块3 (防御)": "Module 3 (DEF)",
    "战斗设置": "Battle Settings",
    "模拟参数": "Simulation Params",
    "默认模拟场数:": "Default Runs:",
    "最大回合数:": "Max Turns:",
    "RDPS统计:": "RDPS Stats:",
    "开启": "On",
    "关闭": "Off",
    "保存全局设置": "Save Global Settings",
    "重置全局设置": "Reset Defaults",
    # Character & Memory tab
    "角色参数": "Characters",
    "回忆图鉴": "Memory Dex",
    "搜索:": "Search:",
    "Tìm:": "Search:",
    "属性:": "Element:",
    "类型:": "Type:",
    "全部": "All",
    "仅收藏": "Favorites",
    "仅已覆盖": "Overridden",
    "单独配置此角色": "Enable custom config for this character",
    "保存角色配置": "Save Character",
    "重置此角色": "Reset Character",
    "重置所有角色": "Reset All Characters",
    "属性预览": "Final Combat Stats",
    "技能列表": "Skills",
    # Battle tabs (CN & VI)
    "己方编队": "Ally Formation",
    "敌方编队": "Enemy Formation",
    "己方回忆卡": "Ally Memories",
    "敌方回忆卡": "Enemy Memories",
    "回忆卡": "Memories",
    "=== Đội hình ta ===": "=== Ally Team ===",
    "=== Thẻ Memory phe ta ===": "=== Ally Memories ===",
    "清空编队": "Clear Team",
    "清空回忆": "Clear Memories",
    "保存预设": "Save Preset",
    "加载预设": "Load Preset",
    "删除预设": "Delete Preset",
    "Lưu": "Save",
    "Tải": "Load",
    "Xóa": "Delete",
    "开始模拟": "▶ Run Simulation",
    "开始批量模拟": "▶ Run Simulation",
    "开始战斗": "▶ Start Battle",
    "▶ Chạy mô phỏng": "▶ Run Simulation",
    "Chạy 1 trận + Log": "Run 1 + Log",
    "查看战斗日志": "View Battle Log",
    "单场日志": "Single Battle Log",
    "模拟场数:": "Runs:",
    "模拟次数:": "Runs:",
    "Số trận:": "Runs:",
    "选择敌方": "Select Boss",
    "敌方详情": "Boss Details",
    "智能优化": "Auto Optimize",
    "队伍管理": "3-Team Manager",
    "队伍1": "Team 1",
    "队伍2": "Team 2",
    "队伍3": "Team 3",
    "上移": "Up",
    "下移": "Down",
    "清空当前队": "Clear Current",
    "清空全部队伍": "Clear All 3 Teams",
    "赛季:": "Season / Stage:",
    "Kết quả mô phỏng": "Simulation Results",
    "Hoàn tất!": "Done!",
    # Auto Optimizer (Brute Force) tab (VI -> EN)
    "Thiết lập vét cạn (tự thử toàn bộ tổ hợp Nhân vật & Thẻ Memory)": "Optimizer Setup (Auto-Search Characters, Positions, Memories & Link Level)",
    "Chế độ:": "Mode:",
    "Diễn tập (Tactical)": "Tactical Exercise",
    "Co-op Tactic": "Co-op Tactic",
    "Tháp mô phỏng (Tower)": "Sim Tower",
    "Cốt truyện Hard": "Hard Story",
    "Boss / Màn:": "Boss / Stage:",
    "Tầng:": "Floor:",
    "Màn:": "Stage:",
    "Cách vét Memory:": "Search Mode:",
    "Số NV:": "Team Size:",
    "Số Memory:": "Memories:",
    "Top đội (Pha 1):": "Top Teams (P1):",
    "Số trận / tổ hợp:": "Runs / Combo:",
    "CPU:": "CPUs:",
    "Tự áp Link Level cho NV Lv 1": "Auto Link Lv for Lv.1",
    "Tối ưu Link Lv (Lv.1/Link)": "Optimize Link Lv (Lv.1/Link)",
    "Dừng khi thắng ≥": "Stop at Win ≥",
    "Co-op: tìm đủ 3 đội": "Co-op: Find 3 Teams",
    "Nhân vật ứng viên": "Candidate Characters",
    "Thẻ Memory ứng viên": "Candidate Memories",
    "(Click: Chọn | Click phải: Cố định ★)": "(Click: Pick | Right-Click: Lock ★)",
    "Chọn NV đã có": "Owned Chars",
    "Chọn hết": "Select All",
    "Bỏ chọn": "Clear",
    "Cố định ★": "Lock ★",
    "Memory đã có": "Owned Memories",
    "Chọn LR+UR": "Select LR+UR",
    "Chọn": "Pick",
    "Cố định": "Lock",
    "Lv / Hiếm": "Lv / Rarity",
    "Thẻ Memory": "Memory Card",
    "Độ hiếm": "Rarity",
    "Xếp hạng đội hình & Memory tối ưu (Sát thương TB cao nhất)": "Optimized Team & Memory Rankings",
    "▶ Bắt đầu vét cạn": "▶ Start Optimization",
    "■ Dừng": "■ Stop",
    "Áp dụng Đội & Memory vào tab Diễn tập": "Apply Team & Memories to Tactical Tab",
    "Áp dụng Đội & Memory vào tab Co-op Tactic": "Apply Team & Memories to Co-op Tab",
    "Áp dụng Đội & Memory vào tab Tháp": "Apply Team & Memories to Tower Tab",
    "Áp dụng Đội & Memory vào tab Đội hình": "Apply Team & Memories to Team Tab",
    "Sát thương TB": "Avg Damage",
    "Tỉ lệ thắng": "Win Rate",
    "Diệt HP TB": "Avg Enemy HP%",
    "Điểm tối ưu": "Opt Score",
    "Đội hình": "Formation",
    "Bộ thẻ Memory": "Memory Deck",
    "Chi tiết dòng đang chọn (Đầy đủ 6 ô vị trí & 6 Thẻ Memory)": "Selected Row Details (Full 6 Slots & 6 Memories)",
    "Sẵn sàng. Chọn Nhân vật + Thẻ Memory rồi bấm '▶ Bắt đầu vét cạn'.": "Ready. Select Characters + Memories and click '▶ Start Optimization'.",
    # Result table headers
    "角色": "Character",
    "造成伤害": "Damage Dealt",
    "受到伤害": "Damage Taken",
    "提供回复": "Healing",
    "存活率": "Survival",
    "Tỉ lệ sống": "Survival",
    "行动次数": "Actions",
    "我方角色明细": "Ally Details",
    "敌方角色明细": "Enemy Details",
    "合计": "Totals",
    "输出占比": "DMG %",
    "来源": "Source",
    "基础伤害": "Base DMG",
    "增益贡献": "Buff Contrib",
    "总RDPS": "Total RDPS",
    "确定": "OK",
    "取消": "Cancel",
    "应用": "Apply",
    "关闭": "Close",
    "刷新": "Refresh",
    "导出": "Export",
    "导入": "Import",
    "删除": "Delete",
    "保存": "Save",
    "重置": "Reset",
    "复制": "Copy",
    "清空": "Clear",
}

# Ordered longest-first substring replacements (CN + VI -> EN)
SUBSTR_MAP: List[Tuple[str, str]] = [
    # Vietnamese Optimizer / Status / Dialog phrases
    ("Đang chạy Tìm tối ưu thông minh với ", "Running Smart Optimizer with "),
    (" luồng CPU...", " CPU threads..."),
    ("Bước 1/4: Sàng lọc đội khởi đầu...", "Phase 1/4: Screening initial teams..."),
    ("Bước 1/4: Sàng lọc ", "Phase 1/4: Screening "),
    (" đội khởi đầu (", " initial teams ("),
    ("Bước 2/4 (Vòng ", "Phase 2/4 (Round "),
    ("): Thử thay NV + tự khớp Memory (", "): Testing char swaps + auto Memory ("),
    ("): Tối ưu NV + Memory...", "): Optimizing chars + Memories..."),
    ("): Tối ưu thẻ Memory...", "): Optimizing Memories..."),
    ("Bước 2B: Thử cặp Combo 2 nhân vật (", "Phase 2B: Testing 2-char synergy pairs ("),
    ("Bước 2B: Đang thử cặp Combo 2 NV...", "Phase 2B: Testing 2-char combos..."),
    ("Bước 3/4: Vét sạch ", "Phase 3/4: Sweeping all "),
    (" vị trí 6 ô (vòng 1 nhanh)...", " 6-slot formations (fast pass)..."),
    ("Bước 3/4: Đang vét 720 vị trí...", "Phase 3/4: Sweeping 720 positions..."),
    ("Bước 3/4: Kiểm chứng Top ", "Phase 3/4: Verifying Top "),
    (" vị trí tốt nhất (", " best positions ("),
    ("Bước 3/4: Chốt vị trí tối ưu...", "Phase 3/4: Finalizing best position..."),
    ("Bước 3B: Chốt Memory theo vị trí mới...", "Phase 3B: Re-tuning Memories for new position..."),
    ("Bước 3C: Tối ưu Link Level (", "Phase 3C: Tuning Link Level ("),
    ("Bước 3C: Thử Lv.1 vs Link ", "Phase 3C: Testing Lv.1 vs Link "),
    ("Bước 4/4: Kiểm chứng ", "Phase 4/4: Verifying "),
    (" trận cho Top ", " runs for Top "),
    (" đội KHÁC NHAU...", " DISTINCT teams..."),
    (" trận/đội...", " runs/team..."),
    ("Đạt ≥", "Reached ≥"),
    ("% thắng! Kiểm chứng nhanh ", "% win rate! Fast-verifying "),
    (" trận để dừng sớm...", " runs for early stop..."),
    ("Kiểm chứng dừng sớm (", "Early-stop verification ("),
    ("[Tinh chỉnh 3 đội]", "[3-Team Refine]"),
    ("Bước 5A: Thử cả 6 thứ tự ra sân của 3 đội...", "Phase 5A: Testing all 6 team orders..."),
    ("Bước 5A: Thử 6 thứ tự ra sân...", "Phase 5A: Testing 6 team orders..."),
    ("Bước 5B (Lượt ", "Phase 5B (Pass "),
    ("): Đổi chéo nhân vật giữa 3 đội (", "): Cross-swapping chars across 3 teams ("),
    ("): Đổi chéo Đội 1↔2↔3...", "): Cross-swapping Teams 1↔2↔3..."),
    ("Bước 5C: Tối ưu ngược Đội ", "Phase 5C: Reverse re-optimizing Team "),
    (" theo tổng 3 đội (", " for 3-team total ("),
    ("Bước 5D: Kiểm chứng cuối ", "Phase 5D: Final verification ("),
    (" trận cho tổng cả 3 đội...", " runs for 3-team total)..."),
    ("Bước 5D: Chốt tổng 3 đội (", "Phase 5D: Finalizing 3-team total ("),
    ("Đã thử:", "Tested:"),
    ("Tốt nhất:", "Best:"),
    ("Thắng ", "Win "),
    ("(Diệt ", "(Enemy HP -"),
    ("Diệt HP địch TB:", "Avg Enemy HP Lost:"),
    ("Tỉ lệ thắng:", "Win Rate:"),
    ("Sát thương TB:", "Avg Damage:"),
    ("Đội hình:", "Formation:"),
    ("Thẻ Memory (6 ô):", "Memories (6 slots):"),
    ("Chỉnh Link Level trong game:", "In-game Link Level adjustments:"),
    ("Rút ", "Remove "),
    (" về Lv.1 (đang ", " to Lv.1 (currently "),
    ("Bỏ ", "Put "),
    (" vào Link ", " into Link "),
    (" [Để Lv.1 ★]", " [Set Lv.1 ★]"),
    (" [Link ", " [Link "),
    ("Hoàn tất tối ưu & tinh chỉnh chéo 3 đội Co-op sau ", "Finished 3-team Co-op optimization in "),
    ("Tổng sát thương TB cả 3 đội:", "Total 3-Team Avg Damage:"),
    ("(Bấm 'Áp dụng' để điền luôn cả 3 đội + 3 bộ Memory!)", "(Click 'Apply' to fill all 3 teams + 3 Memory decks!)"),
    ("Hoàn tất", "Completed"),
    (" (đã dừng sớm)", " (stopped early)"),
    (" sau ", " in "),
    ("Tốt nhất đạt TB ", "Best Avg "),
    (" sát thương.", " damage."),
    ("Thông minh (3 đội Co-op):", "Smart (3-Team Co-op):"),
    ("Thông minh (1 đội):", "Smart (1 Team):"),
    (" + Đảo 6 ô vị trí", " + 6-Slot Positions"),
    ("NV × ", "Chars × "),
    ("tổ hợp)", "combos)"),
    ("cách)", "ways)"),
    ("trận)", "runs)"),
    ("trận", "runs"),
    ("giây", "s"),
    ("Đội ", "Team "),
    ("Tầng ", "Floor "),
    ("Chương ", "Chapter "),
    ("Mùa ", "Season "),
    ("Tháp Tổng hợp (Mọi hệ)", "Main Tower (All Elements)"),
    ("Tháp Hệ ", "Element Tower: "),
    ("Đang dừng vét cạn...", "Stopping optimization..."),
    ("Đã áp dụng", "Applied"),
    ("Đã điền đầy đủ cả 3 Đội (đúng 6 ô vị trí) + 3 bộ 6 Thẻ Memory vào tab Co-op Tactic!", "Applied all 3 Teams (6 slots) + 3 Memory decks to the Co-op Tactic tab!"),
    ("Đã điền Đội hình (đúng 6 ô vị trí) + 6 Thẻ Memory tối ưu vào tab ", "Applied optimized Team (6 slots) + 6 Memories to the "),
    ("★ Lưu ý chỉnh Link Level trong game cho khớp:", "★ Remember to adjust Link Level in-game to match:"),
    ("Trái-T", "Front-L"),
    ("Giữa-T", "Front-C"),
    ("Phải-T", "Front-R"),
    ("Trái-S", "Back-L"),
    ("Giữa-S", "Back-C"),
    ("Phải-S", "Back-R"),
    ("Trái trước", "Front Left"),
    ("Giữa trước", "Front Center"),
    ("Phải trước", "Front Right"),
    ("Trái sau", "Back Left"),
    ("Giữa sau", "Back Center"),
    ("Phải sau", "Back Right"),
    ("Đội mẫu (Lưu / Tải Đội + Tháp/Tầng + Memory)", "Presets (Save / Load Team + Floor + Memories)"),
    ("Xuất log trận (từ kết quả chạy nhiều trận)", "Export Battle Log (from batch results)"),
    ("Chọn từ lần chạy gần nhất:", "Pick from last run:"),
    ("Xuất log trận này", "Export This Log"),
    ("Xuất các trận thắng", "Export Wins"),
    ("Xuất các trận thua", "Export Losses"),
    ("【Ghi chú kỹ năng】", "[Skill Notes]"),
    # Chinese upstream battle reports & tables -> English
    ("バトルシミュレート - 総合シミュレート", "Sim Tower - Main Tower"),
    ("战术演习结果", "Tactical Exercise Results"),
    ("复合战术演习结果", "Co-op Tactic Results"),
    ("模拟场数:", "Simulations:"),
    ("模拟回合:", "Turns:"),
    ("平均清除阶段数:", "Avg Stages Cleared:"),
    ("最高清除阶段数:", "Max Stages Cleared:"),
    ("平均回合数:", "Avg Turns:"),
    ("平均Lượt:", "Avg Turns:"),
    ("平均回合:", "Avg Turns:"),
    ("败北:", "Defeats:"),
    ("超时:", "Timeouts:"),
    ("胜率:", "Win Rate:"),
    ("胜:", "Wins:"),
    ("负:", "Losses:"),
    ("失败:", "Losses:"),
    ("效率:", "Speed:"),
    ("场/秒", "runs/s"),
    ("耗时", "Elapsed"),
    ("秒", "s"),
    ("【计分统计", "[Score Summary"),
    ("场均得分:", "Avg Score:"),
    ("得分分布:", "Score Distribution:"),
    ("最高分:", "Max Score:"),
    ("最低分:", "Min Score:"),
    ("第25百分位", "25th percentile"),
    ("第75百分位", "75th percentile"),
    ("标准差:", "Std Dev:"),
    ("每日5次取最高", "Best of 5 daily runs"),
    ("得分明细（场均）:", "Score Breakdown (Avg):"),
    ("对敌方造成伤害:", "Damage to Enemies:"),
    ("敌方受到回复:", "Enemy Healing:"),
    ("【我方合计（场均）】", "[Ally Totals (Avg)]"),
    ("【敌方合计（场均）】", "[Enemy Totals (Avg)]"),
    ("【RDPS验证", "[RDPS Check"),
    ("对敌方总伤害:", "Total Enemy Damage:"),
    ("角色RDPS合计:", "Character RDPS Total:"),
    ("记忆卡RDPS合计:", "Memory RDPS Total:"),
    ("差异:", "Diff:"),
    ("【备注信息】", "[Notes]"),
    ("── 特殊值日志导出 ──", "-- Notable Battle Log Exports --"),
    ("（点击下方按钮导出对应战斗日志）", "(Click buttons below to export battle logs)"),
    ("我方角色明细", "Ally Details"),
    ("敌方角色明细", "Enemy Details"),
    ("合计", "Totals"),
    ("场均", "Avg"),
    ("第", "Floor "),
    ("层", ""),
    ("未使用AS2", "did not use AS2"),
    ("其中", "In "),
    ("阵亡", "Dead"),
    ("存活", "Alive"),
    ("回合", "Turns"),
    ("场", " runs"),
    # Auto Optimizer report (upstream)
    ("自动优化", "Auto Optimize"),
    ("均值（稳定）", "Mean (Stable)"),
    ("预算", "Budget"),
    ("实际", "Actual"),
    ("用时", "Time"),
    ("进程", "Workers"),
    ("空间", "Space"),
    ("站位", "Positions"),
    ("回忆", "Memories"),
    ("冠军", "Champion"),
    ("与当前阵容对比", "vs Current Team"),
    ("当前", "Current"),
    ("提升", "Gain"),
    ("候选排行", "Top Candidates"),
    ("应用最优站位", "Apply Best Formation"),
    ("点击", "Click"),
    ("提示：", "Tip: "),
    # Johren Sync dialog (VI -> EN)
    ("Đồng bộ tài khoản Johren Global (Chrome)", "Sync Johren Global Account (Chrome)"),
    ("Bắt đầu đồng bộ ngay", "Start Sync Now"),
    ("Đồng bộ thành công", "Sync Successful"),
    ("Chưa đồng bộ", "Not synced"),
    ("Đã đồng bộ", "Synced"),
]

_HAS_NON_ASCII_UI = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\u00c0-\u024f\u1e00-\u1eff]")


def translate_text(text: str) -> str:
    if not text or not isinstance(text, str):
        return text
    if not _HAS_NON_ASCII_UI.search(text):
        return text
    stripped = text.strip()
    if stripped in EXACT_MAP:
        return text.replace(stripped, EXACT_MAP[stripped], 1)
    out = text
    for src, dst in SUBSTR_MAP:
        if src in out:
            out = out.replace(src, dst)
    return out


def localize_widget_tree(widget: tk.Misc) -> None:
    """Recursively translate static widget labels, notebook tabs, treeview headings, and window titles to English."""
    try:
        # 1. Standard text widgets (skip ones driven by textvariable)
        if isinstance(widget, (tk.Label, ttk.Label, tk.Button, ttk.Button,
                               tk.Checkbutton, ttk.Checkbutton,
                               tk.Radiobutton, ttk.Radiobutton,
                               tk.LabelFrame, ttk.LabelFrame)):
            has_tv = False
            try:
                has_tv = bool(widget.cget("textvariable"))
            except Exception:
                has_tv = False
            if not has_tv:
                try:
                    cur = str(widget.cget("text"))
                    new = translate_text(cur)
                    if new != cur:
                        widget.configure(text=new)
                except Exception:
                    pass
        # 2. Notebook tab titles
        elif isinstance(widget, ttk.Notebook):
            try:
                for tab_id in widget.tabs():
                    cur = str(widget.tab(tab_id, "text"))
                    new = translate_text(cur)
                    if new != cur:
                        widget.tab(tab_id, text=new)
            except Exception:
                pass
        # 3. Treeview headings
        elif isinstance(widget, ttk.Treeview):
            try:
                cols = list(widget["columns"] or [])
                for col in ("#0", *cols):
                    try:
                        h = widget.heading(col)
                        cur = str(h.get("text", ""))
                        new = translate_text(cur)
                        if new != cur:
                            widget.heading(col, text=new)
                    except Exception:
                        pass
            except Exception:
                pass
        # 4. Toplevel window title
        elif isinstance(widget, tk.Toplevel):
            try:
                cur = widget.title()
                new = translate_text(cur)
                if new != cur:
                    widget.title(new)
            except Exception:
                pass
    except Exception:
        pass

    try:
        for child in widget.winfo_children():
            localize_widget_tree(child)
    except Exception:
        pass


_EN_HOOKS_INSTALLED = False


def install_global_en_hooks() -> None:
    """Install safe global hooks on StringVar.set, Text.insert, and messagebox so dynamic UI text is English."""
    global _EN_HOOKS_INSTALLED
    if _EN_HOOKS_INSTALLED:
        return
    _EN_HOOKS_INSTALLED = True

    from tkinter import messagebox

    _SKIP_EXACT = {"深色", "浅色", "跟随系统", "主号", "必选", "候选", "排除", "Tối", "Sáng", "Theo hệ thống"}

    # 1. Hook tk.StringVar.set
    _orig_sv_set = tk.StringVar.set

    def _en_sv_set(self, value):
        if isinstance(value, str) and value not in _SKIP_EXACT and _HAS_NON_ASCII_UI.search(value):
            value = translate_text(value)
        return _orig_sv_set(self, value)

    tk.StringVar.set = _en_sv_set  # type: ignore[assignment]

    # 2. Hook tk.Text.insert so battle reports / logs / detail boxes translate cleanly
    _orig_text_insert = tk.Text.insert

    def _en_text_insert(self, index, chars, *args):
        if isinstance(chars, str) and _HAS_NON_ASCII_UI.search(chars):
            chars = translate_text(chars)
        return _orig_text_insert(self, index, chars, *args)

    tk.Text.insert = _en_text_insert  # type: ignore[assignment]

    # 2b. Hook Widget.configure/config for dynamic label/button text updates
    _orig_misc_cfg = tk.Misc.configure

    def _en_misc_cfg(self, cnf=None, **kw):
        if "text" in kw and isinstance(kw["text"], str) and _HAS_NON_ASCII_UI.search(kw["text"]):
            kw["text"] = translate_text(kw["text"])
        if isinstance(cnf, dict) and "text" in cnf and isinstance(cnf["text"], str) and _HAS_NON_ASCII_UI.search(cnf["text"]):
            cnf = dict(cnf)
            cnf["text"] = translate_text(cnf["text"])
        return _orig_misc_cfg(self, cnf, **kw)

    tk.Misc.configure = _en_misc_cfg  # type: ignore[assignment]
    tk.Misc.config = _en_misc_cfg  # type: ignore[assignment]

    # 3. Hook messagebox popups
    for fn_name in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel", "askyesnocancel"):
        orig = getattr(messagebox, fn_name, None)
        if orig is None:
            continue

        def _make_wrapper(fn):
            def _wrapped(title=None, message=None, **options):
                if isinstance(title, str):
                    title = translate_text(title)
                if isinstance(message, str):
                    message = translate_text(message)
                return fn(title, message, **options)
            return _wrapped

        setattr(messagebox, fn_name, _make_wrapper(orig))
