# 更新紀錄 Changelog

資料的版號寫在 `data.json` 最前面的 `version`，網站頁尾會顯示它。規則：

- 第三碼：修正（錯字、補來源、改說明），沒有新增或刪除節點和線。
- 第二碼：加了或刪了書、作者、主題、影響線。
- 第一碼：資料格式改到舊頁面讀不懂（`format` 也會跟著加一），或 id 大規模改名。

每次改 `data.json` 都要升版號，並在這裡最上面加一節；CI 會檢查。合併到 `main` 後會自動打 tag、發 GitHub Release。

## v2.0.0 (2026-12-06)

資料格式第 2 版：程式會拿來比對的值從中文字改成代碼，內容沒有增減（節點和線的數量、說明文字、來源都一樣）。

- `lang`：語言改成 ISO 639 代碼（`英文` → `en`、`古希臘文` → `grc`）。
- `country`：國家改成 ISO 3166 兩碼（`美國` → `US`）；沒有現行代碼的用 `x-` 開頭的自訂代碼（`x-ancient-greece`、`x-ancient-rome`、`x-austria-hungary`、`x-tibet`），蘇聯用 `SU`。原本寫在括號裡的補充搬到新欄位 `countryNote`，英文在 `countryNoteEn`。
- `how`：`師承` → `teacher`、`自述` → `own-account`、`評論` → `critics`、`改寫` → `rewriting`、`致敬` → `homage`、`回應` → `response`、`同一作者` → `same-writer`。
- `aspect`：`文體` → `style`、`主題` → `theme`、`形式` → `form`、`思想` → `ideas`、`題材` → `subject`、`啟蒙` → `first-spark`。
- 領域的 `level`：`大類` → `broad`、`文類` → `genre`。
- 檢查工具現在會擋下寫成文字的語言和國家。
- 網站（程式 v0.2.0 起）兩種格式都讀得懂；自己拿這份資料寫程式的人需要改讀代碼。舊檔可以用程式 repo 的 `tools/upgrade_data.py` 轉。

## v1.0.0 (2026-12-06)

第一個有版號的版本。

- 864 本書、617 位作者、183 個主題、22 個母題、21 個領域、14 個獎項。
- 770 條譜系線（755 條影響、9 條引用、6 條書中提到），每條都有說明，769 條有來源連結。
- 母題的問句有中文和英文。
- 檔案開頭多了 `format`（資料格式的編號，現在是 1）和 `version`。
