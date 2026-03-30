#!/usr/bin/env python3
"""
Blog PDF Generator
Generates images via Kie.ai API and assembles a professional PDF blog post.
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
import tempfile
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

# PDF generation
from fpdf import FPDF

# ─── Configuration ───────────────────────────────────────────────────────────

KIE_CREATE_TASK = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_RECORD_INFO = "https://api.kie.ai/api/v1/jobs/recordInfo"
POLL_INTERVAL = 10  # seconds
MAX_POLL_TIME = 300  # 5 minutes
MAX_RETRIES = 3
RETRY_DELAY = 15  # seconds

# ─── Kie.ai API Client ──────────────────────────────────────────────────────


def get_api_key():
    key = os.environ.get("KIE_API_KEY")
    if not key:
        print("ERROR: KIE_API_KEY environment variable is not set.", file=sys.stderr)
        print("Set it with: export KIE_API_KEY='your-api-key-here'", file=sys.stderr)
        sys.exit(1)
    return key


def api_request(method, url, data=None, api_key=None):
    """Make an API request to Kie.ai."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        print(f"  HTTP {e.code}: {error_body}", file=sys.stderr)
        return None
    except urllib.error.URLError as e:
        print(f"  Network error: {e.reason}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  Unexpected error: {e}", file=sys.stderr)
        return None


def generate_image(prompt, api_key, aspect_ratio="3:2"):
    """Submit an image generation task to Kie.ai using nano-banana-pro model."""
    data = {
        "model": "nano-banana-pro",
        "input": {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "resolution": "1K",
            "output_format": "png",
        },
    }
    result = api_request("POST", KIE_CREATE_TASK, data=data, api_key=api_key)

    if result and result.get("code") == 200:
        task_id = result["data"]["taskId"]
        print(f"  Task created: {task_id}")
        return task_id
    else:
        print(f"  Failed to create task: {result}", file=sys.stderr)
        return None


def poll_task(task_id, api_key):
    """Poll until the task completes or fails."""
    url = f"{KIE_RECORD_INFO}?taskId={task_id}"
    elapsed = 0

    while elapsed < MAX_POLL_TIME:
        result = api_request("GET", url, api_key=api_key)

        if result and result.get("code") == 200:
            data = result["data"]
            state = data.get("state", "")

            if state == "success":
                # Parse resultJson to get URLs
                result_json_str = data.get("resultJson", "{}")
                try:
                    result_json = json.loads(result_json_str)
                    urls = result_json.get("resultUrls", [])
                    if urls:
                        print(f"  Image ready: {urls[0][:60]}...")
                        return urls[0]
                except json.JSONDecodeError:
                    pass
                print("  Task succeeded but no URLs in resultJson", file=sys.stderr)
                return None
            elif state == "fail":
                error_msg = data.get("failMsg", "Unknown error")
                print(f"  Generation failed: {error_msg}", file=sys.stderr)
                return None

            print(f"  Polling... state: {state}")

        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL

    print(f"  Timeout after {MAX_POLL_TIME}s", file=sys.stderr)
    return None


def download_image(url, output_path, api_key=None):
    """Download an image to a local file."""
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Mozilla/5.0")
        with urllib.request.urlopen(req, timeout=60) as resp:
            with open(output_path, "wb") as f:
                f.write(resp.read())
        return True
    except Exception as e:
        print(f"  Download failed: {e}", file=sys.stderr)
        return False


def generate_and_download_image(prompt, api_key, output_path, aspect_ratio="3:2"):
    """Full pipeline: generate, poll, download. With retries."""
    for attempt in range(1, MAX_RETRIES + 1):
        print(f"  Attempt {attempt}/{MAX_RETRIES}...")

        task_id = generate_image(prompt, api_key, aspect_ratio)
        if not task_id:
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
            continue

        image_url = poll_task(task_id, api_key)
        if not image_url:
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
            continue

        if download_image(image_url, output_path, api_key=api_key):
            return True

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY)

    return False


# ─── PDF Generation ──────────────────────────────────────────────────────────


