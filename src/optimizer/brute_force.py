# -*- coding: utf-8 -*-
"""Exhaustive Brute-Force Team & Memory Optimizer for Tactical Exercise & Combined Tactical Exercise (Co-op)."""
from __future__ import annotations

import copy
import itertools
import math
import os
import random
import statistics
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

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

_WORKER_CTX: Dict[str, Any] = {}


def _init_worker(base_path: str, user_data_dir: Optional[str], panel_dict: Dict[str, Any]) -> None:
    _silence_worker_battle_logging()
    dl = DataLoader(base_path=base_path, user_data_dir=user_data_dir)
    dl.load_all()
    dl.get_tactical_exercise_enemies()
    panel = panel_from_dict(panel_dict)
    player = panel.get_player_config()
    calc = StatCalculator(dl.load_level_lerp_data(), data_loader=dl)
    _WORKER_CTX.clear()
    _WORKER_CTX.update(
        {
            "dl": dl,
            "panel": panel,
            "player": player,
            "calc": calc,
            "mem_cache": {},
        }
    )


def _get_memory_cards(base_dl: DataLoader, memory_ids: Tuple[int, ...]) -> List[MemoryCard]:
    cache: Dict[int, MemoryCard] = _WORKER_CTX["mem_cache"]
    cards: List[MemoryCard] = []
    for mid in memory_ids:
        if mid is None:
            continue
        card = cache.get(mid)
        if card is None:
            m = base_dl.get_memory(mid)
            if m is None:
                continue
            card = MemoryCard(
                card_id=mid,
                name=m.name,
                description=m.description,
                rarity=m.rarity,
                highlights=[MemoryHighlight(**asdict(h)) for h in m.highlights],
            )
            cache[mid] = card
        cards.append(card)
    return cards


def _eval_batch(task: Dict[str, Any]) -> List[Dict[str, Any]]:
    base_dl: DataLoader = _WORKER_CTX["dl"]
    panel: PanelConfig = _WORKER_CTX["panel"]
    player = _WORKER_CTX["player"]
    calc: StatCalculator = _WORKER_CTX["calc"]

    mode: str = task["mode"]  # "tactical" or "composite"
    enemy_list: List[Dict[str, Any]] = task["enemies"]
    max_turns: int = int(task.get("max_turns", 5))
    runs: int = max(1, int(task.get("runs", 10)))
    base_seed: int = int(task.get("base_seed", 42))
    exhaustion_debuff: float = float(task.get("exhaustion_debuff", 0.5))
    is_endless: bool = bool(task.get("is_endless", True))
    # Each item is (char_combo_tuple, mem_combo_tuple)
    pairs: List[Tuple[Tuple[int, ...], Tuple[int, ...]]] = task["pairs"]

    boss_unit_id = ""
    if mode == "composite":
        for ed in enemy_list:
            if ed.get("is_boss"):
                boss_unit_id = f"E_{ed['enemy_id']}_{ed['slot']}"
                break

    results: List[Dict[str, Any]] = []
    for combo, mem_ids in pairs:
        mem_cards = _get_memory_cards(base_dl, mem_ids)
        scores: List[float] = []
        wins = 0
        enemy_hp_pcts: List[float] = []
        for r_idx in range(runs):
            random.seed(base_seed + r_idx * 7919)
            dl = BattleDataView(base_dl)
            bf = BattlefieldState()

            if mode == "composite":
                team_units = []
                for slot_i, cid in enumerate(combo):
                    if slot_i >= len(ALLY_POSITIONS):
                        break
                    u = _create_unit_worker(dl, panel, player, calc, cid, Side.ALLY, ALLY_POSITIONS[slot_i])
                    if u is not None:
                        team_units.append(u)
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
                    teams=[team_units],
                    team_memories=[list(mem_cards)],
                    boss_unit_id=boss_unit_id,
                    exhaustion_debuff=exhaustion_debuff,
                    is_endless=is_endless,
                )
                res = ctrl.execute_battle()
                scores.append(float(res.get("score", 0)))
            elif mode in ("tower", "hard_story"):
                for slot_i, cid in enumerate(combo):
                    if slot_i >= len(ALLY_POSITIONS):
                        break
                    u = _create_unit_worker(dl, panel, player, calc, cid, Side.ALLY, ALLY_POSITIONS[slot_i])
                    if u is not None:
                        bf.add_unit(u)
                for en_cfg in enemy_list:
                    en_unit = create_simulation_tower_enemy(dl, copy.deepcopy(en_cfg))
                    if en_unit is not None:
                        bf.add_unit(en_unit)
                bf.memory_cards = list(mem_cards)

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
                for slot_i, cid in enumerate(combo):
                    if slot_i >= len(ALLY_POSITIONS):
                        break
                    u = _create_unit_worker(dl, panel, player, calc, cid, Side.ALLY, ALLY_POSITIONS[slot_i])
                    if u is not None:
                        bf.add_unit(u)
                for en_cfg in enemy_list:
                    en_copy = copy.deepcopy(en_cfg)
                    pos_idx = max(0, min(5, int(en_copy.get("position", 2)) - 1))
                    en_unit = _create_tactical_enemy_worker(dl, en_copy, ENEMY_POSITIONS[pos_idx])
                    if en_unit is not None:
                        bf.add_unit(en_unit)
                bf.memory_cards = list(mem_cards)

                ctrl = TacticalExerciseController(
                    bf,
                    BattleConfig(max_turns=max_turns, enable_rdps=False),
                    data_loader=dl,
                    narrative=None,
                )
                res = ctrl.execute_battle()
                scores.append(float(res["score"]["total_score"]))

        mean_val = sum(scores) / len(scores)
        min_val = min(scores)
        max_val = max(scores)
        std_val = statistics.pstdev(scores) if len(scores) > 1 else 0.0
        entry: Dict[str, Any] = {
            "combo": list(combo),
            "memory_ids": list(mem_ids),
            "mean": mean_val,
            "min": min_val,
            "max": max_val,
            "std": std_val,
        }
        if mode in ("tower", "hard_story"):
            entry["win_rate"] = wins * 100.0 / len(scores)
            entry["enemy_hp_pct"] = sum(enemy_hp_pcts) / max(1, len(enemy_hp_pcts))
        results.append(entry)
    return results


