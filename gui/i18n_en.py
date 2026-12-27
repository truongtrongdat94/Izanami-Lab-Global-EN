# -*- coding: utf-8 -*-
"""Comprehensive English UI localization layer for Izanami Lab (Global Edition)."""
from __future__ import annotations

import os
import re
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Tuple

# Exact matches first (highest priority; CN + JP UI + VI -> EN)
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
    # Global params tab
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
    "物理": "Physical",
    "敏捷": "Agility",
    "物理": "Physical",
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
    "角色列表": "Character List",
    "回忆图鉴": "Memory Dex",
    "搜索:": "Search:",
    "Tìm:": "Search:",
    "属性:": "Element:",
    "副属性:": "Sub-Element:",
    "类型:": "Type:",
    "定位:": "Role:",
    "位置:": "Position:",
    "名称:": "Name:",
    "备注:": "Notes:",
    "全部": "All",
    "无": "None",
    "混合": "Mixed",
    "风": "Wind",
    "火": "Fire",
    "水": "Water",
    "土": "Earth",
    "光": "Light",
    "暗": "Dark",
    "仅收藏": "Favorites",
    "仅已覆盖": "Overridden",
    "Chỉ hiện NV đã có trong acc": "Owned Characters Only",
    "单独配置此角色": "Enable custom config for this character",
    "保存角色配置": "Save Character",
    "重置此角色": "Reset Character",
    "重置选中角色": "Reset Selected",
    "重置所有角色": "Reset All Characters",
    "全部应用全局": "Apply Global to All",
    "全部重置": "Reset All",
    "属性预览": "Final Combat Stats",
    "技能列表": "Skills",
    "选择左侧角色查看/编辑参数": "Select a character on the left to view/edit parameters",
    "选择左侧回忆卡查看卡面与效果": "Select a Memory Card on the left to view artwork & effects",
    "列表": "List",
    "头像": "Grid",
    # Custom Dummy tab
    "自定义木桩管理": "Custom Dummy Manager",
    "已注册木桩": "Registered Dummies",
    "木桩属性编辑": "Dummy Stat Editor",
    "基础属性": "Base Stats",
    "预设:": "Preset:",
    "应用预设": "Apply Preset",
    "注册/更新木桩": "Save / Update Dummy",
    "等级(仅记录):": "Level (display):",
    "攻击力:": "ATK:",
    "防御力:": "DEF:",
    "速度:": "SPD:",
    "暴击率:": "Crit Rate:",
    "暴击伤害:": "Crit DMG:",
    "有利加成:": "Adv DMG:",
    "EP上限:": "Max EP:",
    "初始EP:": "Start EP:",
    "永久盾类型:": "Perm Shield Type:",
    "永久盾值:": "Perm Shield Value:",
    "复活次数:": "Revives:",
    "不复活": "No Revive",
    "首次倍率:": "1st Revive Mult:",
    "每次增量:": "Per-Revive Step:",
    "复活倍率预览:": "Revive Mult Preview:",
    "AS技能 (0~4个)": "AS Skills (0-4)",
    "PS技能 (0~4个)": "PS Skills (0-4)",
    "+ 添加AS技能": "+ Add AS Skill",
    "+ 添加PS技能": "+ Add PS Skill",
    "追加技能ID:": "Extra Skill ID:",
    "编辑": "Edit",
    "空白木桩": "Blank Dummy",
    "说明：暴击伤害填倍率（1.5=无额外）；有利加成填额外值（0.255=3条彩S=克制1.505）；EP上限0=按EX技能自动推断": "Note: Crit DMG is multiplier (1.5 = base); Adv DMG is bonus (0.255 = 3 rainbow S); Max EP 0 = auto from EX skill.",
    # Step Crit tab
    "模式选择": "Mode",
    "预填序列模式": "Preset Sequence Mode",
    "交互式模式": "Interactive Mode",
    "预设选择": "Select Preset",
    "编队与战斗": "Team Battle",
    "战术演习": "Tactical Exercise",
    "对抗压制战": "Circle Battle",
    "复合战术演习": "Co-op Tactic",
    "对抗压制战敌方": "Circle Battle Enemies",
    "刷新列表": "Refresh List",
    "未加载预设（将使用「编队与战斗」标签页的配置）": "No preset loaded (uses Team Battle tab config)",
    "暴击序列（C=暴击, N=不暴击, 空格/逗号分隔可选）": "Crit Sequence (C=Crit, N=Non-Crit, space/comma optional)",
    "示例: CNNCCN 或 C,N,N,C,C,N  序列用完后回退随机": "Example: CNNCCN or C,N,N,C,C,N (falls back to RNG after end)",
    "随机种子（序列用完后的回退随机用）": "Random Seed (fallback RNG after sequence ends)",
    "随机": "Random",
    "交互式控制": "Interactive Controls",
    "预填序列:": "Prefill Seq:",
    "(自动应用到指定步骤后切换交互)": "(auto-runs until end, then switches to interactive)",
    "等待开始...": "Waiting to start...",
    "★ 暴击 (C)": "★ Crit (C)",
    "· 不暴击 (N)": "· Non-Crit (N)",
    "↩ 回退": "↩ Undo",
    "停止": "Stop",
    "保存序列": "Save Seq",
    "加载序列": "Load Seq",
    "删除序列": "Delete Seq",
    "导出命令台": "Export Console",
    "分支决策": "Branch Decisions",
    "分支预填:": "Branch Prefill:",
    "(block_id逗号分隔, 如 1,2,5,6)": "(comma-separated block_ids, e.g. 1,2,5,6)",
    "等待分支决策点...": "Waiting for branch point...",
    "生成报告": "Generate Report",
    # Battle / Formation / Tactical / Circle / Tower / Co-op tabs
    "=== 己方编队 ===": "=== Ally Formation ===",
    "=== 敌方编队 ===": "=== Enemy Formation ===",
    "=== 回忆卡 ===": "=== Memory Cards ===",
    "=== 己方回忆卡 ===": "=== Ally Memories ===",
    "=== 敌方回忆卡 ===": "=== Enemy Memories ===",
    "=== Đội hình ta ===": "=== Ally Formation ===",
    "=== Thẻ Memory phe ta ===": "=== Ally Memories ===",
    "=== 战术演习 - 敌方选择 ===": "=== Tactical Exercise - Boss Select ===",
    "=== 对抗压制战 ===": "=== Circle Battle ===",
    "=== 复合战术演习 ===": "=== Co-op Tactic ===",
    "=== バトルシミュレート（爬塔） ===": "=== Simulation Tower ===",
    "=== バトルシミュレート (爬塔) ===": "=== Simulation Tower ===",
    "Bấm chọn": "Click to Pick",
    "左前(1)": "Front-L (1)",
    "中前(2)": "Front-C (2)",
    "右前(3)": "Front-R (3)",
    "左后(4)": "Back-L (4)",
    "中后(5)": "Back-C (5)",
    "右后(6)": "Back-R (6)",
    "己方编队": "Ally Formation",
    "敌方编队": "Enemy Formation",
    "己方回忆卡": "Ally Memories",
    "敌方回忆卡": "Enemy Memories",
    "回忆卡": "Memory Cards",
    "清空编队": "Clear Team",
    "清空回忆": "Clear Memories",
    "保存预设": "Save Preset",
    "加载预设": "Load Preset",
    "删除预设": "Delete Preset",
    "预设管理": "Preset Manager",
    "加载": "Load",
    "Lưu": "Save",
    "Tải": "Load",
    "Xóa": "Delete",
    "开始模拟": "▶ Run Simulation",
    "▶ 开始模拟": "▶ Run Simulation",
    "开始批量模拟": "▶ Run Batch Sim",
    "▶ 开始批量模拟": "▶ Run Batch Sim",
    "▶ 开始战术演习": "▶ Run Tactical Sim",
    "📊 批量模拟": "📊 Batch Sim",
    "📋 单次战斗+日志": "📋 Single + Log",
    "📋 单次模拟+日志": "📋 Single + Log",
    "📋 单次演习+日志": "📋 Single + Log",
    "单次模拟+日志": "Single + Log",
    "📤 导出RDPS日志": "📤 Export RDPS Log",
    "⚙ 智能优化": "⚙ Auto Optimize",
    "开始战斗": "▶ Start Battle",
    "▶ Chạy mô phỏng": "▶ Run Simulation",
    "Chạy 1 trận + Log": "Run 1 + Log",
    "查看战斗日志": "View Battle Log",
    "单场日志": "Single Battle Log",
    "模拟场数:": "Runs:",
    "模拟次数:": "Runs:",
    "批量场数:": "Batch Runs:",
    "Số trận:": "Runs:",
    "选择敌方": "Select Boss",
    "选择敌方:": "Select Boss:",
    "敌方详情": "Boss Details",
    "敌方单位": "Enemy Units",
    "敌方属性:": "Enemy Element:",
    "弱点属性:": "Weakness:",
    "点击头像查看详情": "Click portrait for details",
    "敌方阵容（点击头像查看详情）": "Enemy Team (Click portrait for details)",
    "敌方阵容（点击卡片查看详情）": "Enemy Team (Click card for details)",
    "敌方阵容（点击头像查看详情，★为BOSS）": "Enemy Team (Click portrait for details, ★ = BOSS)",
    "智能优化": "Auto Optimize",
    "演习结果": "Tactical Results",
    "战斗结果": "Battle Results",
    "模拟结果": "Simulation Results",
    "Kết quả mô phỏng": "Simulation Results",
    "Hoàn tất!": "Done!",
    # Circle Battle v2
    "赛季/阶段选择": "Season / Stage",
    "赛季:": "Season:",
    "阶段:": "Stage:",
    "难度:": "Difficulty:",
    "阶段属性预览": "Stage Stat Preview",
    "殲滅戦 Lv / 词条 / PT": "Annihilation Lv / Modifiers / PT",
    "殲滅戦 Lv:": "Annihilation Lv:",
    "威胁度（敌方词条）": "Threat Level (Enemy Modifiers)",
    "作戦バフ（己方词条，消耗贡献度 PT）": "Strategy Buffs (Ally Buffs, Costs PT)",
    "贡献度 PT（难度基准）": "Contribution PT (Difficulty Base)",
    "固定 Lv5": "Fixed Lv5",
    "我方 AP -1": "Ally AP -1",
    "我方 PP -1": "Ally PP -1",
    "我方白值 -5%": "Ally Base Stats -5%",
    "敌方 +5%": "Enemy +5%",
    "AP減少": "AP Down",
    "PP減少": "PP Down",
    "恐怖心": "Fear",
    "BOSS継続回復": "Boss Regen",
    "脅威度UP「攻撃力」": "Threat UP [ATK]",
    "脅威度UP「防御力」": "Threat UP [DEF]",
    "脅威度UP「行動速度」": "Threat UP [SPD]",
    "攻撃力UP": "ATK UP",
    "防御力UP": "DEF UP",
    "行動速度UP": "SPD UP",
    "前列のみ攻撃力UP": "Front Row ATK UP",
    "後列のみ攻撃力UP": "Back Row ATK UP",
    "前列のみ防御力UP": "Front Row DEF UP",
    "後列のみ防御力UP": "Back Row DEF UP",
    "被ダメージ軽減": "DMG Taken Down",
    "与ダメージ増加": "DMG Dealt Up",
    # Sim Tower
    "塔/层选择": "Tower / Floor Select",
    "塔:": "Tower:",
    "层:": "Floor:",
    "场地:": "Stage:",
    "关卡信息": "Stage Info",
    "主塔：不限制编队属性，可作为任意阵容的基准测试场。": "Main Tower: No element restriction; ideal benchmark for any team.",
    "叙事日志导出（批量结果）": "Export Battle Log (Batch Results)",
    "从上次批量结果中选择：": "Pick from last batch run:",
    "（尚未批量模拟）": "(No batch run yet)",
    "导出该场日志": "Export Selected Log",
    "导出全部胜利场": "Export All Wins",
    "导出全部败北场": "Export All Losses",
    "导出最高分日志": "Export Max Score Log",
    "导出最低分日志": "Export Min Score Log",
    "导出Q1分日志": "Export Q1 Score Log",
    "导出Q3分日志": "Export Q3 Score Log",
    "导出最高伤害日志": "Export Max DMG Log",
    "导出最低伤害日志": "Export Min DMG Log",
    "导出Q1伤害日志": "Export Q1 DMG Log",
    "导出Q3伤害日志": "Export Q3 DMG Log",
    # Co-op Tactic
    "队伍管理": "3-Team Manager",
    "队伍管理（出战顺序：队伍1→队伍2→队伍3）": "Team Manager (Order: Team 1 -> Team 2 -> Team 3)",
    "队伍列表": "Teams",
    "队伍数:": "Teams:",
    "每队最大回合:": "Max Turns / Team:",
    "队伍1": "Team 1",
    "队伍2": "Team 2",
    "队伍3": "Team 3",
    "队伍 1": "Team 1",
    "队伍 2": "Team 2",
    "队伍 3": "Team 3",
    "↑ 上移": "↑ Up",
    "↓ 下移": "↓ Down",
    "上移": "Up",
    "下移": "Down",
    "交换 1↔2": "Swap 1↔2",
    "交换 1↔3": "Swap 1↔3",
    "交换 2↔3": "Swap 2↔3",
    "清空当前队": "Clear Current",
    "清空全部队伍": "Clear All 3 Teams",
    "全部满血复活": "Full HP All",
    "小怪全死": "Kill All Mobs",
    "死亡": "Dead",
    "辅助": "Support",
    # Auto Optimizer (Brute Force) tab
    "Thiết lập vét cạn (tự thử toàn bộ tổ hợp Nhân vật & Thẻ Memory)": "Optimizer Setup (Auto-Search Characters, Positions, Memories & Link Level)",
    "Chế độ:": "Mode:",
    "Diễn tập (Tactical)": "Tactical Exercise",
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
    # Result table headers & common buttons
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
    # Dialogs, pickers, char_params, custom_dummy rows, step_crit, memory_dex, optimizer
    "冷更新下载中...": "Downloading hotfix...",
    "检查中...": "Checking...",
    "检查更新": "Check Updates",
    "点击选择": "Click to Select",
    "修改备注": "Edit Note",
    "切换到此账号": "Switch to Account",
    "备注": "Note",
    "导入旧版文件夹": "Import Legacy Folder",
    "导入账号包": "Import Account Bundle",
    "导出账号包": "Export Account Bundle",
    "打开文件夹": "Open Folder",
    "新建": "New",
    "最后使用": "Last Used",
    "账号名": "Account Name",
    "选择旧版账号文件夹（含 global_config.json 的目录）": "Select legacy account folder (containing global_config.json)",
    "重命名": "Rename",
    "木桩": "Dummy",
    "选择角色": "Select Character",
    "| 冷却: 无": "| CD: None",
    "(无技能)": "(No Skills)",
    "属性": "Element",
    "技能": "Skills",
    "无头像": "No Avatar",
    "当期演习敌方": "Current Exercise Bosses",
    "往期演习敌方": "Past Exercise Bosses",
    "显示往期敌方": "Show Past Bosses",
    "选择敌方单位": "Select Enemy Unit",
    "隐藏往期敌方": "Hide Past Bosses",
    "写入前备份当前配置": "Backup current config before writing",
    "导入到当前账号": "Import to Current Account",
    "导入范围": "Import Scope",
    "提示：用配套的浏览器脚本在游戏页导出数据文件（脚本私下分发，不在本程序内）。": "Tip: Export your game data file using the companion script or 1-click Sync.",
    "数据文件：": "Data File:",
    "覆盖已锁定角色": "Overwrite Locked Characters",
    "选择文件…": "Browse...",
    "选择游戏数据文件": "Select Game Data File",
    "预览（旧 → 新）": "Preview (Old -> New)",
    "Chọn file dữ liệu đã lưu (.bin hoặc .har)": "Import saved game data file (.bin or .har)",
    "Tùy chọn nâng cao ▴": "Advanced Options ▴",
    "Tùy chọn nâng cao ▾": "Advanced Options ▾",
    "选择回忆卡": "Select Memory Card",
    "优化目标": "Optimization Objective",
    "保底（最差 10%）—— 每次战斗都真实有效，追求最差一成抬升": "Floor (Worst 10%) — Maximize the worst-case 10% tail",
    "候选卡池…": "Candidate Pool...",
    "共享回忆（在卡池内组合）": "Shared Memories (combinations from pool)",
    "回忆卡池（搜索范围）": "Memory Pool (Search Scope)",
    "均值（稳定）—— 追求平均得分最高": "Mean (Stable) — Maximize average score",
    "开始优化": "Start Optimization",
    "当日最高 Roll5 —— 追求每日 5 次中的最好一次": "Daily Best (Roll5) — Maximize best of 5 daily runs",
    "必选回忆…": "Required Memories...",
    "搜索只会在候选卡池内进行；必选回忆始终上场且不参与替换。": "Search runs only inside the candidate pool; required Memories are always equipped.",
    "搜索维度": "Search Dimensions",
    "本次搜索规模（自动）": "Search Space Size (Auto)",
    "角色站位（6 个站位排列）": "Character Positions (6-slot permutations)",
    "选择候选卡池": "Select Candidate Pool",
    "选择必选回忆": "Select Required Memories",
    "固定": "Lock",
    "确认": "Confirm",
    "◀ 上一页": "◀ Prev",
    "下一页 ▶": "Next ▶",
    "最优阵容预览": "Best Formation Preview",
    "■ 停止优化": "■ Stop Optimizer",
    "✔ 应用最优站位": "✔ Apply Best Formation",
    "拖拽中...": "Dragging...",
    "Sẵn sàng. Chọn Nhân vật + Thẻ Memory rồi bấm": "Ready. Select Characters + Memories and click",
    "参数配置 🔒 已锁定": "Parameters 🔒 Locked",
    "基础参数": "Base Parameters",
    "应用设置": "Apply Settings",
    "技能效果预览": "Skill Effects Preview",
    "模块设置": "Module Settings",
    "模块词条 (每角色共9槽，分3组，同组不可复选相同类型):": "Module Traits (9 slots in 3 groups; no duplicate type per group):",
    "角色面板预览": "Character Stats Preview",
    "重置为全局默认": "Reset to Global Default",
    "失败": "Defeat",
    "已夹到 %d": "Clamped to %d",
    "空位": "Empty",
    "胜利": "Victory",
    "请输入 1~%d 的整数": "Enter an integer between 1 and %d",
    "超时": "Timeout",
    "+ 添加效果": "+ Add Effect",
    "EP值:": "EP:",
    "优先级:": "Priority:",
    "冷却:": "CD:",
    "冷却计时:": "CD Timing:",
    "威力%:": "Power %:",
    "持续:": "Duration:",
    "效果列表": "Effects List",
    "数值%:": "Value %:",
    "数值:": "Value:",
    "段数:": "Hits:",
    "消耗:": "Cost:",
    "状态:": "Status:",
    "目标类型:": "Target Type:",
    "盾值:": "Shield:",
    "范围:": "Range:",
    "触发时机:": "Trigger:",
    "计时:": "Unit:",
    "Chưa đồng bộ dữ liệu game": "Not synced yet",
    "卡面文本": "Card Description",
    "已收藏 - 点击取消收藏": "Favorited - Click to unfavorite",
    "效果": "Effects",
    "没有符合条件的回忆卡": "No matching Memory Cards",
    "（无效果数据）": "(No effect data)",
    "（缺少效果数据）": "(Missing effect data)",
    "★暴击": "★ Crit",
    "分支已选择，继续战斗...": "Branch selected, continuing battle...",
    "回退中，等待战斗线程结束...": "Rolling back, waiting for battle thread...",
    "已停止": "Stopped",
    "战斗出错": "Battle Error",
    "战斗结束": "Battle Ended",
    "等待第一个暴击决策点...": "Waiting for first crit decision point...",
    "随机抽取": "Random",
    "点击选择敌方单位": "Click to Select Enemy",
    "自定义木桩（负 ID 合成单位，可作演习敌方）": "Custom Dummy (Negative-ID unit usable as boss)",
    "负 ID 合成单位": "Custom Dummy Unit",
    "固定 Lv%d": "Fixed Lv%d",
    "导出 RDPS 追踪日志": "Export RDPS Trace Log",
}

