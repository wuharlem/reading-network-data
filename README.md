# reading-network-data

[閱讀網絡 Reading Network](https://github.com/wuharlem/reading-network) 的公開資料：一個檔案，`data.json`。

The public dataset behind [Reading Network](https://github.com/wuharlem/reading-network), in one file, `data.json`.

## 裡面有什麼 What is in it

- 864 本書、617 位作者、183 個主題、22 個母題、21 個領域、14 個獎項
- 755 條影響線，另有 9 條引用、6 條書中提到；每條都附說明，770 條裡 769 條有來源連結
- 書和作者的 `source` 是查證用的來源網址
- 母題的問句有中文（`question`）和英文（`questionEn`）；影響線的說明目前只有中文

864 books, 617 writers, 183 themes, 22 motifs (each a question, in Chinese and English), and 770 lineage lines, 769 of them with source links. The notes on the lines are in Traditional Chinese only for now.

格式見程式 repo 的 [docs/DATA.md](https://github.com/wuharlem/reading-network/blob/main/docs/DATA.md)，查證的做法見 [docs/METHOD.md](https://github.com/wuharlem/reading-network/blob/main/docs/METHOD.md)。

## 要注意的地方 Caveats

- 說明文字以繁體中文寫成。書名和作者名用台灣通行的譯名，`original` 是原文。
- 影響線的說明裡，事實有出處，詮釋會標明是詮釋。來源偏弱或查不到原始出處的線，會在 `refNote` 或說明裡直接寫出來。
- 作者的國家和生卒年多數來自 Wikidata，屬於輔助來源。有些欄位還是空的：查不到來源的不填。

### 現在的缺口（2026-12-06）

照[方法](https://github.com/wuharlem/reading-network/blob/main/docs/METHOD.md)的標準，這份資料還沒到位的地方，直接列出來：

| 項目 | 數量 |
|---|---|
| 影響線帶有警語（`refNote`） | 770 條裡 150 條：只有紙本來源 53、來源偏弱 51、來源存疑 22、連結待補 13、未能核對 3、說法分歧 1 |
| 完全沒有來源連結的影響線 | 1 條 |
| 來源只有維基百科或 Wikidata 的節點（方法裡算輔助來源） | 書 463 本、作者 291 位 |
| 沒有國家的作者 | 55 位（其中 1 位只有出生地的補充） |
| 沒有生卒年的作者 | 55 位 |
| 沒有首次出版年的書 | 27 本 |
| 沒有原文書名的書 | 57 本 |
| 還沒標主題的書 | 61 本 |
| 還沒有中文譯名的作者（顯示原文姓名） | 246 位 |

The table above lists where the data still falls short of its own method: 150 of 770 lines carry a caveat in `refNote` (print-only source, weak source, doubtful source, link still missing), and 754 nodes are sourced only from Wikipedia or Wikidata. Better sources are welcome as issues or pull requests.
- 資料會持續更新，id 盡量不變。

發現錯誤或有更好的來源，歡迎開 issue。要直接改資料，請看 [CONTRIBUTING.md](CONTRIBUTING.md)：開 feature branch 發 pull request，檢查通過才合併。

網站：https://wuharlem.github.io/reading-network/

## 版號 Versions

`data.json` 開頭的 `version` 是這份資料的版號，每次修改都會升，紀錄在 [CHANGELOG.md](CHANGELOG.md)，每一版都有 [Release](https://github.com/wuharlem/reading-network-data/releases)。`format` 是資料格式的編號，現在是 2：語言、國家、影響的依據和面向都寫成代碼（`en`、`US`、`own-account`），畫面上的中英文由網站決定。網站頁尾顯示的「資料 v2.0.0」就是這個版號。

Every change raises `version` in `data.json`; see [CHANGELOG.md](CHANGELOG.md) and the releases. To pin a version, use its tag in place of `main` in the address below.

## 直接使用 Use it

```
https://raw.githubusercontent.com/wuharlem/reading-network-data/main/data.json
```

## 授權 License

[CC BY 4.0](LICENSE)。可以自由使用、改作，請標示出處「閱讀網絡 Reading Network (wuharlem)」並附上這個 repo 的連結。
