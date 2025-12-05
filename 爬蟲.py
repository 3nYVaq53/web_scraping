from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
import time
import json 
import datetime

# 錯誤日誌函式：寫入錯誤訊息和當前 URL
def write_error_log(error_msg, current_url):
    """將錯誤訊息和當前 URL 寫入 error.log 檔案。"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] URL: {current_url}\n{error_msg}\n---\n"
    
    try:
        with open("error.log", "a", encoding="utf-8") as f:
            f.write(log_entry)
    except Exception as io_e:
        print(f"🚨 寫入日誌失敗：{io_e}")

# --- 爬蟲初始化設定 ---
# 假設 chromedriver.exe 位於當前目錄
service = Service('./chromedriver.exe') 
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--incognito")

# ⚠️ 注意：此處需根據您的實際環境設定 WebDriver
try:
    driver = webdriver.Chrome(service=service, options=options)
except Exception as e:
    print(f"❌ 啟動 WebDriver 失敗，請檢查 chromedriver 路徑和版本: {e}")
    exit()

keyword = "衛生紙"
base = "https://online.carrefour.com.tw/on/demandware.store/Sites-Carrefour-Site/default/Search-Show?q=" + keyword

# 建立一個空列表來儲存所有商品資料
all_products_data = [] 

# 🎯 篩選關鍵字清單：只保留與「衛生紙」強相關的商品
# 排除如：濕紙巾、面紙、架子、吸油面紙、口罩等雜項
TARGET_FILTERS = ["抽取式衛生紙", "捲筒衛生紙", "平版衛生紙", "濕式衛生紙"] 
EXCLUDE_FILTERS = ["面紙盒", "紙巾架", "口罩", "吸油面紙"]


driver.get(base)
time.sleep(3)

page = 0 # start = page * 24

# --- 翻頁與爬取主體 ---
while True:
    current_url = f"{base}&start={page * 24}"
    print(f"📄 正在爬第 {page+1} 頁, 網址: {current_url}")
    
    driver.get(current_url)
    time.sleep(3)

    # 抓取商品列表
    products = driver.find_elements(By.CSS_SELECTOR, ".hot-recommend-item.line")

    # 沒商品代表最後一頁
    if len(products) == 0:
         print("✔ 已到最後一頁，結束爬取。")
         break

    print(f"找到商品數：{len(products)}")

    # 解析商品
    for i, p in enumerate(products):
        # 確保在嘗試解析前記錄當前頁面 URL
        current_page_url = driver.current_url
        
        # 1. 解析名稱
        try:
            name = p.find_element(By.CSS_SELECTOR, ".commodity-desc").text
        except Exception as e:
            error_detail = f"[名稱解析失敗 - 第{i+1}個商品] 錯誤: {type(e).__name__} - {e}"
            write_error_log(error_detail, current_page_url)
            name = "無名稱"

        # 2. 解析價格 (優化：清理符號並確保價格有效)
        price = "無價格" # 預設值
        try:
            raw_price = p.find_element(By.CSS_SELECTOR, ".current-price").text
            # 🔑 清理 $ 和 , 符號
            price = raw_price.replace('$', '').replace(',', '').strip()
            # 檢查清理後價格是否為空，或是否包含非數字字符 (若需要嚴格檢查)
            if not price:
                 raise ValueError("清理後的價格為空")
        except Exception as e:
            error_detail = f"[價格解析失敗 - 第{i+1}個商品] 錯誤: {type(e).__name__} - {e}"
            write_error_log(error_detail, current_page_url)
            # price 保持為 "無價格"

        # 3. 解析連結
        try:
            link = p.find_element(By.CSS_SELECTOR, ".gtm-product-alink").get_attribute("href")
        except Exception as e:
            error_detail = f"[連結解析失敗 - 第{i+1}個商品] 錯誤: {type(e).__name__} - {e}"
            write_error_log(error_detail, current_page_url)
            link = "無連結"

        # 🔑 排除無效資料 (第一次檢查)：如果解析失敗，則跳過此筆
        if name == "無名稱" or price == "無價格" or link == "無連結":
             print(f"⚠️ 跳過第 {i+1} 筆失敗的商品: 名稱={name}, 價格={price}")
             continue
             
        # 🎯 篩選：確保商品名稱與核心關鍵字相關 (第二次檢查)
        
        # 檢查是否包含在排除清單中 (例如：口罩、吸油面紙)
        is_excluded = any(ex_k in name for ex_k in EXCLUDE_FILTERS)
        # 檢查是否包含在目標清單中
        is_target = any(k in name for k in TARGET_FILTERS) or "衛生紙" in name 
        
        # 如果包含在排除清單中 **或者** 不包含在目標清單中，則跳過
        if is_excluded or not is_target:
             print(f"🚯 篩選掉非目標商品 (類別不符): {name}")
             continue

        # 將單一商品資料儲存為字典
        product_info = {
            "名稱": name,
            "價格": price, # 此處已是清理後的價格字串
            "連結": link
        }
 
        # 將字典加入總列表
        all_products_data.append(product_info)

    page += 1 # 換下一頁


# --- 輸出 JSON 檔案 ---
output_filename = f"{keyword}_carrefour_products_filtered.json"

try:
    with open(output_filename, 'w', encoding='utf-8') as f:
        # 使用 ensure_ascii=False 確保中文正常顯示，indent=4 確保格式美觀
        json.dump(all_products_data, f, ensure_ascii=False, indent=4)
        print(f"\n🎉 爬蟲完成！所有 {len(all_products_data)} 筆資料已儲存至 {output_filename}")
        print("💡 這次的 JSON 檔案已過濾非衛生紙商品，數據更乾淨。")
except Exception as e:
    print(f"❌ 寫入 JSON 檔案失敗: {e}")

# 關閉瀏覽器
driver.quit()