# Ordered longest-first substring replacements (CN + JP UI + VI -> EN)
# NOTE: Never replace single ambiguous characters like '场' or '层' standalone!
SUBSTR_MAP: List[Tuple[str, str]] = [
    # Long explanatory notes
    ("说明：复活机制同战术演习换阶段——血量归零后满血复活、清除非回忆卡buff/debuff、AP/PP/EP保持不变；倍率作用于 HP/ATK/DEF/SPD（暴击率不变），基准是第一条命的进场属性。1.0+0/次 = 完全不膨胀（照搬第一条命）。",
     "Note: Revive works like Tactical phase transitions (full HP, clears non-Memory buffs/debuffs, keeps AP/PP/EP; mult scales HP/ATK/DEF/SPD from 1st-life stats). 1.0+0 = no scaling."),
    ("（≥5 场才输出 Roll5 期望；对数用「全局参数」页的回合上限与 RDPS 开关）",
     "(Roll5 expected score requires ≥5 runs; uses Max Turns & RDPS settings from Global Params)"),
    ("配置预设（保存/加载 阵容 + 塔/层 + 回忆卡）", "Presets (Save/Load Team + Tower/Floor + Memories)"),
    ("配置预设（保存/加载3队阵容+回忆卡）", "Presets (Save/Load 3 Teams + Memories)"),
    ("配置预设（保存/加载当前阵容+敌方+回忆卡）", "Presets (Save/Load Team + Boss + Memories)"),
    ("配置预设（保存/加载当前阵容+阶段+回忆卡）", "Presets (Save/Load Team + Stage + Memories)"),
    ("特殊值日志导出（多场模拟后可用）", "Notable Log Exports (after batch run)"),
    ("特殊值日志导出（批量模拟后可用，以我方伤害为标准）", "Notable Log Exports (after batch run, by Ally DMG)"),
    # Sim Tower combobox items
    ("塔1 総合シミュレート（属性自由）", "Tower 1: Main Tower (All Elements)"),
    ("塔2 アグレッシブシミュレート（仅火属性）", "Tower 2: Aggressive Tower (Fire Only)"),
    ("塔3 スマートシミュレート（仅水属性）", "Tower 3: Smart Tower (Water Only)"),
    ("塔4 シャイシミュレート（仅风属性）", "Tower 4: Shy Tower (Wind Only)"),
    ("塔5 キュートシミュレート（仅土属性）", "Tower 5: Cute Tower (Earth Only)"),
    # Circle Battle dynamic labels
    ("未购买（Lv1 需 ", "Not bought (Lv1 costs "),
    ("，已选 ", ", Selected "),
    (" 项", " items"),
    ("合计消耗 ", "Total Cost: "),
    ("合计 Lv ", "Total Lv "),
    ("BOSS 每回合回 ", "Boss Regen / Turn: "),
    # Custom dummy presets
    ("标准演习Boss·火·真实HP", "Standard Boss - Fire (Real HP)"),
    ("标准演习Boss·水·真实HP", "Standard Boss - Water (Real HP)"),
    ("标准演习Boss·风·真实HP", "Standard Boss - Wind (Real HP)"),
    ("标准演习Boss·土·真实HP", "Standard Boss - Earth (Real HP)"),
    ("标准演习Boss·火·计量HP", "Standard Boss - Fire (Meter HP)"),
    ("标准演习Boss·水·计量HP", "Standard Boss - Water (Meter HP)"),
    ("标准演习Boss·风·计量HP", "Standard Boss - Wind (Meter HP)"),
    ("标准演习Boss·土·计量HP", "Standard Boss - Earth (Meter HP)"),
    ("演习复刻·阶段10（带技能）", "Tactical Replica - Stage 10 (w/ Skills)"),
    ("打桩靶·旧榜口径", "Dummy Target - Legacy Rank"),
    ("打桩靶·演习阶段0", "Dummy Target - Tactical Stage 0"),
    ("打桩靶·演习阶段10", "Dummy Target - Tactical Stage 10"),
    ("打桩靶·零防", "Dummy Target - 0 DEF"),
    # Listbox / preset / slot items
    ("[编队] 预设", "[Team] Preset "),
    ("队伍 1 (", "Team 1 ("),
    ("队伍 2 (", "Team 2 ("),
    ("队伍 3 (", "Team 3 ("),
    ("/5角色)", "/5 chars)"),
    ("配置", "Preset "),
    ("预设", "Preset "),
    ("(左前)", "(Front-L)"),
    ("(中前)", "(Front-C)"),
    ("(右前)", "(Front-R)"),
    ("(左后)", "(Back-L)"),
    ("(中后)", "(Back-C)"),
    ("(右后)", "(Back-R)"),
    # Global tab import status
    ("Gần nhất: ", "Last sync: "),
    (" |  NV: ", " |  Chars: "),
    (" | NV: ", " | Chars: "),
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
    ("NV × ", "Chars x "),
    (" Chars × ", " Chars x "),
    (" Memory", " Memories"),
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
    ("最大回合:", "Max Turns:"),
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
    ("未使用AS2", "did not use AS2"),
    ("其中", "In "),
    ("阵亡", "Dead"),
    ("存活", "Alive"),
    ("回合", "Turns"),
    # Auto Optimizer report (upstream)
    ("自动优化", "Auto Optimize"),
    ("均值（稳定）", "Mean (Stable)"),
    ("预算", "Budget"),
    ("实际", "Actual"),
    ("用时", "Time"),
    ("进程", "Workers"),
    ("空间", "Space"),
    ("站位", "Positions"),
    ("回忆卡", "Memories"),
    ("回忆", "Memories"),
    ("冠军", "Champion"),
    ("与当前阵容对比", "vs Current Team"),
    ("当前", "Current"),
    ("提升", "Gain"),
    ("候选排行", "Top Candidates"),
    ("应用最优站位", "Apply Best Formation"),
    ("提示：", "Tip: "),
    # Johren / Erolabs Sync dialog (VI -> EN)
    ("Đang tìm game Erolabs PC đang chạy", "Searching for running Erolabs PC game"),
    ("Đã thấy game (", "Found game ("),
    ("), đang đọc phiên đăng nhập (chỉ-đọc, không sửa file game)...", "), reading session (read-only, no game files modified)..."),
    ("Đang tải dữ liệu tài khoản từ ", "Downloading account data from "),
    ("Đã lấy được dữ liệu Erolabs PC, đang phân tích và lưu...", "Downloaded Erolabs PC data, parsing & saving..."),
    ("Đang kết nối tới cửa sổ Chrome đang mở game...", "Connecting to Chrome window with game open..."),
    ("Đã bắt được dữ liệu tài khoản, đang đọc và lưu...", "Captured account data, parsing & saving..."),
    ("✓ ĐÃ LẤY DỮ LIỆU THÀNH CÔNG!", "✓ ACCOUNT SYNCED SUCCESSFULLY!"),
    ("• Tài khoản: ", "• Account: "),
    ("• Học viện: ", "• School: "),
    ("• Nhân vật: ", "• Characters: "),
    ("• Thẻ Memory đang có: ", "• Owned Memories: "),
    ("Đã cập nhật (", "Updated ("),
    (" nhánh)", " branches)"),
    (" nhân vật (đủ cấp, sao, skill, module, trang bị)", " characters (levels, rarities, skills, modules, gear)"),
    (" thẻ", " cards"),
    ("Đồng bộ thành công", "Sync Successful"),
    ("Đã lấy dữ liệu xong", "Sync Complete"),
    ("Khởi động lại ứng dụng ngay để hiển thị toàn bộ dữ liệu mới?", "Restart the app now to display all updated data?"),
    ("Sẵn sàng. Hãy mở game Johren trên Chrome rồi bấm ", "Ready. Open Johren in Chrome or Erolabs PC and click "),
    ("Tự động đọc toàn bộ thông tin tài khoản (nhân vật, cấp, độ hiếm, skill,\ntrang bị, học viện, module) trực tiếp từ cửa sổ Chrome đang mở game.\nBạn chỉ cần mở sẵn game trên Chrome rồi bấm nút bên dưới.",
     "Automatically read your account data (characters, levels, rarities, skills,\ngear, school levels, modules, memories) from Johren Chrome or Erolabs PC."),
    ("Tự tải lại trang game để lấy dữ liệu mới nhất (nên để tích sẵn)", "Auto-reload Johren page to fetch latest data (recommended)"),
    ("Tùy chọn nâng cao (thường không cần chỉnh)", "Advanced Options (usually not needed)"),
    ("Cổng kết nối Chrome:", "Chrome CDP Port:"),
    ("Nhập từ file lưu sẵn...", "Import from File..."),
    ("Cập nhật lại cả những nhân vật bạn từng tự sửa tay trước đó", "Also overwrite characters previously edited manually"),
    ("Tiến trình", "Progress"),
    ("Đóng", "Close"),
    # ── Smart Search / Brute Force progress & detail logs (VI -> EN) ──
    ("Bước 1/4: Sàng lọc đội khởi đầu...", "Step 1/4: Screening starter teams..."),
    ("Bước 1/4: Sàng lọc ", "Step 1/4: Screening "),
    ("Bước 2/4 (Vòng ", "Step 2/4 (Round "),
    ("): Tối ưu NV + Memory...", "): Optimizing Characters + Memories..."),
    ("): Thử thay NV + tự khớp Memory (", "): Swapping chars + matching Memories ("),
    ("): Tinh chỉnh 6 thẻ Memory (", "): Fine-tuning 6 Memories ("),
    ("): Tinh chỉnh Memory...", "): Fine-tuning Memories..."),
    ("Bước 2B: Đang thử cặp Combo 2 NV...", "Step 2B: Testing 2-char combos..."),
    ("Bước 2B: Thử cặp Combo 2 nhân vật (", "Step 2B: Testing 2-char combos ("),
    ("Bước 3/4: Đang vét 720 vị trí...", "Step 3/4: Searching 720 positions..."),
    ("Bước 3/4: Chốt vị trí tối ưu...", "Step 3/4: Finalizing best positions..."),
    ("Bước 3/4: Vét sạch ", "Step 3/4: Exhaustive "),
    ("Bước 3/4: Kiểm chứng Top ", "Step 3/4: Verifying Top "),
    ("Bước 3B: Chốt Memory theo vị trí mới...", "Step 3B: Re-tuning Memories for new positions..."),
    ("Bước 3C: Tối ưu Link Level (Lv.1 / Lv.", "Step 3C: Optimizing Link Level (Lv.1 / Lv."),
    ("Bước 3C: Thử Lv.1 vs Link Lv.", "Step 3C: Testing Lv.1 vs Link Lv."),
    ("Bước 4/4: Kiểm chứng ", "Step 4/4: Verifying "),
    ("Bước 5A: Thử cả 6 thứ tự ra sân của 3 đội...", "Step 5A: Testing all 6 team orders..."),
    ("Bước 5A: Thử 6 thứ tự ra sân...", "Step 5A: Testing 6 team orders..."),
    ("Bước 5B (Lượt ", "Step 5B (Pass "),
    ("): Đổi chéo nhân vật giữa 3 đội (", "): Cross-swapping chars across 3 teams ("),
    ("): Đổi chéo Đội 1↔2↔3...", "): Cross-swapping Teams 1<->2<->3..."),
    ("Bước 5C: Tối ưu ngược Đội ", "Step 5C: Reverse-optimizing Team "),
    ("Bước 5D: Chốt tổng 3 đội (", "Step 5D: Finalizing 3-team total ("),
    ("Bước 5D: Kiểm chứng cuối ", "Step 5D: Final verification "),
    ("[Tinh chỉnh 3 đội]", "[3-Team Refine]"),
    ("Kiểm chứng dừng sớm (", "Early-stop check ("),
    ("Đạt ≥", "Reached >="),
    ("% thắng! Kiểm chứng nhanh ", "% win rate! Quick check "),
    ("vị trí 6 ô (vòng 1 nhanh)...", "6-slot positions (fast pass)..."),
    ("vị trí tốt nhất (", "best positions ("),
    ("theo tổng 3 đội (", "by 3-team total ("),
    ("trận cho tổng cả 3 đội...", "runs for all 3 teams..."),
    ("trận để dừng sớm...", "runs for early-stop..."),
    ("trận cho Top ", "runs for Top "),
    ("trận/đội...", "runs/team..."),
    ("Tốt nhất:", "Best:"),
    ("Thắng ", "Win "),
    ("(Diệt ", "(HP Cleared "),
    ("Đã thử:", "Tested:"),
    ("Đã thử ", "Tested "),
    ("|  Tổng đánh giá:", "|  Total evals:"),
    ("|  Còn lại ~", "|  ETA ~"),
    ("Đang khởi tạo ", "Starting "),
    ("luồng CPU cho ", "CPU threads for "),
    ("tổ hợp...", "combos..."),
    ("tổ hợp (", "combos ("),
    ("Tổ hợp NV:", "Char combos:"),
    ("Tổng số tổ hợp cần thử:", "Total combos to test:"),
    ("Chưa chọn Boss / Màn", "No Boss / Stage Selected"),
    ("Vui lòng chọn Boss / Màn / Tầng Tháp hợp lệ.", "Please select a valid Boss / Stage / Tower Floor."),
    ("Chưa đủ nhân vật", "Not Enough Characters"),
    ("Chưa đủ thẻ Memory", "Not Enough Memories"),
    ("Chưa chọn kết quả", "No Result Selected"),
    ("Hãy chọn 1 dòng trong bảng xếp hạng.", "Please select a row from the ranking table."),
    ("Không có kết quả.", "No results."),
    ("Không có kết quả", "No results"),
    ("Lỗi vét cạn", "Optimization Error"),
    ("Số tổ hợp rất lớn", "Large Search Space"),
    ("Cần chọn ít nhất ", "Select at least "),
    ("nhân vật (và số cố định ≤ ", "characters (locked <= "),
    ("nhân vật.", "characters."),
    ("Hãy chọn thẻ Memory ở tab 'Thẻ Memory ứng viên' (số cố định ≤ ", "Select Memories in 'Candidate Memories' tab (locked <= "),
    ("(Không dùng)", "(None)"),
    ("(mặc định)", "(default)"),
    ("(đang Lv.", "(currently Lv."),
    ("3 đội Co-op", "3-Team Co-op"),
    ("1 đội", "1 Team"),
    ("địch)", "enemies)"),
    ("tầng)", "floors)"),
    ("%  |  Điểm:", "%  |  Score:"),
    ("% HP địch).", "% enemy HP)."),
    ("Lỗi:", "Error:"),
    # ── Battle Reports, Tower, Circle, Co-op, Team, Step Crit, RDPS, Optimizer Reports (CN -> EN) ──
    ("对抗压制战结果", "Circle Battle Results"),
    ("对抗压制战", "Circle Battle"),
    ("战术演习配置", "Tactical Preset"),
    ("模拟统计", "Simulation Stats"),
    ("单次模拟", "Single Simulation"),
    ("叙事日志导出完成", "Battle Log Export Complete"),
    ("叙事日志:", "Battle Log:"),
    ("日志文件:", "Log File:"),
    ("日志已导出:", "Log Exported:"),
    ("正在进行战术演习...", "Running Tactical Exercise..."),
    ("正在单次战术演习并生成日志...", "Running single Tactical Exercise + log..."),
    ("正在进行对抗压制战", "Running Circle Battle"),
    ("正在单次战斗并生成日志", "Running single battle + log"),
    ("正在批量模拟", "Running batch simulation"),
    ("正在单次模拟并生成日志...", "Running single simulation + log..."),
    ("正在单次模拟", "Running single simulation"),
    ("正在模拟...", "Simulating..."),
    ("正在模拟", "Simulating"),
    ("正在导出", "Exporting"),
    ("没有产生有效战斗结果。", "No valid battle results produced."),
    ("没有可导出的", "No exportable "),
    ("编队不完整", "Incomplete Formation"),
    ("请至少为己方和敌方各选择1个角色", "Please select at least 1 ally and 1 enemy character."),
    ("请至少为己方选择1个角色，并选择敌方单位", "Please select at least 1 ally character and an enemy boss."),
    ("请至少为己方选择1个角色", "Please select at least 1 ally character."),
    ("请输入预设名称", "Please enter a preset name."),
    ("请先选择一个预设", "Please select a preset first."),
    ("请先执行一次批量模拟", "Please run a batch simulation first."),
    ("请先在下拉框中选择一场战斗", "Please select a battle from the dropdown first."),
    ("名称为空", "Empty Name"),
    ("未选择", "Not Selected"),
    ("已保存", "saved"),
    ("保存失败", "Save Failed"),
    ("加载失败", "Load Failed"),
    ("删除失败", "Delete Failed"),
    ("确定删除", "Confirm delete"),
    ("完成!", "Done!"),
    ("单场完成", "Single Run Done"),
    ("错误!", "Error!"),
    ("演习出错:", "Exercise Error:"),
    ("战斗出错:", "Battle Error:"),
    ("日志出错:", "Log Error:"),
    ("【结算数据】", "[Battle Summary]"),
    ("【未击杀目标统计】", "[Surviving Enemies]"),
    ("【特殊值日志导出（我方伤害标准）】", "[Notable Battle Log Exports (by Ally DMG)]"),
    ("【我方合计】", "[Ally Totals]"),
    ("【敌方合计】", "[Enemy Totals]"),
    ("我方合计:", "Ally Totals:"),
    ("敌方合计:", "Enemy Totals:"),
    ("我方伤害:", "Ally DMG:"),
    ("造成伤害:", "Damage Dealt:"),
    ("受到伤害:", "Damage Taken:"),
    ("提供回复:", "Healing Done:"),
    ("敌方受到回复（场均）:", "Enemy Healing (Avg):"),
    ("计入回复后的场均净伤:", "Avg Net DMG (after heal):"),
    ("关卡通过率:", "Stage Clear Rate:"),
    ("失败场次数:", "Failed Runs:"),
    ("平均每次失败模拟敌方受到的净伤害量:", "Avg Enemy Net DMG on Failed Runs:"),
    ("（净伤害 = 造成的伤害 − 敌方自身回复，含威胁度 BOSS継続回復）", "(Net DMG = Damage Dealt - Enemy Self-Heal, incl. Boss Regen)"),
    ("得分区间分布 (每", "Score Bucket Distribution (step "),
    ("得分区间分布", "Score Bucket Distribution"),
    ("一档, 共", " per bucket, total "),
    ("场平均值)】", "runs Avg)]"),
    ("平均值)】", "Avg)]"),
    ("】", "]"),
    ("得分明细:", "Score Breakdown:"),
    ("总得分:", "Total Score:"),
    ("得分:", "Score:"),
    ("总回合数:", "Total Turns:"),
    ("回合数:", "Turns:"),
    ("清除阶段数:", "Stages Cleared:"),
    ("Roll5期望", "Expected Roll5"),
    ("Q1分数:", "Q1 Score:"),
    ("Q3分数:", "Q3 Score:"),
    ("Q1伤害:", "Q1 DMG:"),
    ("Q3伤害:", "Q3 DMG:"),
    ("最高伤害:", "Max DMG:"),
    ("最低伤害:", "Min DMG:"),
    ("最高伤害", "Max DMG"),
    ("最低伤害", "Min DMG"),
    ("最大伤害", "Max DMG"),
    ("最高分", "Max Score"),
    ("最低分", "Min Score"),
    ("最高:", "Max:"),
    ("最低:", "Min:"),
    ("通过:", "Clears:"),
    ("胜利:", "Wins:"),
    ("超时(判负)", "Timeout (Loss)"),
    ("结果:", "Result:"),
    ("场次:", "Runs:"),
    ("目录:", "Folder:"),
    ("已导出", "Exported"),
    ("个文件）", " files)"),
    ("无数据", "No Data"),
    ("数据不存在", "Data Not Found"),
    ("阶段错误", "Stage Error"),
    ("输入错误", "Input Error"),
    ("赛季和阶段必须是整数", "Season and Stage must be integers."),
    ("RDPS追踪日志:", "RDPS Trace Log:"),
    ("行（可点击\"导出RDPS日志\"按钮导出）", " lines (click 'Export RDPS Log' to save)"),
    ("当前无 RDPS 追踪日志。请先运行单次模拟（需启用RDPS统计）。", "No RDPS trace log available. Run a single simulation with RDPS enabled first."),
    ("RDPS 追踪日志已导出：", "RDPS trace log exported: "),
    ("PASS: 所有 track 守恒性检查通过", "PASS: All RDPS tracks passed conservation check"),
    ("个 track 违反守恒性！", " tracks violated conservation!"),
    ("个 track 违反守恒性", " tracks violated conservation"),
    ("守恒性验证结果", "Conservation Check Result"),
    ("守恒性验证通过。", "Conservation check passed."),
    ("RDPS乘区细分", "RDPS Multiplier Breakdown"),
    ("角色RDPS", "Character RDPS"),
    ("直接伤害", "Direct DMG"),
    ("ATK增益", "ATK Buff"),
    ("DEF减益", "DEF Debuff"),
    ("给予伤害", "DMG Dealt"),
    ("受击伤害", "DMG Taken"),
    ("附魔贡献", "Enchant Contrib"),
    ("减益贡献", "Debuff Contrib"),
    ("穿透", "Penetration"),
    ("暴击", "Crit"),
    ("目标选择概率", "Target Selection Rate"),
    ("目标选择", "Target Selection"),
    ("未使用EX。", "did not use EX."),
    ("场未使用AS2)", " runs without AS2)"),
    ("场未使用EX)", " runs without EX)"),
    # Upstream Auto Optimize report & mixin
    ("【智能优化 · ", "[Auto Optimize - "),
    ("═══ 候选排行（前 ", "=== Top Candidates (Top "),
    ("候选排行（前 ", "Top Candidates (Top "),
    ("（前 ", " (Top "),
    ("/ 共 ", "/ Total "),
    ("【当前阵容】", "[Current Team]"),
    ("提示：点击「应用最优站位」可写回当前页面。", "Tip: Click 'Apply Best Formation' to write back to this tab."),
    ("没有候选进入复评名单；可提高预算或缩小卡池。", "No candidates passed screening; increase budget or narrow pool."),
    ("阵容见下方缩略图", "See formation preview below"),
    ("结果：", "Result: "),
    ("阶段：", "Phase: "),
    ("结果交付", "Completed"),
    ("快速复评与独立决赛计划完成，剩余预算未强制使用。", "Quick review & final evaluation finished; remaining budget unused."),
    ("回忆剪枝后入围联合基础空间已完整覆盖；", "Pruned joint search space fully covered; "),
    ("未声明原始空间完整覆盖；", "full original space not claimed; "),
    ("领先证据较充分（配对t近似假设下）；", "strong lead evidence (paired-t approx); "),
    ("暂无法区分；", "statistically tied; "),
    ("不是全局最优证明", "not a global optimality proof"),
    ("粗筛", "Screen"),
    ("保底", "Floor"),
    ("当日最高", "Roll5"),
    ("均值", "Mean"),
    ("下降", "Drop"),
    ("自动", "Auto"),
    ("未知角色", "Unknown Char"),
    ("未知回忆", "Unknown Memory"),
    ("（未选）", "(None)"),
    ("✔ 已应用最优站位与回忆到当前页面。", "✔ Applied best formation & Memories to this tab."),
    ("智能优化启动中…", "Starting Auto Optimizer..."),
    ("正在停止；会等待当前一场战斗结束后保留结果…", "Stopping; waiting for current battle to finish..."),
    ("将优化得到的最优站位与回忆应用到当前页面。\n这会替换当前页面的编队显示（不影响角色参数）。是否继续？",
     "Apply optimized formation & Memories to this tab?\nThis replaces the current formation slots (character params unchanged). Continue?"),
    ("应用最优结果", "Apply Best Result"),
    ("尚无可应用的优化结果", "No optimization result to apply yet."),
    ("已有优化任务在运行；可先停止或等待完成。", "An optimization job is already running; stop it or wait."),
    ("启动失败", "Start Failed"),
    ("应用失败", "Apply Failed"),
    ("阵容无效", "Invalid Formation"),
    ("未选择敌方", "No Enemy Selected"),
    ("请先选好己方阵容再优化", "Please select your team before optimizing."),
    ("请先选择战术演习 Boss", "Please select a Tactical Exercise Boss first."),
    ("候选卡池不足", "Candidate Pool Too Small"),
    # Battle narrative key tags
    ("[使用技能·", "[Skill: "),
    ("[伤害]", "[DMG]"),
    ("[伤害共享]", "[DMG Share]"),
    ("[伤害转移]", "[DMG Transfer]"),
    ("[伤害链接]", "[DMG Link]"),
    ("[治疗]", "[Heal]"),
    ("[护盾]", "[Shield]"),
    ("[暴击]", "[CRIT]"),
    ("[阵亡]", "[KO]"),
    ("[复活]", "[Revive]"),
    ("[冷却重置]", "[CD Reset]"),
    ("[冰冻]", "[Freeze]"),
    ("[冻结解除]", "[Unfreeze]"),
    ("[免疫减益]", "[Debuff Immune]"),
    ("[EP满]", "[EP Full]"),
    ("[HP消耗]", "[HP Cost]"),
    ("第1回合", "Turn 1"),
    ("战斗开始", "Battle Start"),
    ("战斗结束", "Battle End"),
    ("我方", "Ally"),
    ("敌方", "Enemy"),
    ("物理攻击手", "Physical Attacker"),
    ("EN攻击手", "EN Attacker"),
    ("坦克", "Tank"),
    ("控制", "Control"),
    ("攻击力", "ATK"),
    ("防御力", "DEF"),
    ("暴击率", "Crit Rate"),
    ("速度", "SPD"),
    ("名称", "Name"),
    ("定位", "Role"),
    ("位置", "Position"),
    ("状态", "Status"),
    ("阵营", "Side"),
    ("败北", "Defeat"),
    ("胜利", "Victory"),
    # Clean up full-width punctuation left over in translated strings
    ("：", ": "),
    ("（", " ("),
    ("）", ")"),
    ("，", ", "),
    ("；", "; "),
    ("。", "."),
]