@dataclass
class BruteForceConfig:
    base_path: str
    user_data_dir: Optional[str]
    panel_dict: Dict[str, Any]
    mode: str  # "tactical" | "composite"
    enemies: List[Dict[str, Any]]
    max_turns: int
    pool_ids: List[int]
    fixed_ids: List[int]
    team_size: int
    memory_ids: List[int] = field(default_factory=list)  # used when memory_mode == "fixed"
    runs_per_combo: int = 10
    workers: int = 4
    base_seed: int = 42
    exhaustion_debuff: float = 0.5
    is_endless: bool = True
    # Memory brute-force fields
    memory_mode: str = "fixed"  # "fixed" | "two_stage" | "brute_all"
    memory_pool_ids: List[int] = field(default_factory=list)
    memory_fixed_ids: List[int] = field(default_factory=list)
    memory_slots: int = 6
    stage1_top_n: int = 10


def count_combinations(pool_size: int, fixed_size: int, team_size: int) -> int:
    need = team_size - fixed_size
    if need < 0 or need > pool_size:
        return 0
    return math.comb(pool_size, need)


def _run_pairs(
    ex: ProcessPoolExecutor,
    cfg: BruteForceConfig,
    pairs: List[Tuple[Tuple[int, ...], Tuple[int, ...]]],
    stop_check: Callable[[], bool],
    on_progress: Optional[Callable[[int, int, Optional[Dict[str, Any]]], None]],
    top_k: int,
    done_offset: int = 0,
    grand_total: Optional[int] = None,
) -> List[Dict[str, Any]]:
    total = len(pairs)
    if total == 0:
        return []
    workers = max(1, min(int(cfg.workers or 1), os.cpu_count() or 4, total))
    chunk_size = max(1, min(8, math.ceil(total / (workers * 6))))
    chunks = [pairs[i : i + chunk_size] for i in range(0, total, chunk_size)]

    best_results: List[Dict[str, Any]] = []
    done = 0
    report_total = grand_total if grand_total is not None else total

    futures = [
        ex.submit(
            _eval_batch,
            {
                "mode": cfg.mode,
                "enemies": cfg.enemies,
                "max_turns": cfg.max_turns,
                "runs": cfg.runs_per_combo,
                "base_seed": cfg.base_seed,
                "exhaustion_debuff": cfg.exhaustion_debuff,
                "is_endless": cfg.is_endless,
                "pairs": chunk,
            },
        )
        for chunk in chunks
    ]
    for fut in as_completed(futures):
        if stop_check():
            for f in futures:
                f.cancel()
            break
        batch_res = fut.result()
        best_results.extend(batch_res)
        best_results.sort(key=lambda r: r["mean"], reverse=True)
        if len(best_results) > top_k:
            best_results = best_results[:top_k]
        done += len(batch_res)
        if on_progress:
            on_progress(done_offset + done, report_total, best_results[0] if best_results else None)

    return best_results


