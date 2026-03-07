import time
import csv
import os
import re
import random
import requests
import subprocess
import pandas as pd
import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ThreadPoolExecutor

# ================= 1. 核心配置 =================
CONFIG = {
    "BASE_URL": "https://www2.hm.com",
    "CSV_PATH": "hm_final_project_v97.csv", # 繼續沿用之前的進度檔
    "IMAGE_DIR": "hm_project_images",
    "RESTART_LIMIT": 35,
    "MAX_THREADS": 4,
    "CHROME_VERSION": 144
}

# 任務清單：包含您接下來要跑的分類
RAW_TASKS = [
    # {"url": "/zh_asia3/men/shop-by-product/hoodies-sweatshirts.html", "gender": "男裝"},
    # {"url": "/zh_asia3/men/shop-by-product/cardigans-jumpers.html", "gender": "男裝"},
    # {"url": "/zh_asia3/men/shop-by-product/trousers.html", "gender": "男裝"},
    # {"url": "/zh_asia3/men/shop-by-product/jeans.html", "gender": "男裝"},
    # {"url": "/zh_asia3/men/shop-by-product/shorts.html", "gender": "男裝"},
    {"url": "/zh_asia3/ladies/shop-by-product/tops.html", "gender": "女裝"},
    {"url": "/zh_asia3/ladies/shop-by-product/trousers.html", "gender": "女裝"},
    {"url": "/zh_asia3/ladies/shop-by-product/shorts.html", "gender": "女裝"},


]

