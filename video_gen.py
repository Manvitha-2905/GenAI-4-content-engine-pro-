"""
video_gen.py — Video Concept Generation Module for Content Engine Pro.

Generates a detailed video production concept / storyboard using the LLM.
Output is a structured video brief that can be handed off to a production
team or fed into a video AI tool like Runway, Kling, or Pika.
"""

import logging

from config import TEXT_MODEL
from text_gen import _call_openrouter

logger = logging.getLogger(__name__)


# ── System Prompt ─────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """\
You are a Creative Director writing a short promotional video brief.

Write a clean, concise video production brief for a 5–8 second social media ad.

Use this exact structure with these exact headings:

## 🎬 Video Title
One punchy working title.

## ⏱ Duration
State: 5–8 seconds

## 🎥 Scenes
Number each scene (Scene 1, Scene 2, etc.). For each write 2–3 sentences:
what is shown visually, camera movement, and mood. Maximum 4 scenes.

## 💡 Lighting
One short paragraph on lighting style.

## 🎵 Audio
One short paragraph on music style, tempo, and any sound effects.

## 📣 Call to Action
The final frame: on-screen text, tagline placement, and brand logo treatment.

Rules:
- No markdown tables
- No code fences
- Keep each section brief — this is a brief, not a novel
- Match the brand tone throughout
"""


# ── Video Concept Generator ───────────────────────────────────────────────

def generate_video_concept(
    product: str,
    tone: str,
    image_url: str,
    tagline: str,
) -> str:
    """Generate a clean video production brief using the LLM.

    Args:
        product: Product name.
        tone: Brand tone.
        image_url: Hero image reference URL or data URI (context for the model).
        tagline: Campaign tagline to weave into the brief.

    Returns:
        Markdown-formatted video production brief.
    """
    user_prompt = (
        f"Product: {product}\n"
        f"Brand Tone: {tone}\n"
        f'Campaign Tagline: "{tagline}"\n\n'
        "Write the video production brief:"
    )

    try:
        concept = _call_openrouter(
            _SYSTEM_PROMPT,
            user_prompt,
            max_retries=2,
            model=TEXT_MODEL,
        )
        logger.info("Video concept generated (%d chars)", len(concept))
        return concept
    except Exception as e:
        logger.error("Video concept generation failed: %s", e)
        return (
            "## 🎬 Video Concept\n\n"
            "> Video concept generation failed. Please try again.\n\n"
            f"**Error:** {e}"
        )


# ── Public Wrapper ────────────────────────────────────────────────────────

def generate_video(
    image_url: str,
    tone: str,
    product: str = "campaign product",
    tagline: str = "campaign tagline",
) -> str:
    """Public entry point for video concept generation.

    Args:
        image_url: Hero image data URI or URL (reference context).
        tone: Brand tone.
        product: Product name.
        tagline: Campaign tagline.

    Returns:
        Markdown-formatted video production brief string.
    """
    logger.info("Generating video production brief for: %s", product)
    return generate_video_concept(
        product=product,
        tone=tone,
        image_url=image_url,
        tagline=tagline,
    )
