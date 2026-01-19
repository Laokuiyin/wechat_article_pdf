---
name: wechat-article-pdf
description: Extract clean article content from WeChat official account articles and generate PDF files. Use when the user provides a WeChat article URL and wants to extract only the main article text without ads images or comments generate a PDF file with proper formatting and save the PDF with a filename pattern containing account author date and title. The skill handles Chinese character support content sanitization and automatic PDF generation.
---

# WeChat Article to PDF

## Overview

This skill converts WeChat official account articles into clean, readable PDF files by extracting only the main article content, removing ads, images, comments, and interactive elements.

## Quick Start

**One-click conversion (recommended):**
```bash
~/.claude/skills/wechat-article-pdf/scripts/wechat_to_pdf.sh "<article_url>"
```

Or manually with the workflow below:

1. **Check dependencies** - Ensure required Python packages are installed
2. **Extract article content** - Use the extraction script to get clean text and metadata
3. **Generate PDF** - Use the PDF generation script to create the formatted PDF
4. **Save to specified location** - Default: `/Users/laokui/Documents/公众号文章/`

## Workflow

### Step 1: Check Dependencies

Ensure these Python packages are installed:

```bash
pip3 install requests beautifulsoup4 html2text reportlab
```

**Required packages:**
- `requests` - Fetch article HTML
- `beautifulsoup4` - Parse HTML structure
- `html2text` - Convert HTML to clean markdown/text
- `reportlab` - Generate PDF with Chinese font support

### Step 2: Extract Article Content

Use `extract_wechat_article.py` with the article URL:

```bash
python3 /path/to/skill/scripts/extract_wechat_article.py "<article_url>"
```

The script outputs JSON with:
- `metadata.account` - 公众号名称
- `metadata.author` - 作者
- `metadata.date` - 发布日期 (YYYYMMDD format)
- `metadata.title` - 文章标题
- `paragraphs` - Array of paragraph texts (preserves original structure)

**Output example:**
```json
{
  "metadata": {
    "account": "TechDaily",
    "author": "张三",
    "date": "20240115",
    "title": "AI技术发展趋势"
  },
  "paragraphs": [
    "第一段内容...",
    "第二段内容...",
    "第三段内容..."
  ]
}
```

**How it cleans content:**
- Removes all `<img>` tags
- Removes ads, QR codes, follow buttons
- Removes comments section and related articles
- Removes scripts, styles, iframes
- Removes content from "题图标题" onwards (footer sections)
- Removes miniprogram embeds and promotional content
- Preserves article structure and formatting

### Step 3: Generate PDF

Use `generate_pdf.py` with the extracted JSON:

```bash
python3 /path/to/skill/scripts/generate_pdf.py <json_file> /Users/laokui/Documents/公众号文章
```

**Features:**
- Automatic Chinese font support (uses system fonts: STHeiti, PingFang)
- PDF metadata includes: title, author, account, publish date
- Proper paragraph formatting with justified text alignment
- Clean spacing between paragraphs for better readability
- Filename pattern: `公众号_作者_日期_标题.pdf`

**Example filename:**
```
TechDaily_张三_20240115_AI技术发展趋势.pdf
```

### Step 4: Verify Output

Confirm the PDF was created successfully at the target location.

## Example Usage

**User request:** "帮我把这篇微信公众号文章转成PDF：https://mp.weixin.qq.com/s/xxxxx"

**Response:**
1. Run extraction script with the URL
2. Save JSON output to temp file
3. Run PDF generation script
4. Report success with PDF path

**User request:** "从这些公众号文章链接批量生成PDF"

**Response:**
- Process each URL sequentially
- Use the same extraction and generation workflow
- Report progress for each article

## Troubleshooting

**Issue:** "Missing required library"
- **Solution:** Install dependencies with `pip3 install requests beautifulsoup4 html2text reportlab`

**Issue:** "Error fetching article"
- **Causes:** Invalid URL, network issues, or article deleted/private
- **Solution:** Verify the URL is accessible in a browser

**Issue:** "Chinese characters not displaying"
- **Solution:** Ensure macOS system fonts are installed; the script uses standard macOS fonts

**Issue:** "Output directory not found"
- **Solution:** The script automatically creates the directory if it doesn't exist

## Resources

### scripts/wechat_to_pdf.sh
**One-click conversion script** - Recommended for most use cases.
Automates the entire workflow: extract article content and generate PDF in a single command.
```bash
~/.claude/skills/wechat-article-pdf/scripts/wechat_to_pdf.sh "<article_url>" [output_dir]
```
- Default output directory: `/Users/laokui/Documents/公众号文章/`
- No manual intervention required

### scripts/extract_wechat_article.py
Main extraction script that:
- Fetches article HTML from URL
- Parses WeChat article structure using multiple selectors
- Extracts metadata from meta tags and embedded data:
  - Account name from `nickname` attribute
  - Author from `og:article:author` meta tag
  - Title from `og:title` meta tag or h1 element
  - Publish date from embedded JSON or meta tags
- Extracts content as separate paragraphs (preserves original structure)
- Removes ads, images, comments, and non-essential content
- Removes content from "题图标题" onwards (footer, promotional sections)
- Outputs clean JSON with metadata and paragraphs array

### scripts/generate_pdf.py
PDF generation script that:
- Takes extracted article JSON as input (supports both old content format and new paragraphs format)
- Generates formatted PDF with proper paragraph structure
- Uses justified text alignment for better readability
- Applies proper spacing between paragraphs
- Supports Chinese fonts automatically
- Saves PDF with filename pattern: `公众号_作者_日期_标题.pdf`
- Creates output directory if needed
