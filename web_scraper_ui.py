import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import requests
from bs4 import BeautifulSoup
import os
from urllib.parse import urljoin, urlparse
import threading
from pathlib import Path


class WebScraperUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Web Scraper - Image & Sticker Downloader")
        self.root.geometry("800x600")
        
        # Variables
        self.url_var = tk.StringVar()
        self.save_path_var = tk.StringVar(value=str(Path.home() / "Downloads" / "scraped_images"))
        self.status_var = tk.StringVar(value="Ready")
        self.is_scraping = False
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # URL Input Section
        ttk.Label(main_frame, text="Website URL:", font=('Arial', 10, 'bold')).grid(
            row=0, column=0, sticky=tk.W, pady=5
        )
        url_entry = ttk.Entry(main_frame, textvariable=self.url_var, width=50)
        url_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5, padx=5)
        url_entry.insert(0, "https://www.flaticon.com/stickers-pack/pets-92")
        
        # Save Path Section
        ttk.Label(main_frame, text="Save Location:", font=('Arial', 10, 'bold')).grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        path_frame = ttk.Frame(main_frame)
        path_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        path_frame.columnconfigure(0, weight=1)
        
        ttk.Entry(path_frame, textvariable=self.save_path_var).grid(
            row=0, column=0, sticky=(tk.W, tk.E), padx=(5, 2)
        )
        ttk.Button(path_frame, text="Browse", command=self.browse_folder).grid(
            row=0, column=1, padx=(2, 5)
        )
        
        # Options Section
        options_frame = ttk.LabelFrame(main_frame, text="Scraping Options", padding="5")
        options_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        options_frame.columnconfigure(1, weight=1)
        
        self.img_types_var = tk.StringVar(value="jpg,jpeg,png,gif,svg,webp")
        ttk.Label(options_frame, text="Image Extensions:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(options_frame, textvariable=self.img_types_var).grid(
            row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=2
        )
        
        self.min_size_var = tk.IntVar(value=100)
        ttk.Label(options_frame, text="Min Size (bytes):").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(options_frame, textvariable=self.min_size_var, width=15).grid(
            row=1, column=1, sticky=tk.W, padx=5, pady=2
        )
        
        # Buttons Section
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=10)
        
        self.scrape_btn = ttk.Button(
            button_frame, text="Start Scraping", command=self.start_scraping,
            style='Accent.TButton'
        )
        self.scrape_btn.grid(row=0, column=0, padx=5)
        
        self.stop_btn = ttk.Button(
            button_frame, text="Stop", command=self.stop_scraping,
            state='disabled'
        )
        self.stop_btn.grid(row=0, column=1, padx=5)
        
        ttk.Button(button_frame, text="Clear Log", command=self.clear_log).grid(
            row=0, column=2, padx=5
        )
        
        # Progress Bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # Status Label
        ttk.Label(main_frame, textvariable=self.status_var, foreground='blue').grid(
            row=5, column=0, columnspan=2, sticky=tk.W, pady=2
        )
        
        # Log Section
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="5")
        log_frame.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure main frame row weights
        main_frame.rowconfigure(6, weight=1)
        
    def browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.save_path_var.get())
        if folder:
            self.save_path_var.set(folder)
            
    def log_message(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def clear_log(self):
        self.log_text.delete(1.0, tk.END)
        
    def update_status(self, message):
        self.status_var.set(message)
        
    def start_scraping(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Input Required", "Please enter a URL")
            return
            
        if not url.startswith(('http://', 'https://')):
            messagebox.showwarning("Invalid URL", "URL must start with http:// or https://")
            return
            
        self.is_scraping = True
        self.scrape_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.progress.start(10)
        
        # Start scraping in a separate thread
        thread = threading.Thread(target=self.scrape_website, args=(url,))
        thread.daemon = True
        thread.start()
        
    def stop_scraping(self):
        self.is_scraping = False
        self.update_status("Stopping...")
        self.log_message("⚠️ Scraping stopped by user")
        
    def scrape_website(self, url):
        try:
            self.log_message(f"🔍 Starting to scrape: {url}")
            self.update_status("Fetching webpage...")
            
            # Create save directory
            save_path = Path(self.save_path_var.get())
            save_path.mkdir(parents=True, exist_ok=True)
            
            # Set headers to mimic a browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            # Fetch the webpage
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            self.log_message(f"✅ Successfully fetched webpage (Status: {response.status_code})")
            self.update_status("Parsing HTML...")
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all image tags
            image_tags = soup.find_all(['img', 'source'])
            self.log_message(f"📷 Found {len(image_tags)} image tags")
            
            # Extract image URLs
            image_urls = set()
            allowed_extensions = [ext.strip() for ext in self.img_types_var.get().split(',')]
            
            for tag in image_tags:
                img_url = tag.get('src') or tag.get('data-src') or tag.get('srcset') or tag.get('data-lazy-src')
                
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
            
            # Filter by extensions
            filtered_urls = []
            for img_url in image_urls:
                parsed = urlparse(img_url)
                path = parsed.path.lower()
                if any(path.endswith(f'.{ext}') for ext in allowed_extensions):
                    filtered_urls.append(img_url)
            
            self.log_message(f"🎯 Found {len(filtered_urls)} images with valid extensions")
            
            if not filtered_urls:
                self.log_message("⚠️ No images found matching the criteria")
                self.finish_scraping()
                return
            
            # Download images
            self.update_status(f"Downloading {len(filtered_urls)} images...")
            downloaded = 0
            min_size = self.min_size_var.get()
            
            for idx, img_url in enumerate(filtered_urls, 1):
                if not self.is_scraping:
                    break
                    
                try:
                    self.update_status(f"Downloading {idx}/{len(filtered_urls)}...")
                    
                    img_response = requests.get(img_url, headers=headers, timeout=10)
                    img_response.raise_for_status()
                    
                    # Check file size
                    if len(img_response.content) < min_size:
                        self.log_message(f"⏭️ Skipped (too small): {img_url}")
                        continue
                    
                    # Generate filename
                    filename = os.path.basename(urlparse(img_url).path)
                    if not filename or '.' not in filename:
                        ext = img_url.split('.')[-1].split('?')[0][:4]
                        filename = f"image_{idx}.{ext}"
                    
                    # Save file
                    file_path = save_path / filename
                    
                    # Handle duplicate filenames
                    counter = 1
                    while file_path.exists():
                        name, ext = os.path.splitext(filename)
                        file_path = save_path / f"{name}_{counter}{ext}"
                        counter += 1
                    
                    with open(file_path, 'wb') as f:
                        f.write(img_response.content)
                    
                    downloaded += 1
                    self.log_message(f"✅ Downloaded ({downloaded}): {filename}")
                    
                except Exception as e:
                    self.log_message(f"❌ Failed to download {img_url}: {str(e)}")
            
            self.log_message(f"\n🎉 Scraping completed! Downloaded {downloaded} images to: {save_path}")
            self.update_status(f"Completed - Downloaded {downloaded} images")
            
            if downloaded > 0:
                messagebox.showinfo(
                    "Success",
                    f"Successfully downloaded {downloaded} images!\n\nLocation: {save_path}"
                )
            
        except requests.RequestException as e:
            self.log_message(f"❌ Network error: {str(e)}")
            messagebox.showerror("Error", f"Failed to fetch webpage:\n{str(e)}")
            
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
            messagebox.showerror("Error", f"An error occurred:\n{str(e)}")
            
        finally:
            self.finish_scraping()
            
    def finish_scraping(self):
        self.is_scraping = False
        self.progress.stop()
        self.scrape_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        if self.status_var.get() == "Stopping...":
            self.update_status("Stopped")


def main():
    root = tk.Tk()
    app = WebScraperUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
