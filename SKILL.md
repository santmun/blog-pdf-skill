---
name: blog-pdf
description: >
  Generate professional blog posts with AI-generated images and compile them into polished PDFs.
  Use this skill whenever the user wants to create a blog post, article, or written content
  that should be delivered as a PDF. Also trigger when the user mentions "blog", "PDF blog",
  "article PDF", "content for leads", "blog para leads", "crear blog", "generar blog",
  "blog con imagenes", "blog with images", "escribir un blog", "write a blog post",
  "contenido en PDF", "lead magnet blog", or any combination of blog/article creation
  with PDF output. Even if the user just says "write me a blog about X" without mentioning
  PDF, use this skill since the PDF output is the default deliverable.
---

# Blog PDF Generator

Create professional blog posts with AI-generated images, compiled into ready-to-send PDFs.

## How It Works

This skill orchestrates a three-stage pipeline:

1. **Content Creation** - Write the blog post with structured sections
2. **Image Generation** - Create custom images for each section via Kie.ai
3. **PDF Assembly** - Compile everything into a polished, professional PDF

## Step-by-Step Process

### Stage 1: Gather Requirements

Ask the user for:
- **Topic** (required): What the blog is about
- **Target audience** (optional): Who will read this (default: general professional audience)
- **Tone** (optional): casual, professional, educational, persuasive (default: professional but approachable)
- **Language** (optional): Spanish or English (default: Spanish)
- **Number of sections** (optional): 3-6 sections (default: 4)
- **Image style** (optional): photorealistic, illustration, minimalist, corporate (default: photorealistic)

If the user provides a topic and nothing else, proceed with defaults. Don't over-ask.

### Stage 2: Write the Blog Content

Structure the blog as:

```
Title: [Compelling, SEO-friendly title]

Introduction: 2-3 paragraphs hooking the reader

Section 1: [Header]
- 2-4 paragraphs of substantive content
- Image prompt suggestion for this section

Section 2: [Header]
- 2-4 paragraphs
- Image prompt suggestion

[...repeat for each section...]

Conclusion: 2-3 paragraphs with clear takeaway/CTA
```

Writing guidelines:
- Write in the specified language (default Spanish)
- Keep paragraphs concise (3-5 sentences each)
- Use a conversational but professional tone — like explaining to a smart colleague
- Include actionable insights, not just fluff
- Each section should stand on its own while building toward the conclusion
- Total length: 1,500-2,500 words depending on section count

### Stage 3: Generate Images with Kie.ai

For each section, craft a detailed image prompt and generate it via the Kie.ai API.

Run the image generation script:

```bash
python3 /Users/santiagomunoz/Documents/skills/.claude/skills/blog-pdf/scripts/generate_blog_pdf.py \
  --prompts '<JSON array of image prompts>' \
  --output '/path/to/output.pdf' \
  --title '<Blog Title>' \
  --content '<JSON with blog content>' \
  --language '<es|en>' \
  --image-style '<style>'
```

The script handles:
- Calling Kie.ai API to generate images (reads `KIE_API_KEY` from environment)
- Polling for completion
- Downloading generated images
- Assembling the final PDF

**Image Prompt Guidelines:**
- Be specific and descriptive (50-100 words per prompt)
- Include: subject, setting, lighting, mood, color palette
- Match the blog's tone and topic
- Avoid text in images (it renders poorly in AI generation)
- Example: "A modern office workspace with a laptop showing analytics dashboards, warm natural lighting from large windows, minimalist decor with green plants, professional and inviting atmosphere, photorealistic style"

### Stage 4: Deliver the PDF

After the script completes:
1. Confirm the PDF was generated successfully
2. Tell the user the file path
3. Offer to adjust anything (content, images, layout)

## Environment Setup

The Kie.ai API key must be set as an environment variable:
```bash
export KIE_API_KEY="your-api-key-here"
```

If the key is not set, the script will error with a clear message telling the user to set it.

## Content JSON Format

When calling the script, pass the blog content as a JSON string with this structure:

```json
{
  "title": "Blog Title",
  "subtitle": "Optional subtitle",
  "author": "Author name",
  "date": "2026-03-30",
  "introduction": "Introduction paragraph text...",
  "sections": [
    {
      "header": "Section 1 Title",
      "body": "Section body text...",
      "image_prompt": "Detailed prompt for image generation..."
    }
  ],
  "conclusion": "Conclusion text..."
}
```

## Error Handling

- If Kie.ai API fails for an image, the script retries up to 3 times with 15-second delays
- If an image still fails after retries, the PDF is generated without that image (with a placeholder note)
- If `KIE_API_KEY` is not set, the script exits with a clear error message
- If all images fail, the script still generates a text-only PDF and warns the user

## Output

The default output path is `~/Documents/blog-output/` with the filename based on the blog title and date. The user can specify a custom output path.
