"""
Simple CLI Web Scraper for Flaticon and similar sites
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from pathlib import Path
import time
import sys


def scrape_flaticon(url, save_dir="scraped_images", max_items=10):
    """Scrape images from Flaticon or similar websites"""
    
    print(f"\n{'='*60}")
    print(f"🔍 Web Scraper - Starting...")
    print(f"{'='*60}\n")
    
    # Extract keyword from URL to create organized folder
    url_parts = urlparse(url).path.split('/')
    keyword = "images"  # default
    
    # Try to extract meaningful keyword from URL
    for part in reversed(url_parts):
        if part and part not in ['', 'pack', 'stickers', 'stickers-pack']:
            keyword = part.replace('-', '_')
            break
    
    # Create organized directory structure
    save_path = Path(save_dir) / keyword
    save_path.mkdir(parents=True, exist_ok=True)
    print(f"📁 Save location: {save_path.absolute()}")
    print(f"📊 Max items to download: {max_items}")
    
    # Create session with enhanced headers
    session = requests.Session()
    
    # Headers that mimic a real browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Cache-Control': 'max-age=0',
    }
    session.headers.update(headers)
    
    try:
        print(f"\n📡 Fetching: {url}")
        
        # First, make a request to establish session
        time.sleep(1)
        response = session.get(url, timeout=20, allow_redirects=True)
        
        if response.status_code == 403:
            print("\n⚠️  Website is blocking the scraper (403 Forbidden)")
            print("💡 Trying alternative method...\n")
            
            # Try with additional headers
            session.headers.update({
                'Referer': 'https://www.google.com/',
                'Origin': urlparse(url).scheme + '://' + urlparse(url).netloc
            })
            time.sleep(2)
            response = session.get(url, timeout=20)
        
        response.raise_for_status()
        print(f"✅ Page fetched successfully (Status: {response.status_code})")
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find images - try multiple selectors
        image_urls = set()
        
        # Method 1: Standard img tags
        for img in soup.find_all('img'):
            src = img.get('src') or img.get('data-src') or img.get('data-original')
            if src:
                image_urls.add(urljoin(url, src))
        
        # Method 2: Look for download links (common in Flaticon)
        for link in soup.find_all('a', href=True):
            href = link['href']
            if any(ext in href.lower() for ext in ['.png', '.jpg', '.svg', '.webp']):
                image_urls.add(urljoin(url, href))
        
        # Method 3: Look for data attributes
        for elem in soup.find_all(attrs={'data-png': True}):
            image_urls.add(urljoin(url, elem['data-png']))
        
        for elem in soup.find_all(attrs={'data-image': True}):
            image_urls.add(urljoin(url, elem['data-image']))
        
        print(f"📷 Found {len(image_urls)} potential image URLs")
        
        # Filter valid image URLs
        extensions = ['png', 'jpg', 'jpeg', 'svg', 'webp', 'gif']
        filtered_urls = []
        
        for img_url in image_urls:
            parsed = urlparse(img_url)
            path = parsed.path.lower()
            if any(path.endswith(f'.{ext}') for ext in extensions):
                # Skip tiny icons and thumbnails
                if 'icon' not in path and 'thumb' not in path or 'flaticon' in path:
                    filtered_urls.append(img_url)
        
        print(f"🎯 Filtered to {len(filtered_urls)} downloadable images\n")
        
        if not filtered_urls:
            print("❌ No images found. The website might require JavaScript.")
            print("💡 Try using the Selenium version: python web_scraper_selenium.py")
            return
        
        # Limit to max_items
        if len(filtered_urls) > max_items:
            print(f"⚡ Limiting download to first {max_items} items\n")
            filtered_urls = filtered_urls[:max_items]
        
        # Download images
        downloaded = 0
        
        for idx, img_url in enumerate(filtered_urls, 1):
            try:
                print(f"⬇️  [{idx}/{len(filtered_urls)}] Downloading: {img_url[:70]}...")
                
                time.sleep(0.5)  # Be polite
                img_response = session.get(img_url, timeout=15)
                img_response.raise_for_status()
                
                # Skip small files (likely icons)
                if len(img_response.content) < 500:
                    print(f"    ⏭️  Skipped (too small)\n")
                    continue
                
                # Generate filename
                filename = urlparse(img_url).path.split('/')[-1].split('?')[0]
                if not filename:
                    ext = img_url.split('.')[-1].split('?')[0][:4]
                    filename = f"image_{idx}.{ext}"
                
                # Clean filename
                filename = "".join(c for c in filename if c.isalnum() or c in '.-_')
                
                # Handle duplicates
                file_path = save_path / filename
                counter = 1
                while file_path.exists():
                    name, ext = file_path.stem, file_path.suffix
                    file_path = save_path / f"{name}_{counter}{ext}"
                    counter += 1
                
                # Save file
                with open(file_path, 'wb') as f:
                    f.write(img_response.content)
                
                size_kb = len(img_response.content) / 1024
                downloaded += 1
                print(f"    ✅ Saved: {file_path.name} ({size_kb:.1f} KB)\n")
                
            except Exception as e:
                print(f"    ❌ Failed: {str(e)[:80]}\n")
        
        print(f"\n{'='*60}")
        print(f"🎉 Download Complete!")
        print(f"{'='*60}")
        print(f"✅ Downloaded: {downloaded} images")
        print(f"📁 Location: {save_path.absolute()}")
        print(f"{'='*60}\n")
        
    except requests.RequestException as e:
        print(f"\n❌ Network Error: {str(e)}")
        print("\n💡 Tips:")
        print("   - Check your internet connection")
        print("   - Try a different URL")
        print("   - Use the Selenium version for protected sites")
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")


if __name__ == "__main__":
    # Default URL
    url = "https://www.flaticon.com/stickers-pack/pets-92"
    save_dir = "scraped_images"
    max_items = 10  # Default: download 10 items
    
    # Check for command line arguments
    if len(sys.argv) > 1:
        url = sys.argv[1]
    if len(sys.argv) > 2:
        save_dir = sys.argv[2]
    if len(sys.argv) > 3:
        try:
            max_items = int(sys.argv[3])
        except ValueError:
            print("⚠️  Invalid max_items value, using default: 10")
    
    print("\n🌐 Simple Web Scraper")
    print(f"📝 URL: {url}")
    
    scrape_flaticon(url, save_dir, max_items)
