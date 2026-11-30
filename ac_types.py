# ac_types.py
# New Action Command types built on top of timing_bar() and qte_test()
# Exported API: run_ac(ac=..., **kwargs)

import math
from roguelike.infrastructure.qte_random import with_qte_rng
import time
from typing import Dict, Any, List, Tuple
from shm_timing import timing_bar
import qte_test as qte  

# ==========================================
# 內部輔助函數
# ==========================================

def _phase_info(res: Dict[str, Any]) -> Tuple[str, float]:
    """從 timing_bar() 的結果計算「早/晚」與帶符號誤差(ms)。"""
    t0   = res.get("t_start", 0.0)
    tp   = res.get("t_press") or t0
    params = res.get("params", {})
    hz   = params.get("freq_hz", 0.8)
    omg  = 2 * math.pi * hz
    dt   = tp - t0
    
    if omg != 0:
        k = round((omg * dt) / math.pi)
        tctr = k * math.pi / omg
    else:
        tctr = 0.0
        
    dms  = (dt - tctr) * 1000.0
    return ("early" if dms < 0 else "late"), dms

def _default_zones():
    return [
        ("perfect", 30.0, (255, 236, 120)),
        ("great",   70.0, (100, 220, 180)),
        ("good",   120.0, (120, 160, 240)),
    ]

def _default_mult_attack():
    return {"perfect": 1.44, "great": 1.00, "good": 0.70, "miss": 0.00}

def _get_worst_rating(ratings: List[str]) -> str:
    """從多個 rating 中找出最差的，用作整體評價。"""
    order = {"perfect": 4, "great": 3, "good": 2, "miss": 1}
    valid_ratings = [r for r in ratings if r]
    if not valid_ratings:
        return "miss"
    return min(valid_ratings, key=lambda r: order.get(r.lower(), 0))

def _make_log_entry(step_name: str, res: dict, mult: float = 1.0, extra: dict | None = None) -> dict:
    """建立統一的 log 條目格式"""
    if "signed_error_ms" in res:
        side = res.get("side", "none")
        signed_ms = res["signed_error_ms"]
    else:
        side, signed_ms = _phase_info(res)
        
    entry = {
        "step": step_name,
        "rating": res.get("rating", "miss").lower(),
        "error_ms": res.get("error_ms", 0.0),
        "side": side,
        "signed_error_ms": signed_ms,
        "mult": mult
    }
    if extra:
        entry.update(extra)
    return entry

def _build_standard_result(
    ac_type: str, ok: bool, rating: str, total_mult: float,
    error_ms: float, signed_error_ms: float, side: str,
    log: List[dict], **kwargs
) -> dict:
    """建立統一的回傳字典格式"""
    out = {
        "type": ac_type,
        "ok": ok,
        "rating": rating.lower(),
        "total_mult": total_mult,
        "error_ms": error_ms,
        "signed_error_ms": signed_error_ms,
        "side": side,
        "log": log
    }
    out.update(kwargs)
    return out

def _announce(title: str, desc: str = "", delay: float = 0.3, color_bg: tuple = (0, 50, 100), qte_id: str = ""):
    """美化輸出並提供玩家反應緩衝時間，同時支援顯示 QTE ID"""
    qte.clear_stdin()
    id_display = f" {qte.fg(200, 200, 200)}[ID: {qte_id}]{qte.RESET}" if qte_id else ""
    print(f"\n{qte.bg(*color_bg)}{qte.fg(255, 255, 255)}{qte.BOLD} {title}{id_display} {qte.RESET}")
    if desc:
        print(f"{qte.fg(180, 180, 180)}{desc}{qte.RESET}")
    time.sleep(delay)

