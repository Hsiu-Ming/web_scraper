import streamlit as st
import requests
from bs4 import BeautifulSoup
import csv
from urllib.parse import urljoin, unquote, urlparse
import time
import io

# --- 網頁的基本設定 ---
st.set_page_config(page_title="包租代管 智能爬蟲 Web 版", page_icon="🕸️", layout="centered")

def fetch_article_content(url):
    """進入單一網址，抓取完整內文"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        time.sleep(1.5)
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        paragraphs = soup.find_all('p')
        return "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])
    except Exception as e:
        return f"無法抓取內文: {e}"

def crawl_entire_site(seed_url, keywords, log_placeholder, max_pages=30):
    """全站探索蜘蛛"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    domain = urlparse(seed_url).netloc
    visited = set()
    to_visit = [seed_url]
    results = []
    log_text = f"🕸️ 啟動全站探索模式 (目標網域: {domain})\n⚠️ 最多將自動探索 {max_pages} 個頁面...\n"
    log_placeholder.text(log_text)

    while to_visit and len(visited) < max_pages:
        url = to_visit.pop(0)
        if url in visited: continue
        visited.add(url)

        log_text += f"\n探索中 ({len(visited)}/{max_pages}): {unquote(url)}"
        log_placeholder.text(log_text)
        time.sleep(1)

        try:
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            paragraphs = soup.find_all('p')
            article_text = "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])
            title_tag = soup.find(['h1', 'title'])
            title = title_tag.text.strip() if title_tag else "無標題"

            is_match = not keywords
            if keywords:
                for kw in keywords:
                    if kw in article_text or kw in title:
                        is_match = True
                        break

            if is_match and len(article_text) > 50:
                results.append({
                    'Title (文章標題)': title,
                    'Content (文章內容)': article_text,
                    'Article_Link (文章連結)': unquote(url),
                    'Source_URL (來源網址)': seed_url
                })
                log_text += f"\n  ⭐ 找到包含關鍵字的文章！已收集: {title[:15]}..."
                log_placeholder.text(log_text)

            for a in soup.find_all('a', href=True):
                full_link = urljoin(url, a['href']).split('#')[0]
                if domain in full_link and full_link not in visited and full_link not in to_visit:
                    if not any(full_link.lower().endswith(ext) for ext in ['.jpg', '.png', '.pdf', '.mp4']):
                        to_visit.append(full_link)

        except Exception as e:
            log_text += f"\n  ❌ 讀取失敗: {e}"
            log_placeholder.text(log_text)

    return results

def scrape_article_data(url, keywords, log_placeholder):
    """指定目錄爬取法"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    log_text = f"正在處理頁面: {url}...\n"
    log_placeholder.text(log_text)
    try:
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        article_data = []
        headings = soup.find_all(['h2', 'h3', 'h4'])
        
        # 如果沒有標題標籤，我們也嘗試把當前頁面當作單篇文章抓取
        if not headings:
             content = fetch_article_content(url)
             title_tag = soup.find(['h1', 'title'])
             title = title_tag.text.strip() if title_tag else url
             article_data.append({
                 'Title (文章標題)': title,
                 'Content (文章內容)': content,
                 'Article_Link (文章連結)': unquote(url),
                 'Source_URL (來源網址)': url
             })
             log_text += f"\n⭐ 直接抓取單頁內容完成！"
             log_placeholder.text(log_text)
             return article_data

        for h in headings:
            link_tag = h.find('a')
            if link_tag and link_tag.text.strip():
                title = link_tag.text.strip()
                href = link_tag.get('href')
                full_link = urljoin(url, href)
                readable_link = unquote(full_link)
                
                if len(title) > 5:
                    log_text += f"\n-> 進入抓取內文: {title[:15]}..."
                    log_placeholder.text(log_text)
                    content = fetch_article_content(full_link)
                    
                    is_match = not keywords
                    if keywords:
                        for kw in keywords:
                            if kw in content or kw in title:
                                is_match = True
                                break
                    
                    if is_match:
                        article_data.append({
                            'Title (文章標題)': title,
                            'Content (文章內容)': content,
                            'Article_Link (文章連結)': readable_link,
                            'Source_URL (來源網址)': url
                        })
                        log_text += f"\n    ⭐ 符合關鍵字，已收集！"
                    else:
                        log_text += f"\n    ⏭️ 未包含關鍵字，略過。"
                    log_placeholder.text(log_text)
        
        return article_data
    except Exception as e:
        log_text += f"\n❌ 爬取失敗 {url} : {e}\n"
        log_placeholder.text(log_text)
        return []

# === 網頁前端介面 (Streamlit) ===
st.title("🏠 包租代管 智能爬蟲 Web 版")
st.markdown("將任何包租代管知識網站，轉化為你的專屬資料庫！")

# 1. 輸入區塊
url_input = st.text_area("1️⃣ 請輸入目標網址 (一行一個網址):", placeholder="https://www.example.com/\nhttps://...", height=150)
kw_input = st.text_input("2️⃣ 爬蟲內文關鍵字過濾 (選填，多個請用逗號 , 隔開):", placeholder="例如：包租代管, 租金, 補助")
is_spider_mode = st.checkbox("🕸️ 啟動「全站探索模式」 (若勾選，只需輸入主網址，爬蟲會自動翻找整個網站內的連結)")

# 2. 執行按鈕
if st.button("🚀 開始智能爬取", type="primary"):
    raw_urls = url_input.strip().split('\n')
    urls = [url.strip() for url in raw_urls if url.strip()]
    
    if not urls:
        st.warning("⚠️ 請至少輸入一個網址！")
    else:
        keywords = [k.strip() for k in kw_input.split(',')] if kw_input else []
        
        st.subheader("執行進度")
        log_placeholder = st.empty() 
        all_gathered_data = []

        with st.spinner('機器人正在努力爬文中，這可能需要幾分鐘的時間...'):
            for url in urls:
                if is_spider_mode:
                    data = crawl_entire_site(url, keywords, log_placeholder)
                else:
                    data = scrape_article_data(url, keywords, log_placeholder)
                all_gathered_data.extend(data)

        st.success(f"🎉 全部爬取完成！總共獲得 {len(all_gathered_data)} 筆符合條件的資料。")

        # 3. 檔案下載區塊
        if all_gathered_data:
            output = io.StringIO()
            fieldnames = ['Title (文章標題)', 'Content (文章內容)', 'Article_Link (文章連結)', 'Source_URL (來源網址)']
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            for row in all_gathered_data:
                writer.writerow(row)
            
            csv_data = output.getvalue().encode('utf-8-sig')
            
            st.download_button(
                label="📥 下載 CSV 檔案",
                data=csv_data,
                file_name="rental_smart_data.csv",
                mime="text/csv"
            )
        else:
            st.info("沒有找到任何符合關鍵字的資料，請嘗試更換網址或放寬關鍵字條件。")
