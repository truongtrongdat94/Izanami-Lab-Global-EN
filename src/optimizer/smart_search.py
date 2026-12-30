# -*- coding: utf-8 -*-
"""Smart Multi-Stage Optimizer v2:
1. Auto Highlight-Matched Memory on every character swap
2. Full 6! = 720 Position Sweep (2-stage: 1 fast run -> Top 15 -> final runs)
3. Distinct Beam (width=8) + Common Random Numbers (fast_runs=4)
4. 2-Swap Combo Synergy Search
5. Joint 3-Team Co-op Refinement (6 team orders + Cross-Team Swaps + Reverse Re-Opt)
"""
from __future__ import annotations

import copy
import itertools
import math
import os
import random
import statistics
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, as_completed, wait as futures_wait
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from src.combat_v2.battle_flow_controller import BattleConfig, BattleFlowController
from src.combat_v2.composite_tactic_controller import CompositeTacticController
from src.combat_v2.tactical_exercise_controller import TacticalExerciseController
from src.config.panel_config import PanelConfig
from src.data.data_loader import DataLoader
from src.data.stat_calculator import StatCalculator
from src.entities.memory_card import MemoryCard, MemoryHighlight
from src.entities_v2.battlefield_state import BattlefieldState
from src.entities_v2.enums import Position, Side
from src.optimizer.engine import BattleDataView
from src.optimizer.model import panel_from_dict
from src.utils.batch_simulator import (
    _create_composite_enemy_worker,
    _create_tactical_enemy_worker,
    _create_unit_worker,
    _silence_worker_battle_logging,
    create_simulation_tower_enemy,
)

ALLY_POSITIONS = [
    Position.ALLY_LEFT_FRONT,
    Position.ALLY_CENTER_FRONT,
    Position.ALLY_RIGHT_FRONT,
    Position.ALLY_LEFT_BACK,
    Position.ALLY_CENTER_BACK,
    Position.ALLY_RIGHT_BACK,
]
ENEMY_POSITIONS = [
    Position.ENEMY_LEFT_FRONT,
    Position.ENEMY_CENTER_FRONT,
    Position.ENEMY_RIGHT_FRONT,
    Position.ENEMY_LEFT_BACK,
    Position.ENEMY_CENTER_BACK,
    Position.ENEMY_RIGHT_BACK,
]

TeamSpec = Tuple[Tuple[Optional[int], ...], Tuple[int, ...]]
_SMART_CTX: Dict[str, Any] = {}


def _init_smart_worker(base_path: str, user_data_dir: Optional[str], panel_dict: Dict[str, Any]) -> None:
    _silence_worker_battle_logging()
    dl = DataLoader(base_path=base_path, user_data_dir=user_data_dir)
    dl.load_all()
    dl.get_tactical_exercise_enemies()
    panel = panel_from_dict(panel_dict)
    player = panel.get_player_config()
    calc = StatCalculator(dl.load_level_lerp_data(), data_loader=dl)
    _SMART_CTX.clear()
    _SMART_CTX.update(
        {
            "dl": dl,
            "panel": panel,
            "player": player,
            "calc": calc,
            "mem_cache": {},
        }
    )


def _get_mem_cards(base_dl: DataLoader, mem_ids: Sequence[int]) -> List[MemoryCard]:
    cache: Dict[int, MemoryCard] = _SMART_CTX["mem_cache"]
    cards: List[MemoryCard] = []
    for mid in mem_ids:
        if mid is None:
            continue
        c = cache.get(mid)
        if c is None:
            m = base_dl.get_memory(mid)
            if m is None:
                continue
            c = MemoryCard(
                card_id=mid,
                name=m.name,
                description=m.description,
                rarity=m.rarity,
                highlights=[MemoryHighlight(**asdict(h)) for h in m.highlights],
            )
            cache[mid] = c
        cards.append(c)
    return cards


def _build_team_units(dl, panel, player, calc, slots_6: Sequence[Optional[int]]):
    units = []
    seen: Dict[int, int] = {}
    for pos_i, cid in enumerate(slots_6):
        if cid is None or pos_i >= len(ALLY_POSITIONS):
            continue
        u = _create_unit_worker(dl, panel, player, calc, cid, Side.ALLY, ALLY_POSITIONS[pos_i])
        if u is not None:
            cnt = seen.get(cid, 0)
            if cnt > 0:
                u.unit_id = f"{u.unit_id}_dup{cnt}"
            seen[cid] = cnt + 1
            units.append(u)
    return units


