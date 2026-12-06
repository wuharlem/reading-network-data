# reading-network-data

[閱讀網絡 Reading Network](https://github.com/wuharlem/reading-network) 的公開資料：一個檔案，`data.json`。

The public dataset behind [Reading Network](https://github.com/wuharlem/reading-network), in one file, `data.json`.

## 裡面有什麼 What is in it

- 864 本書、716 位作者、183 個主題、22 個母題、21 個領域、14 個獎項
- 755 條影響線，另有 9 條引用、6 條書中提到；每條都附說明，幾乎都有來源連結
- 書和作者的 `source` 是查證用的來源網址

格式見程式 repo 的 [docs/DATA.md](https://github.com/wuharlem/reading-network/blob/main/docs/DATA.md)，查證的做法見 [docs/METHOD.md](https://github.com/wuharlem/reading-network/blob/main/docs/METHOD.md)。

## 要注意的地方 Caveats

- 說明文字以繁體中文寫成。書名和作者名用台灣通行的譯名，`original` 是原文。
- 影響線的說明裡，事實有出處，詮釋會標明是詮釋。來源偏弱或查不到原始出處的線，會在 `refNote` 或說明裡直接寫出來。
- 作者的國家和生卒年多數來自 Wikidata，屬於輔助來源。有些欄位還是空的：查不到來源的不填。
- 資料會持續更新，id 盡量不變。

發現錯誤或有更好的來源，歡迎開 issue。要直接改資料，請看 [CONTRIBUTING.md](CONTRIBUTING.md)：開 feature branch 發 pull request，檢查通過才合併。

網站：https://wuharlem.github.io/reading-network/

## 直接使用 Use it

```
https://raw.githubusercontent.com/wuharlem/reading-network-data/main/data.json
```

## 授權 License

[CC BY 4.0](LICENSE)。可以自由使用、改作，請標示出處「閱讀網絡 Reading Network (wuharlem)」並附上這個 repo 的連結。