_PUNCT_CLEANUP: List[Tuple[str, str]] = [
    ("：", ": "),
    ("（", " ("),
    ("）", ")"),
    ("，", ", "),
    ("；", "; "),
    ("。", "."),
]

# Sort SUBSTR_MAP longest-first so short terms never break longer phrases!
_SUBSTR_SORTED: List[Tuple[str, str]] = sorted(
    [(s, d) for (s, d) in SUBSTR_MAP if s not in {"：", "（", "）", "，", "；", "。"}],
    key=lambda kv: len(kv[0]),
    reverse=True,
) + _PUNCT_CLEANUP

_REGEX_MAP: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"第(\d+)场"), r"Run #\1"),
    (re.compile(r"第(\d+)赛季"), r"Season \1"),
    (re.compile(r"第(\d+)层"), r"Floor \1"),
    (re.compile(r"第(\d+)回合"), r"Turn \1"),
    (re.compile(r"阶段(\d+)"), r"Stage \1"),
    (re.compile(r"殲滅戦Lv(\d+|\?)"), r"Annihilation Lv\1"),
    (re.compile(r"共(\d+)次"), r"total \1"),
    (re.compile(r"(\d+(?:,\d+)*(?:\.\d+)?)万"), r"\1x10k"),
    (re.compile(r"(\d+(?:,\d+)*(?:\.\d+)?)亿"), r"\1x100M"),
    (re.compile(r"(\d+)\s*场"), r"\1 runs"),
    (re.compile(r"(\d+)\s*次"), r"\1x"),
    (re.compile(r"(\d+)\s*套"), r"\1 sets"),
    (re.compile(r"(\d+)\s*个"), r"\1"),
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
    for src, dst in _SUBSTR_SORTED:
        if src in out:
            out = out.replace(src, dst)
    if _HAS_NON_ASCII_UI.search(out):
        for pat, repl in _REGEX_MAP:
            out = pat.sub(repl, out)
    return out