def _eval_smart_batch(task: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluate 1-team candidates (Tactical or sequential Co-op with prior_teams)."""
    base_dl: DataLoader = _SMART_CTX["dl"]
    panel: PanelConfig = _SMART_CTX["panel"]
    player = _SMART_CTX["player"]
    calc: StatCalculator = _SMART_CTX["calc"]

    mode: str = task["mode"]
    enemy_list: List[Dict[str, Any]] = task["enemies"]
    max_turns: int = int(task.get("max_turns", 5))
    runs: int = max(1, int(task.get("runs", 4)))
    base_seed: int = int(task.get("base_seed", 42))
    exhaustion_debuff: float = float(task.get("exhaustion_debuff", 0.5))
    is_endless: bool = bool(task.get("is_endless", True))
    prior_teams: List[TeamSpec] = task.get("prior_teams") or []
    candidates: List[TeamSpec] = task["candidates"]

    boss_unit_id = ""
    if mode == "composite":
        for ed in enemy_list:
            if ed.get("is_boss"):
                boss_unit_id = f"E_{ed['enemy_id']}_{ed['slot']}"
                break

    prior_mem_cards = [_get_mem_cards(base_dl, m_ids) for _, m_ids in prior_teams]
    prior_cids: Set[int] = {c for p_slots, _ in prior_teams for c in p_slots if c is not None}
    prior_key = tuple((tuple(p_slots), tuple(m_ids)) for p_slots, m_ids in prior_teams)
    enemy_sig = tuple((e.get("slot"), e.get("enemy_id"), e.get("level"), e.get("hp")) for e in enemy_list)
    prefix_cache: Dict[Any, Dict[str, Any]] = _SMART_CTX.setdefault("prefix_cache", {})

    results: List[Dict[str, Any]] = []
    for cand in candidates:
        if len(cand) == 3:
            slots_6, mem_ids, level_overrides = cand
        else:
            slots_6, mem_ids = cand
            level_overrides = None
        level_overrides = dict(level_overrides) if level_overrides else {}
        saved_levels: Dict[int, Any] = {}
        _MISSING = object()
        for cid_k, lv_v in level_overrides.items():
            saved_levels[cid_k] = panel.character_levels.get(cid_k, _MISSING)
            panel.character_levels[cid_k] = int(lv_v)
        try:
            cand_mem_cards = _get_mem_cards(base_dl, mem_ids)
            scores: List[float] = []
            wins = 0
            enemy_hp_pcts: List[float] = []
            for r_idx in range(runs):
                random.seed(base_seed + r_idx * 7919)
                dl = BattleDataView(base_dl)
                bf = BattlefieldState()

                if mode == "composite":
                    bc = BattleConfig(max_turns=max_turns, enable_rdps=False)
                    can_use_prefix = bool(prior_teams) and not any(c in prior_cids for c in level_overrides)
                    if can_use_prefix:
                        ckey = (prior_key, enemy_sig, max_turns, exhaustion_debuff, is_endless, base_seed, r_idx)
                        snap = prefix_cache.get(ckey)
                        if snap is None:
                            p_bf = BattlefieldState()
                            p_units = [_build_team_units(dl, panel, player, calc, p_slots) for p_slots, _ in prior_teams]
                            for en_cfg in enemy_list:
                                en_unit = _create_composite_enemy_worker(dl, copy.deepcopy(en_cfg))
                                if en_unit is not None:
                                    p_bf.add_unit(en_unit)
                            p_ctrl = CompositeTacticController(
                                p_bf,
                                data_loader=dl,
                                config=bc,
                                narrative=None,
                                teams=p_units,
                                team_memories=[list(mc) for mc in prior_mem_cards],
                                boss_unit_id=boss_unit_id,
                                exhaustion_debuff=exhaustion_debuff,
                                is_endless=is_endless,
                            )
                            p_ctrl.execute_battle()
                            snap = p_ctrl.capture_prefix_snapshot()
                            if len(prefix_cache) >= 96:
                                prefix_cache.clear()
                            prefix_cache[ckey] = snap
                        cand_units = _build_team_units(dl, panel, player, calc, slots_6)
                        ctrl = CompositeTacticController(
                            bf,
                            data_loader=dl,
                            config=bc,
                            narrative=None,
                            teams=[],
                            team_memories=[],
                            boss_unit_id=boss_unit_id,
                            exhaustion_debuff=exhaustion_debuff,
                            is_endless=is_endless,
                        )
                        res = ctrl.execute_from_prefix(snap, cand_units, cand_mem_cards)
                    else:
                        teams_units = [_build_team_units(dl, panel, player, calc, p_slots) for p_slots, _ in prior_teams]
                        teams_units.append(_build_team_units(dl, panel, player, calc, slots_6))
                        all_mem_cards = [list(mc) for mc in prior_mem_cards] + [list(cand_mem_cards)]
                        for en_cfg in enemy_list:
                            en_unit = _create_composite_enemy_worker(dl, copy.deepcopy(en_cfg))
                            if en_unit is not None:
                                bf.add_unit(en_unit)
                        ctrl = CompositeTacticController(
                            bf,
                            data_loader=dl,
                            config=bc,
                            narrative=None,
                            teams=teams_units,
                            team_memories=all_mem_cards,
                            boss_unit_id=boss_unit_id,
                            exhaustion_debuff=exhaustion_debuff,
                            is_endless=is_endless,
                        )
                        res = ctrl.execute_battle()
                    scores.append(float(res.get("score", 0)))
                elif mode in ("tower", "hard_story"):
                    for pos_i, cid in enumerate(slots_6):
                        if cid is None or pos_i >= len(ALLY_POSITIONS):
                            continue
                        u = _create_unit_worker(dl, panel, player, calc, cid, Side.ALLY, ALLY_POSITIONS[pos_i])
                        if u is not None:
                            bf.add_unit(u)
                    for en_cfg in enemy_list:
                        en_unit = create_simulation_tower_enemy(dl, copy.deepcopy(en_cfg))
                        if en_unit is not None:
                            bf.add_unit(en_unit)
                    bf.memory_cards = list(cand_mem_cards)

                    ctrl = BattleFlowController(
                        bf,
                        data_loader=dl,
                        config=BattleConfig(max_turns=max_turns, enable_rdps=False),
                    )
                    res = ctrl.execute_battle()
                    won = (res.get("result") == "FINISHED" and res.get("winner") == "FRIEND")
                    total_en_hp = max(1, sum(e.max_hp for e in bf.enemy_team))
                    left_en_hp = sum(e.current_hp for e in bf.enemy_team if e.is_alive)
                    hp_pct_lost = max(0.0, min(1.0, (total_en_hp - left_en_hp) / total_en_hp))
                    enemy_hp_pcts.append(hp_pct_lost * 100.0)
                    if won:
                        wins += 1
                        alive_ratio = sum(1 for u in bf.friend_team if u.is_alive) / max(1, len(bf.friend_team))
                        turns_used = int(res.get("total_turns") or max_turns)
                        speed_bonus = max(0.0, (max_turns - turns_used) / max(1, max_turns))
                        scores.append(100.0 + 2.0 * alive_ratio + 1.0 * speed_bonus)
                    else:
                        scores.append(99.0 * hp_pct_lost)
                else:
                    for pos_i, cid in enumerate(slots_6):
                        if cid is None or pos_i >= len(ALLY_POSITIONS):
                            continue
                        u = _create_unit_worker(dl, panel, player, calc, cid, Side.ALLY, ALLY_POSITIONS[pos_i])
                        if u is not None:
                            bf.add_unit(u)
                    for en_cfg in enemy_list:
                        en_copy = copy.deepcopy(en_cfg)
                        pos_idx = max(0, min(5, int(en_copy.get("position", 2)) - 1))
                        en_unit = _create_tactical_enemy_worker(dl, en_copy, ENEMY_POSITIONS[pos_idx])
                        if en_unit is not None:
                            bf.add_unit(en_unit)
                    bf.memory_cards = list(cand_mem_cards)

                    ctrl = TacticalExerciseController(
                        bf,
                        BattleConfig(max_turns=max_turns, enable_rdps=False),
                        data_loader=dl,
                        narrative=None,
                    )
                    res = ctrl.execute_battle()
                    scores.append(float(res["score"]["total_score"]))
        finally:
            for cid_k, old_v in saved_levels.items():
                if old_v is _MISSING:
                    panel.character_levels.pop(cid_k, None)
                else:
                    panel.character_levels[cid_k] = old_v

        mean_val = sum(scores) / len(scores)
        entry: Dict[str, Any] = {
            "slots": list(slots_6),
            "combo": [c for c in slots_6 if c is not None],
            "memory_ids": list(mem_ids),
            "level_overrides": level_overrides,
            "mean": mean_val,
            "min": min(scores),
            "max": max(scores),
            "std": statistics.pstdev(scores) if len(scores) > 1 else 0.0,
        }
        if mode in ("tower", "hard_story"):
            entry["win_rate"] = wins * 100.0 / len(scores)
            entry["enemy_hp_pct"] = sum(enemy_hp_pcts) / max(1, len(enemy_hp_pcts))
        results.append(entry)
    return results


def _eval_3team_batch(task: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluate complete 3-team Co-op configurations jointly (for Phase 5 refinement)."""
    base_dl: DataLoader = _SMART_CTX["dl"]
    panel: PanelConfig = _SMART_CTX["panel"]
    player = _SMART_CTX["player"]
    calc: StatCalculator = _SMART_CTX["calc"]

    enemy_list: List[Dict[str, Any]] = task["enemies"]
    max_turns: int = int(task.get("max_turns", 5))
    runs: int = max(1, int(task.get("runs", 4)))
    base_seed: int = int(task.get("base_seed", 42))
    exhaustion_debuff: float = float(task.get("exhaustion_debuff", 0.5))
    is_endless: bool = bool(task.get("is_endless", True))
    # Each candidate is (t1, t2, t3) or (t1, t2, t3, level_overrides_dict)
    configs: List[Any] = task["configs"]

    boss_unit_id = ""
    for ed in enemy_list:
        if ed.get("is_boss"):
            boss_unit_id = f"E_{ed['enemy_id']}_{ed['slot']}"
            break

    _MISSING = object()
    out: List[Dict[str, Any]] = []
    for raw_cfg in configs:
        if len(raw_cfg) == 4:
            cfg3 = (raw_cfg[0], raw_cfg[1], raw_cfg[2])
            lv_ov: Dict[int, int] = dict(raw_cfg[3] or {})
        else:
            cfg3 = raw_cfg
            lv_ov = {}

        saved_levels: Dict[int, Any] = {}
        for cid_k, lv_v in lv_ov.items():
            saved_levels[cid_k] = panel.character_levels.get(cid_k, _MISSING)
            panel.character_levels[cid_k] = int(lv_v)

        try:
            mem_cards_3 = [_get_mem_cards(base_dl, m_ids) for _, m_ids in cfg3]
            scores: List[float] = []
            per_team_dmgs: List[List[float]] = [[], [], []]
            for r_idx in range(runs):
                random.seed(base_seed + r_idx * 7919)
                dl = BattleDataView(base_dl)
                bf = BattlefieldState()
                teams_units = [_build_team_units(dl, panel, player, calc, sl) for sl, _ in cfg3]
                for en_cfg in enemy_list:
                    en_unit = _create_composite_enemy_worker(dl, copy.deepcopy(en_cfg))
                    if en_unit is not None:
                        bf.add_unit(en_unit)
                bc = BattleConfig(max_turns=max_turns, enable_rdps=False)
                ctrl = CompositeTacticController(
                    bf,
                    data_loader=dl,
                    config=bc,
                    narrative=None,
                    teams=teams_units,
                    team_memories=[list(mc) for mc in mem_cards_3],
                    boss_unit_id=boss_unit_id,
                    exhaustion_debuff=exhaustion_debuff,
                    is_endless=is_endless,
                )
                res = ctrl.execute_battle()
                scores.append(float(res.get("score", 0)))
                trs = res.get("team_results") or []
                for ti in range(3):
                    dmg = float(trs[ti].get("damage_to_boss", 0)) if ti < len(trs) else 0.0
                    per_team_dmgs[ti].append(dmg)

            mean_val = sum(scores) / len(scores)
            out.append(
                {
                    "teams": [
                        {
                            "slots": list(cfg3[ti][0]),
                            "combo": [c for c in cfg3[ti][0] if c is not None],
                            "memory_ids": list(cfg3[ti][1]),
                            "level_overrides": {
                                c: lv_ov[c] for c in cfg3[ti][0] if c is not None and c in lv_ov
                            },
                            "mean": sum(per_team_dmgs[ti]) / len(per_team_dmgs[ti]),
                            "min": min(per_team_dmgs[ti]),
                            "max": max(per_team_dmgs[ti]),
                            "std": statistics.pstdev(per_team_dmgs[ti]) if len(per_team_dmgs[ti]) > 1 else 0.0,
                        }
                        for ti in range(3)
                    ],
                    "level_overrides": dict(lv_ov),
                    "mean": mean_val,
                    "min": min(scores),
                    "max": max(scores),
                    "std": statistics.pstdev(scores) if len(scores) > 1 else 0.0,
                }
            )
        finally:
            for cid_k, old_v in saved_levels.items():
                if old_v is _MISSING:
                    panel.character_levels.pop(cid_k, None)
                else:
                    panel.character_levels[cid_k] = old_v
    return out


@dataclass
class SmartSearchConfig:
    base_path: str
    user_data_dir: Optional[str]
    panel_dict: Dict[str, Any]
    mode: str  # "tactical" | "composite"
    enemies: List[Dict[str, Any]]
    max_turns: int
    pool_ids: List[int]
    fixed_ids: List[int]
    team_size: int = 5
    memory_pool_ids: List[int] = field(default_factory=list)
    memory_fixed_ids: List[int] = field(default_factory=list)
    memory_slots: int = 6
    fast_runs: int = 4
    final_runs: int = 20
    beam_width: int = 8
    max_rounds: int = 4
    workers: int = 4
    base_seed: int = 42
    exhaustion_debuff: float = 0.5
    is_endless: bool = True
    coop_3teams: bool = False
    full_720_pos: bool = True
    enable_2swap: bool = True
    optimize_link_level: bool = False
    link_level: int = 120
    orig_levels: Dict[int, int] = field(default_factory=dict)
    early_stop_win_rate: float = 0.0


def _place_team_by_position_type(dl: DataLoader, cids: Sequence[int]) -> Tuple[Optional[int], ...]:
    front, flex, back = [], [], []
    for cid in cids:
        ch = dl.get_character_by_id(cid)
        pt = getattr(ch, "position_type", 3) if ch else 3
        if pt == 1:
            front.append(cid)
        elif pt == 2:
            back.append(cid)
        else:
            flex.append(cid)

    slots: List[Optional[int]] = [None] * 6
    f_slots = [0, 1, 2]
    b_slots = [3, 4, 5]
    overflow: List[int] = []
    for cid in front:
        (slots.__setitem__(f_slots.pop(0), cid) if f_slots else overflow.append(cid))
    for cid in back:
        (slots.__setitem__(b_slots.pop(0), cid) if b_slots else overflow.append(cid))
    for cid in flex + overflow:
        if f_slots:
            slots[f_slots.pop(0)] = cid
        elif b_slots:
            slots[b_slots.pop(0)] = cid
    return tuple(slots)


def _rank_memories_for_team(
    dl: DataLoader,
    slots_6: Sequence[Optional[int]],
    mem_pool: Sequence[int],
    fixed_mems: Sequence[int],
) -> List[int]:
    chars = []
    for pos_i, cid in enumerate(slots_6):
        if cid is not None:
            ch = dl.get_character_by_id(cid)
            if ch:
                chars.append((pos_i, cid, ch))

    scored: List[Tuple[float, int]] = []
    fixed_set = set(fixed_mems)
    for mid in mem_pool:
        if mid in fixed_set:
            continue
        m = dl.get_memory(mid)
        if m is None:
            continue
        rar = float(getattr(m, "rarity", 1))
        match_score = 0.0
        highlights = getattr(m, "highlights", None) or []
        if not highlights:
            match_score = 1.0
        else:
            for h in highlights:
                if not getattr(h, "is_targeting_friendly_party", True):
                    match_score += 2.5
                    continue
                h_attr = getattr(h, "character_attribute", 0) or 0
                h_type = getattr(h, "character_type", 0) or 0
                h_role = getattr(h, "character_role", 0) or 0
                h_cid = getattr(h, "character_master_id", 0) or 0
                h_base = getattr(h, "character_base_master_id", 0) or 0
                h_team = getattr(h, "character_team_master_id", 0) or 0
                h_pos = getattr(h, "party_position", 0) or 0
                if h_attr == 0 and h_type == 0 and h_role == 0 and h_cid == 0 and h_base == 0 and h_team == 0 and h_pos == 0:
                    match_score += len(chars) * 0.8
                    continue
                for pos_i, cid, ch in chars:
                    ok = True
                    if h_attr and h_attr not in (getattr(ch, "attribute", 0), getattr(ch, "sub_attribute", 0)):
                        ok = False
                    if h_type and h_type != getattr(ch, "character_type", 0):
                        ok = False
                    if h_role and h_role != getattr(ch, "role_type", 0):
                        ok = False
                    if h_cid and h_cid != cid:
                        ok = False
                    if h_base and h_base != getattr(ch, "character_base_id", 0):
                        ok = False
                    if h_pos == 1 and pos_i >= 3:
                        ok = False
                    if h_pos == 2 and pos_i < 3:
                        ok = False
                    if ok:
                        match_score += 1.5
        scored.append((match_score * 10.0 + rar * 3.0, mid))

    scored.sort(key=lambda x: (-x[0], x[1]))
    return [mid for _, mid in scored]


def _pick_initial_memories(
    dl: DataLoader,
    slots_6: Sequence[Optional[int]],
    mem_pool: Sequence[int],
    fixed_mems: Sequence[int],
    mem_slots: int,
) -> Tuple[int, ...]:
    if mem_slots <= 0:
        return ()
    fixed = list(dict.fromkeys(fixed_mems))[:mem_slots]
    need = mem_slots - len(fixed)
    if need <= 0:
        return tuple(fixed)
    ranked = _rank_memories_for_team(dl, slots_6, mem_pool, fixed)
    return tuple(fixed + ranked[:need])


def _generate_seed_teams(
    dl: DataLoader,
    panel: PanelConfig,
    pool_c: List[int],
    fixed_c: List[int],
    team_size: int,
    prior_used: Set[int],
    rng: random.Random,
) -> List[Tuple[Optional[int], ...]]:
    need = team_size - len(fixed_c)
    if need <= 0:
        return [_place_team_by_position_type(dl, fixed_c[:team_size])]

    def char_priority(cid: int) -> Tuple[int, int, int, int]:
        ch = dl.get_character_by_id(cid)
        used_pen = 1 if cid in prior_used else 0
        rar = panel.rarities.get(cid, getattr(ch, "default_rarity", 1) if ch else 1)
        lv = panel.character_levels.get(cid, panel.character_level)
        return (used_pen, -rar, -lv, cid)

    sorted_pool = sorted(pool_c, key=char_priority)
    seeds_cids: List[List[int]] = [fixed_c + sorted_pool[:need]]

    for attr in (1, 2, 3, 4, 5, 6):
        same_attr = [c for c in sorted_pool if getattr(dl.get_character_by_id(c), "attribute", 0) == attr]
        if len(same_attr) >= 2:
            pick = same_attr[:need]
            if len(pick) < need:
                pick += [c for c in sorted_pool if c not in pick][: need - len(pick)]
            seeds_cids.append(fixed_c + pick)

    for ctype in (1, 2, 3):
        same_t = [c for c in sorted_pool if getattr(dl.get_character_by_id(c), "character_type", 0) == ctype]
        if len(same_t) >= 2:
            pick = same_t[:need]
            if len(pick) < need:
                pick += [c for c in sorted_pool if c not in pick][: need - len(pick)]
            seeds_cids.append(fixed_c + pick)

    top_slice = sorted_pool[: max(need + 5, min(28, len(sorted_pool)))]
    for _ in range(8):
        if len(top_slice) >= need:
            seeds_cids.append(fixed_c + rng.sample(top_slice, need))

    seen: Set[Tuple[int, ...]] = set()
    placed: List[Tuple[Optional[int], ...]] = []
    for cids in seeds_cids:
        key = tuple(sorted(cids))
        if key not in seen and len(cids) == team_size:
            seen.add(key)
            placed.append(_place_team_by_position_type(dl, cids))
    return placed


def _kill_executor_workers(ex: ProcessPoolExecutor) -> None:
    """Force-stop only the child worker processes owned by this executor for instant cancel."""
    try:
        ex.shutdown(wait=False, cancel_futures=True)
    except Exception:
        pass
    procs = list((getattr(ex, "_processes", None) or {}).values())
    for p in procs:
        try:
            if p.is_alive():
                p.terminate()
        except Exception:
            pass
    for p in procs:
        try:
            p.join(timeout=0.5)
        except Exception:
            pass


def _iter_futures_stop_aware(futures, stop_check: Callable[[], bool], poll_s: float = 0.25):
    """Yield completed futures as they finish, waking every poll_s to honor stop_check immediately."""
    pending = set(futures)
    while pending:
        if stop_check():
            for f in pending:
                f.cancel()
            return
        done, pending = futures_wait(pending, timeout=poll_s, return_when=FIRST_COMPLETED)
        for f in done:
            yield f
            if stop_check():
                for rem in pending:
                    rem.cancel()
                return


def _eval_candidates_parallel(
    ex: ProcessPoolExecutor,
    cfg: SmartSearchConfig,
    candidates: List[TeamSpec],
    runs: int,
    prior_teams: List[TeamSpec],
    stop_check: Callable[[], bool],
    on_step: Optional[Callable[[int, Optional[Dict[str, Any]]], None]] = None,
    allow_early_break: bool = True,
) -> List[Dict[str, Any]]:
    if not candidates:
        return []
    workers = max(1, min(int(cfg.workers or 1), os.cpu_count() or 4, len(candidates)))
    chunk_size = max(1, min(12, math.ceil(len(candidates) / (workers * 4))))
    chunks = [candidates[i : i + chunk_size] for i in range(0, len(candidates), chunk_size)]

    out: List[Dict[str, Any]] = []
    futures = [
        ex.submit(
            _eval_smart_batch,
            {
                "mode": cfg.mode,
                "enemies": cfg.enemies,
                "max_turns": cfg.max_turns,
                "runs": runs,
                "base_seed": cfg.base_seed,
                "exhaustion_debuff": cfg.exhaustion_debuff,
                "is_endless": cfg.is_endless,
                "prior_teams": prior_teams,
                "candidates": ch,
            },
        )
        for ch in chunks
    ]
    thr = float(cfg.early_stop_win_rate or 0.0) if (allow_early_break and cfg.mode in ("tower", "hard_story")) else 0.0
    for fut in _iter_futures_stop_aware(futures, stop_check):
        if stop_check():
            for f in futures:
                f.cancel()
            break
        res = fut.result()
        out.extend(res)
        best_now = max(out, key=lambda r: r["mean"]) if out else None
        if on_step:
            on_step(len(res), best_now)
        if thr > 0.0 and best_now is not None and best_now.get("win_rate", 0.0) >= thr:
            for f in futures:
                f.cancel()
            break
    out.sort(key=lambda r: r["mean"], reverse=True)
    return out


def _eval_3team_parallel(
    ex: ProcessPoolExecutor,
    cfg: SmartSearchConfig,
    configs: List[Tuple[TeamSpec, TeamSpec, TeamSpec]],
    runs: int,
    stop_check: Callable[[], bool],
    on_step: Optional[Callable[[int, Optional[Dict[str, Any]]], None]] = None,
) -> List[Dict[str, Any]]:
    if not configs:
        return []
    workers = max(1, min(int(cfg.workers or 1), os.cpu_count() or 4, len(configs)))
    chunk_size = max(1, min(6, math.ceil(len(configs) / (workers * 3))))
    chunks = [configs[i : i + chunk_size] for i in range(0, len(configs), chunk_size)]

    out: List[Dict[str, Any]] = []
    futures = [
        ex.submit(
            _eval_3team_batch,
            {
                "enemies": cfg.enemies,
                "max_turns": cfg.max_turns,
                "runs": runs,
                "base_seed": cfg.base_seed,
                "exhaustion_debuff": cfg.exhaustion_debuff,
                "is_endless": cfg.is_endless,
                "configs": ch,
            },
        )
        for ch in chunks
    ]
    for fut in _iter_futures_stop_aware(futures, stop_check):
        if stop_check():
            for f in futures:
                f.cancel()
            break
        res = fut.result()
        out.extend(res)
        if on_step:
            best_now = max(out, key=lambda r: r["mean"]) if out else None
            on_step(len(res), best_now)
    out.sort(key=lambda r: r["mean"], reverse=True)
    return out


def _dedup_by_char_set(rows: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    rows_sorted = sorted(rows, key=lambda r: r["mean"], reverse=True)
    out: List[Dict[str, Any]] = []
    seen: Set[Tuple[int, ...]] = set()
    for r in rows_sorted:
        key = tuple(sorted(r["combo"]))
        if key not in seen:
            seen.add(key)
            out.append(r)
        if len(out) >= limit:
            break
    return out


def _sweep_720_positions(
    ex: ProcessPoolExecutor,
    cfg: SmartSearchConfig,
    slots_6: Sequence[Optional[int]],
    mem_ids: Sequence[int],
    prior_teams: List[TeamSpec],
    stop_check: Callable[[], bool],
    report: Callable[[str, int, Optional[Dict[str, Any]]], None],
    final_runs: int,
) -> Optional[Dict[str, Any]]:
    """Exhaustive 2-stage sweep over ALL 6! = 720 grid placements (1 fast run -> Top 15 -> final_runs)."""
    unique_perms = list(dict.fromkeys(itertools.permutations(slots_6)))
    t_mems = tuple(mem_ids)
    cands = [(p, t_mems) for p in unique_perms]
    report(f"Bước 3/4: Vét sạch {len(cands)} vị trí 6 ô (vòng 1 nhanh)...", 0, None)
    s1 = _eval_candidates_parallel(
        ex, cfg, cands, 1, prior_teams, stop_check,
        on_step=lambda d, b: report("Bước 3/4: Đang vét 720 vị trí...", d, b),
    )
    if stop_check() or not s1:
        return s1[0] if s1 else None

    top15 = [(tuple(r["slots"]), t_mems) for r in s1[:15]]
    report(f"Bước 3/4: Kiểm chứng Top {len(top15)} vị trí tốt nhất ({final_runs} trận)...", 0, None)
    s2 = _eval_candidates_parallel(
        ex, cfg, top15, final_runs, prior_teams, stop_check,
        on_step=lambda d, b: report("Bước 3/4: Chốt vị trí tối ưu...", d, b),
    )
    return s2[0] if s2 else s1[0]


def _optimize_single_team(
    ex: ProcessPoolExecutor,
    dl: DataLoader,
    panel: PanelConfig,
    cfg: SmartSearchConfig,
    prior_teams: List[TeamSpec],
    stop_check: Callable[[], bool],
    on_status: Optional[Callable[[str, int, Optional[Dict[str, Any]]], None]],
    team_label: str = "",
) -> List[Dict[str, Any]]:
    rng = random.Random(cfg.base_seed + len(prior_teams) * 1337)
    fixed_c = list(dict.fromkeys(cfg.fixed_ids))
    pool_c = [c for c in dict.fromkeys(cfg.pool_ids) if c not in fixed_c]
    fixed_c_set = set(fixed_c)
    fixed_m = list(dict.fromkeys(cfg.memory_fixed_ids))
    pool_m = [m for m in dict.fromkeys(cfg.memory_pool_ids) if m not in fixed_m]
    fixed_m_set = set(fixed_m)

    prior_used: Set[int] = {c for p_slots, _ in prior_teams for c in p_slots if c is not None}

    eval_count = 0
    best_overall: Optional[Dict[str, Any]] = None
    verified_failed_keys: Set[Tuple[Any, ...]] = set()

    def report(phase: str, delta: int = 0, cand_best: Optional[Dict[str, Any]] = None):
        nonlocal eval_count, best_overall
        eval_count += delta
        if cand_best and (best_overall is None or cand_best["mean"] > best_overall["mean"]):
            best_overall = cand_best
        if on_status:
            prefix = f"[{team_label}] " if team_label else ""
            on_status(f"{prefix}{phase}", eval_count, best_overall)

    def _try_early_stop(cur_beam: List[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
        """For tower/hard_story: if any candidate meets early_stop_win_rate, verify with final_runs and stop early."""
        nonlocal best_overall
        thr = float(cfg.early_stop_win_rate or 0.0)
        if cfg.mode not in ("tower", "hard_story") or thr <= 0.0 or not cur_beam:
            return None
        def _vkey(r: Dict[str, Any]) -> Tuple[Any, ...]:
            return (tuple(r["slots"]), tuple(sorted(r["memory_ids"])), tuple(sorted((r.get("level_overrides") or {}).items())))
        qualifying = [
            r for r in _dedup_by_char_set(cur_beam, min(beam_width, 6))
            if r.get("win_rate", 0.0) >= thr and _vkey(r) not in verified_failed_keys
        ]
        if not qualifying:
            return None
        v_cands = [
            (tuple(r["slots"]), tuple(r["memory_ids"]), dict(r.get("level_overrides") or {}))
            for r in qualifying[:4]
        ]
        report(f"Đạt ≥{thr:.0f}% thắng! Kiểm chứng nhanh {cfg.final_runs} trận để dừng sớm...")
        verified = _eval_candidates_parallel(
            ex, cfg, v_cands, cfg.final_runs, prior_teams, stop_check,
            on_step=lambda d, b: report(f"Kiểm chứng dừng sớm ({cfg.final_runs} trận)...", d, b),
            allow_early_break=False,
        )
        if verified and verified[0].get("win_rate", 0.0) >= thr:
            verified[0]["early_stopped"] = True
            return verified
        # Update cur_beam & best_overall with real verified stats so stale 4-run lucky win_rate is cleared
        ver_by_key = {_vkey(vr): vr for vr in (verified or [])}
        for k in ver_by_key:
            verified_failed_keys.add(k)
        for idx, r in enumerate(cur_beam):
            rk = _vkey(r)
            if rk in ver_by_key:
                cur_beam[idx] = ver_by_key[rk]
        cur_beam.sort(key=lambda r: r["mean"], reverse=True)
        if cur_beam:
            best_overall = cur_beam[0]
        return None

    # ── Phase 1: Diverse seed screening (fast_runs=4 CRN) ──
    seed_slots = _generate_seed_teams(dl, panel, pool_c, fixed_c, cfg.team_size, prior_used, rng)
    seed_cands = [(sl, _pick_initial_memories(dl, sl, pool_m, fixed_m, cfg.memory_slots)) for sl in seed_slots]
    report(f"Bước 1/4: Sàng lọc {len(seed_cands)} đội khởi đầu ({cfg.fast_runs} trận)...")
    beam_res = _eval_candidates_parallel(
        ex, cfg, seed_cands, cfg.fast_runs, prior_teams, stop_check,
        on_step=lambda d, b: report("Bước 1/4: Sàng lọc đội khởi đầu...", d, b),
    )
    if stop_check() or not beam_res:
        return beam_res

    beam_width = max(1, int(cfg.beam_width or 8))
    beam = _dedup_by_char_set(beam_res, beam_width)
    early_hit = _try_early_stop(beam)
    if early_hit:
        return early_hit
    evaluated_keys: Set[Tuple[Tuple[Optional[int], ...], Tuple[int, ...]]] = {
        (tuple(r["slots"]), tuple(sorted(r["memory_ids"]))) for r in beam_res
    }

    # ── Phase 2: Multi-Beam 1-Swap with AUTO Highlight-Matched Memory on every swap ──
    for rnd in range(1, max(1, cfg.max_rounds) + 1):
        if stop_check():
            break
        prev_best_score = beam[0]["mean"]

        # 2A: Character 1-swaps (Upgrade 1: auto-match 6 memories for the new team!)
        char_neighbors: List[TeamSpec] = []
        for entry in beam:
            cur_slots = list(entry["slots"])
            cur_team_set = {c for c in cur_slots if c is not None}
            for slot_i, old_cid in enumerate(cur_slots):
                if old_cid is None or old_cid in fixed_c_set:
                    continue
                for new_cid in pool_c:
                    if new_cid in cur_team_set:
                        continue
                    new_slots = list(cur_slots)
                    new_slots[slot_i] = new_cid
                    t_slots = tuple(new_slots)
                    auto_mems = _pick_initial_memories(dl, t_slots, pool_m, fixed_m, cfg.memory_slots)
                    key = (t_slots, tuple(sorted(auto_mems)))
                    if key not in evaluated_keys:
                        evaluated_keys.add(key)
                        char_neighbors.append((t_slots, auto_mems))

        if char_neighbors:
            report(f"Bước 2/4 (Vòng {rnd}): Thử thay NV + tự khớp Memory ({len(char_neighbors)} tổ hợp)...")
            n_res = _eval_candidates_parallel(
                ex, cfg, char_neighbors, cfg.fast_runs, prior_teams, stop_check,
                on_step=lambda d, b, r=rnd: report(f"Bước 2/4 (Vòng {r}): Tối ưu NV + Memory...", d, b),
            )
            beam = _dedup_by_char_set(beam + n_res, beam_width)
            early_hit = _try_early_stop(beam)
            if early_hit:
                return early_hit

        if stop_check():
            break

        # 2B: Memory 1-swaps on top half of beam
        if cfg.memory_slots > 0 and len(pool_m) > 0:
            mem_neighbors: List[TeamSpec] = []
            for entry in beam[: max(3, beam_width // 2)]:
                t_slots = tuple(entry["slots"])
                cur_mems = list(entry["memory_ids"])
                ranked_mems = _rank_memories_for_team(dl, t_slots, pool_m, fixed_m)[:22]
                cur_mem_set = set(cur_mems)
                for m_idx, old_mid in enumerate(cur_mems):
                    if old_mid in fixed_m_set:
                        continue
                    for new_mid in ranked_mems:
                        if new_mid in cur_mem_set:
                            continue
                        nm = list(cur_mems)
                        nm[m_idx] = new_mid
                        t_mems = tuple(nm)
                        key = (t_slots, tuple(sorted(t_mems)))
                        if key not in evaluated_keys:
                            evaluated_keys.add(key)
                            mem_neighbors.append((t_slots, t_mems))
            if mem_neighbors:
                report(f"Bước 2/4 (Vòng {rnd}): Tinh chỉnh 6 thẻ Memory ({len(mem_neighbors)} tổ hợp)...")
                m_res = _eval_candidates_parallel(
                    ex, cfg, mem_neighbors, cfg.fast_runs, prior_teams, stop_check,
                    on_step=lambda d, b, r=rnd: report(f"Bước 2/4 (Vòng {r}): Tinh chỉnh Memory...", d, b),
                )
                beam = _dedup_by_char_set(beam + m_res, beam_width)
                early_hit = _try_early_stop(beam)
                if early_hit:
                    return early_hit

        if beam[0]["mean"] <= prev_best_score * 1.0005:
            break

    # ── Phase 2C: 2-Swap Combo Synergy Search (Upgrade 4) ──
    if cfg.enable_2swap and not stop_check() and len(pool_c) >= 4:
        top_entry = beam[0]
        cur_slots = list(top_entry["slots"])
        cur_set = {c for c in cur_slots if c is not None}
        swappable_slots = [i for i, c in enumerate(cur_slots) if c is not None and c not in fixed_c_set]
        # Top 12 unused candidates by rarity & level
        unused_ranked = sorted(
            [c for c in pool_c if c not in cur_set],
            key=lambda c: (
                1 if c in prior_used else 0,
                -panel.rarities.get(c, 1),
                -panel.character_levels.get(c, panel.character_level),
                c,
            ),
        )[:12]
        # Same-element or same-type pairs from top 12
        synergy_pairs: List[Tuple[int, int]] = []
        for a, b in itertools.combinations(unused_ranked, 2):
            ca, cb = dl.get_character_by_id(a), dl.get_character_by_id(b)
            if ca and cb and (
                getattr(ca, "attribute", 0) == getattr(cb, "attribute", -1)
                or getattr(ca, "character_type", 0) == getattr(cb, "character_type", -1)
            ):
                synergy_pairs.append((a, b))
        two_swap_cands: List[TeamSpec] = []
        for si, sj in itertools.combinations(swappable_slots, 2):
            for a, b in synergy_pairs[:16]:
                ns = list(cur_slots)
                ns[si], ns[sj] = a, b
                ts = tuple(ns)
                am = _pick_initial_memories(dl, ts, pool_m, fixed_m, cfg.memory_slots)
                key = (ts, tuple(sorted(am)))
                if key not in evaluated_keys:
                    evaluated_keys.add(key)
                    two_swap_cands.append((ts, am))
                if len(two_swap_cands) >= 120:
                    break
            if len(two_swap_cands) >= 120:
                break
        if two_swap_cands:
            report(f"Bước 2B: Thử cặp Combo 2 nhân vật ({len(two_swap_cands)} tổ hợp)...")
            c2_res = _eval_candidates_parallel(
                ex, cfg, two_swap_cands, cfg.fast_runs, prior_teams, stop_check,
                on_step=lambda d, b: report("Bước 2B: Đang thử cặp Combo 2 NV...", d, b),
            )
            beam = _dedup_by_char_set(beam + c2_res, beam_width)

    if stop_check():
        return beam

    # ── Phase 3: Full 6! = 720 Position Sweep on Top 1 + pairwise on rest (Upgrade 2) ──
    early_hit = _try_early_stop(beam)
    if early_hit:
        return early_hit
    if cfg.full_720_pos and beam:
        best_pos = _sweep_720_positions(
            ex, cfg, beam[0]["slots"], beam[0]["memory_ids"], prior_teams,
            stop_check, report, final_runs=max(cfg.fast_runs, 6),
        )
        if best_pos:
            beam[0] = best_pos
            early_hit = _try_early_stop(beam)
            if early_hit:
                return early_hit
            # Re-check 1-swap Memory on the newly optimized 720 position!
            if cfg.memory_slots > 0 and len(pool_m) > 0 and not stop_check():
                t_slots = tuple(best_pos["slots"])
                cur_mems = list(best_pos["memory_ids"])
                ranked_mems = _rank_memories_for_team(dl, t_slots, pool_m, fixed_m)[:20]
                cur_mem_set = set(cur_mems)
                m_cands = []
                for m_idx, old_mid in enumerate(cur_mems):
                    if old_mid in fixed_m_set:
                        continue
                    for new_mid in ranked_mems:
                        if new_mid not in cur_mem_set:
                            nm = list(cur_mems)
                            nm[m_idx] = new_mid
                            m_cands.append((t_slots, tuple(nm)))
                if m_cands:
                    m2 = _eval_candidates_parallel(
                        ex, cfg, m_cands, cfg.fast_runs, prior_teams, stop_check,
                        on_step=lambda d, b: report("Bước 3B: Chốt Memory theo vị trí mới...", d, b),
                    )
                    if m2 and m2[0]["mean"] > beam[0]["mean"]:
                        beam[0] = m2[0]
                    early_hit = _try_early_stop(beam)
                    if early_hit:
                        return early_hit

    if stop_check():
        return beam

    # ── Phase 3C: Link Level Tuning (Lv.1 vs Link Lv) on Top distinct teams ──
    distinct_top = _dedup_by_char_set(beam, min(beam_width, 8))
    if cfg.optimize_link_level and cfg.link_level > 1 and distinct_top and not stop_check():
        tune_cands: List[Any] = []
        for r in distinct_top:
            t_slots = tuple(r["slots"])
            t_mems = tuple(r["memory_ids"])
            toggleable = [
                cid for cid in t_slots
                if cid is not None and cfg.orig_levels.get(cid, panel.character_levels.get(cid, cfg.link_level)) <= cfg.link_level
            ]
            if not toggleable:
                tune_cands.append((t_slots, t_mems, {}))
                continue
            for bits in itertools.product((1, cfg.link_level), repeat=len(toggleable)):
                lv_map = dict(zip(toggleable, bits))
                tune_cands.append((t_slots, t_mems, lv_map))
        if tune_cands:
            report(f"Bước 3C: Tối ưu Link Level (Lv.1 / Lv.{cfg.link_level}) cho Top {len(distinct_top)} đội ({len(tune_cands)} tổ hợp)...")
            tuned_res = _eval_candidates_parallel(
                ex, cfg, tune_cands, max(cfg.fast_runs, 6), prior_teams, stop_check,
                on_step=lambda d, b: report(f"Bước 3C: Thử Lv.1 vs Link Lv.{cfg.link_level}...", d, b),
            )
            if tuned_res and not stop_check():
                def _diff_count(ov: Dict[int, int]) -> int:
                    return sum(
                        1 for cid_k, lv_v in ov.items()
                        if lv_v != cfg.orig_levels.get(cid_k, panel.character_levels.get(cid_k, cfg.link_level))
                    )
                best_per_team: Dict[Tuple[Any, Any], Dict[str, Any]] = {}
                for tr in tuned_res:
                    tk_key = (tuple(tr["slots"]), tuple(tr["memory_ids"]))
                    prev = best_per_team.get(tk_key)
                    if prev is None:
                        best_per_team[tk_key] = tr
                    else:
                        # Prefer higher mean; if nearly tied (within 0.05 in tower or 0.1% in dmg), prefer fewer Link Lv changes
                        tol = 0.05 if cfg.mode in ("tower", "hard_story") else max(1.0, prev["mean"] * 0.001)
                        if tr["mean"] > prev["mean"] + tol:
                            best_per_team[tk_key] = tr
                        elif abs(tr["mean"] - prev["mean"]) <= tol:
                            if _diff_count(tr.get("level_overrides") or {}) < _diff_count(prev.get("level_overrides") or {}):
                                best_per_team[tk_key] = tr
                distinct_top = sorted(best_per_team.values(), key=lambda x: x["mean"], reverse=True)

    # ── Phase 4: High-precision multi-run verification on DISTINCT Top teams ──
    verify_cands = [
        (tuple(r["slots"]), tuple(r["memory_ids"]), dict(r.get("level_overrides") or {}))
        for r in distinct_top
    ]
    report(f"Bước 4/4: Kiểm chứng {cfg.final_runs} trận cho Top {len(verify_cands)} đội KHÁC NHAU...")
    final_res = _eval_candidates_parallel(
        ex, cfg, verify_cands, cfg.final_runs, prior_teams, stop_check,
        on_step=lambda d, b: report(f"Bước 4/4: Kiểm chứng {cfg.final_runs} trận/đội...", d, b),
    )
    return final_res


def _refine_coop_3teams(
    ex: ProcessPoolExecutor,
    dl: DataLoader,
    cfg: SmartSearchConfig,
    initial_teams: List[Dict[str, Any]],
    stop_check: Callable[[], bool],
    on_status: Optional[Callable[[str, int, Optional[Dict[str, Any]]], None]],
) -> List[Dict[str, Any]]:
    """Phase 5: Joint 3-Team Refinement (6 orders + Cross-Team Swaps + Reverse Re-Opt + Final 20-run verify)."""
    if len(initial_teams) != 3:
        return initial_teams

    pool_c = list(dict.fromkeys(cfg.pool_ids))
    fixed_c_set = set(cfg.fixed_ids)
    fixed_m = list(dict.fromkeys(cfg.memory_fixed_ids))
    pool_m = [m for m in dict.fromkeys(cfg.memory_pool_ids) if m not in set(fixed_m)]

    cur_cfg: Tuple[TeamSpec, TeamSpec, TeamSpec] = (
        (tuple(initial_teams[0]["slots"]), tuple(initial_teams[0]["memory_ids"])),
        (tuple(initial_teams[1]["slots"]), tuple(initial_teams[1]["memory_ids"])),
        (tuple(initial_teams[2]["slots"]), tuple(initial_teams[2]["memory_ids"])),
    )

    eval_count = 0

    def report5(phase: str, delta: int = 0, best_obj: Optional[Dict[str, Any]] = None):
        nonlocal eval_count
        eval_count += delta
        if on_status:
            on_status(f"[Tinh chỉnh 3 đội] {phase}", eval_count, best_obj)

    # ── 5A: Test all 6 team order permutations (3! = 6) ──
    order_cands = [
        (cur_cfg[i], cur_cfg[j], cur_cfg[k])
        for i, j, k in itertools.permutations((0, 1, 2))
    ]
    report5("Bước 5A: Thử cả 6 thứ tự ra sân của 3 đội...")
    ord_res = _eval_3team_parallel(
        ex, cfg, order_cands, max(cfg.fast_runs, 4), stop_check,
        on_step=lambda d, b: report5("Bước 5A: Thử 6 thứ tự ra sân...", d, b),
    )
    if stop_check() or not ord_res:
        return initial_teams

    best_3 = ord_res[0]
    cur_cfg = tuple((tuple(t["slots"]), tuple(t["memory_ids"])) for t in best_3["teams"])  # type: ignore[assignment]

    # ── 5B: Cross-Team Character Swaps (Team 1 <-> 2 <-> 3, up to 2 passes) ──
    for p_idx in range(2):
        if stop_check():
            break
        swap_cands: List[Tuple[TeamSpec, TeamSpec, TeamSpec]] = []
        seen_3: Set[Any] = set()
        for tA, tB in ((0, 1), (0, 2), (1, 2)):
            sA, sB = list(cur_cfg[tA][0]), list(cur_cfg[tB][0])
            setA, setB = {c for c in sA if c is not None}, {c for c in sB if c is not None}
            for i, cA in enumerate(sA):
                if cA is None or cA in fixed_c_set:
                    continue
                for j, cB in enumerate(sB):
                    if cB is None or cB in fixed_c_set or cA == cB:
                        continue
                    if cB in setA or cA in setB:
                        continue
                    nsA, nsB = list(sA), list(sB)
                    nsA[i], nsB[j] = cB, cA
                    tsA, tsB = tuple(nsA), tuple(nsB)
                    mA = _pick_initial_memories(dl, tsA, pool_m, fixed_m, cfg.memory_slots)
                    mB = _pick_initial_memories(dl, tsB, pool_m, fixed_m, cfg.memory_slots)
                    cand_list = list(cur_cfg)
                    cand_list[tA] = (tsA, mA)
                    cand_list[tB] = (tsB, mB)
                    cand3 = (cand_list[0], cand_list[1], cand_list[2])
                    key = tuple(tuple(sorted(c for c in t[0] if c is not None)) for t in cand3)
                    if key not in seen_3:
                        seen_3.add(key)
                        swap_cands.append(cand3)
        if not swap_cands:
            break
        report5(f"Bước 5B (Lượt {p_idx + 1}): Đổi chéo nhân vật giữa 3 đội ({len(swap_cands)} cách)...")
        s_res = _eval_3team_parallel(
            ex, cfg, swap_cands, cfg.fast_runs, stop_check,
            on_step=lambda d, b, p=p_idx + 1: report5(f"Bước 5B (Lượt {p}): Đổi chéo Đội 1↔2↔3...", d, b),
        )
        if s_res and s_res[0]["mean"] > best_3["mean"] * 1.001:
            best_3 = s_res[0]
            cur_cfg = tuple((tuple(t["slots"]), tuple(t["memory_ids"])) for t in best_3["teams"])  # type: ignore[assignment]
        else:
            break

    # ── 5C: Reverse Re-Optimization (re-optimize Team 1 given 2 & 3, then Team 2 given 1 & 3) ──
    for t_idx in (0, 1):
        if stop_check():
            break
        reopt_cands: List[Tuple[TeamSpec, TeamSpec, TeamSpec]] = []
        sT = list(cur_cfg[t_idx][0])
        setT = {c for c in sT if c is not None}
        other_cids = {
            c for oi, (o_slots, _) in enumerate(cur_cfg) if oi != t_idx
            for c in o_slots if c is not None
        }
        for slot_i, old_c in enumerate(sT):
            if old_c is None or old_c in fixed_c_set:
                continue
            for new_c in pool_c:
                if new_c in setT or new_c in other_cids:
                    continue
                ns = list(sT)
                ns[slot_i] = new_c
                ts = tuple(ns)
                nm = _pick_initial_memories(dl, ts, pool_m, fixed_m, cfg.memory_slots)
                cl = list(cur_cfg)
                cl[t_idx] = (ts, nm)
                reopt_cands.append((cl[0], cl[1], cl[2]))
        if reopt_cands:
            report5(f"Bước 5C: Tối ưu ngược Đội {t_idx + 1} theo tổng 3 đội ({len(reopt_cands)} cách)...")
            r_res = _eval_3team_parallel(
                ex, cfg, reopt_cands, cfg.fast_runs, stop_check,
                on_step=lambda d, b, ti=t_idx + 1: report5(f"Bước 5C: Tối ưu ngược Đội {ti}...", d, b),
            )
            if r_res and r_res[0]["mean"] > best_3["mean"] * 1.001:
                best_3 = r_res[0]
                cur_cfg = tuple((tuple(t["slots"]), tuple(t["memory_ids"])) for t in best_3["teams"])  # type: ignore[assignment]

    if stop_check():
        return _format_3team_output(best_3)

    # ── 5C-Link: Fast Joint Link Level Optimization (Lv.1 vs Link Lv) on finalized 3 teams ──
    cur_lv_ov: Dict[int, int] = {}
    if cfg.optimize_link_level and cfg.link_level > 1 and not stop_check():
        decided_cids: Set[int] = set()
        def _diff_cnt_3(ov: Dict[int, int]) -> int:
            return sum(
                1 for cid_k, lv_v in ov.items()
                if lv_v != cfg.orig_levels.get(cid_k, cfg.link_level)
            )
        for ti in (0, 1, 2):
            if stop_check():
                break
            toggleable = []
            for cid in cur_cfg[ti][0]:
                if cid is not None and cid not in decided_cids and cid not in toggleable:
                    if cfg.orig_levels.get(cid, cfg.link_level) <= cfg.link_level:
                        toggleable.append(cid)
            if not toggleable:
                continue
            lv_cands: List[Any] = []
            for bits in itertools.product((1, cfg.link_level), repeat=len(toggleable)):
                merged_ov = dict(cur_lv_ov)
                for c, lv in zip(toggleable, bits):
                    merged_ov[c] = lv
                lv_cands.append((cur_cfg[0], cur_cfg[1], cur_cfg[2], merged_ov))
            report5(f"Bước 5D: Tối ưu Link Level (Lv.1 / Lv.{cfg.link_level}) cho Đội {ti + 1}/3 ({len(lv_cands)} tổ hợp)...")
            lv_res = _eval_3team_parallel(
                ex, cfg, lv_cands, max(cfg.fast_runs, 6), stop_check,
                on_step=lambda d, b, t=ti + 1: report5(f"Bước 5D: Thử Lv.1 vs Link Lv.{cfg.link_level} (Đội {t}/3)...", d, b),
            )
            if lv_res and not stop_check():
                best_lv = lv_res[0]
                tol = max(1.0, best_lv["mean"] * 0.001)
                for cand_r in lv_res[1:]:
                    if cand_r["mean"] >= best_lv["mean"] - tol:
                        if _diff_cnt_3(cand_r.get("level_overrides") or {}) < _diff_cnt_3(best_lv.get("level_overrides") or {}):
                            best_lv = cand_r
                cur_lv_ov = dict(best_lv.get("level_overrides") or {})
                best_3 = best_lv
            decided_cids.update(toggleable)

    if stop_check():
        return _format_3team_output(best_3)

    # ── 5E: Final multi-run verification of the finalized 3-team plan ──
    report5(f"Bước 5E: Kiểm chứng cuối {cfg.final_runs} trận cho tổng cả 3 đội...")
    fin_cand = (cur_cfg[0], cur_cfg[1], cur_cfg[2], cur_lv_ov) if cur_lv_ov else cur_cfg
    fin = _eval_3team_parallel(
        ex, cfg, [fin_cand], cfg.final_runs, stop_check,
        on_step=lambda d, b: report5(f"Bước 5E: Chốt tổng 3 đội ({cfg.final_runs} trận)...", d, b),
    )
    if fin:
        best_3 = fin[0]
    return _format_3team_output(best_3)


def _format_3team_output(best_3: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return 3 team dicts with per-team damage AND cumulative total attached."""
    teams = best_3["teams"]
    out: List[Dict[str, Any]] = []
    running_mean = 0.0
    for i, t in enumerate(teams):
        running_mean += t["mean"]
        entry = dict(t)
        if i == 2:
            # Show total 3-team verified mean/min/max on Team 3 summary line
            entry["total_3team_mean"] = best_3["mean"]
            entry["total_3team_min"] = best_3["min"]
            entry["total_3team_max"] = best_3["max"]
        out.append(entry)
    return out


def run_smart_search(
    cfg: SmartSearchConfig,
    stop_check: Callable[[], bool],
    on_status: Optional[Callable[[str, int, Optional[Dict[str, Any]]], None]] = None,
) -> Dict[str, Any]:
    dl = DataLoader(base_path=cfg.base_path, user_data_dir=cfg.user_data_dir)
    dl.load_all()
    panel = panel_from_dict(cfg.panel_dict)
    workers = max(1, min(int(cfg.workers or 1), os.cpu_count() or 4))

    ex = ProcessPoolExecutor(
        max_workers=workers,
        initializer=_init_smart_worker,
        initargs=(cfg.base_path, cfg.user_data_dir, cfg.panel_dict),
    )
    aborted = False
    try:
        if cfg.mode == "composite" and cfg.coop_3teams:
            prior: List[TeamSpec] = []
            coop_teams: List[Dict[str, Any]] = []
            for t_num in (1, 2, 3):
                if stop_check():
                    aborted = True
                    break
                # Keep per-team search snappy since Phase 5 refines all 3 jointly (Phase 5 uses Auto Link Lv)
                sub_cfg = copy.copy(cfg)
                sub_cfg.final_runs = max(cfg.fast_runs, 6)
                sub_cfg.beam_width = min(cfg.beam_width, 5)
                sub_cfg.max_rounds = min(cfg.max_rounds, 3)
                sub_cfg.optimize_link_level = False
                res = _optimize_single_team(
                    ex, dl, panel, sub_cfg, prior, stop_check, on_status, team_label=f"Đội {t_num}/3"
                )
                if not res:
                    break
                best_t = res[0]
                coop_teams.append(best_t)
                prior.append((tuple(best_t["slots"]), tuple(best_t["memory_ids"])))

            if len(coop_teams) == 3 and not stop_check():
                coop_teams = _refine_coop_3teams(ex, dl, cfg, coop_teams, stop_check, on_status)

            aborted = bool(stop_check())
            return {
                "is_3team": True,
                "results": coop_teams,
                "coop_teams": coop_teams,
            }
        else:
            res = _optimize_single_team(ex, dl, panel, cfg, [], stop_check, on_status, team_label="")
            aborted = bool(stop_check())
            return {
                "is_3team": False,
                "results": res,
                "coop_teams": [],
            }
    except Exception:
        aborted = True
        raise
    finally:
        if aborted or stop_check():
            _kill_executor_workers(ex)
        else:
            ex.shutdown(wait=True)