class HM_V100_Master_Scraper:
    def __init__(self):
        # 確保進度載入時補足 10 位數
        self.processed_skus = self._load_progress()
        self.item_count = 0
        self.driver = None
        if not os.path.exists(CONFIG["IMAGE_DIR"]):
            os.makedirs(CONFIG["IMAGE_DIR"], exist_ok=True)

    def _init_driver(self):
        print(f"🔄 [系統] 清理殘留進程並啟動 Chrome...")
        subprocess.call("taskkill /f /im chrome.exe /t", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.call("taskkill /f /im chromedriver.exe /t", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        options = uc.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-gpu")
        # 隨機化視窗大小增加偵測難度
        options.add_argument(f"--window-size={random.randint(1280, 1600)},{random.randint(720, 900)}")
        driver = uc.Chrome(options=options, version_main=CONFIG["CHROME_VERSION"])
        return driver

    def _load_progress(self):
        """讀取 CSV 並校正 SKU 格式"""
        skus = set()
        if os.path.exists(CONFIG["CSV_PATH"]):
            try:
                df = pd.read_csv(CONFIG["CSV_PATH"], dtype={'sku_id': str})
                skus = set(df["sku_id"].str.zfill(10).tolist())
                print(f"📈 [紀錄] 成功載入 {len(skus)} 個已完成 SKU (首位零已校正)。")
            except: 
                print("⚠️ CSV 讀取異常，將開啟新進度。")
        return skus

    def _get_category_label(self, url):
        """自動判斷類別：Tops 或 Bottoms"""
        tops_keywords = ['hoodies', 'sweatshirts', 'cardigans', 'jumpers', 't-shirts', 'shirts','tops']
        bottoms_keywords = ['trousers', 'jeans', 'shorts', 'sweatpants']
        
        url_lower = url.lower()
        if any(k in url_lower for k in bottoms_keywords):
            return "Bottoms"
        if any(k in url_lower for k in tops_keywords):
            return "Tops"
        return "Others"

    def _save_row_flush(self, row):
        """即時寫入硬碟，防止因 403 斷線導致資料遺失"""
        file_exists = os.path.exists(CONFIG["CSV_PATH"])
        cols = ["sku_id", "gender", "category", "product_name", "color", "sizes_in_stock", "sizes_out_of_stock", "price", "product_url", "all_image_urls"]
        
        with open(CONFIG["CSV_PATH"], mode="a", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
            f.flush()

    def _handle_cookies(self):
        try:
            wait = WebDriverWait(self.driver, 7)
            btn = wait.until(EC.element_to_be_clickable((By.ID, "banner-accept-btn")))
            if btn.is_displayed():
                ActionChains(self.driver).move_to_element(btn).pause(0.5).click().perform()
                print("    ✅ [Cookie] 已接受")
        except: pass

    def start(self):
        self.driver = self._init_driver()
        try:
            for task in RAW_TASKS:
                cat_label = self._get_category_label(task["url"])
                target_url = CONFIG["BASE_URL"] + task["url"]
                
                print(f"\n📂 [目前類別]：{task['gender']} - {cat_label} ({task['url']})")
                self.driver.get(target_url)
                time.sleep(5)
                self._handle_cookies()

                while True:
                    # 403 偵測
                    if "Access Denied" in self.driver.title:
                        print("🛑 [警告] Access Denied！請切換手機熱點更換 IP...")
                        time.sleep(300)
                        self.driver.quit()
                        self.driver = self._init_driver()
                        self.driver.get(target_url)
                        continue

                    soup = BeautifulSoup(self.driver.page_source, "lxml")
                    links = [CONFIG["BASE_URL"] + a['href'].split("?")[0] for a in soup.find_all("a", href=True) if "productpage" in a["href"]]
                    
                    # 列表頁第一層過濾：減少無謂點擊
                    new_links = []
                    for l in links:
                        s_match = re.search(r'(\d{10})', l)
                        if s_match:
                            sku = s_match.group(1).zfill(10)
                            if sku not in self.processed_skus:
                                new_links.append(l)

                    if new_links:
                        print(f"📦 發現 {len(new_links)} 個尚未處理的新商品，開始解析...")
                        self._process_batch(new_links, task["gender"], cat_label)
                        self.driver.get(target_url)
                        time.sleep(4)
                        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight - 1000);")
                    
                    try:
                        btn = WebDriverWait(self.driver, 5).until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-elid='pagination-hybrid-button']")))
                        if btn.get_attribute("aria-disabled") == "true": break
                        self.driver.execute_script("arguments[0].click();", btn)
                        time.sleep(random.uniform(6, 10))
                    except: break
        finally:
            if self.driver: self.driver.quit()

    def _process_batch(self, links, gender, category):
        for link in links:
            if self.item_count >= CONFIG["RESTART_LIMIT"]:
                print("♻️ [重啟] 刷新 Session 以防偵測...")
                self.driver.quit()
                time.sleep(5)
                self.driver = self._init_driver()
                self.item_count = 0

            try:
                self.driver.get(link)
                time.sleep(random.uniform(3, 5))
                self._handle_cookies()
                
                res = self._parse_details(gender, category)
                if not res: continue

                # 不同顏色變體處理
                for v_url in (res["v_urls"] if res["v_urls"] else [link]):
                    v_sku = re.search(r'(\d{10})', v_url).group(1).zfill(10)
                    
                    # 第二層過濾
                    if v_sku in self.processed_skus: continue

                    if v_url != self.driver.current_url:
                        self.driver.get(v_url)
                        time.sleep(2)
                        v_res = self._parse_details(gender, category)
                    else:
                        v_res = res

                    if v_res:
                        # 圖片存取規則：N > 3 抓最後 3；N <= 3 抓前 2
                        raw_imgs = v_res["img_list"]
                        final_imgs = raw_imgs[-3:] if len(raw_imgs) > 3 else raw_imgs[:2]
                        
                        # 下載與紀錄
                        self._download_images(final_imgs, v_sku)
                        v_res["row"]["sku_id"] = v_sku 
                        v_res["row"]["all_image_urls"] = " | ".join(final_imgs)
                        
                        self._save_row_flush(v_res["row"])
                        self.processed_skus.add(v_sku)
                        self.item_count += 1
                        print(f"   ✅ [OK] {v_sku} | {v_res['row']['color']} | {category}")

            except Exception as e:
                print(f"   ❌ 跳過異常商品: {e}")

    def _parse_details(self, gender, category):
        try:
            soup = BeautifulSoup(self.driver.page_source, "lxml")
            sku = re.search(r'(\d{10})', self.driver.current_url).group(1).zfill(10)
            
            # 庫存解析
            in_s, out_s = [], []
            grid = soup.find("ul", {"data-testid": "grid"})
            if grid:
                for it in grid.find_all("div", {"data-testid": re.compile(r"sizeButton-\d+")}):
                    lbl, name = it.get("aria-label", ""), it.get_text(strip=True)
                    if "有貨" in lbl or "少數" in lbl: in_s.append(name)
                    else: out_s.append(name)

            all_imgs = [img.get("src").split('?')[0] for img in soup.select('ul[data-testid="grid-gallery"] img') if img.get("src")]
            p_name = soup.title.text.split("-")[0].strip()
            price = "".join(filter(str.isdigit, soup.find(attrs={"data-testid": "white-price"}).text)) if soup.find(attrs={"data-testid": "white-price"}) else "0"
            color = soup.find("section", {"data-testid": "color-selector"}).find("p").get_text(strip=True) if soup.find("section", {"data-testid": "color-selector"}) else "N/A"
            v_links = [CONFIG["BASE_URL"] + a['href'] for a in (soup.find("div", {"data-testid": "grid"}).find_all("a", href=True) if soup.find("div", {"data-testid": "grid"}) else [])]

            return {
                "row": {
                    "sku_id": sku, "gender": gender, "category": category,
                    "product_name": p_name, "color": color,
                    "sizes_in_stock": " | ".join(in_s), "sizes_out_of_stock": " | ".join(out_s),
                    "price": price, "product_url": self.driver.current_url, "all_image_urls": ""
                },
                "img_list": all_imgs, "v_urls": list(set(v_links))
            }
        except: return None

    def _download_images(self, urls, sku):
        def _dl(args):
            u, i = args
            try:
                path = os.path.join(CONFIG["IMAGE_DIR"], f"{sku}_{i}.jpg")
                if os.path.exists(path): return
                # 下載時加入基礎 Headers 避開 CDN 阻擋
                res = requests.get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
                if res.status_code == 200:
                    with open(path, "wb") as f: f.write(res.content)
            except: pass
        with ThreadPoolExecutor(max_workers=CONFIG["MAX_THREADS"]) as ex:
            ex.map(_dl, [(u, i) for i, u in enumerate(urls)])

if __name__ == "__main__":
    HM_V100_Master_Scraper().start()