class BlogPDF(FPDF):
    """Custom PDF class for blog generation."""

    def __init__(self, language="es"):
        super().__init__()
        self.language = language
        self.set_auto_page_break(auto=True, margin=25)

        # Use built-in fonts (Helvetica family - universal, no files needed)
        self.title_font = "Helvetica"
        self.body_font = "Helvetica"

    def _safe_text(self, text):
        """Replace characters not supported by latin-1 encoding."""
        replacements = {
            "\u2018": "'", "\u2019": "'",  # smart quotes
            "\u201c": '"', "\u201d": '"',
            "\u2013": "-", "\u2014": "--",  # dashes
            "\u2026": "...",  # ellipsis
            "\u00a0": " ",  # non-breaking space
            "\u2022": "-",  # bullet
            "\u00b7": "-",  # middle dot
            "\u2032": "'",  # prime
            "\u2033": '"',  # double prime
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        # Encode to latin-1, replacing any remaining unsupported chars
        return text.encode("latin-1", errors="replace").decode("latin-1")

    def cover_page(self, title, subtitle="", author="", date_str=""):
        """Create a cover page."""
        self.add_page()

        # Background accent bar
        self.set_fill_color(41, 98, 255)  # Blue accent
        self.rect(0, 0, 210, 8, "F")

        # Title area
        self.ln(50)
        self.set_font(self.title_font, "B", 32)
        self.set_text_color(33, 33, 33)
        self.multi_cell(0, 14, self._safe_text(title), align="C")

        if subtitle:
            self.ln(5)
            self.set_font(self.title_font, "I", 16)
            self.set_text_color(100, 100, 100)
            self.multi_cell(0, 10, self._safe_text(subtitle), align="C")

        # Author & date
        self.ln(20)
        self.set_font(self.body_font, "", 12)
        self.set_text_color(120, 120, 120)

        if author:
            self.cell(0, 8, self._safe_text(author), align="C", new_x="LMARGIN", new_y="NEXT")
        if date_str:
            self.cell(0, 8, self._safe_text(date_str), align="C", new_x="LMARGIN", new_y="NEXT")

        # Bottom accent
        self.set_fill_color(41, 98, 255)
        self.rect(0, 289, 210, 8, "F")

    def section_header(self, text):
        """Add a section header."""
        self.ln(8)
        # Blue accent line
        self.set_fill_color(41, 98, 255)
        self.rect(self.l_margin, self.get_y(), 40, 1.5, "F")
        self.ln(6)

        self.set_font(self.title_font, "B", 20)
        self.set_text_color(33, 33, 33)
        self.multi_cell(0, 10, self._safe_text(text))
        self.ln(4)

    def body_text(self, text):
        """Add body text with proper formatting."""
        self.set_font(self.body_font, "", 11)
        self.set_text_color(55, 55, 55)

        paragraphs = text.strip().split("\n\n")
        for para in paragraphs:
            clean = " ".join(para.split())
            if clean:
                self.multi_cell(0, 6.5, self._safe_text(clean))
                self.ln(4)

    def add_image_block(self, image_path, caption=""):
        """Add an image with optional caption."""
        if not os.path.exists(image_path):
            return

        # Check if we need a new page (leave room for image)
        if self.get_y() > 180:
            self.add_page()
            self.ln(10)

        # Calculate image dimensions to fit page width with margins
        usable_width = self.w - self.l_margin - self.r_margin
        img_width = min(usable_width, 170)

        try:
            self.image(image_path, x=(self.w - img_width) / 2, w=img_width)
        except Exception as e:
            print(f"  Warning: Could not embed image: {e}", file=sys.stderr)
            return

        if caption:
            self.ln(3)
            self.set_font(self.body_font, "I", 9)
            self.set_text_color(130, 130, 130)
            self.multi_cell(0, 5, self._safe_text(caption), align="C")

        self.ln(6)

    def footer(self):
        """Page footer with page number."""
        self.set_y(-15)
        self.set_font(self.body_font, "", 8)
        self.set_text_color(180, 180, 180)
        self.cell(0, 10, f"{self.page_no()}", align="C")


# ─── Main Pipeline ───────────────────────────────────────────────────────────


def build_pdf(content, image_paths, output_path, language="es"):
    """Assemble the final PDF from content and images."""
    pdf = BlogPDF(language=language)

    # Cover page
    date_str = content.get("date", datetime.now().strftime("%Y-%m-%d"))
    pdf.cover_page(
        title=content["title"],
        subtitle=content.get("subtitle", ""),
        author=content.get("author", ""),
        date_str=date_str,
    )

    # Introduction
    pdf.add_page()
    pdf.ln(5)

    intro_header = "Introduccion" if language == "es" else "Introduction"
    pdf.section_header(intro_header)
    pdf.body_text(content.get("introduction", ""))

    # Sections
    sections = content.get("sections", [])
    for i, section in enumerate(sections):
        # Check if we should start a new page
        if pdf.get_y() > 200:
            pdf.add_page()
            pdf.ln(5)

        pdf.section_header(section["header"])

        # Add image if available
        if i < len(image_paths) and image_paths[i]:
            pdf.add_image_block(image_paths[i])

        pdf.body_text(section["body"])

    # Conclusion
    if pdf.get_y() > 200:
        pdf.add_page()
        pdf.ln(5)

    conclusion_header = "Conclusion" if language == "es" else "Conclusion"
    pdf.section_header(conclusion_header)
    pdf.body_text(content.get("conclusion", ""))

    # Save
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    pdf.output(output_path)
    print(f"\nPDF saved to: {output_path}")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Generate a blog PDF with AI images")
    parser.add_argument("--prompts", required=True, help="JSON array of image prompts")
    parser.add_argument("--output", required=True, help="Output PDF file path")
    parser.add_argument("--title", required=True, help="Blog title")
    parser.add_argument("--content", required=True, help="JSON string with blog content")
    parser.add_argument("--language", default="es", choices=["es", "en"], help="Language")
    parser.add_argument("--image-style", default="photorealistic", help="Image style hint")
    parser.add_argument("--skip-images", action="store_true", help="Skip image generation (text-only PDF)")

    args = parser.parse_args()

    # Parse inputs
    try:
        prompts = json.loads(args.prompts)
    except json.JSONDecodeError as e:
        print(f"Error parsing prompts JSON: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        content = json.loads(args.content)
    except json.JSONDecodeError as e:
        print(f"Error parsing content JSON: {e}", file=sys.stderr)
        sys.exit(1)

    image_paths = [None] * len(prompts)

    if not args.skip_images:
        api_key = get_api_key()
        output_dir = os.path.dirname(args.output) or "."
        os.makedirs(output_dir, exist_ok=True)

        def process_image(index, prompt):
            """Generate and download a single image (runs in thread)."""
            full_prompt = f"{prompt}. Style: {args.image_style}, high quality, professional"
            persistent_path = os.path.join(output_dir, f"blog_image_{index}.png")
            print(f"[Image {index + 1}/{len(prompts)}] Starting: {prompt[:60]}...")
            if generate_and_download_image(full_prompt, api_key, persistent_path):
                print(f"[Image {index + 1}/{len(prompts)}] Done!")
                return index, persistent_path
            print(f"[Image {index + 1}/{len(prompts)}] FAILED")
            return index, None

        print(f"\nGenerating {len(prompts)} images in PARALLEL via Kie.ai...\n")

        with ThreadPoolExecutor(max_workers=len(prompts)) as executor:
            futures = {
                executor.submit(process_image, i, p): i
                for i, p in enumerate(prompts)
            }
            for future in as_completed(futures):
                idx, path = future.result()
                image_paths[idx] = path

        # Build PDF
        print("\nAssembling PDF...")
        build_pdf(content, image_paths, args.output, language=args.language)
    else:
        print("\nSkipping image generation (--skip-images)")
        print("Assembling text-only PDF...")
        build_pdf(content, [], args.output, language=args.language)

    # Summary
    generated = sum(1 for p in image_paths if p)
    failed = len(prompts) - generated
    print(f"\nDone!")
    print(f"  Images generated: {generated}/{len(prompts)}")
    if failed:
        print(f"  Images failed: {failed}")
    print(f"  Output: {args.output}")


if __name__ == "__main__":
    main()
