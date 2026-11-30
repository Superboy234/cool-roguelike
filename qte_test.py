# qte_test.py
# 高幀率、可深度定製的終端機 QTE 集合 (支援多段評級、背景漸層與多行渲染)
# 【極致定製版】全面開放字元設定、顏色設定、物理參數設定與邏輯微調。
# 已新增 prompt 支援並利用 **kwargs 避免意外的 TypeError 崩潰

import sys
import time
import shutil
import os
import math
from roguelike.infrastructure.qte_input import read_enter, clear_stdin, qte_session
from roguelike.infrastructure.qte_random import qte_rng
from typing import List, Dict, Any, Tuple, Optional

# ========== 通用工具與常數 ==========
ESC = "\033"
RESET = "\033[0m"
BOLD = "\033[1m"
CLR = "\033[K"    # 清除游標到行尾
UP1 = "\033[1A"   # 游標上移一行
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"

def term_cols() -> int:
    try: 
        return shutil.get_terminal_size().columns
    except: 
        return 80

def safe_len(requested_len: int, reserve: int = 25) -> int:
    """確保渲染長度不會超過目前終端機寬度，避免折行"""
    return min(requested_len, max(10, term_cols() - reserve))

# ========== 色彩與漸層工具 ==========
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))

def mix(a: tuple, b: tuple, t: float) -> tuple:
    t = clamp01(t)
    return (
        int(round(a[0] * (1 - t) + b[0] * t)),
        int(round(a[1] * (1 - t) + b[1] * t)),
        int(round(a[2] * (1 - t) + b[2] * t)),
    )

def bg(r: int, g: int, b: int) -> str: 
    return f"\033[48;2;{int(r)};{int(g)};{int(b)}m"

def fg(r: int, g: int, b: int) -> str: 
    return f"\033[38;2;{int(r)};{int(g)};{int(b)}m"

def colorize(text: str, rgb: tuple) -> str: 
    return fg(*rgb) + text + RESET

def fg_auto(rgb: tuple) -> tuple:
    """根據背景色亮度自動選擇黑/白字體"""
    lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    return (0, 0, 0) if lum > 128 else (255, 255, 255)

def get_bg_gradient(
    i: int, 
    target_idx: float, 
    grad_radius: float, 
    center_rgb: tuple = (255, 215, 0), 
    edge_rgb: tuple = (100, 100, 100), 
    outer_rgb: tuple = (50, 50, 50)
) -> tuple:
    """計算距目標點不同距離的背景漸層色"""
    d = abs(i - target_idx)
    if d <= grad_radius:
        t = 1.0 - d / max(grad_radius, 1e-9)
        return mix(edge_rgb, center_rgb, t)
    else:
        t = (d - grad_radius) / max(grad_radius, 1e-9)
        return mix(edge_rgb, outer_rgb, t)

# ========== 輸入讀取 ==========
# ========== 判定系統 (Zones) ==========
def _default_time_zones() -> List[Tuple[str, float, tuple]]:
    # 誤差越小越好 (閾值由小到大)
    return [
        ("perfect", 40.0,  (50, 255, 50)),
        ("great",   100.0, (100, 200, 255)),
        ("good",    200.0, (255, 200, 50)),
        ("miss",    math.inf, (255, 50, 50))
    ]

def _get_rating_info(value: float, zones: list, higher_is_better: bool = False) -> Tuple[str, tuple]:
    """根據數值取得對應的區間名稱與顏色"""
    if higher_is_better:
        for name, threshold, rgb in zones:
            if value >= threshold:
                return name, rgb
    else:
        for name, threshold, rgb in zones:
            if value <= threshold:
                return name, rgb
    return zones[-1][0], zones[-1][2]

def _build_result(ac_type: str, rating: str, error_ms: float = 0.0, signed_ms: float = 0.0, **kwargs) -> Dict[str, Any]:
    side = "early" if signed_ms < 0 else ("late" if signed_ms > 0 else "none")
    out = {
        "type": ac_type,
        "rating": rating,
        "ok": rating.lower() not in ("miss", "fail", "dead"),
        "error_ms": abs(error_ms),
        "signed_error_ms": signed_ms,
        "side": side,
    }
    out.update(kwargs)
    return out


