"""全部的顏色、字型和尺寸都在這裡。尺寸是 100% 的像素，用時乘 dpi_factor。"""

import os

INK, MUTE, OFF = "#1c2b2a", "#50625f", "#83928f"  # 文字、次要、灰色按鈕的字
BAR, OPT, RAIL, MAT = "#f4f7f6", "#e5ecea", "#d8e2df", "#a9bbb6"  # 指令列、選項列、左側、畫布外圍
SIDE, LINE, EDGE = "#ffffff", "#c9d4d1", "#90a5a0"  # 右欄、分隔線、按鈕和輸入框的框
GREEN, GREEN_HOVER, GREEN_DOWN, GREEN_INK = "#087b72", "#066a62", "#04524c", "#065f57"
HOVER, DOWN = "#cfdcd8", "#b5c7c2"
TINT, TINT_DOWN = "#cbe7e2", "#b4dcd5"  # 選取的底色、使用中的工具被按住
RED, RED_TINT, RED_TINT_DOWN = "#a8322a", "#f7e4e1", "#f0d3cf"  # 刪除類
FAMILY = "Microsoft JhengHei UI" if os.name == "nt" else "Noto Sans CJK TC"

COMMANDS, OPTIONS, PLAYBACK, STATUS = 46, 52, 46, 28  # 各列的高
TOOLS, PANEL, BUTTON = 84, 286, 32  # 左側寬、右欄寬、按鈕高


def font(factor, size=13, bold=False):
    return (FAMILY, -round(size * factor)) + (("bold",) if bold else ())
