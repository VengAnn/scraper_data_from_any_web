"""
Alternative Web Scraper using Selenium for JavaScript-heavy websites
This can bypass many anti-bot protections but requires ChromeDriver
"""

from flask import Flask, render_template, request, jsonify
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import requests
import os
from urllib.parse import urljoin, urlparse
from pathlib import Path
import time

app = Flask(__name__)

# Global variables
scraping_status = {
    'is_running': False,
    'progress': 0,
    'total': 0,
    'downloaded': 0,
    'logs': [],
    'save_path': str(Path.home() / "Downloads" / "scraped_images")
}


def log_message(message):
    """Add a message to the log"""
    timestamp = time.strftime("%H:%M:%S")
    scraping_status['logs'].append(f"[{timestamp}] {message}")
    print(message)


def setup_driver():
    """Setup Chrome driver with options"""
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # Run in background
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver


@app.route('/')
def index():
    """Render the main page"""
    return render_template('index_selenium.html')


@app.route('/scrape', methods=['POST'])
def scrape():
    """Handle scraping with Selenium"""
    if scraping_status['is_running']:
        return jsonify({'error': 'Scraping is already in progress'}), 400
    
    data = request.json
    url = data.get('url', '').strip()
    save_path = data.get('save_path', scraping_status['save_path'])
    img_types = data.get('img_types', 'jpg,jpeg,png,gif,svg,webp')
    min_size = int(data.get('min_size', 100))
    
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    # Reset status
    scraping_status['is_running'] = True
    scraping_status['progress'] = 0
    scraping_status['total'] = 0
    scraping_status['downloaded'] = 0
    scraping_status['logs'] = []
    scraping_status['save_path'] = save_path
    
    driver = None
    
    try:
        log_message(f"🔍 Starting to scrape: {url}")
        
        # Create save directory
        save_path_obj = Path(save_path)
        save_path_obj.mkdir(parents=True, exist_ok=True)
        
        # Setup Selenium driver
        log_message("🌐 Launching browser...")
        driver = setup_driver()
        
        # Navigate to URL
        log_message("📡 Fetching webpage with browser...")
        driver.get(url)
        
        # Wait for page to load
        time.sleep(3)
        
        # Scroll to load lazy images
        log_message("📜 Scrolling to load all images...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
        
        # Get page source
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        log_message("✅ Page loaded successfully")
        
        # Find all image elements
        image_tags = soup.find_all(['img', 'source'])
        log_message(f"📷 Found {len(image_tags)} image tags")
        
        # Extract image URLs
        image_urls = set()
        allowed_extensions = [ext.strip() for ext in img_types.split(',')]
        
        for tag in image_tags:
            img_url = (tag.get('src') or tag.get('data-src') or 
                      tag.get('srcset') or tag.get('data-lazy-src') or
                      tag.get('data-original') or tag.get('data-url'))
            
            if img_url:
                if 'srcset' in str(img_url):
                    urls = img_url.split(',')
                    for u in urls:
                        u = u.strip().split(' ')[0]
                        if u and u.startswith('http'):
                            image_urls.add(u)
                else:
                    full_url = urljoin(url, img_url)
                    if full_url.startswith('http'):
                        image_urls.add(full_url)
        
        # Filter by extensions
        filtered_urls = []
        for img_url in image_urls:
            parsed = urlparse(img_url)
            path = parsed.path.lower().split('?')[0]
            if any(path.endswith(f'.{ext}') for ext in allowed_extensions):
                filtered_urls.append(img_url)
        
        scraping_status['total'] = len(filtered_urls)
        log_message(f"🎯 Found {len(filtered_urls)} images with valid extensions")
        
        if not filtered_urls:
            log_message("⚠️ No images found matching the criteria")
            driver.quit()
            scraping_status['is_running'] = False
            return jsonify({
                'success': True,
                'downloaded': 0,
                'total': 0,
                'message': 'No images found'
            })
        
        # Download images
        downloaded = 0
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': url
        })
        
        for idx, img_url in enumerate(filtered_urls, 1):
            scraping_status['progress'] = idx
            
            try:
                log_message(f"⬇️ Downloading {idx}/{len(filtered_urls)}: {img_url[:60]}...")
                
                time.sleep(0.3)
                img_response = session.get(img_url, timeout=15)
                img_response.raise_for_status()
                
                if len(img_response.content) < min_size:
                    log_message(f"⏭️ Skipped (too small)")
                    continue
                
                filename = os.path.basename(urlparse(img_url).path).split('?')[0]
                if not filename or '.' not in filename:
                    ext = allowed_extensions[0]
                    filename = f"image_{idx}.{ext}"
                
                filename = "".join(c for c in filename if c.isalnum() or c in '.-_')
                file_path = save_path_obj / filename
                
                counter = 1
                while file_path.exists():
                    name, ext = os.path.splitext(filename)
                    file_path = save_path_obj / f"{name}_{counter}{ext}"
                    counter += 1
                
                with open(file_path, 'wb') as f:
                    f.write(img_response.content)
                
                downloaded += 1
                scraping_status['downloaded'] = downloaded
                log_message(f"✅ Downloaded ({downloaded}): {filename}")
                
            except Exception as e:
                log_message(f"❌ Failed: {str(e)[:100]}")
        
        log_message(f"\n🎉 Completed! Downloaded {downloaded} images to: {save_path}")
        
        driver.quit()
        scraping_status['is_running'] = False
        
        return jsonify({
            'success': True,
            'downloaded': downloaded,
            'total': len(filtered_urls),
            'save_path': str(save_path_obj),
            'message': f'Successfully downloaded {downloaded} images!'
        })
        
    except Exception as e:
        log_message(f"❌ Error: {str(e)}")
        if driver:
            driver.quit()
        scraping_status['is_running'] = False
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500


@app.route('/status')
def status():
    """Get current scraping status"""
    return jsonify(scraping_status)


@app.route('/stop', methods=['POST'])
def stop():
    """Stop the scraping process"""
    scraping_status['is_running'] = False
    log_message("⚠️ Scraping stopped by user")
    return jsonify({'success': True})


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 Selenium Web Scraper Starting...")
    print("="*60)
    print("\n⚠️  Note: Requires Chrome and ChromeDriver installed")
    print("📱 Open your browser and go to:")
    print("\n   👉 http://localhost:5000\n")
    print("="*60 + "\n")
    app.run(debug=True, port=5000, use_reloader=False)
