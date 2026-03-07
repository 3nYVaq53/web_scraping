H&M 商品資訊自動化採集工具 (V100 Master Scraper)
📖 專案簡介
本工具是一個基於 Python 的自動化爬蟲，專門用於抓取 H&M 官網的商品詳情。它能自動遍歷指定類別（如女裝、男裝的上衣與下身），提取 SKU、庫存狀況（有貨/無貨尺寸）、價格、顏色及商品圖片，並支持斷點續傳功能。

✨ 核心功能
反偵測機制：採用 undetected-chromedriver 規避網站的自動化操作檢測。

斷點續傳：自動讀取已存在的 CSV 進度檔，跳過已處理的 SKU，避免重複抓取。

動態分頁處理：自動模擬點擊「載入更多」按鈕，直到抓取該分類下所有商品。

變體抓取：進入商品頁後，會自動遍歷同一款式的不同顏色變體頁面。

多執行緒下載：使用 ThreadPoolExecutor 並行下載商品圖片，提升效率。

自動防禦機制：偵測到 403 Access Denied 時自動暫停並重啟 Session；每處理 35 個品項自動重啟瀏覽器清空緩存。

🛠️ 技術棧
語言: Python 3.8+

核心庫:

undetected-chromedriver: 瀏覽器自動化。

BeautifulSoup (lxml): 高效解析 HTML 內容。

pandas: 用於處理與校正 CSV 進度紀錄。

requests: 用於圖片下載。

concurrent.futures: 多執行緒併發處理。

🚀 快速開始
1. 環境準備
請確保您的電腦已安裝 Google Chrome 瀏覽器（版本需與代碼中的 CHROME_VERSION 匹配或相近）。

2. 安裝依賴項
Bash
pip install requests pandas beautifulsoup4 lxml undetected-chromedriver
3. 配置參數
在 CONFIG 字典中可以根據需求調整：

CSV_PATH: 資料儲存路徑。

MAX_THREADS: 圖片下載的線程數（建議 4-8）。

RESTART_LIMIT: 設定抓取多少件商品後重啟瀏覽器。

4. 執行腳本
Bash
python your_script_name.py
📂 輸出說明
1. CSV 資料格式
抓取的資料將即時寫入 hm_final_project_v97.csv，包含以下欄位：
| 欄位名 | 說明 |
| :--- | :--- |
| sku_id | 商品唯一識別碼（補足 10 位數） |
| gender | 商品性別分類 |
| category | 商品類別（Tops / Bottoms / Others） |
| product_name | 商品名稱 |
| color | 顏色名稱 |
| sizes_in_stock | 目前有庫存的尺寸 (以 \| 分隔) |
| sizes_out_of_stock | 已售罄的尺寸 (以 \| 分隔) |
| price | 數字價格 |
| product_url | 商品詳情頁連結 |
| all_image_urls | 下載的圖片原始網址 |

2. 圖片儲存
圖片將保存在 hm_project_images 資料夾中，命名規則為 {sku_id}_{index}.jpg。

下載規則：若商品圖多於 3 張，抓取最後 3 張（通常包含細節與平拍）；若少於 3 張，則抓取前 2 張。

⚠️ 注意事項
IP 被封鎖：若出現 Access Denied，腳本會自動暫停 5 分鐘。建議手動切換手機熱點更換 IP 以繼續。

Chrome 版本：請確認 CONFIG["CHROME_VERSION"] 與你電腦上的 Chrome 主版本號一致，否則 undetected-chromedriver 可能無法啟動。

合規性：本腳本僅供學習與研究使用，請遵守 H&M 網站的 robots.txt 規範，勿進行高頻大規模攻擊。

🔄 更新紀錄
V100: 最佳化 SKU 補零邏輯、強化 403 異常處理、新增圖片抓取策略、整合多執行緒下載與 Session 重啟機制。
