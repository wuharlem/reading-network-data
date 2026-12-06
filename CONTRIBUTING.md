# 怎麼改這份資料 Contributing

## 規則 Rules

1. **不直接推到 `main`**。每次修改都開一個 feature branch，再發 pull request。
2. **CI 全部通過才能合併**。`Validate data` 這個檢查是紅的就不合併，先修好。
3. **只放公開層**。閱讀狀態、評分、讀完日期、ISBN、譯者、筆記、任何指向個人帳號的連結，都不屬於這個 repo。

Never push to `main`: open a feature branch and a pull request, and merge only when the `Validate data` check is green. Only the public layer belongs here.

## 流程 Steps

```
git checkout -b add-some-books
# 修改 data.json
python3 scripts/validate.py data.json     # 本機先檢查
git commit -am "Add ..." && git push -u origin add-some-books
# 到 GitHub 開 pull request，等檢查通過再合併
```

## 檢查什麼 What the check does

`scripts/validate.py` 會擋下：

- 不在[資料格式](https://github.com/wuharlem/reading-network/blob/main/docs/DATA.md)裡的欄位、節點類型、連線類型。個人欄位就是靠這份白名單擋住的。
- 重複或格式不對的 id、連到不存在節點的線、方向接反的線、重複的線。
- 沒有任何連線的節點（例如只剩名字的譯者）。
- 用搜尋結果頁當 `source`（例如博客來的搜尋網址）。請連到那本書或那位作者自己的頁面；圖書館的館藏紀錄可以。
- 沒有說明的譜系線，`how`、`aspect` 用了固定詞以外的字。
- 不是 http(s) 的來源連結，指向個人帳號的連結（Goodreads 個人書櫃、Kobo 書櫃、Notion、Google 文件等），電子郵件地址。
- `FORBIDDEN` 環境變數指定的字（CI 裡已經設好，要加字就在 repo 變數 `FORBIDDEN_WORDS` 加）。

資料的查證原則見[方法](https://github.com/wuharlem/reading-network/blob/main/docs/METHOD.md)：書目事實要有來源，查不到就留空；譜系線要有出處，風格相近不算影響。
