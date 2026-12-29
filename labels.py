"""Studio 顯示文字。序號從 1 開始，統計傳入 audit.json 的內容。"""
from functools import lru_cache

import centerline
import studio_core as core
from thread_plan import validate_thread


def object_label(obj, number, max_chars=24):
    """最多 max_chars 字，包含編號與省略號。"""
    obj = obj or {}
    kind = core.DISPLAY_KINDS.get(obj.get("kind"), "")
    name = " ".join((obj.get("name") or obj.get("svg_id") or "").split())
    parts = [f"{number:02}" if number is not None else "", kind, name]
    text = " ".join(filter(None, parts))
    if max_chars <= 0:
        return ""
    return text if len(text) <= max_chars else text[:max_chars-1].rstrip() + "…"


def stats_label(stats):
    if not stats or stats.get("max_stitch_mm") is None:
        return "還沒算預覽"
    n = len(stats.get("jumps") or ())
    jumps = f"跳針 {n} 次" if n else "沒有跳針"
    return f"最長 {stats['max_stitch_mm']:.1f} mm，{jumps}"


_EFFECT = {
    "clockwise": "開啟後沿輪廓順時針繡",
    "lines": "調大會多繡幾條波紋",
    "width": "調大會讓鋸齒變寬",
    "peak": "調大會讓鋸齒更疏",
    "tie_in": "開啟後在起點鎖線",
    "tie_out": "開啟後在終點鎖線",
    "lock": "開啟後在兩端鎖線",
    "step": "調大會拉開落針距離",
    "max": "調大可允許更長的針步",
    "pitch": "調大會讓填針更疏",
    "angle": "調大會轉動填針方向",
    "base": "開啟後先打底再填面",
    "spacing": "調大會讓平包針更疏",
    "center": "開啟後先沿中心打底",
    "edge_base": "開啟後先沿兩邊打底",
    "zig_base": "開啟後用鋸齒打底",
    "split_mm": "調大較少分割",
    "pull_mm": "調大每側外擴更多，有洞限零",
    "around_holes": "開啟後連接線不穿過洞",
}


def _range(key):
    label, _, low, high, *_ = core.FIELDS[key]
    if low is None:
        return "開／關"
    unit = " mm" if "mm" in label else "°" if "°" in label else " 整數"
    return f"{low:g}–{high:g}{unit}"


@lru_cache
def _split_range(low, high):
    # 欄位只列總範圍。依現有驗證器找出第一個允許的非零十分位。
    params = core.defaults("satin")
    for i in range(1, int(high*10)+1):
        params["split_mm"] = i/10
        try:
            core.check_params("satin", params)
        except ValueError:
            continue
        return f"{low:g} 關閉，{i/10:g}–{high:g} mm"
    return f"{low:g} 關閉"


@lru_cache
def _thread_limit(key):
    for n in range(1, 501):
        try:
            validate_thread({key: "9"*n})
        except ValueError:
            return n-1
    return None


def tip(field):
    """傳入右欄欄位鍵名。未識別的欄位不顯示提示。"""
    if field in _EFFECT:
        limits = (_split_range(*core.FIELDS[field][2:4])
                  if field == "split_mm" else _range(field))
        return f"{_EFFECT[field]}（{limits}）"
    if field == "band":
        return f"調大會加寬整條色帶（{centerline.LOW:g}–{centerline.HIGH:g} mm）"
    if field == "cycles":
        return f"正整數調大會更密（間距 {_range('spacing')}）"
    if field == "auto":
        return "開啟後按週期數換算間距（開／關）"
    if field == "color":
        return "設定設計線色（#RRGGBB）"
    if field == "needle":
        return f"填上機針位（可留空或 1–{10**_thread_limit(field)-1}）"
    if field in ("brand", "code", "material"):
        return f"只記錄線材，不改針路（最多 {_thread_limit(field)} 字）"
    return ""
