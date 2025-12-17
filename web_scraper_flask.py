from flask import Flask, render_template, request, jsonify, send_from_directory
import requests
from bs4 import BeautifulSoup
import os
from urllib.parse import urljoin, urlparse
from pathlib import Path
import time

app = Flask(__name__)

# Global variables to store scraping status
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


@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')


@app.route('/scrape', methods=['POST'])
def scrape():
    """Handle the scraping request"""
    if scraping_status['is_running']:
        return jsonify({'error': 'Scraping is already in progress'}), 400
    
    data = request.json
    url = data.get('url', '').strip()
    save_path = data.get('save_path', scraping_status['save_path'])
    img_types = data.get('img_types', 'jpg,jpeg,png,gif,svg,webp')
    min_size = int(data.get('min_size', 100))
    
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    if not url.startswith(('http://', 'https://')):
        return jsonify({'error': 'URL must start with http:// or https://'}), 400
    
    # Reset status
    scraping_status['is_running'] = True
    scraping_status['progress'] = 0
    scraping_status['total'] = 0
    scraping_status['downloaded'] = 0
    scraping_status['logs'] = []
    scraping_status['save_path'] = save_path
    
    try:
        log_message(f"🔍 Starting to scrape: {url}")
        
        # Create save directory
        save_path_obj = Path(save_path)
        save_path_obj.mkdir(parents=True, exist_ok=True)
        
        # Create a session to maintain cookies
        session = requests.Session()
        
        # Set enhanced headers to mimic a real browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'Referer': 'https://www.google.com/'
        }
        session.headers.update(headers)
        
        # Fetch the webpage
        log_message("📡 Fetching webpage...")
        time.sleep(1)  # Small delay to appear more human-like
        response = session.get(url, timeout=15, allow_redirects=True)
        response.raise_for_status()
        
        log_message(f"✅ Successfully fetched webpage (Status: {response.status_code})")
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find all image tags
        image_tags = soup.find_all(['img', 'source'])
        log_message(f"📷 Found {len(image_tags)} image tags")
        
        # Extract image URLs
        image_urls = set()
        allowed_extensions = [ext.strip() for ext in img_types.split(',')]
        
        for tag in image_tags:
            img_url = (tag.get('src') or tag.get('data-src') or 
                      tag.get('srcset') or tag.get('data-lazy-src') or
                      tag.get('data-original'))
            
            if img_url:
                # Handle srcset (multiple URLs)
                if 'srcset' in str(img_url):
                    urls = img_url.split(',')
                    for u in urls:
                        u = u.strip().split(' ')[0]
                        if u:
                            image_urls.add(urljoin(url, u))
                else:
                    image_urls.add(urljoin(url, img_url))
        
        # Also check for background images in style attributes
        elements_with_style = soup.find_all(style=True)
        for elem in elements_with_style:
            style = elem.get('style', '')
            if 'background-image' in style or 'background:' in style:
                import re
                urls = re.findall(r'url\(["\']?([^"\'()]+)["\']?\)', style)
                for img_url in urls:
                    image_urls.add(urljoin(url, img_url))
        
        # Filter by extensions
        filtered_urls = []
        for img_url in image_urls:
            parsed = urlparse(img_url)
            path = parsed.path.lower()
            # Remove query parameters for extension check
            path_clean = path.split('?')[0]
            if any(path_clean.endswith(f'.{ext}') for ext in allowed_extensions):
                filtered_urls.append(img_url)
        
        scraping_status['total'] = len(filtered_urls)
        log_message(f"🎯 Found {len(filtered_urls)} images with valid extensions")
        
        if not filtered_urls:
            log_message("⚠️ No images found matching the criteria")
            scraping_status['is_running'] = False
            return jsonify({
                'success': True,
                'downloaded': 0,
                'total': 0,
                'message': 'No images found'
            })
        
        # Download images
        downloaded = 0
        
        for idx, img_url in enumerate(filtered_urls, 1):
            scraping_status['progress'] = idx
            
            try:
                log_message(f"⬇️ Downloading {idx}/{len(filtered_urls)}: {img_url[:60]}...")
                
                # Add small delay between downloads
                time.sleep(0.5)
                img_response = session.get(img_url, timeout=15, allow_redirects=True)
                img_response.raise_for_status()
                
                # Check file size
                if len(img_response.content) < min_size:
                    log_message(f"⏭️ Skipped (too small): {os.path.basename(img_url)}")
                    continue
                
                # Generate filename
                filename = os.path.basename(urlparse(img_url).path)
                if not filename or '.' not in filename:
                    ext = img_url.split('.')[-1].split('?')[0][:4]
                    filename = f"image_{idx}.{ext}"
                
                # Clean filename
                filename = "".join(c for c in filename if c.isalnum() or c in '.-_')
                
                # Save file
                file_path = save_path_obj / filename
                
                # Handle duplicate filenames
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
        
        log_message(f"\n🎉 Scraping completed! Downloaded {downloaded} images to: {save_path}")
        
        scraping_status['is_running'] = False
        
        return jsonify({
            'success': True,
            'downloaded': downloaded,
            'total': len(filtered_urls),
            'save_path': str(save_path_obj),
            'message': f'Successfully downloaded {downloaded} images!'
        })
        
    except requests.RequestException as e:
        log_message(f"❌ Network error: {str(e)}")
        scraping_status['is_running'] = False
        return jsonify({'error': f'Network error: {str(e)}'}), 500
        
    except Exception as e:
        log_message(f"❌ Error: {str(e)}")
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
    print("🚀 Web Scraper Server Starting...")
    print("="*60)
    print("\n📱 Open your browser and go to:")
    print("\n   👉 http://localhost:5000\n")
    print("="*60 + "\n")
    app.run(debug=True, port=5000, use_reloader=False)