def run_brute_force(
    cfg: BruteForceConfig,
    stop_check: Callable[[], bool],
    on_progress: Optional[Callable[[int, int, Optional[Dict[str, Any]]], None]] = None,
    top_k: int = 30,
) -> List[Dict[str, Any]]:
    """Exhaustively simulate Character and/or Memory combinations and return Top-K by mean score."""
    fixed_c = list(dict.fromkeys(cfg.fixed_ids))
    pool_c = [cid for cid in dict.fromkeys(cfg.pool_ids) if cid not in fixed_c]
    need_c = cfg.team_size - len(fixed_c)
    if need_c < 0 or need_c > len(pool_c):
        raise ValueError(f"Số nhân vật không hợp lệ: cố định={len(fixed_c)}, ứng viên={len(pool_c)}, cỡ đội={cfg.team_size}")

    char_combos = [tuple(fixed_c) + comb for comb in itertools.combinations(pool_c, need_c)]
    if not char_combos:
        return []

    mem_mode = cfg.memory_mode or "fixed"
    if mem_mode in ("two_stage", "brute_all") and cfg.memory_slots > 0:
        fixed_m = list(dict.fromkeys(cfg.memory_fixed_ids))
        pool_m = [mid for mid in dict.fromkeys(cfg.memory_pool_ids) if mid not in fixed_m]
        target_m = min(cfg.memory_slots, len(fixed_m) + len(pool_m))
        need_m = target_m - len(fixed_m)
        if need_m < 0 or need_m > len(pool_m):
            raise ValueError(f"Số thẻ Memory không hợp lệ: cố định={len(fixed_m)}, ứng viên={len(pool_m)}, số ô={cfg.memory_slots}")
        mem_combos = [tuple(fixed_m) + comb for comb in itertools.combinations(pool_m, need_m)]
    else:
        mem_combos = [tuple(cfg.memory_ids or [])]

    workers = max(1, min(int(cfg.workers or 1), os.cpu_count() or 4))

    with ProcessPoolExecutor(
        max_workers=workers,
        initializer=_init_worker,
        initargs=(cfg.base_path, cfg.user_data_dir, cfg.panel_dict),
    ) as ex:
        if mem_mode == "brute_all":
            all_pairs = [(c, m) for c in char_combos for m in mem_combos]
            return _run_pairs(ex, cfg, all_pairs, stop_check, on_progress, top_k=top_k)

        if mem_mode == "two_stage" and len(mem_combos) > 1:
            # Stage 1: exhaustive over all character combos using fixed memories (or first mem combo)
            s1_mem = tuple(cfg.memory_fixed_ids) if cfg.memory_fixed_ids else tuple(cfg.memory_ids or [])
            s1_pairs = [(c, s1_mem) for c in char_combos]
            top_n = max(1, min(int(cfg.stage1_top_n or 10), len(char_combos)))
            grand_total = len(s1_pairs) + top_n * len(mem_combos)

            s1_best = _run_pairs(
                ex, cfg, s1_pairs, stop_check, on_progress,
                top_k=top_n, done_offset=0, grand_total=grand_total,
            )
            if stop_check() or not s1_best:
                return s1_best

            # Stage 2: exhaustive over ALL memory combos for each Top-N team
            s2_pairs = [(tuple(r["combo"]), m) for r in s1_best for m in mem_combos]
            return _run_pairs(
                ex, cfg, s2_pairs, stop_check, on_progress,
                top_k=top_k, done_offset=len(s1_pairs), grand_total=grand_total,
            )

        # Default: fixed memory set
        pairs = [(c, mem_combos[0]) for c in char_combos]
        return _run_pairs(ex, cfg, pairs, stop_check, on_progress, top_k=top_k)