def _merge_composite(ac_type: str, results: List[dict]) -> dict:
    """自動合併多個 run_ac 的結果，生成複合技的最終報告"""
    ok = all(r.get("ok", False) for r in results)
    ratings = [r.get("rating", "miss") for r in results]
    worst_rating = _get_worst_rating(ratings)
    
    total_mult = 1.0
    errors = []
    combined_log = []
    
    for r in results:
        total_mult *= r.get("total_mult", 1.0)
        errors.append(r.get("error_ms", 0.0))
        if "log" in r:
            combined_log.extend(r["log"])
            
    avg_error = sum(errors) / len(errors) if errors else 0.0
    
    return _build_standard_result(
        ac_type=ac_type,
        ok=ok,
        rating=worst_rating,
        total_mult=total_mult if ok else 0.0,
        error_ms=avg_error,
        signed_error_ms=0.0,
        side="none",
        log=combined_log
    )

# ==========================================
# 核心調用入口
# ==========================================
@with_qte_rng
def run_ac(
    ac: str = "single",
    *,
    zones: list | dict | None = None,
    ac_params: dict | None = None,
    mult_map: dict | None = None,
    combine: str = "product",
    steps: int = 3,
    speedup: float = 1.12,
    break_on_miss: bool = True,
    parry_map: dict | None = None,
    verbose: bool = True,
) -> dict:
    
    if zones is None and ac in ("single", "double", "chain", "parry"):
        zones = _default_zones()
    
    # 複製一份避免修改到外部傳入的字典
    ac_params = dict(ac_params) if ac_params is not None else {}

    p = dict(
        zones=zones, print_result=False,
        fallback_name="miss", fallback_rgb=(80, 80, 80),
        length=25, fps=60, freq_hz=0.8, transition=1.0, zone_alpha=1.0,
        edge_rgb=(100, 100, 100), edge_outer_rgb=(60, 60, 60), center_rgb=(255, 215, 0),
        dot_char="●"
    )
    p.update(ac_params) 
    mm = mult_map or _default_mult_attack()

    # ==========================================
    # 原版 shm_timing QTE (支援 prompt)
    # ==========================================
    if ac == "single":
        if verbose and "prompt" not in ac_params: 
            _announce("【精準打擊】", "游標至中心時按下 Enter！", delay=0.2, qte_id=ac)
        res = timing_bar(**p)
        side, signed_ms = _phase_info(res)
        rating_lower = res["rating"].lower()
        mult = mm.get(rating_lower, mm.get("miss", 0.0))
        return _build_standard_result("single", rating_lower != "miss", rating_lower, mult, res.get("error_ms", 0.0), signed_ms, side, [_make_log_entry("single", res, mult)])

    elif ac == "double":
        if verbose: _announce("【雙重連擊】", "準備進行連續兩次精準打擊！", delay=0.3, qte_id=ac)
        log, totals, errors, signed_errors, ratings = [], [], [], [], []
        for i in range(2):
            q = dict(p); q["prompt"] = ac_params.get("prompt", f"雙段 {i+1}/2")
            res = timing_bar(**q)
            side, signed_ms = _phase_info(res)
            rating_lower = res.get("rating", "miss").lower()
            m = mm.get(rating_lower, mm.get("miss", 0.0))
            totals.append(m); errors.append(res.get("error_ms", 0.0)); signed_errors.append(signed_ms); ratings.append(rating_lower)
            log.append(_make_log_entry(f"double_{i+1}", res, m))
            if rating_lower == "miss" and break_on_miss: break
            
        total_mult = (totals[0] * totals[1]) if len(totals) == 2 else 0.0
        ok = all(m > 0 for m in totals) and len(totals) == 2
        return _build_standard_result("double", ok, _get_worst_rating(ratings), total_mult if ok else 0.0, sum(errors)/max(1, len(errors)), sum(signed_errors)/max(1, len(signed_errors)), "none", log, parts=totals)

    elif ac == "chain":
        if verbose: _announce(f"【高速連斬】", f"維持節奏，連續 {steps} 段！", delay=0.4, qte_id=ac)
        log, errors, signed_errors, ratings = [], [], [], []
        streak, total_mult, ok, hz0 = 0, 1.0, True, p["freq_hz"]
        for i in range(steps):
            p_i = dict(p, freq_hz=hz0 * (speedup ** i), prompt=ac_params.get("prompt", f"連段 {i+1}/{steps}"))
            res = timing_bar(**p_i)
            side, signed_ms = _phase_info(res)
            rating_lower = res.get("rating", "miss").lower()
            m = mm.get(rating_lower, mm.get("miss", 0.0))
            errors.append(res.get("error_ms", 0.0)); signed_errors.append(signed_ms); ratings.append(rating_lower)
            log.append(_make_log_entry(f"chain_{i+1}", res, m, {"freq_hz": p_i["freq_hz"]}))
            if rating_lower == "miss":
                ok = False
                if break_on_miss: break
            else:
                streak += 1; total_mult *= max(0.0, m)
                
        return _build_standard_result("chain", (ok and streak > 0), _get_worst_rating(ratings), total_mult if ok else 0.0, sum(errors)/max(1, len(errors)), 0.0, "none", log, streak=streak, steps=steps)

    elif ac == "parry":
        parry_map = parry_map or {"perfect":"counter", "great":"parry", "good":"parry", "miss":"hit"}
        p["prompt"] = ac_params.get("prompt", "【招架】抓準敵方攻擊瞬間！")
        res = timing_bar(**p)
        side, signed_ms = _phase_info(res)
        rating_lower = res.get("rating", "miss").lower()
        outcome = parry_map.get(rating_lower, "hit")
        return _build_standard_result("parry", outcome in ("parry", "counter"), rating_lower, 1.0, res.get("error_ms", 0.0), signed_ms, side, [_make_log_entry("parry", res, 1.0, {"outcome": outcome})], outcome=outcome)

    # ==========================================
    # 基礎 qte_test QTE (已支援 prompt 參數及安全容錯)
    # ==========================================
    elif ac in ("charge", "mash", "focus", "balance", "intercept", "path", "cover"):
        func_map = {
            "charge": qte.qte_charge_bar, 
            "mash": qte.qte_button_mash, 
            "focus": qte.qte_shrinking_focus, 
            "balance": qte.qte_balance_survive, 
            "intercept": qte.qte_rhythm_intercept, 
            "path": qte.qte_path_nodes, 
            "cover": qte.qte_tracking_cover
        }
        
        # 由於現在 qte 支援 prompt 和 **kwargs 容錯，不再需要手動 pop
        
        if verbose and ac not in getattr(run_ac, "_is_nested", []):
            title_map = {
                "charge": "蓄力", "mash": "連打", "focus": "對焦", 
                "balance": "平衡", "intercept": "攔截", "path": "路徑", "cover": "掩護"
            }
            title = f"【{title_map.get(ac, ac.capitalize())}】"
            # 由於 qte 自己會顯示 prompt，這裡就不需在 desc 重複印出
            desc = "" if "prompt" in ac_params else "準備開始..."
            _announce(title, desc, delay=0.2, qte_id=ac)

        res = func_map[ac](zones=zones, verbose=verbose, **ac_params)
        rating_lower = res["rating"].lower()
        mult = mm.get(rating_lower, mm.get("miss", 0.0))
        
        base_keys = {"type", "rating", "ok", "error_ms", "signed_error_ms", "side", "log"}
        extra_kwargs = {k: v for k, v in res.items() if k not in base_keys}
        
        return _build_standard_result(ac, res["ok"], rating_lower, mult, res.get("error_ms", 0.0), res.get("signed_error_ms", 0.0), res.get("side", "none"), [_make_log_entry(ac, res, mult, extra=extra_kwargs)], **extra_kwargs)

    # ==========================================
    # 衍生參數強化版
    # ==========================================
    elif ac == "wild_charge":
        wp = dict(v_range=(15.0, 30.0), a_range=(-40.0, 40.0), color_fill_start=(255, 50, 50), char_fill="~")
        wp.update(ac_params)
        return run_ac("charge", zones=zones, ac_params=wp, mult_map=mult_map, verbose=verbose)

    elif ac == "burst_mash":
        bp = dict(duration=2.0, clicks_target=7, decay_per_sec=0.8, color_start=(255,100,0), char_fill="■")
        bp.update(ac_params)
        return run_ac("mash", zones=zones, ac_params=bp, mult_map=mult_map, verbose=verbose)

    elif ac == "endurance_balance":
        ep = dict(duration=6.0, base_velocity=22.0, char_cursor="¥", color_cursor_bg=(255,100,100))
        ep.update(ac_params)
        return run_ac("balance", zones=zones, ac_params=ep, mult_map=mult_map, verbose=verbose)

    elif ac == "hard_cover":
        hp = dict(cover_ratio=0.25, hp_drain=25.0, hp_heal=35.0, base_velocity=35.0, char_ball="!", char_left="│", char_right="│")
        hp.update(ac_params)
        return run_ac("cover", zones=zones, ac_params=hp, mult_map=mult_map, verbose=verbose)

    # ==========================================
    # 複合 Action Commands
    # ==========================================
    
    elif ac == "triple_strike":
        if verbose: _announce("【三段燕返】", ac_params.get("prompt", "凝神靜氣，連續斬出精準的三劍！"), delay=0.5, color_bg=(50, 50, 150), qte_id=ac)
        results = []
        for i in range(3):
            res = run_ac("single", ac_params={"freq_hz": 0.8 + i*0.2, "prompt": f"第 {i+1} 劍！"}, verbose=False)
            results.append(res)
            if res["rating"] == "miss" and break_on_miss: break
            time.sleep(0.1)
        return _merge_composite(ac, results)

    elif ac == "charge_smash":
        if verbose: _announce("【蓄力重擊】", ac_params.get("prompt", "先穩住魔力蓄力，然後在完美瞬間劈下！"), delay=0.5, color_bg=(150, 50, 0), qte_id=ac)
        r1 = run_ac("charge", ac_params={"duration": 2.0}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        time.sleep(0.2)
        _announce("【釋放！】", delay=0.2, color_bg=(255, 50, 50), qte_id="single")
        r2 = run_ac("single", ac_params={"freq_hz": 1.2, "prompt": "劈斬！"}, verbose=False)
        return _merge_composite(ac, [r1, r2])

    elif ac == "focus_strike":
        if verbose: _announce("【破綻猛擊】", ac_params.get("prompt", "對焦鎖定敵人的弱點，然後給予打擊！"), delay=0.5, color_bg=(50, 100, 50), qte_id=ac)
        r1 = run_ac("focus", ac_params={"duration": 0.8}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        time.sleep(0.2)
        _announce("【猛擊！】", "全力連打！", delay=0.2, color_bg=(200, 150, 0), qte_id="mash")
        r2 = run_ac("mash", ac_params={"duration": 2.0, "clicks_target": 7, "decay_per_sec": 0.8}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        time.sleep(1.2) # 猛擊後的加長準備時間
        _announce("【終結！】", delay=0.2, color_bg=(255, 50, 50), qte_id="single")
        r3 = run_ac("single", ac_params={"freq_hz": 1.5}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])

    elif ac == "stealth_assassinate":
        if verbose: _announce("【潛行處決】", ac_params.get("prompt", "保持在陰影中，鎖定目標，一擊斃命。"), delay=0.5, color_bg=(20, 20, 20), qte_id=ac)
        r1 = run_ac("cover", ac_params={"duration": 3.0, "cover_ratio": 0.4}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        _announce("【鎖定】", delay=0.2, color_bg=(50, 50, 50), qte_id="focus")
        r2 = run_ac("focus", ac_params={"duration": 0.6}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        _announce("【處決！】", delay=0.2, color_bg=(150, 0, 0), qte_id="single")
        r3 = run_ac("single", ac_params={"freq_hz": 1.5, "prompt": "殺！"}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])

    elif ac == "mana_burst":
        if verbose: _announce("【魔力極限解放】", ac_params.get("prompt", "連打汲取魔力 -> 穩定能量 -> 精準轟出！"), delay=0.5, color_bg=(100, 0, 200), qte_id=ac)
        r1 = run_ac("mash", ac_params={"duration": 2.5, "clicks_target": 8, "decay_per_sec": 0.8}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        time.sleep(1.2) # 猛擊後的加長準備時間
        _announce("【穩定核心】", "維持平衡！", delay=0.2, color_bg=(50, 0, 150), qte_id="balance")
        r2 = run_ac("balance", ac_params={"duration": 4.0, "base_velocity": 18.0}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        _announce("【發射！】", delay=0.2, color_bg=(200, 0, 255), qte_id="charge")
        r3 = run_ac("charge", ac_params={"v_range": (20, 30)}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])

    elif ac == "phantom_dance":
        if verbose: _announce("【幻影亂舞】", ac_params.get("prompt", "穿梭接近目標 -> 狂風連斬 -> 雙刃終結！"), delay=0.5, color_bg=(100, 50, 150), qte_id=ac)
        r1 = run_ac("path", ac_params={"num_nodes": 3, "speed": 15.0}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        _announce("【連斬！】", delay=0.2, color_bg=(150, 50, 100), qte_id="chain")
        r2 = run_ac("chain", steps=4, speedup=1.1, verbose=False) 
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        _announce("【終結！】", delay=0.2, color_bg=(255, 0, 50), qte_id="double")
        r3 = run_ac("double", ac_params={"freq_hz": 1.4}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])

    elif ac == "omni_slash":
        if verbose: _announce("【無明神風流】", ac_params.get("prompt", "穿梭戰場 -> 凝神鎖定 -> 終結雙刃！"), delay=0.5, color_bg=(255, 255, 255), qte_id=ac)
        r1 = run_ac("path", ac_params={"num_nodes": 3, "speed": 18.0}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        time.sleep(0.2)
        _announce("【鎖定！】", delay=0.2, color_bg=(200, 200, 200), qte_id="focus")
        r2 = run_ac("focus", ac_params={"duration": 0.8}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        time.sleep(0.2)
        _announce("【斬！】", delay=0.2, color_bg=(255, 50, 50), qte_id="double")
        r3 = run_ac("double", ac_params={"freq_hz": 1.2}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])

    elif ac == "meteor_strike":
        if verbose: _announce("【隕石墜落】", ac_params.get("prompt", "高空極限蓄力 -> 突破大氣層(連打) -> 毀滅轟炸！"), delay=0.5, color_bg=(150, 50, 0), qte_id=ac)
        r1 = run_ac("charge", ac_params={"duration": 2.5}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        _announce("【突破極限！】", "連打加速！", delay=0.2, color_bg=(200, 100, 0), qte_id="mash")
        r2 = run_ac("mash", ac_params={"duration": 3.0, "clicks_target": 10, "decay_per_sec": 0.8}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        time.sleep(1.2) # 猛擊後的加長準備時間
        _announce("【轟炸！】", delay=0.2, color_bg=(255, 0, 0), qte_id="single")
        r3 = run_ac("single", ac_params={"freq_hz": 1.5, "prompt": "砸！"}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])

    elif ac == "elemental_symphony":
        if verbose: _announce("【元素交響】", ac_params.get("prompt", "火之蓄力 -> 冰之對焦 -> 風之平衡 -> 地之連打"), delay=0.5, color_bg=(100, 100, 150), qte_id=ac)
        r1 = run_ac("charge", ac_params={"duration": 2.0, "color_fill_start": (255, 50, 50)}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        r2 = run_ac("focus", ac_params={"duration": 1.0, "color_pulse_start": (100, 200, 255)}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        r3 = run_ac("balance", ac_params={"duration": 3.0, "base_velocity": 15.0}, verbose=False)
        if r3["rating"] == "miss": return _merge_composite(ac, [r1, r2, r3])
        r4 = run_ac("mash", ac_params={"duration": 2.5, "clicks_target": 8, "decay_per_sec": 0.8, "color_start": (150, 100, 50)}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3, r4])

    elif ac == "assassin_rush":
        if verbose: _announce("【刺客突襲】", ac_params.get("prompt", "極速接近 -> 致命三連擊 -> 雙刃終結"), delay=0.5, color_bg=(30, 30, 50), qte_id=ac)
        r1 = run_ac("path", ac_params={"num_nodes": 2, "speed": 18.0}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        results = [r1]
        _announce("【連擊！】", delay=0.1, color_bg=(100, 0, 0), qte_id="single")
        for i in range(3):
            r = run_ac("single", ac_params={"freq_hz": 1.0 + i*0.2, "prompt": f"第 {i+1} 擊！"}, verbose=False)
            results.append(r)
            if r["rating"] == "miss": return _merge_composite(ac, results)
        _announce("【終結！】", delay=0.1, color_bg=(200, 0, 0), qte_id="double")
        r_final = run_ac("double", ac_params={"freq_hz": 1.2}, verbose=False)
        results.append(r_final)
        return _merge_composite(ac, results)

    elif ac == "survival_instinct":
        if verbose: _announce("【生存本能】", ac_params.get("prompt", "尋找掩護 -> 屏息維持平衡 -> 逃離險境"), delay=0.5, color_bg=(50, 80, 50), qte_id=ac)
        r1 = run_ac("cover", ac_params={"duration": 4.0, "cover_ratio": 0.4}, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        r2 = run_ac("balance", ac_params={"duration": 4.0, "base_velocity": 20.0}, verbose=False)
        if r2["rating"] == "miss": return _merge_composite(ac, [r1, r2])
        r3 = run_ac("path", ac_params={"num_nodes": 3, "speed": 16.0}, verbose=False)
        return _merge_composite(ac, [r1, r2, r3])
        
    elif ac == "magical_overload":
        if verbose: _announce("【魔力超載】", ac_params.get("prompt", "雙重汲取 -> 三段極限蓄力 -> 毀滅釋放"), delay=0.5, color_bg=(150, 0, 200), qte_id=ac)
        results = []
        for i in range(2):
            r = run_ac("mash", ac_params={"duration": 2.0, "clicks_target": 6, "decay_per_sec": 0.8}, verbose=False)
            results.append(r)
            if r["rating"] == "miss": return _merge_composite(ac, results)
        time.sleep(1.2) # 猛擊後的加長準備時間
        _announce("【蓄力！】", delay=0.2, color_bg=(200, 50, 255), qte_id="charge")
        for i in range(3):
            r = run_ac("charge", ac_params={"duration": 1.5, "v_range": (15+i*5, 25+i*5)}, verbose=False)
            results.append(r)
            if r["rating"] == "miss": return _merge_composite(ac, results)
        _announce("【毀滅！】", delay=0.2, color_bg=(255, 255, 255), qte_id="single")
        r_final = run_ac("single", ac_params={"freq_hz": 1.8}, verbose=False)
        results.append(r_final)
        return _merge_composite(ac, results)

    elif ac == "rhythmic_slashes":
        if verbose: _announce("【節奏劍舞】", ac_params.get("prompt", "狂風暴雨般的六段連斬 -> 蓄力一擊"), delay=0.5, color_bg=(200, 150, 50), qte_id=ac)
        r1 = run_ac("chain", steps=6, speedup=1.08, verbose=False)
        if r1["rating"] == "miss": return _merge_composite(ac, [r1])
        _announce("【終極一擊！】", delay=0.2, color_bg=(255, 200, 100), qte_id="charge")
        r2 = run_ac("charge", ac_params={"duration": 2.0}, verbose=False)
        return _merge_composite(ac, [r1, r2])

    else:
        raise ValueError(f"Unknown AC type: {ac}")

# ==========================================
# 互動式測試選單
# ==========================================
if __name__ == "__main__":
    menu = [
        ("單段：精準打擊 (Single)", "single"),
        ("單段：雙重連擊 (Double)", "double"),
        ("單段：招架反擊 (Parry)", "parry"),
        ("基礎：精準蓄力 (Charge)", "charge"),
        ("基礎：連打爆發 (Mash)", "mash"),
        ("基礎：縮圈對焦 (Focus)", "focus"),
        ("基礎：極限平衡 (Balance)", "balance"),
        ("基礎：攔截目標 (Intercept)", "intercept"),
        ("基礎：軌跡節點 (Path)", "path"),
        ("基礎：動態覆蓋 (Cover)", "cover"),
        ("衍生：狂野蓄力 (Wild Charge)", "wild_charge"),
        ("衍生：瞬間爆發 (Burst Mash)", "burst_mash"),
        ("衍生：極限耐力 (Endurance Balance)", "endurance_balance"),
        ("衍生：絕境掩護 (Hard Cover)", "hard_cover"),
        ("複合：三段燕返 (Triple Strike)", "triple_strike"),
        ("複合：蓄力重擊 (Charge & Smash)", "charge_smash"),
        ("複合：破綻猛擊 (Focus Strike)", "focus_strike"),
        ("複合：潛行處決 (Stealth Assassinate)", "stealth_assassinate"),
        ("複合：魔力解放 (Mana Burst)", "mana_burst"),
        ("複合：幻影亂舞 (Phantom Dance)", "phantom_dance"),
        ("複合：無明神風流 (Omni Slash)", "omni_slash"),
        ("複合：隕石墜落 (Meteor Strike)", "meteor_strike"),
        ("複合：元素交響 (Elemental Symphony)", "elemental_symphony"),
        ("複合：刺客突襲 (Assassin Rush)", "assassin_rush"),
        ("複合：生存本能 (Survival Instinct)", "survival_instinct"),
        ("複合：魔力超載 (Magical Overload)", "magical_overload"),
        ("複合：節奏劍舞 (Rhythmic Slashes)", "rhythmic_slashes"),
    ]
    
    while True:
        print(f"\n{qte.bg(0, 100, 50)}{qte.fg(255, 255, 255)}{qte.BOLD} === 終極 Action Command 測試選單 === {qte.RESET}")
        for i, (name, tag) in enumerate(menu, 1):
            if "複合" in name:
                print(f"{qte.fg(255, 200, 50)}{i:2d}. {name}{qte.RESET}")
            else:
                print(f"{i:2d}. {name}")
        print(" 0. 離開")
        
        choice = input(f"\n請選擇要測試的動作指令 (0-{len(menu)}): ")
        if choice == '0':
            print("結束測試。")
            break
            
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(menu):
                tag = menu[idx][1]
                # 測試傳入包含頻率設定是否會崩潰
                result = run_ac(tag, ac_params={"prompt": "測試 Prompt 顯示", "freq_hz": 1.5})
                
                print(f"\n{qte.bg(50, 50, 50)}{qte.fg(255, 255, 255)} [系統回傳結果] {qte.RESET}")
                for k, v in result.items():
                    if k == "log":
                        print("  - log 紀錄:")
                        for entry in v: print(f"      {entry}")
                    else:
                        print(f"  - {k}: {v}")
                print("="*50)
                time.sleep(1)
            else:
                print("無效的選擇。")
        except ValueError:
            print("請輸入數字。")