# ==========================================
# 1. 精準蓄力 (Charge Bar)
# ==========================================
@qte_session
def qte_charge_bar(
    length: int = 40, 
    fps: int = 144, 
    duration: float = 3.0, 
    v_range: Tuple[float, float] = (7.0, 17.6),   # 初始速度隨機範圍
    a_range: Tuple[float, float] = (30.0, 50.0),  # 加速度隨機範圍
    char_fill: str = " ",                         # 填充字元
    color_fill_start: tuple = (0, 100, 255),      # 填充漸層起點色
    color_empty_start: tuple = (60, 60, 60),      # 空白漸層起點色
    color_empty_end: tuple = (20, 20, 20),        # 空白漸層終點色
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    zones = zones or _default_time_zones()
    length = safe_len(length)
    
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【精準蓄力】進度條向右填滿，碰到最右側會自動反彈！")
        print(f"請在進度條最滿（最右側）時按 Enter 擊出最高評價！")
        
    t0 = time.perf_counter()
    frame_time = 1.0 / fps
    
    v = qte_rng().uniform(*v_range)    
    a = qte_rng().uniform(*a_range)   
    pos = 0.0
    ts = None
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            now = time.perf_counter()
            t = now - t0
            if t >= duration + 0.5: 
                break
                
            ts = read_enter()
            if ts is not None:
                break
                
            v += a * frame_time
            pos += v * frame_time
            
            if pos >= length - 1:
                pos = length - 1
                v = -abs(v)  
                
            if pos <= 0:
                pos = 0
                v = abs(v)   
                
            current_idx = int(pos)
            
            distance_to_right = (length - 1) - pos
            current_err_ms = distance_to_right * 15.0
            rating, rgb = _get_rating_info(current_err_ms, zones)
            
            bar = ""
            for i in range(length):
                if i <= current_idx: 
                    ratio = i / max(1, current_idx)
                    cell_rgb = mix(color_fill_start, rgb, ratio)
                    bar += bg(*cell_rgb) + char_fill + RESET
                else: 
                    ratio = (i - current_idx) / max(1, length - current_idx)
                    cell_rgb = mix(color_empty_start, color_empty_end, ratio)
                    bar += bg(*cell_rgb) + " " + RESET
                    
            sys.stdout.write(f"\r[{bar}] {CLR}")
            sys.stdout.flush()
            time.sleep(frame_time)
            
        pressed = ts is not None
        if ts is None: 
            ts = time.perf_counter()
            
        distance_to_right = (length - 1) - pos
        err_ms = distance_to_right * 15.0
        signed_ms = -err_ms if v > 0 else err_ms
        rating, rgb = _get_rating_info(err_ms, zones)
        if not pressed:
            rating = "miss"
        
        if verbose:
            print(f"\n結果: {colorize(rating.upper(), rgb)} (誤差 {err_ms:.0f}ms, {'太早' if signed_ms < 0 else '太晚'})")
            
        return _build_result("charge_bar", rating, err_ms, signed_ms)
    finally:
        sys.stdout.write(SHOW_CURSOR)


# ==========================================
# 2. 連打爆發 (Button Mash)
# ==========================================
@qte_session
def qte_button_mash(
    length: int = 30, 
    fps: int = 144, 
    duration: float = 3.5, 
    clicks_target: int = 15, 
    decay_per_sec: float = 1.55,
    char_fill: str = " ",                     # 填充字元
    color_start: tuple = (255, 50, 50),       # 低能量顏色
    color_end: tuple = (50, 255, 50),         # 高能量顏色
    flash_edge: bool = True,                  # 邊緣是否閃爍高光
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    length = safe_len(length)
    
    score_zones = zones or [
        ("perfect", clicks_target * 1.3, (50, 255, 50)), 
        ("great",   clicks_target * 1.0, (100, 200, 255)), 
        ("good",    clicks_target * 0.7, (255, 200, 50)), 
        ("miss",    0.0, (255, 50, 50))
    ]
    
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【連打爆發】在 {duration} 秒內狂按 Enter 填滿能量條！(目標: {clicks_target}下)")
        
    t0 = time.perf_counter()
    clicks = 0.0
    frame_time = 1.0 / fps
    log = []
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            now = time.perf_counter()
            t = now - t0
            if t >= duration: 
                break
                
            if read_enter() is not None: 
                clicks += 1
                log.append(now - t0)
                
            clicks = max(0.0, clicks - decay_per_sec * frame_time)
            fill = min(length, int((clicks / clicks_target) * length))
            
            bar = ""
            for i in range(length):
                if i < fill:
                    progress_ratio = i / max(1, length - 1)
                    cell_col = mix(color_start, color_end, progress_ratio)
                    if flash_edge and i == fill - 1:
                        cell_col = mix(cell_col, (255, 255, 255), 0.5)
                    bar += bg(*cell_col) + char_fill + RESET
                else:
                    ratio = (i - fill) / max(1, length - fill)
                    cell_col = mix((50, 50, 50), (15, 15, 15), ratio)
                    bar += bg(*cell_col) + " " + RESET
            
            sys.stdout.write(f"\r[{bar}] 剩餘 {duration-t:.1f}s {CLR}")
            sys.stdout.flush()
            time.sleep(frame_time)
            
        rating, rgb = _get_rating_info(clicks, score_zones, higher_is_better=True)
        
        if verbose:
            print(f"\n結果: {colorize(rating.upper(), rgb)} (最終火力: {int(clicks)} / 標定: {clicks_target})")
            
        return _build_result("button_mash", rating, hits=len(log), final_clicks=clicks, log=log)
    finally:
        sys.stdout.write(SHOW_CURSOR)

# ==========================================
# 3. 縮圈對焦 (Shrinking Focus)
# ==========================================
@qte_session
def qte_shrinking_focus(
    max_width: int = 40, 
    fps: int = 144, 
    duration: float = 0.5, 
    char_left: str = "[",                     # 左側縮圈符號
    char_right: str = "]",                    # 右側縮圈符號
    char_center: str = "|",                   # 中心目標符號
    color_pulse_start: tuple = (50, 100, 50), # 脈衝背景色起點
    color_pulse_end: tuple = (100, 255, 100), # 脈衝背景色終點
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    zones = zones or _default_time_zones()
    max_width = safe_len(max_width)
    
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【縮圈對焦】當兩側 {char_left} {char_right} 縮小到最中心的 {char_center} 時按下 Enter！")
        
    t0 = time.perf_counter()
    frame_time = 1.0 / fps
    ts = None
    center = max_width // 2
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            t = time.perf_counter() - t0
            if t >= duration + 0.5: 
                break
                
            dist_ratio = clamp01(1 - t / duration)
            dist = int((max_width / 2) * dist_ratio)
            bracket_col = mix((50, 255, 50), (100, 100, 100), dist_ratio)
            
            ts = read_enter()
            if ts is not None: 
                break
                
            pulse = 1.0 - (dist / (max_width / 2.0))
            c_rgb = mix(color_pulse_start, color_pulse_end, pulse)
            
            view = ""
            for i in range(max_width):
                bg_col = get_bg_gradient(
                    i, center, max_width / 2.0, 
                    center_rgb=c_rgb, edge_rgb=(20, 20, 20), outer_rgb=(5, 5, 5)
                )

                if dist == 0:
                    if i == center - 1: view += bg(255, 255, 0) + fg(0, 0, 0) + BOLD + char_left + RESET
                    elif i == center: view += bg(255, 255, 0) + fg(0, 0, 0) + BOLD + char_center + RESET
                    elif i == center + 1: view += bg(255, 255, 0) + fg(0, 0, 0) + BOLD + char_right + RESET
                    else: view += bg(*bg_col) + " " + RESET
                else:
                    if i == center - dist: view += bg(*bg_col) + fg(*bracket_col) + BOLD + char_left + RESET
                    elif i == center + dist: view += bg(*bg_col) + fg(*bracket_col) + BOLD + char_right + RESET
                    elif i == center: view += bg(*bg_col) + fg(150, 150, 150) + char_center + RESET
                    else: view += bg(*bg_col) + " " + RESET
                
            sys.stdout.write(f"\r{view} {CLR}")
            sys.stdout.flush()
            time.sleep(frame_time)
            
        pressed = ts is not None
        if ts is None: 
            ts = time.perf_counter()
            
        signed_ms = (ts - t0 - duration) * 1000.0
        err_ms = abs(signed_ms)
        rating, rgb = _get_rating_info(err_ms, zones)
        if not pressed:
            rating = "miss"
        
        if verbose:
            print(f"\n結果: {colorize(rating.upper(), rgb)} (誤差 {err_ms:.0f}ms)")
            
        return _build_result("shrinking_focus", rating, err_ms, signed_ms)
    finally:
        sys.stdout.write(SHOW_CURSOR)


# ==========================================
# 4. 極限平衡 (Balance Survive)
# ==========================================
@qte_session
def qte_balance_survive(
    length: int = 30, 
    fps: int = 144, 
    duration: float = 5.0, 
    base_velocity: float = 18.0,
    char_cursor: str = "*",                   # 平衡點符號
    color_cursor_fg: tuple = (0, 0, 0),       # 平衡點文字顏色
    color_cursor_bg: tuple = (255, 255, 255), # 平衡點背景顏色
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    length = safe_len(length)
    center = length / 2.0
    
    dev_zones = zones or [
        ("perfect", 0.15, (50, 255, 50)), 
        ("great",   0.30, (100, 200, 255)), 
        ("good",    0.55, (255, 200, 50)), 
        ("miss",    1.00, (255, 50, 50))
    ]
    
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【極限平衡】游標 '{char_cursor}' 會滑動，按 Enter 反轉方向。盡量維持在綠色中心！({duration} 秒)")
        time.sleep(0.5)
        
    pos = center
    velocity = base_velocity
    t0 = time.perf_counter()
    frame_time = 1.0 / fps
    total_dev = 0.0
    frames = 0
    survived = True
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            t = time.perf_counter() - t0
            if t >= duration: 
                break
                
            if read_enter() is not None: 
                velocity = -velocity
                
            pos += velocity * frame_time
            dev_ratio_raw = abs(pos - center) / center
            total_dev += dev_ratio_raw
            frames += 1
            
            if pos < 0 or pos >= length - 1: 
                survived = False
                break
                
            dev_ratio_clamped = clamp01(dev_ratio_raw)
            current_center_rgb = mix((50, 255, 50), (255, 50, 50), dev_ratio_clamped)
            
            view = ""
            int_pos = int(pos)
            for i in range(length):
                bg_col = get_bg_gradient(
                    i, center, center * 0.8, 
                    center_rgb=current_center_rgb, edge_rgb=(80, 40, 40), outer_rgb=(150, 20, 20)
                )
                if i == int_pos: 
                    view += bg(*color_cursor_bg) + fg(*color_cursor_fg) + BOLD + char_cursor + RESET
                else: 
                    view += bg(*bg_col) + " " + RESET
                    
            sys.stdout.write(f"\r[{view}] 剩餘: {duration-t:.1f}s {CLR}")
            sys.stdout.flush()
            time.sleep(frame_time)

        if not survived:
            if verbose: print(f"\n{colorize('失去平衡，墜落邊緣！', (255,50,50))}")
            return _build_result("balance_survive", "miss", survive_time=t)
            
        avg_dev = total_dev / frames if frames > 0 else 1.0
        rating, rgb = _get_rating_info(avg_dev, dev_zones)
        
        if verbose:
            print(f"\n存活成功！結果: {colorize(rating.upper(), rgb)} (平均偏移: {avg_dev*100:.1f}%)")
            
        return _build_result("balance_survive", rating, error_ms=avg_dev*1000, avg_deviation=avg_dev)
    finally:
        sys.stdout.write(SHOW_CURSOR)

# ==========================================
# 5. 攔截目標 (Rhythm Intercept)
# ==========================================
@qte_session
def qte_rhythm_intercept(
    length: int = 40, 
    fps: int = 144, 
    speed: float = 20.0, 
    target_idx: int = 4, 
    char_cursor: str = "<",                   # 飛入游標符號
    char_target_left: str = "[",              # 判定區左括號
    char_target_right: str = "]",             # 判定區右括號
    char_target_center: str = "|",            # 判定區中心符號
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    zones = zones or _default_time_zones()
    length = safe_len(length)
    
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【攔截目標】游標 '{char_cursor}' 從右側飛來，進入判定區 {char_target_left}{char_target_center}{char_target_right} 瞬間按 Enter！")
        
    t0 = time.perf_counter()
    frame_time = 1.0 / fps
    target_time = ((length - 1) - target_idx) / speed
    ts = None
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            t = time.perf_counter() - t0
            pos_float = (length - 1) - (t * speed)
            pos = int(pos_float)
            if pos_float < -2: 
                break
                
            ts = read_enter()
            if ts is not None: 
                break
                
            view = ""
            for i in range(length):
                bg_col = get_bg_gradient(
                    i, target_idx, 6.0, 
                    center_rgb=(0, 150, 150), edge_rgb=(20, 50, 50), outer_rgb=(10, 10, 20)
                )
                
                dist_to_cursor = i - pos
                if 0 < dist_to_cursor < 6 and i > target_idx:
                    bg_col = mix((0, 255, 255), bg_col, dist_to_cursor / 6.0)

                if i == pos:
                    if pos == target_idx:
                        view += bg(255, 255, 0) + fg(0, 0, 0) + BOLD + char_cursor + RESET
                    else:
                        view += bg(200, 200, 200) + fg(0, 0, 0) + BOLD + char_cursor + RESET
                elif i == target_idx - 1:
                    view += bg(*bg_col) + BOLD + char_target_left + RESET
                elif i == target_idx + 1:
                    view += bg(*bg_col) + BOLD + char_target_right + RESET
                elif i == target_idx:
                    view += bg(*bg_col) + BOLD + char_target_center + RESET
                else:
                    view += bg(*bg_col) + " " + RESET
                    
            sys.stdout.write(f"\r|{view}| {CLR}")
            sys.stdout.flush()
            time.sleep(frame_time)
            
        pressed = ts is not None
        if ts is None: 
            ts = time.perf_counter()
            
        signed_ms = ((ts - t0) - target_time) * 1000.0
        err_ms = abs(signed_ms)
        rating, rgb = _get_rating_info(err_ms, zones)
        if not pressed:
            rating = "miss"
        
        if verbose:
            print(f"\n結果: {colorize(rating.upper(), rgb)} (時間誤差: {err_ms:.0f}ms, {'太早' if signed_ms < 0 else '太晚'})")
            
        return _build_result("rhythm_intercept", rating, err_ms, signed_ms)
    finally:
        sys.stdout.write(SHOW_CURSOR)


# ==========================================
# 6. 軌跡節點 (Path Nodes)
# ==========================================
@qte_session
def qte_path_nodes(
    length: int = 60,             
    fps: int = 144,
    speed: float = 12.0,          
    num_nodes: int = 5,
    node_width: float = 3.0,      
    char_cursor: str = ">",                   # 前進游標符號
    char_node: str = "O",                     # 節點預設符號
    char_hit: str = "✓",                      # 擊中符號
    char_miss: str = "X",                     # 錯過符號
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    length = safe_len(length, reserve=5)
    num_nodes = max(1, min(num_nodes, max(1, (length - 4) // max(2, int(node_width) + 1))))
    
    count_zones = zones or [
        ("perfect", num_nodes, (50, 255, 50)),
        ("great",   max(1, num_nodes - 1), (100, 200, 255)),
        ("good",    max(1, num_nodes - 2), (255, 200, 50)),
        ("miss",    0, (255, 50, 50))
    ]
        
    length = safe_len(length, reserve=5)
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【軌跡節點】游標 '{char_cursor}' 推進。當其進入目標區域 [{char_node}] 內時按 Enter 擊破！")
        time.sleep(1.0)
    
    nodes = []
    segment_len = max(1, (length - 10) // num_nodes)
    start_offset = 5
    for i in range(num_nodes):
        seg_start = start_offset + i * segment_len
        low = seg_start + int(node_width)
        high = seg_start + segment_len - int(node_width) - 1
        # Preserve normal-width placement; narrow terminals need a valid fallback.
        if low > high:
            low = min(length - 2, seg_start)
            high = min(length - 2, seg_start + segment_len - 1)
        pos = qte_rng().randint(low, high)
        nodes.append({"pos": pos, "hit": False, "attempted": False, "rgb": (100, 100, 100)})

    t0 = time.perf_counter()
    frame_time = 1.0 / fps
    active_idx = 0
    hits = 0
    log = []
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            t = time.perf_counter() - t0
            pos_float = t * speed
            pos_int = int(pos_float)
            
            if pos_float >= length: 
                break
                
            if active_idx < len(nodes):
                active_node = nodes[active_idx]
                if pos_float > active_node["pos"] + node_width / 2.0:
                    active_node["attempted"] = True
                    active_node["hit"] = False
                    active_node["rgb"] = (255, 50, 50)
                    active_idx += 1
                    
            ts = read_enter()
            if ts is not None and active_idx < len(nodes):
                active_node = nodes[active_idx]
                dist = abs(pos_float - active_node["pos"])
                
                if dist <= node_width / 2.0:
                    active_node["attempted"] = True
                    active_node["hit"] = True
                    active_node["rgb"] = (50, 255, 50)
                    hits += 1
                    active_idx += 1
                    log.append({"node": active_idx, "status": "Hit", "dist": dist})
                else:
                    active_node["attempted"] = True
                    active_node["hit"] = False
                    active_node["rgb"] = (255, 50, 50)
                    active_idx += 1
                    log.append({"node": active_idx, "status": "Miss", "dist": dist})
                    
            view = ""
            for i in range(length):
                node_here = next((n for n in nodes if abs(n["pos"] - i) <= node_width / 2.0), None)
                trail_dist = pos_float - i
                
                bg_col = mix((30, 30, 50), (10, 10, 15), i / length)
                
                if 0 < trail_dist < 8 and i < pos_int:
                    bg_col = mix((100, 200, 255), bg_col, trail_dist / 8.0)
                    
                if i == pos_int:
                    v_bg = bg(255, 255, 255) if not (node_here and node_here.get("hit")) else bg(*node_here["rgb"])
                    view += v_bg + fg(0, 0, 0) + BOLD + char_cursor + RESET
                elif node_here:
                    is_center = (i == int(node_here["pos"]))
                    
                    dist_to_node_center = abs(i - node_here["pos"]) / (node_width / 2.0)
                    node_base_rgb = node_here["rgb"] if node_here["attempted"] else (200, 200, 50)
                    v_bg_rgb = mix(node_base_rgb, bg_col, clamp01(dist_to_node_center))
                    
                    char = char_node if is_center else " "
                    if node_here.get("hit") and is_center: char = char_hit
                    elif node_here.get("attempted") and not node_here.get("hit") and is_center: char = char_miss
                    
                    view += bg(*v_bg_rgb) + fg(0, 0, 0) + BOLD + char + RESET
                else:
                    view += bg(*bg_col) + " " + RESET
                    
            sys.stdout.write(f"\r[{view}] {CLR}\n")
            progress_pct = min(100.0, (pos_float / length) * 100.0)
            sys.stdout.write(f"\r進度: {progress_pct:3.0f}%  |  擊破數量: {hits}/{num_nodes} {CLR}{UP1}")
            sys.stdout.flush()
            time.sleep(frame_time)
            
        sys.stdout.write("\n\n") 
        final_rating, rgb = _get_rating_info(hits, count_zones, higher_is_better=True)
        
        if verbose:
            print(colorize(f"抵達終點！整體評價: {final_rating.upper()} (總擊破: {hits}/{num_nodes})", rgb))
            
        return _build_result("path_nodes", final_rating, hits=hits, total=num_nodes, log=log)
    finally:
        sys.stdout.write(SHOW_CURSOR)

# ==========================================
# 7. 動態覆蓋 (Tracking Cover)
# ==========================================
@qte_session
def qte_tracking_cover(
    length: int = 60,              
    fps: int = 144,
    duration: float = 8.0,
    cover_ratio: float = 0.35,     
    base_velocity: float = 35.0,   
    max_ball_step: float = 12.0,
    char_left: str = "[",                     # 遮罩左邊界
    char_right: str = "]",                    # 遮罩右邊界
    char_ball: str = "O",                     # 逃竄目標符號
    hp_start: float = 25.0,                   # 起始能量 (進度)
    hp_drain: float = 15.0,                   # 每秒未覆蓋流失量
    hp_heal: float = 22.5,                    # 每秒覆蓋回復量
    zones: list = None,
    verbose: bool = True,
    prompt: str = None,
    **kwargs
) -> dict:
    clear_stdin()
    length = safe_len(length, reserve=5) 
    bracket_width = int(length * cover_ratio) 
    
    hp_zones = zones or [
        ("perfect", 90.0, (50, 255, 50)),
        ("great",   70.0, (100, 200, 255)),
        ("good",    40.0, (255, 200, 50)),
        ("miss",    0.0,  (255, 50, 50))
    ]
    
    if prompt:
        print(prompt)
    elif verbose:
        print(f"【動態覆蓋】框 {char_left}   {char_right} 會滑動，按 Enter 反轉。")
        print(f"罩住逃竄的目標 '{char_ball}'，達到 100% 將提前退出！(遮罩佔 {int(cover_ratio*100)}%) ({duration} 秒)")
        time.sleep(1.0)
    
    bracket_pos = length / 2.0
    bracket_vel = base_velocity
    ball_pos = length / 2.0
    ball_target = ball_pos
    last_ai_time = 0
    
    hp = hp_start
    hp_max = 100.0
    
    t0 = time.perf_counter()
    frame_time = 1.0 / fps
    
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            t = time.perf_counter() - t0
            if t >= duration or hp <= 0 or hp >= hp_max:
                break
                
            if read_enter() is not None:
                bracket_vel = -bracket_vel
                
            bracket_pos += bracket_vel * frame_time
            b_half = bracket_width / 2.0
            if bracket_pos - b_half < 0:
                bracket_pos = b_half  
            elif bracket_pos + b_half >= length:
                bracket_pos = length - 1 - b_half
                
            if t - last_ai_time > 0.6:
                move_step = qte_rng().uniform(-max_ball_step, max_ball_step)
                ball_target = ball_pos + move_step
                ball_target = max(1.0, min(float(length - 2), ball_target))
                last_ai_time = t
                
            ball_pos += (ball_target - ball_pos) * 3.0 * frame_time
            
            b_left = int(bracket_pos - b_half)
            b_right = int(bracket_pos + b_half)
            ball_int = int(ball_pos)
            is_covered = (b_left <= ball_int <= b_right)
            
            if is_covered: 
                hp = min(hp_max, hp + hp_heal * frame_time)
            else: 
                hp -= hp_drain * frame_time
            
            view = ""
            b_center = (b_left + b_right) / 2.0
            for i in range(length):
                is_ball = (i == ball_int)
                is_edge = (i == b_left or i == b_right)
                in_bracket = (b_left < i < b_right)
                
                if in_bracket:
                    base_in = mix((50, 220, 50), (220, 50, 50), 1.0 - (hp / hp_max))
                    dist_to_c = abs(i - b_center) / max(1, bracket_width / 2.0)
                    bg_col = mix(base_in, (40, 90, 40), dist_to_c)
                else:
                    dist_to_ball = abs(i - ball_int) / 15.0
                    bg_col = mix((80, 40, 40), (20, 20, 25), clamp01(dist_to_ball))

                if is_ball and in_bracket: 
                    view += bg(255, 255, 255) + fg(0, 0, 0) + BOLD + char_ball + RESET
                elif is_ball: 
                    view += bg(255, 50, 50) + fg(255, 255, 255) + BOLD + char_ball + RESET
                elif is_edge: 
                    view += bg(200, 200, 200) + fg(0, 0, 0) + BOLD + (char_left if i == b_left else char_right) + RESET
                else: 
                    view += bg(*bg_col) + " " + RESET
                    
            bars = int((hp / hp_max) * 10)
            hp_color = (50, 255, 50) if hp > 50 else ((255, 200, 50) if hp > 25 else (255, 50, 50))
            hp_bar = colorize("█" * bars + " " * (10 - bars), hp_color)
            
            sys.stdout.write(f"\r{view} {CLR}\n")
            sys.stdout.write(f"\r進度: [{hp_bar}] 剩餘: {duration-t:.1f}s {CLR}{UP1}")
            sys.stdout.flush()
            time.sleep(frame_time)

        sys.stdout.write("\n\n")
        
        if hp <= 0:
            if verbose: print(colorize("進度歸零，目標逃脫！", (255, 50, 50)))
            return _build_result("tracking_cover", "miss", final_hp=0)
        elif hp >= hp_max:
            if verbose: print(f"完美覆蓋！進度達 100% 提前完成！結果: {colorize('PERFECT', (50, 255, 50))}")
            return _build_result("tracking_cover", "perfect", final_hp=100.0)
        else:
            rating, rgb = _get_rating_info(hp, hp_zones, higher_is_better=True)
            if verbose: print(f"追蹤成功！結果: {colorize(rating.upper(), rgb)} (保留能量: {hp:.0f}%)")
            return _build_result("tracking_cover", rating, final_hp=hp)
    finally:
        sys.stdout.write(SHOW_CURSOR)

# ==========================================
# 測試選單 (展示客製化參數帶入)
# ==========================================
if __name__ == "__main__":
    
    # 用 lambda 封裝帶有客製化參數的版本
    qtes = [
        lambda: qte_charge_bar(color_fill_start=(255,0,255), a_range=(40, 60)
        ), 
        lambda: qte_button_mash(
            char_fill="█", color_start=(100,0,200), color_end=(0,255,255), decay_per_sec=2.0
        ), 
        lambda: qte_shrinking_focus(
            char_left="{", char_right="}", char_center="X"
        ), 
        lambda: qte_balance_survive(
            char_cursor="@", color_cursor_bg=(255,255,0), duration=4.0
        ), 
        lambda: qte_rhythm_intercept(
            char_cursor="►", char_target_left="(", char_target_right=")", char_target_center="+"
        ),
        lambda: qte_path_nodes(
            char_cursor="»", char_node="♦", char_hit="★", char_miss="-"
        ),
        lambda: qte_tracking_cover(
            char_left="<", char_right=">", char_ball="●", hp_drain=25.0
        )
    ]
    
    # 建立選單顯示名稱
    qte_names = [
        "精準蓄力 (客製紫粉漸層與 '=' 號)",
        "連打爆發 (客製賽博龐克色與 '█' 塊)",
        "縮圈對焦 (客製括號 '{}' 與中心 'X')",
        "極限平衡 (客製黃底遊標 '@')",
        "攔截目標 (客製遊標 '►' 與目標 '(+)')",
        "軌跡節點 (客製菱形節點與星星擊破)",
        "動態覆蓋 (客製邊界 '<>' 與目標 '●', 加快扣血)"
    ]
    
    while True:
        print(f"\n{bg(0,50,100)}{fg(255,255,255)}{BOLD} === 核心 QTE 測試終端機 (客製化展示版) === {RESET}")
        for i, name in enumerate(qte_names, 1):
            print(f"{i}. {name}")
        print("0. 離開")
        
        choice = input("請選擇要測試的 QTE (0-7): ")
        if choice == '0': break
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(qtes):
                print("\n" + "="*50)
                time.sleep(0.5)
                result = qtes[idx]()  # 執行對應的封裝函式
                print("\n[系統回傳資料]:")
                for k, v in result.items():
                    if k != 'log': print(f"  - {k}: {v}")
                print("="*50)
                time.sleep(1)
        except ValueError:
            pass

