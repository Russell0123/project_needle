# Studio 製版功能核對表

基準 `ee5b231`。沿用原表 01–53 編號，新增 54 起的操作列。只列程式已提供的範圍，檢查檔是驗證入口，本次未重跑。

## 已接入與部分接入

|列|功能與來源|範圍|程式|檢查|
|---|---|---|---|---|
|01|[平針](https://inkstitch.org/docs/stitches/running-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[studio_check.py](studio_check.py)、[pen_tool_check.py](pen_tool_check.py)|
|02|[Ripple（無孔封閉單線、波紋線數）](https://inkstitch.org/docs/stitches/ripple-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[advanced_check.py](advanced_check.py)|
|03|[Zigzag 走線（寬度與同側峰距）](https://inkstitch.org/docs/stitches/zigzag-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[advanced_check.py](advanced_check.py)|
|04|[手動針點（逐點折線）](https://inkstitch.org/docs/stitches/manual-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[studio_check.py](studio_check.py)、[pen_tool_check.py](pen_tool_check.py)|
|05|[平包針（雙軌、中心線、方向線增刪、固定間距或目標週期）](https://inkstitch.org/docs/stitches/satin-column/)|介面與後端|[satin_input.py](satin_input.py)、[centerline.py](centerline.py)、[studio_core.py](studio_core.py)|[satin_input_check.py](satin_input_check.py)、[satin_center_check.py](satin_center_check.py)、[satin_rungs_check.py](satin_rungs_check.py)、[satin_params_check.py](satin_params_check.py)|
|09|[填針（榻榻米，最多 20 個洞）](https://inkstitch.org/docs/stitches/fill-stitch/)|介面與後端|[studio_geometry.py](studio_geometry.py)、[hole_ops.py](hole_ops.py)、[studio.py](studio.py)|[multi_hole_check.py](multi_hole_check.py)、[hole_tool_check.py](hole_tool_check.py)、[hole_ops_check.py](hole_ops_check.py)|
|10|[圓形填針（多邊形、走針針距）](https://inkstitch.org/docs/stitches/circular-fill/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[advanced_check.py](advanced_check.py)|
|11|[輪廓填針（多邊形、方向與行距）](https://inkstitch.org/docs/stitches/contour-fill/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[advanced_check.py](advanced_check.py)|
|17|[鎖針（手動首尾、Zigzag 起退分控）](https://inkstitch.org/docs/stitches/lock-stitches/)|介面與後端|[studio_core.py](studio_core.py)、[thread_plan.py](thread_plan.py)|[thread_check.py](thread_check.py)|
|20|[命令（填針與平包針起收針、剪線要求）](https://inkstitch.org/docs/commands/)|介面與後端|[machine.py](machine.py)、[machine_panel.py](machine_panel.py)|[commands_check.py](commands_check.py)、[machine_panel_check.py](machine_panel_check.py)、[satin_point_check.py](satin_point_check.py)|
|22|[其他編輯工具](https://inkstitch.org/docs/edit/)|部分，節點增刪、復原與重做|[nodes.py](nodes.py)、[studio.py](studio.py)|[nodes_check.py](nodes_check.py)、[delete_check.py](delete_check.py)|
|26|[九種針法的指定參數與同針法預設](https://inkstitch.org/docs/params/)|介面與後端|[production.py](production.py)、[studio_core.py](studio_core.py)|[production_check.py](production_check.py)、[panel_check.py](panel_check.py)|
|28|[Tools: Fill](https://inkstitch.org/docs/fill-tools/)|部分，填針換法、多洞及外框|[studio.py](studio.py)、[studio_core.py](studio_core.py)、[hole_ops.py](hole_ops.py)|[advanced_check.py](advanced_check.py)、[hole_tool_check.py](hole_tool_check.py)|
|29|[Tools: Satin](https://inkstitch.org/docs/satin-tools/)|部分，中心線轉平包針、方向線與外框|[centerline.py](centerline.py)、[outline.py](outline.py)、[studio_core.py](studio_core.py)|[satin_center_check.py](satin_center_check.py)、[outline_check.py](outline_check.py)、[line_swap_check.py](line_swap_check.py)|
|30|[Tools: Stroke](https://inkstitch.org/docs/stroke-tools/)|部分，平針、三次繡、鋸齒與中心線平包針互換|[studio.py](studio.py)、[studio_core.py](studio_core.py)|[line_swap_check.py](line_swap_check.py)、[pen_tool_check.py](pen_tool_check.py)|
|31|[物件設計色、指定品牌／色號與上機針位](https://inkstitch.org/docs/thread-color/)|介面與後端|[studio_core.py](studio_core.py)、[thread_plan.py](thread_plan.py)|[thread_check.py](thread_check.py)|
|32|[Studio 針路檢查（孔洞、針步、色段首末、換色與跳針清單）](https://inkstitch.org/docs/troubleshoot/)|介面與後端|[route_audit.py](route_audit.py)、[studio.py](studio.py)|[route_check.py](route_check.py)、[hole_route_regression_check.py](hole_route_regression_check.py)|
|33|[DST 落針播放、暫停、續播、單步、回起點](https://inkstitch.org/docs/visualize/)|桌面操作|[studio.py](studio.py)、[workspace_ui.py](workspace_ui.py)|[badge_check.py](badge_check.py)、[workspace_check.py](workspace_check.py)|
|35|[公制 SVG 子集匯入（可編輯描邊與單色區）](https://inkstitch.org/docs/import-export/)|介面與後端|[svg_import.py](svg_import.py)|[svg_check.py](svg_check.py)、[svg_limits_check.py](svg_limits_check.py)、[multi_hole_check.py](multi_hole_check.py)|
|36|[生產工作單（HTML 經瀏覽器列印 PDF）](https://inkstitch.org/docs/print-pdf/)|介面與後端|[production.py](production.py)|[production_check.py](production_check.py)|
|37|[線表 TXT 輸出](https://inkstitch.org/docs/threadlist/)|僅後端|[ink/export.py](ink/export.py)、[studio_core.py](studio_core.py)|[thread_check.py](thread_check.py)、[studio_check.py](studio_check.py)|
|40|[CLI（專案命令與官方 ZIP 匯出）](https://inkstitch.org/docs/command-line/)|僅後端|[ink/export.py](ink/export.py)、[studio_core.py](studio_core.py)|[thread_check.py](thread_check.py)、[studio_check.py](studio_check.py)|
|41|[三次繡（固定反覆一次，含節點曲線）](https://inkstitch.org/docs/stitches/running-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[studio_check.py](studio_check.py)、[pen_tool_check.py](pen_tool_check.py)|
|43|[參考底圖](https://inkstitch.org/docs/workflow/)|桌面操作|[studio.py](studio.py)、[workspace_ui.py](workspace_ui.py)|[badge_check.py](badge_check.py)、[workspace_check.py](workspace_check.py)|
|44|[折線、平滑曲線、節點加刪與拖曳](https://inkstitch.org/docs/basic-usage/)|介面與後端|[nodes.py](nodes.py)、[studio.py](studio.py)|[nodes_check.py](nodes_check.py)、[delete_check.py](delete_check.py)|
|45|[多洞逐洞新增、選取、刪除與編點](https://inkstitch.org/docs/basic-usage/)|介面與後端|[studio_geometry.py](studio_geometry.py)、[hole_ops.py](hole_ops.py)、[studio.py](studio.py)|[multi_hole_check.py](multi_hole_check.py)、[hole_tool_check.py](hole_tool_check.py)、[hole_ops_check.py](hole_ops_check.py)|
|46|[新增、刪除、調序](https://inkstitch.org/docs/edit/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[studio_check.py](studio_check.py)、[workspace_layers_check.py](workspace_layers_check.py)|
|47|[填針底針](https://inkstitch.org/docs/stitches/fill-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[badge_check.py](badge_check.py)、[studio_check.py](studio_check.py)|
|48|[填針行距](https://inkstitch.org/docs/stitches/fill-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[badge_check.py](badge_check.py)、[studio_check.py](studio_check.py)|
|49|[填針方向](https://inkstitch.org/docs/stitches/fill-stitch/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[badge_check.py](badge_check.py)、[studio_check.py](studio_check.py)|
|50|[DST 預覽補畫拆段長針，跳針仍斷開](https://inkstitch.org/docs/visualize/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[long_preview_check.py](long_preview_check.py)、[workspace_check.py](workspace_check.py)|
|51|[輸出 DST](https://inkstitch.org/docs/import-export/)|介面與後端|[studio_core.py](studio_core.py)、[studio.py](studio.py)|[long_preview_check.py](long_preview_check.py)、[workspace_check.py](workspace_check.py)|
|52|[物件 RGB](https://inkstitch.org/docs/params/)|介面與後端|[studio.py](studio.py)|[studio_inspector_check.py](studio_inspector_check.py)|
|53|[專案 JSON 存取（零或單洞 v2，多洞 v3）](https://inkstitch.org/docs/workflow/)|桌面操作|[studio.py](studio.py)、[studio_core.py](studio_core.py)|[studio_ux_check.py](studio_ux_check.py)、[multi_hole_check.py](multi_hole_check.py)|
|54|八個選單與四個大工具|選取、節點、鋼筆、平移|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)、[icons_check.py](icons_check.py)|
|55|鋼筆|一般開線或封面、平包針左右配對／分側／中心線、逐針|[studio.py](studio.py)、[satin_input.py](satin_input.py)|[pen_tool_check.py](pen_tool_check.py)、[satin_input_check.py](satin_input_check.py)、[satin_center_check.py](satin_center_check.py)|
|56|畫完換針法|線與面分組切換，逐針固定，雙軌無中心線不能轉線|[studio.py](studio.py)、[studio_core.py](studio_core.py)|[pen_tool_check.py](pen_tool_check.py)、[line_swap_check.py](line_swap_check.py)|
|57|疊底針長提醒|同色疊底可辨識時提示長短針，無法歸屬時不推定|[short_stitch.py](short_stitch.py)、[route_audit.py](route_audit.py)|[overlap_check.py](overlap_check.py)、[short_stitch_check.py](short_stitch_check.py)|
|58|標註回報|F8 手動送出、離線待送、離開確認，需配套中控台|[review_feedback.py](review_feedback.py)|[annotate_check.py](annotate_check.py)、[annotate_console_check.py](annotate_console_check.py)|
|59|貼邊外框|填針或平包針產生獨立平針或三次繡|[outline.py](outline.py)、[outline_panel.py](outline_panel.py)|[outline_check.py](outline_check.py)|
|60|收縮補償|平包針與無洞填針，含洞填針禁止非零值|[studio_core.py](studio_core.py)、[studio_geometry.py](studio_geometry.py)|[pull_check.py](pull_check.py)|
|61|平包針控制|中心、沿邊、鋸齒底針與長針分割|[studio_core.py](studio_core.py)|[satin_params_check.py](satin_params_check.py)|
|62|輸出打樣包|依稽核決定是否打包，實繡另驗|[sample_pack.py](sample_pack.py)、[route_audit.py](route_audit.py)|[sample_check.py](sample_check.py)|
|63|連接線繞開洞|填針新增洞時，輪廓轉向達 60° 自動勾選，可手動關閉。仍須核對侵孔|[studio.py](studio.py)、[studio_core.py](studio_core.py)、[studio_geometry.py](studio_geometry.py)|[hole_offset_check.py](hole_offset_check.py)|
|64|建議繡的順序…|估算物件順序與走線方向的效果，確認後套用，實際跳針以 DST 為準|[menus.py](menus.py)、[studio.py](studio.py)、[route_order.py](route_order.py)|[route_order_check.py](route_order_check.py)、[suggest_order_check.py](suggest_order_check.py)|
|65|多洞外框避開跨洞跳針|選擇各圈起點，必要時重排洞序，優先避免圈間跳針橫越洞|[outline.py](outline.py)|[hole_ops_check.py](hole_ops_check.py)、[holes_check.py](holes_check.py)|

## 目前未接入

未接項沒有專屬實作或通過測試。下列檔案供核對現有能力邊界，不能當作該功能已驗證。

|列|缺少功能|現有程式邊界|對照檢查|
|---|---|---|---|
|06|[E-Stitch](https://inkstitch.org/docs/stitches/e-stitch/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|07|[S-Stitch](https://inkstitch.org/docs/stitches/s-stitch/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|08|[Zigzag Satin](https://inkstitch.org/docs/stitches/zigzag-satin-stitch/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|12|[Cross stitch](https://inkstitch.org/docs/stitches/cross-stitch/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|13|[Guided Fill](https://inkstitch.org/docs/stitches/guided-fill/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|14|[Linear Gradient Fill](https://inkstitch.org/docs/stitches/linear-gradient-fill/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|15|[Meander Fill](https://inkstitch.org/docs/stitches/meander-fill/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|16|[Tartan Fill](https://inkstitch.org/docs/stitches/tartan-fill/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|18|[Stitch patterns](https://inkstitch.org/docs/stitches/patterns/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|19|[Clones](https://inkstitch.org/docs/stitches/clone/)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
|21|[Cutwork](https://inkstitch.org/docs/cutwork/)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|22|其餘編輯工具（如切開物件）|[nodes.py](nodes.py)、[studio.py](studio.py)|[nodes_check.py](nodes_check.py)、[delete_check.py](delete_check.py)|
|23|[Font Management](https://inkstitch.org/docs/font-tools/)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|24|[Lettering](https://inkstitch.org/docs/lettering/)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|25|[Install Addons](https://inkstitch.org/docs/install-addons)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|27|[Preferences](https://inkstitch.org/docs/preferences/)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|28|其餘填針工具（如自動分區）|[studio.py](studio.py)、[studio_core.py](studio_core.py)、[hole_ops.py](hole_ops.py)|[advanced_check.py](advanced_check.py)、[hole_tool_check.py](hole_tool_check.py)|
|29|其餘平包針工具（如跨筆畫自動鋪接線）|[centerline.py](centerline.py)、[outline.py](outline.py)、[studio_core.py](studio_core.py)|[satin_center_check.py](satin_center_check.py)、[outline_check.py](outline_check.py)、[line_swap_check.py](line_swap_check.py)|
|30|其餘線條工具（如自動接線）|[studio.py](studio.py)、[studio_core.py](studio_core.py)|[line_swap_check.py](line_swap_check.py)、[pen_tool_check.py](pen_tool_check.py)|
|34|[其他檔案格式](https://inkstitch.org/docs/file-formats/)|[ink/export.py](ink/export.py)|[studio_dst_check.py](studio_dst_check.py)|
|38|[Fonts](https://inkstitch.org/docs/fonts/)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|39|[Machine Database](https://inkstitch.org/docs/machine-database/)|[menus.py](menus.py)、[workspace_ui.py](workspace_ui.py)|[layout_check.py](layout_check.py)|
|42|[舊式填針](https://inkstitch.org/docs/stitches/fill-stitch/#legacy-fill)|[studio_core.py](studio_core.py)|[studio_check.py](studio_check.py)|
