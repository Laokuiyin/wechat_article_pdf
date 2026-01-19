#!/usr/bin/env python3
"""
Extract clean text content from WeChat official account articles.
Removes ads, images, comments, and other non-essential content.
Preserves paragraph structure for proper formatting.
"""

import sys
import re
from typing import Dict, Optional, List
from datetime import datetime
import json

try:
    import requests
    from bs4 import BeautifulSoup
    import html2text
except ImportError as e:
    print(f"Error: Missing required library: {e.name}", file=sys.stderr)
    print("Install with: pip3 install requests beautifulsoup4 html2text", file=sys.stderr)
    sys.exit(1)


def fetch_article(url: str) -> str:
    """Fetch the HTML content of the article."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    response.encoding = 'utf-8'
    return response.text


def extract_article_info(html: str) -> Dict[str, Optional[str]]:
    """Extract article metadata including author, date, and title."""
    soup = BeautifulSoup(html, 'html.parser')

    # Extract account name (公众号) from nickname attribute
    account_name = None
    # Try to find in mp-common-profile first
    profile = soup.find('mp-common-profile')
    if profile and profile.get('nickname'):
        account_name = profile.get('nickname')
    else:
        # Fallback to regex search in HTML
        nickname_match = re.search(r'nickname="([^"]+)"', html)
        if nickname_match:
            account_name = nickname_match.group(1)

    # Extract author from meta tag
    author = None
    author_meta = soup.find('meta', property='og:article:author')
    if author_meta:
        author = author_meta.get('content')
    else:
        # Fallback to js_author_name element
        author_elem = soup.find(id='js_author_name')
        if author_elem:
            author = author_elem.get_text(strip=True)

    # Extract publish date - try multiple sources
    publish_date = None

    # Method 1: Try from meta tags
    date_meta = soup.find('meta', property='article:published_time')
    if date_meta:
        date_str = date_meta.get('content', '')
        try:
            # Parse ISO format date
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            publish_date = dt.strftime('%Y%m%d')
        except:
            pass

    # Method 2: Extract from embedded JSON data (specific field names)
    if not publish_date:
        time_match = re.search(r'"msg_create_time"\s*:\s*(\d{10})', html)
        if not time_match:
            time_match = re.search(r'"create_time"\s*:\s*(\d{10})', html)
        if not time_match:
            time_match = re.search(r'"ct"\s*:\s*"(\d{10})', html)
        if not time_match:
            time_match = re.search(r'"time"\s*:\s*"(\d{10})', html)

        if time_match:
            try:
                timestamp = int(time_match.group(1))
                dt = datetime.fromtimestamp(timestamp)
                # Only use if year is reasonable (2010-2026)
                if 2010 <= dt.year <= 2026:
                    publish_date = dt.strftime('%Y%m%d')
            except:
                pass

    # Method 3: Search for any 10-digit timestamp in reasonable range
    if not publish_date:
        # Find all 10-digit numbers
        all_timestamps = re.findall(r'\b(\d{10})\b', html)

        # Convert and filter to reasonable date range (not future dates)
        valid_dates = []
        now = datetime.now()
        for ts_str in all_timestamps:
            try:
                ts = int(ts_str)
                dt = datetime.fromtimestamp(ts)
                # Filter to years 2015 up to today
                if 2015 <= dt.year <= now.year and dt <= now:
                    valid_dates.append((ts, dt))
            except:
                pass

        # Use the oldest timestamp (likely the publish time)
        if valid_dates:
            # Sort by timestamp ascending (oldest first - publish time)
            valid_dates.sort(key=lambda x: x[0])
            publish_date = valid_dates[0][1].strftime('%Y%m%d')

    # Extract title
    title = None
    title_elem = soup.find('h1', class_='rich_media_title')
    if title_elem:
        title = title_elem.get_text(strip=True)

    # If title not found, try meta tag
    if not title:
        title_meta = soup.find('meta', property='og:title')
        if title_meta:
            title = title_meta.get('content', '').strip()

    return {
        'account': account_name or 'Unknown',
        'author': author or 'Unknown',
        'date': publish_date or 'UnknownDate',
        'title': title or 'Untitled'
    }


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace."""
    # Remove leading/trailing whitespace
    text = text.strip()
    # Replace multiple spaces with single space
    text = re.sub(r'\s+', ' ', text)
    return text


def extract_paragraphs(soup: BeautifulSoup) -> List[str]:
    """
    Extract paragraphs from the content while preserving structure.
    Returns a list of paragraph texts.
    """
    content_div = soup.find('div', class_='rich_media_content')
    if not content_div:
        return []

    paragraphs = []

    # WeChat articles use <section> tags for paragraphs
    # Find all sections that contain actual text content
    sections = content_div.find_all('section')

    for section in sections:
        # Get the text content of this section
        text = section.get_text(strip=True)

        # Skip if empty or too short (likely decorative)
        if not text or len(text) < 5:
            continue

        # Skip common footer/promo patterns
        skip_patterns = [
            '题图标题',
            '槽边往事',
            '和菜头 出品',
            '微信号',
            '禅定时刻',
            '南派三叔专区',
            '专营店营业中',
            '菜头特选'
        ]

        should_skip = False
        for pattern in skip_patterns:
            if pattern in text:
                should_skip = True
                # This is a footer marker, stop processing
                if pattern == '题图标题':
                    return paragraphs
                break

        if should_skip:
            continue

        # Clean the text and add to paragraphs
        cleaned = clean_text(text)
        if cleaned:
            paragraphs.append(cleaned)

    return paragraphs


def extract_clean_content(html: str) -> List[str]:
    """
    Extract only the main article content as paragraphs.
    Excludes ads, images, comments, and footer content.
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Find the main content div
    content_div = soup.find('div', class_='rich_media_content')
    if not content_div:
        return []

    # Remove unwanted elements before processing
    unwanted_tags = [
        'script', 'style', 'iframe', 'video', 'audio',
        'noscript', 'aside', 'footer', 'nav'
    ]
    for tag in unwanted_tags:
        for element in content_div.find_all(tag):
            element.decompose()

    # Remove all images
    for img in content_div.find_all('img'):
        img.decompose()

    # Remove miniprogram embeds
    for mp in content_div.find_all('mp-common-miniprogram'):
        mp.decompose()

    # Extract paragraphs
    paragraphs = extract_paragraphs(soup)

    return paragraphs


def main():
    """Main entry point."""
    if len(sys.argv) != 2:
        print("Usage: python3 extract_wechat_article.py <wechat_article_url>", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1]

    try:
        # Fetch article
        html = fetch_article(url)

        # Extract metadata
        info = extract_article_info(html)

        # Extract clean content as paragraphs
        paragraphs = extract_clean_content(html)

        # Output as JSON with paragraphs array
        result = {
            'metadata': info,
            'paragraphs': paragraphs
        }

        print(json.dumps(result, ensure_ascii=False, indent=2))

    except requests.RequestException as e:
        print(f"Error fetching article: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error processing article: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
