#!/usr/bin/env python3
"""
Generate a PDF file from extracted WeChat article content.
Handles paragraph formatting for proper layout.
"""

import sys
import json
import os
from pathlib import Path
from typing import Dict, List

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
except ImportError as e:
    print(f"Error: Missing required library: {e.name}", file=sys.stderr)
    print("Install with: pip3 install reportlab", file=sys.stderr)
    sys.exit(1)


def setup_fonts():
    """Setup fonts for Chinese character support."""
    # Try to use system fonts that support Chinese
    mac_fonts = [
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/System/Library/Fonts/PingFang.ttc',
        '/Library/Fonts/Arial Unicode.ttf'
    ]

    for font_path in mac_fonts:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                return 'ChineseFont'
            except Exception:
                continue

    # Fallback to default
    return 'Helvetica'


def create_pdf(article_data: Dict, output_path: str) -> None:
    """Create PDF from article data with proper paragraph formatting."""

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Create PDF document
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    # Setup styles
    styles = getSampleStyleSheet()
    font_name = setup_fonts()

    # Title style
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontName=font_name,
        fontSize=16,
        spaceAfter=0.5*cm,
        alignment=TA_CENTER,
        textColor='#000000',
        leading=22
    )

    # Metadata style
    meta_style = ParagraphStyle(
        'MetaData',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=9,
        spaceAfter=1*cm,
        alignment=TA_CENTER,
        textColor='#666666',
        leading=14
    )

    # Body paragraph style - justified for better reading
    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['BodyText'],
        fontName=font_name,
        fontSize=11,
        spaceAfter=0.4*cm,
        leading=18,
        alignment=TA_JUSTIFY,
        textColor='#000000'
    )

    # Build content
    story = []
    metadata = article_data['metadata']
    paragraphs = article_data.get('paragraphs', [])

    # Add title
    story.append(Paragraph(metadata['title'], title_style))
    story.append(Spacer(1, 0.3*cm))

    # Add metadata
    meta_text = f"公众号: {metadata['account']}<br/>作者: {metadata['author']}<br/>发布日期: {metadata['date']}"
    story.append(Paragraph(meta_text, meta_style))
    story.append(Spacer(1, 0.5*cm))

    # Add paragraphs
    for para in paragraphs:
        if not para or not para.strip():
            continue

        # Escape HTML special characters
        para = para.replace('&', '&amp;')
        para = para.replace('<', '&lt;')
        para = para.replace('>', '&gt;')

        # Convert newlines to <br/> if any
        para = para.replace('\n', '<br/>')

        # Add paragraph to story
        story.append(Paragraph(para, body_style))

    # Build PDF
    doc.build(story)


def sanitize_filename(filename: str) -> str:
    """Remove invalid characters from filename."""
    # Remove or replace invalid characters
    invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in invalid_chars:
        filename = filename.replace(char, '_')

    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')

    # Limit length (macOS has 255 char limit)
    if len(filename) > 200:
        filename = filename[:200]

    return filename


def generate_filename(metadata: Dict) -> str:
    """Generate filename from metadata: 公众号+作者+日期+标题"""
    account = sanitize_filename(metadata['account'])
    author = sanitize_filename(metadata['author'])
    date = sanitize_filename(metadata['date'])
    title = sanitize_filename(metadata['title'])

    filename = f"{account}_{author}_{date}_{title}.pdf"
    return filename


def main():
    """Main entry point."""
    if len(sys.argv) != 3:
        print("Usage: python3 generate_pdf.py <article_json> <output_directory>", file=sys.stderr)
        sys.exit(1)

    json_file = sys.argv[1]
    output_dir = sys.argv[2]

    try:
        # Read article data
        with open(json_file, 'r', encoding='utf-8') as f:
            article_data = json.load(f)

        # Handle both old format (content string) and new format (paragraphs array)
        if 'content' in article_data and 'paragraphs' not in article_data:
            # Convert old format to new format
            content = article_data['content']
            # Split into paragraphs by double newlines
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            article_data['paragraphs'] = paragraphs

        # Generate filename
        filename = generate_filename(article_data['metadata'])
        output_path = os.path.join(output_dir, filename)

        # Create PDF
        create_pdf(article_data, output_path)

        print(f"✓ PDF created: {output_path}")

    except Exception as e:
        print(f"Error generating PDF: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
