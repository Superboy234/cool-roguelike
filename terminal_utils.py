import shutil

def get_term_width(fallback: int = 60) -> int:
    """獲取終端機寬度，若無法獲取則使用 fallback"""
    return shutil.get_terminal_size((fallback, 20)).columns

def print_divider(char: str = "-", fallback: int = 60) -> None:
    """印出符合終端機寬度的分隔線"""
    width = get_term_width(fallback)
    # 避免分隔線過長導致折行，稍微減去邊距
    actual_width = max(10, width - 2) 
    print(char * actual_width)

def get_colored_text(text: str, color: str) -> str:
    """
    回傳帶有顏色標籤的文字 (假設專案使用 Rich 或自定義 parse)
    如果不需要染色，可以傳入 'white' 或 None
    """
    if not color or color == "white":
        return text
    return f"[{color}]{text}[/{color}]"