def localize_widget_tree(widget: tk.Misc) -> None:
    """Recursively translate static widget labels, notebook tabs, treeview headings, listboxes, and window titles to English."""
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
        # 4. Listbox items (display-only lists like team list / presets)
        elif isinstance(widget, tk.Listbox):
            try:
                n = widget.size()
                for i in range(n):
                    cur = str(widget.get(i))
                    if _HAS_NON_ASCII_UI.search(cur):
                        new = translate_text(cur)
                        if new != cur:
                            widget.delete(i)
                            widget.insert(i, new)
            except Exception:
                pass
        # 5. Toplevel window title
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
    """Install safe global hooks on StringVar.set, Text.insert, Misc.configure, and messagebox so dynamic UI text is English."""
    global _EN_HOOKS_INSTALLED
    if _EN_HOOKS_INSTALLED:
        return
    _EN_HOOKS_INSTALLED = True

    from tkinter import messagebox

    _SKIP_EXACT = {"深色", "浅色", "跟随系统", "主号", "必选", "候选", "排除", "Tối", "Sáng", "Theo hệ thống"}

    # 1. Hook tk.StringVar.__init__ & tk.StringVar.set
    _orig_sv_init = tk.StringVar.__init__
    _orig_sv_set = tk.StringVar.set

    def _en_sv_init(self, master=None, value=None, name=None):
        if isinstance(value, str) and value not in _SKIP_EXACT and _HAS_NON_ASCII_UI.search(value):
            value = translate_text(value)
        return _orig_sv_init(self, master=master, value=value, name=name)

    def _en_sv_set(self, value):
        if isinstance(value, str) and value not in _SKIP_EXACT and _HAS_NON_ASCII_UI.search(value):
            value = translate_text(value)
        return _orig_sv_set(self, value)

    tk.StringVar.__init__ = _en_sv_init  # type: ignore[assignment]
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

    # 2c. Hook BaseWidget.__init__ so newly opened dialogs & dynamic widgets translate automatically
    _orig_bw_init = tk.BaseWidget.__init__

    def _en_bw_init(self, master, widgetName, cnf={}, kw={}, extra=()):
        if isinstance(cnf, dict) and "text" in cnf and isinstance(cnf["text"], str) and _HAS_NON_ASCII_UI.search(cnf["text"]):
            cnf = dict(cnf)
            cnf["text"] = translate_text(cnf["text"])
        if isinstance(kw, dict) and "text" in kw and isinstance(kw["text"], str) and _HAS_NON_ASCII_UI.search(kw["text"]):
            kw = dict(kw)
            kw["text"] = translate_text(kw["text"])
        return _orig_bw_init(self, master, widgetName, cnf, kw, extra)

    tk.BaseWidget.__init__ = _en_bw_init  # type: ignore[assignment]

    # 2d. Hook ttk.Treeview.heading & ttk.Notebook.add & tk.Toplevel.title & tk.Listbox.insert
    _orig_tv_heading = ttk.Treeview.heading

    def _en_tv_heading(self, column, option=None, **kw):
        if "text" in kw and isinstance(kw["text"], str) and _HAS_NON_ASCII_UI.search(kw["text"]):
            kw["text"] = translate_text(kw["text"])
        return _orig_tv_heading(self, column, option=option, **kw)

    ttk.Treeview.heading = _en_tv_heading  # type: ignore[assignment]

    _orig_nb_add = ttk.Notebook.add

    def _en_nb_add(self, child, **kw):
        if "text" in kw and isinstance(kw["text"], str) and _HAS_NON_ASCII_UI.search(kw["text"]):
            kw["text"] = translate_text(kw["text"])
        return _orig_nb_add(self, child, **kw)

    ttk.Notebook.add = _en_nb_add  # type: ignore[assignment]

    _orig_nb_tab = ttk.Notebook.tab

    def _en_nb_tab(self, tab_id, option=None, **kw):
        if "text" in kw and isinstance(kw["text"], str) and _HAS_NON_ASCII_UI.search(kw["text"]):
            kw["text"] = translate_text(kw["text"])
        return _orig_nb_tab(self, tab_id, option=option, **kw)

    ttk.Notebook.tab = _en_nb_tab  # type: ignore[assignment]

    _orig_wm_title = tk.Wm.wm_title

    def _en_wm_title(self, string=None):
        if isinstance(string, str) and _HAS_NON_ASCII_UI.search(string):
            string = translate_text(string)
        return _orig_wm_title(self, string)

    tk.Wm.wm_title = _en_wm_title  # type: ignore[assignment]
    tk.Wm.title = _en_wm_title  # type: ignore[assignment]

    _orig_lb_insert = tk.Listbox.insert

    def _en_lb_insert(self, index, *elements):
        new_elems = [
            translate_text(e) if isinstance(e, str) and _HAS_NON_ASCII_UI.search(e) else e
            for e in elements
        ]
        return _orig_lb_insert(self, index, *new_elems)

    tk.Listbox.insert = _en_lb_insert  # type: ignore[assignment]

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
