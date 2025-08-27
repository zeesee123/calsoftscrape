import requests
from bs4 import BeautifulSoup
import os
import time
import random
from tqdm import tqdm
from urllib.parse import urljoin, urlparse
import json

# Base listing URL
BASE_URL = "https://www.calsoftinc.com/blogs/"

# Headers to mimic a browser
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        "AppleWebKit/537.36 (KHTML, like Gecko)"
        "Chrome/115.0.0.0 Safari/537.36"
    )
}

# Create folders
os.makedirs("images/featured", exist_ok=True)
os.makedirs("images/content", exist_ok=True)

def download_image(image_url, folder):
    """Download an image if it's a valid HTTP(S) link."""
    if not image_url or not image_url.startswith("http"):
        return None
    try:
        img_data = requests.get(image_url, headers=HEADERS).content
        image_name = os.path.basename(urlparse(image_url).path)
        if not image_name:
            image_name = f"image_{int(time.time()*1000)}.jpg"
        image_path = os.path.join(folder, image_name)
        with open(image_path, "wb") as f:
            f.write(img_data)
        return image_path
    except Exception as e:
        print(f"❌ Failed to download image {image_url}: {e}")
        return None

def scrape_blog_card(card):
    """Extract info from a blog card and scrape full blog content."""
    # Featured image
    image_url = None
    img_tag = card.select_one(".thumbnail-wrap img")
    if img_tag:
        image_url = img_tag.get("src")

    # Blog URL
    blog_url = None
    link_tag = card.select_one("a.thumbnail-link.t")
    if link_tag:
        blog_url = link_tag.get("href")

    # Title
    title = None
    title_tag = card.select_one("h2.entry-title a")
    if title_tag:
        title = title_tag.get_text(strip=True)

    # Author
    author = None
    author_tag = card.select_one(".entry-author a")
    if author_tag:
        author = author_tag.get_text(strip=True)

    # Tags
    tags = [t.get_text(strip=True) for t in card.select(".entry-category a")]

    # Publish date
    publish_date = None
    date_tags = card.select(".entry-meta .entry-date")
    if date_tags:
        publish_date = date_tags[0].get_text(strip=True)

    # Reading time
    reading_time = None
    rt_time_tag = card.select_one(".span-reading-time .rt-time")
    if rt_time_tag:
        reading_time = rt_time_tag.get_text(strip=True) + " minutes"

    # Download featured image
    featured_image_path = download_image(image_url, "images/featured")

    # Initialize blog content fields
    content_html = None
    content_images = []
    seo_title = None
    meta_description = None
    structured_data = []

    if blog_url:
        time.sleep(random.uniform(1.5, 3.0))  # polite delay
        blog_html = requests.get(blog_url, headers=HEADERS).text
        blog_soup = BeautifulSoup(blog_html, "html.parser")

        # Blog content
        entry_content = blog_soup.select_one(".entry-content")
        if entry_content:
            content_html = str(entry_content)
            for img in entry_content.select("img"):
                img_src = img.get("src")
                img_path = download_image(img_src, "images/content")
                if img_path:
                    content_images.append(img_path)

        # SEO title
        title_tag_head = blog_soup.select_one("head title")
        if title_tag_head:
            seo_title = title_tag_head.get_text(strip=True)
        else:
            meta_title_tag = blog_soup.select_one('meta[name="title"]')
            if meta_title_tag:
                seo_title = meta_title_tag.get("content")

        # Meta description
        meta_desc_tag = blog_soup.select_one('meta[name="description"]')
        if meta_desc_tag:
            meta_description = meta_desc_tag.get("content")

        # Structured data (JSON-LD)
        for script in blog_soup.select('script[type="application/ld+json"].yoast-schema-graph'):
            try:
                structured_data.append(json.loads(script.string))
            except Exception:
                continue

    return {
        "title": title,
        "url": blog_url,
        "author": author,
        "tags": tags,
        "publish_date": publish_date,
        "reading_time": reading_time,
        "featured_image_url": image_url,
        "featured_image_path": featured_image_path,
        "content_html": content_html,
        "content_images": content_images,
        "seo_title": seo_title,
        "meta_description": meta_description,
        "structured_data": structured_data
    }

def scrape_all_blogs():
    """Scrape all blogs across all pagination pages."""
    all_blogs = []
    page_number = 1

    while True:
        if page_number == 1:
            page_url = BASE_URL
        else:
            page_url = f"{BASE_URL}page/{page_number}/"

        print(f"\n📄 Fetching listing page {page_number}...")
        response = requests.get(page_url, headers=HEADERS)
        soup = BeautifulSoup(response.text, "html.parser")
        cards = soup.select("div.post")

        if not cards:
            print("🚫 No more blog cards found, stopping.")
            break

        for card in tqdm(cards, desc=f"Scraping blogs from page {page_number}"):
            blog_data = scrape_blog_card(card)
            all_blogs.append(blog_data)
            time.sleep(random.uniform(1.0, 2.0))  # polite delay

        page_number += 1

    return all_blogs

if __name__ == "__main__":
    blogs = scrape_all_blogs()

    # Save JSON
    with open("blogs.json", "w", encoding="utf-8") as f:
        json.dump(blogs, f, ensure_ascii=False, indent=4)

    print(f"\n✅ Scraped {len(blogs)} blogs in total.")
    print("📁 Data saved to blogs.json")
    print("🖼 Images saved to images/featured and images/content")
