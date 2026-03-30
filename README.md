# Blog PDF Skill for Claude Code

A Claude Code skill that generates professional blog posts with AI-generated images and compiles everything into a polished PDF ready to send to your leads.

## What it does

1. You tell Claude a blog topic (e.g., "crea un blog sobre automatizacion con IA")
2. Claude writes the full blog content (title, sections, introduction, conclusion)
3. The skill generates images for each section using [Kie.ai](https://kie.ai) (Google's nano-banana-pro model)
4. All images are generated **in parallel** for speed
5. Everything is assembled into a professional PDF with cover page, typography, and embedded images

## Example output

The PDF includes:
- Cover page with title, subtitle, author, and date
- Introduction section
- Multiple content sections, each with an AI-generated image
- Conclusion with call-to-action
- Page numbers and blue accent styling throughout

## Prerequisites

- [Claude Code](https://claude.ai/code) installed
- Python 3.10+
- A [Kie.ai](https://kie.ai) account with API key
- The `fpdf2` Python package

## Installation

### 1. Install the Python dependency

```bash
pip install fpdf2
```

### 2. Get your Kie.ai API key

1. Go to [https://kie.ai/api-key](https://kie.ai/api-key)
2. Create a new API key
3. Set it as an environment variable:

```bash
# Add to your ~/.zshrc or ~/.bashrc
export KIE_API_KEY="your-api-key-here"
```

Then reload your shell:
```bash
source ~/.zshrc
```

### 3. Install the skill

Copy the skill files into your Claude Code skills directory:

```bash
# Create the skill directory
mkdir -p ~/.claude/skills/blog-pdf/scripts

# Clone this repo
git clone https://github.com/santmun/blog-pdf-skill.git /tmp/blog-pdf-skill-repo

# Copy the files
cp /tmp/blog-pdf-skill-repo/SKILL.md ~/.claude/skills/blog-pdf/
cp /tmp/blog-pdf-skill-repo/scripts/generate_blog_pdf.py ~/.claude/skills/blog-pdf/scripts/

# Clean up
rm -rf /tmp/blog-pdf-skill-repo
```

Or if you prefer, install it into a specific project:

```bash
mkdir -p your-project/.claude/skills/blog-pdf/scripts
cp /tmp/blog-pdf-skill-repo/SKILL.md your-project/.claude/skills/blog-pdf/
cp /tmp/blog-pdf-skill-repo/scripts/generate_blog_pdf.py your-project/.claude/skills/blog-pdf/scripts/
```

### 4. Update the script path in SKILL.md

Open `SKILL.md` and update the path to `generate_blog_pdf.py` to match where you installed it:

```bash
# If installed globally:
python3 ~/.claude/skills/blog-pdf/scripts/generate_blog_pdf.py

# If installed in a project:
python3 your-project/.claude/skills/blog-pdf/scripts/generate_blog_pdf.py
```

## Usage

Once installed, just tell Claude what blog you want:

```
crea un blog sobre automatizacion con IA para emprendedores
```

```
write a blog about the future of remote work
```

```
genera un blog sobre marketing digital para pequenas empresas
```

Claude will ask for any missing details or use sensible defaults:

| Parameter | Default | Options |
|-----------|---------|---------|
| Language | Spanish (es) | Spanish, English |
| Sections | 4 | 3-6 |
| Tone | Professional | casual, professional, educational, persuasive |
| Image style | Photorealistic | photorealistic, illustration, minimalist, corporate |
| Output path | ~/Documents/blog-output/ | Any path |

## How it works under the hood

### Image generation (parallel)

The script uses Python's `ThreadPoolExecutor` to generate all images simultaneously via the Kie.ai API:

1. Submits all image generation tasks at once (`POST /api/v1/jobs/createTask`)
2. Each thread polls its own task for completion (`GET /api/v1/jobs/recordInfo`)
3. Downloads completed images in parallel
4. If an image fails, it retries up to 3 times before skipping

This means generating 4 images takes the same time as generating 1.

### PDF assembly

Uses `fpdf2` to create a professional PDF with:
- Custom cover page with blue accent bars
- Section headers with accent lines
- Properly formatted body text
- Centered images between sections
- Page numbers in the footer

### API model

The skill uses `nano-banana-pro` (Google's image generation model) via Kie.ai's marketplace. You can change the model by modifying the `generate_image()` function in `generate_blog_pdf.py`.

## Customization

### Change the image generation model

Edit `scripts/generate_blog_pdf.py` and modify the `generate_image()` function:

```python
def generate_image(prompt, api_key, aspect_ratio="3:2"):
    data = {
        "model": "nano-banana-pro",  # Change this to any Kie.ai model
        "input": {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "resolution": "1K",      # Options: 1K, 2K, 4K
            "output_format": "png",   # Options: png, jpg
        },
    }
```

Available models at [kie.ai/market](https://kie.ai/market).

### Change PDF styling

The `BlogPDF` class in `generate_blog_pdf.py` controls all visual aspects:

- **Colors**: Modify `set_fill_color()` and `set_text_color()` calls
- **Fonts**: Change `self.title_font` and `self.body_font` (Helvetica, Times, Courier)
- **Font sizes**: Adjust the size parameter in `set_font()` calls
- **Margins**: Modify the `set_auto_page_break()` margin value
- **Cover page layout**: Edit the `cover_page()` method
- **Image size**: Change `img_width` in `add_image_block()`

### Use a different image API

Replace the Kie.ai functions (`generate_image`, `poll_task`, `download_image`) with your preferred API. The script expects `generate_and_download_image()` to return `True` and save a PNG file at the given path.

### Change the content JSON structure

The script expects this JSON structure for the blog content:

```json
{
  "title": "Blog Title",
  "subtitle": "Optional subtitle",
  "author": "Author Name",
  "date": "March 31, 2026",
  "introduction": "Intro paragraphs...",
  "sections": [
    {
      "header": "Section Title",
      "body": "Section content...",
      "image_prompt": "Description for AI image"
    }
  ],
  "conclusion": "Conclusion paragraphs..."
}
```

## Standalone usage (without Claude Code)

You can also run the script directly:

```bash
export KIE_API_KEY="your-key"

python3 scripts/generate_blog_pdf.py \
  --title "My Blog" \
  --language "es" \
  --image-style "photorealistic" \
  --output "./output/my-blog.pdf" \
  --prompts '["prompt for image 1", "prompt for image 2"]' \
  --content '{"title": "My Blog", "sections": [...]}'
```

To skip image generation and create a text-only PDF:

```bash
python3 scripts/generate_blog_pdf.py \
  --skip-images \
  --title "My Blog" \
  --output "./output/my-blog.pdf" \
  --prompts '[]' \
  --content '{"title": "My Blog", ...}'
```

## File structure

```
blog-pdf/
├── SKILL.md                          # Claude Code skill definition
├── README.md                         # This file
└── scripts/
    └── generate_blog_pdf.py          # Main script (image gen + PDF assembly)
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `KIE_API_KEY not set` | Run `export KIE_API_KEY="your-key"` or add it to `~/.zshrc` |
| `SSL certificate error` | Run `/Applications/Python 3.x/Install Certificates.command` |
| Images fail to download | The script retries 3 times automatically. Check your internet connection |
| `ModuleNotFoundError: fpdf` | Run `pip install fpdf2` |
| PDF has no images | Check Kie.ai dashboard at [kie.ai/logs](https://kie.ai/logs) for errors |

## License

MIT
