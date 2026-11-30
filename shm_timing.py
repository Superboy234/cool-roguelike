# shm_timing.py
# 可匯入的 timing_bar：支援任意多段判定，用 zones 定義
import sys, time, shutil, math
from roguelike.infrastructure.qte_input import read_enter, clear_stdin, qte_session

@qte_session
def timing_bar(
    length: int = 25,
    fps: int = 60,
    freq_hz: float = 0.5,
    # 多段判定：可用 list[ (name, ms, rgb), ... ] 或 dict[ name ]={ms,rgb}
    zones=None,
    # 背景與外圈漸層
    center_rgb=(255, 215,   0),
    edge_rgb=(100, 100, 100),
    edge_outer_rgb=(60,  60,  60),
    # 若未提供最後無窮門檻，會自動補上這個 fallback
    fallback_name: str = "bad",
    fallback_rgb=(90, 90, 90),
    # 區帶淡出寬度（以格為單位），區帶最大半徑之外做 1→0 淡出
    transition: float = 1.0,
    # 區帶整體透明度
    zone_alpha: float = 1.0,
    # 中心黃漸層半徑（None→自動：= 最外有限門檻 + transition）
    grad_radius: float | None = None,
    # 互動/顯示
    prompt: str | None = "按 Enter 結束並評分。",
    dot_char: str = "●",
    print_result: bool = False,
    duration: float | None = 8.0
) -> dict:
    if length < 3 or fps <= 0 or freq_hz <= 0:
        raise ValueError("length >= 3, fps > 0 and freq_hz > 0 are required")
    clear_stdin()
    ESC, RESET, BOLD, CLR, UP1 = "\033", "\033[0m", "\033[1m", "\033[K", "\033[1A"

    # ---------- utils ----------
    def term_cols():
        try: return shutil.get_terminal_size().columns
        except: return 80
    def clamp01(x): return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    def mix(a, b, t):
        t = clamp01(t); return (
            int(round(a[0]*(1-t)+b[0]*t)),
            int(round(a[1]*(1-t)+b[1]*t)),
            int(round(a[2]*(1-t)+b[2]*t)),
        )
    def bg(rgb): return f"\033[48;2;{rgb[0]};{rgb[1]};{rgb[2]}m"
    def fg(rgb): return f"\033[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m"
    def fg_auto(rgb):
        lum = 0.299*rgb[0] + 0.587*rgb[1] + 0.114*rgb[2]
        return (0,0,0) if lum > 128 else (255,255,255)

    def _parse_zones(z):
        # 預設三段
        if z is None:
            z = [
                ("perfect", 40.0, (255,230,80)),
                ("great",   80.0, ( 80,200,140)),
                # 最外層給 inf；顏色可被 fallback 覆蓋
                (fallback_name, math.inf, fallback_rgb),
            ]
        elif isinstance(z, dict):
            # 尊重插入順序（Py3.7+），轉成 list
            z = [(name, conf["ms"], conf["rgb"]) for name, conf in z.items()]
        # 正規化 + 排序
        norm = []
        for t in z:
            if isinstance(t, (tuple, list)) and len(t) == 3:
                name, ms, rgb = t
            else:
                raise ValueError("zones 裡的元素需為 (name, ms, rgb) 或 dict{name:{ms,rgb}}")
            ms = float(ms)
            rgb = tuple(map(int, rgb))
            norm.append((name, ms, rgb))
        # 依 ms 由小到大
        norm.sort(key=lambda x: x[1])
        # 若最後一段不是 inf，補上一段 fallback=inf
        if not math.isinf(norm[-1][1]):
            norm.append((fallback_name, math.inf, fallback_rgb))
        return norm

    zones_list = _parse_zones(zones)

    # 預先把門檻 ms 轉成「距中心的空間距離」(格)
    OMEGA = 2 * math.pi * freq_hz
    AMP   = (length - 1) / 2.0
    V_C   = AMP * OMEGA  # 中心瞬時速度
    S_list = [ (name, (ms/1000.0)*V_C, rgb) for (name, ms, rgb) in zones_list ]
    # 最大有限門檻
    finite_S = [s for (_, s, _) in S_list if s != math.inf]
    S_max = max(finite_S) if finite_S else 0.0
    GRAD_R = (S_max + transition) if (grad_radius is None) else grad_radius

    def zone_color_by_dist(d, maxd):
        """
        依距離 d 在多段門檻間內插顏色：
        [0..S0] 用 zone0
        [S0..S1] 在 zone0→zone1 線性內插
        ...
        [S_{n-1}..inf] 在 zone_{n-1}→zone_n 內插；若 zone_n 的門檻=inf，則用 maxd 當右端
        """
        # 內圈：直接回第一段
        if d <= S_list[0][1]:
            return S_list[0][2]
        # 找到第一個門檻 >= d
        for i in range(1, len(S_list)):
            name_hi, S_hi, rgb_hi = S_list[i]
            name_lo, S_lo, rgb_lo = S_list[i-1]
            # 右端有效位置
            S_hi_eff = (maxd if math.isinf(S_hi) else S_hi)
            if d <= S_hi_eff or i == len(S_list)-1:
                denom = max(S_hi_eff - S_lo, 1e-9)
                t = clamp01((d - S_lo)/denom)
                return mix(rgb_lo, rgb_hi, t)
        return S_list[-1][2]

    def judge(err_ms):
        # 回傳第一個 ms >= err 的名字；否則最後一段
        for (name, ms, _) in zones_list:
            if err_ms <= ms:
                return name
        return zones_list[-1][0]

    def draw(idx):
        c = (length - 1) / 2.0
        maxd = c if c > 0 else 1.0
        parts = ["|"]
        for i in range(length):
            d = abs(i - c)
            # 背景：中心黃只在 GRAD_R 內；外圈灰
            if d <= GRAD_R:
                t = 1.0 - d/max(GRAD_R, 1e-9)
                base = mix(edge_rgb, center_rgb, t)
            else:
                t = (d - GRAD_R)/max(maxd - GRAD_R, 1e-9)
                base = mix(edge_rgb, edge_outer_rgb, t)

            # 多段判定色
            zone_rgb = zone_color_by_dist(d, maxd)

            # 區帶透明度：S_max 內=1；S_max→S_max+transition 線性降至 0
            if d <= S_max:
                a = 1.0
            elif d <= S_max + transition:
                a = 1.0 - (d - S_max)/max(transition, 1e-9)
            else:
                a = 0.0
            a *= zone_alpha

            final_rgb = mix(base, zone_rgb, a)
            parts.append(bg(final_rgb))
            if i == idx:
                parts.append(fg(fg_auto(final_rgb)) + BOLD + dot_char + RESET)
            else:
                parts.append(" " + RESET)
        parts.append("|")
        return "\r" + "".join(parts) + CLR

    # ------------ 主流程 ------------
    if prompt: print(prompt)
    ncols = term_cols()
    frame = 1.0 / max(1, fps)
    t0 = time.perf_counter()
    pressed = False
    t_press = None
    err_ms = None
    rating = None

    try:
        while True:
            now = time.perf_counter()
            t = now - t0
            if duration is not None and t >= duration:
                break

            c = (length - 1) / 2.0
            x = c + AMP * math.sin(OMEGA * t)
            idx = max(0, min(length - 1, int(round(x))))

            ts = read_enter()
            if ts is not None:
                # 鎖定在按下的畫面
                x2 = c + AMP * math.sin(OMEGA * (ts - t0))
                idx2 = max(0, min(length - 1, int(round(x2))))
                sys.stdout.write(draw(idx2)); sys.stdout.flush()

                k = round((OMEGA * (ts - t0)) / math.pi)  # 最近中心穿越
                t_center = k * math.pi / OMEGA
                err_ms = abs((ts - t0) - t_center) * 1000.0
                rating = judge(err_ms)
                pressed = True
                t_press = ts
                break

            sys.stdout.write(draw(idx)); sys.stdout.flush()
            time.sleep(frame)
    finally:
        if err_ms is None:
            t = time.perf_counter() - t0
            k = round((OMEGA * t) / math.pi)
            t_center = k * math.pi / OMEGA
            err_ms = abs(t - t_center) * 1000.0
            rating = "miss"
        sys.stdout.write("\n" + RESET); sys.stdout.flush()
        if print_result:
            print(f"時間誤差：{err_ms:.2f} ms -> {rating}")

    return {
        "pressed": pressed,
        "error_ms": float(err_ms),
        "rating": rating,
        "t_start": t0,
        "t_press": t_press,
        "params": {
            "length": length, "fps": fps, "freq_hz": freq_hz,
            "transition": transition, "zone_alpha": zone_alpha,
            "grad_radius": GRAD_R,
            "zones": zones_list,  # [(name, ms, rgb), ...]（ms 為你給的、尚未換算）
            "dot_char": dot_char,
            "colors": {"center_rgb": center_rgb, "edge_rgb": edge_rgb, "edge_outer_rgb": edge_outer_rgb},
        }
    }

# 直接執行時才會印結果
if __name__ == "__main__":
    timing_bar(print_result=True)