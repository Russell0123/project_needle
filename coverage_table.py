import json
from pathlib import Path

rows = json.loads(Path("coverage.json").read_text(encoding="utf8"))
lines = [
    "# 製版功能核對表",
    "依 [官方針法庫](https://inkstitch.org/docs/stitch-library/) 與側欄製版功能分類，另拆出可單獨驗證的操作。平台安裝、翻譯與教學頁不列入。參見 [進階針法與孔洞驗收](ADVANCED.md)。[命令與移動清單](COMMANDS.md) 僅核對設計意圖及 DST 記錄。[參數預設及工作單](PRODUCTION.md) 限同針法套用與瀏覽器列印，詳見 [舊參數測試](reports/studio.log)。[SVG 匯入](SVG.md) 限明列的向量子集。各列範圍不等，不以列數估算整體覆蓋率。後端指本專案已接線的功能，非官方軟體能力上限。UI 實測限 Linux Tk，自動替代檔案對話框。底圖、播放與存取由桌面處理。[線色與走線實測](THREADS.md) 涵蓋物件欄位及 CSV 核對。官方 TXT 線表僅後端匯出，不計入 UI。[方向線及針路檢查](RUNGS.md) 僅計已驗子功能，未涵蓋完整官方排錯工具。打樣布章已核對 DST 尺寸、跳針與針步，實物及機台剪線未驗。詳見 [打樣](SAMPLE.md)。核對見 [布章測試](reports/badge.log)、[前版實測](reports/studio.log) 及 [範圍](STUDIO.md)。",
    "",
    "|功能及來源|自有介面|後端|目前未接入|UI 實測|",
    "|---|---|---|---|---|",
]
for r in rows:
    assert not r["tested"] or r["ui"]
    flags = [r["ui"], r["backend"], not (r["ui"] or r["backend"]), r["tested"]]
    lines.append(
        f"|[{r['name']}]({r['url']})|"
        + "|".join("✓" if v else "—" for v in flags)
        + "|"
    )
Path("COVERAGE.md").write_text("\n".join(lines) + "\n", encoding="utf8")
