"""Generate COVERAGE.md from the ordered feature records in coverage.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "coverage.json"
TABLE = ROOT / "COVERAGE.md"
HEADER = """# Studio 製版功能核對表

基準 `ee5b231`。沿用原表 01–53 編號，新增 54 起的操作列。只列程式已提供的範圍，檢查檔是驗證入口，本次未重跑。

## 已接入與部分接入

|列|功能與來源|範圍|程式|檢查|
|---|---|---|---|---|
"""
MISSING = """## 目前未接入

未接項沒有專屬實作或通過測試。下列檔案供核對現有能力邊界，不能當作該功能已驗證。

|列|缺少功能|現有程式邊界|對照檢查|
|---|---|---|---|
"""


def links(paths):
    return "、".join(f"[{path}]({path})" for path in paths)


def render(rows):
    active, missing = [HEADER], [MISSING]
    for number, row in enumerate(rows, 1):
        ui, backend = row["ui"], row["backend"]
        if row["unsupported"] == (ui or backend) or (row["tested"] and not ui):
            raise ValueError(row["id"])
        title = row["name"]
        if row["url"]:
            title = f"[{title}]({row['url']})"
        refs = f"{links(row['files'])}|{links(row['checks'])}|\n"
        if ui or backend:
            default = "介面與後端" if ui and backend else "桌面操作" if ui else "僅後端"
            scope = row.get("scope", default)
            active.append(f"|{number:02}|{title}|{scope}|{refs}")
        if row["unsupported"] or row.get("remaining"):
            gap = row.get("remaining", title)
            missing.append(f"|{number:02}|{gap}|{refs}")
    return "".join(active) + "\n" + "".join(missing)


if __name__ == "__main__":
    TABLE.write_text(render(json.loads(SOURCE.read_text("utf8"))), encoding="utf8")
