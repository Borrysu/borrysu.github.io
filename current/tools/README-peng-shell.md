# 朋朋草稿與 PWA 跨版本驗收
- 這是前端保護，沒有調整正式 API 或安裝流程。朋朋草稿是獨立欄位，舊語音找不到，不會接手傳送。其他助理原本的欄位不變。
- HTML 對 app.js 和 bot_voice.js 核對內容；即使舊 worker 忽略版號把舊檔送回，也不執行。新版 worker 只用自己這一版的精確 URL 與快取。頁面如果連主程式都拿不到，就顯示「畫面版本未載完，請重新開啟」，不冒充可操作。完全尚未升級的舊 App 不在此防護之內。
- 合併核對後，請依實際發版順序選新版本號；對齊 index.html、sw.js 的殼版本。adapter.js／mock.js 的既有 URL 本次不改，仍固定在新版自己的快取中。對**最終要上的樹**執行 `node current/tools/shell-integrity.mjs --write` 生成精確校驗，再執行同指令不帶 `--write` 來驗；任何 app 或 voice 改動都要重新生成。不要只換查詢參數或跳過校驗。
- 使用精確舊 v262 源作離線 fixture（基準 `baef0fbcef0ff3db301a193bdcf01f8d1032f5ac`），指定 `OLD_CURRENT_ROOT` 與 `PW_CHROMIUM` 後跑 `python current/tools/regress-peng-shell.py`。測試只走 localhost 和 mock，不發真訊息；如使用正式批准的子組合，必須對那個精確組合重跑相同案例。
- 裝置瀏覽器寬度不等於 XR 實機。沒有證明這台既有 PWA 當下控制的是這支 worker，先不宣稱已驗真機。
