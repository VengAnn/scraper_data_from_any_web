# Web Scraper - Image & Sticker Downloader

A Python application to scrape and download images and stickers from any website. Multiple versions available!

## 🎯 Available Versions

### 1. **Web UI (Flask)** - Recommended ✨

Modern web interface with real-time progress tracking

```bash
python web_scraper_flask.py
```

Then open: http://localhost:5000

### 2. **Command Line** - Quickest 🚀

Simple terminal-based scraper

```bash
python simple_scraper.py [url] [save_directory]
```

### 3. **Selenium (Advanced)** - For Protected Sites 🔓

Handles JavaScript-heavy sites and anti-bot protection

```bash
python web_scraper_selenium.py
```

_Requires: Chrome browser and ChromeDriver_

## Features

- 🖼️ Download images from any website
- 🎨 User-friendly web interface
- 📂 Custom save location
- 🔍 Filter by image extensions (jpg, png, svg, webp, etc.)
- 📏 Filter by minimum file size
- 📊 Real-time activity log
- ⏸️ Start/Stop controls
- 🚀 Multi-threaded downloading
- 🔓 Anti-bot bypass techniques

## Installation

1. Install required dependencies:

```bash
pip install -r requirements.txt
```

For Selenium version, also install ChromeDriver:

```bash
# macOS
brew install --cask chromedriver

# Or download from: https://chromedriver.chromium.org/
```

## Quick Start

**Easiest method:**

```bash
python simple_scraper.py
```

**With Web UI:**

```bash
python web_scraper_flask.py
```

## Usage Examples

### Command Line

```bash
# Use default Flaticon URL (downloads 10 items into organized folder)
python simple_scraper.py

# Custom URL with custom folder
python simple_scraper.py "https://example.com/images" "my_images"

# Download 20 items from Flaticon pets stickers
python simple_scraper.py "https://www.flaticon.com/stickers-pack/pets-92" "scraped_images" 20

# Download 10 items (default)
python simple_scraper.py "https://www.flaticon.com/stickers-pack/pets-92"
```

**Parameters:**

- `[url]` - Website URL to scrape
- `[save_directory]` - Base directory (default: "scraped_images")
- `[max_items]` - Maximum number of items to download (default: 10)

**Note:** Images are automatically organized into subfolders based on URL keywords

### Web Interface

1. Run: `python web_scraper_flask.py`
2. Open browser: http://localhost:5000
3. Enter URL and configure options
4. Click "Start Scraping"

## Troubleshooting 403 Errors

If you get "403 Forbidden" errors:

1. **Try the enhanced Flask version** (already has better headers)
2. **Use the Selenium version** for JavaScript sites:
   ```bash
   python web_scraper_selenium.py
   ```
3. **Check website's robots.txt** - some sites block scrapers
4. **Use a VPN** if your IP is blocked

## Supported Image Formats

- JPG/JPEG
- PNG
- GIF
- SVG
- WEBP
- And any custom format you specify

## Notes

- ⚠️ Some websites have anti-scraping protection
- 📜 Always respect website's terms of service and robots.txt
- ⏱️ Large websites may take time to scrape
- 💾 Images are saved with their original filenames
- 🤖 The scraper includes delays to be respectful to servers

## Requirements

- Python 3.7+
- requests
- beautifulsoup4
- lxml
- flask (for web UI)
- selenium (for advanced version)
- Chrome + ChromeDriver (for Selenium version only)
