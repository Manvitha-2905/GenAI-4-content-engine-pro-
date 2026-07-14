"""
image_gen.py — AI Image Generation Module for Content Engine Pro.

Constructs a hero image prompt based on the product and brand tone,
then generates the image via Pollinations.ai (free, no API key required).

Falls back to OpenRouter image API (OPENROUTER_IMAGE_KEY) if Pollinations
is unavailable.
"""

import base64
import logging
import re
import time
import urllib.parse
from typing import Any

import requests

from config import (
    IMAGE_MODEL,
    IMAGE_RETRIES,
    OPENROUTER_BASE_URL,
    OPENROUTER_IMAGE_KEY,
    RETRY_BACKOFF,
    STYLE_MAP,
)

logger = logging.getLogger(__name__)

# Pollinations.ai free image endpoint — no authentication needed
_POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"


# ── Prompt Construction ───────────────────────────────────────────────────

def build_image_prompt(product: str, tone: str) -> str:
    """Build a detailed hero image prompt using the style map.

    Formula: Subject + Style + Composition + Lighting + Camera Angle
             + Color Palette + Negative Constraints.

    Args:
        product: Product name.
        tone: Brand tone (e.g. 'premium', 'playful').

    Returns:
        Full image prompt string.
    """
    style = STYLE_MAP.get(tone.lower(), STYLE_MAP["premium"])
    prompt = (
        f"{style} of {product}. "
        "Centered composition. "
        "Soft studio lighting. "
        "Luxury atmosphere. "
        "16:9 aspect ratio. "
        "Shallow depth of field. "
        "Minimal background. "
        "No text. No logos. No watermark. "
        "Ultra high resolution."
    )
    return prompt


# ── Pollinations Image Fetch ──────────────────────────────────────────────

def _call_pollinations(prompt: str) -> str:
    """Fetch an image from Pollinations.ai and return it as a base64 data URI.

    Args:
        prompt: The image generation prompt.

    Returns:
        Base64 data URI string (data:image/jpeg;base64,...).

    Raises:
        RuntimeError: On HTTP failure or non-image response.
    """
    encoded_prompt = urllib.parse.quote(prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        "?width=1024&height=576&model=flux&nologo=true&enhance=true"
    )

    logger.info("Requesting image from Pollinations: %s...", url[:80])

    resp = requests.get(url, timeout=90)

    if resp.status_code != 200:
        raise RuntimeError(
            f"Pollinations returned HTTP {resp.status_code}: {resp.text[:200]}"
        )

    content_type = resp.headers.get("Content-Type", "")
    if "image" not in content_type:
        raise RuntimeError(
            f"Expected image response, got Content-Type: {content_type}"
        )

    fmt = "jpeg" if "jpeg" in content_type else "png"
    b64 = base64.b64encode(resp.content).decode("utf-8")
    data_uri = f"data:image/{fmt};base64,{b64}"

    logger.info(
        "Image generated via Pollinations (fmt=%s, size=%d bytes)",
        fmt,
        len(resp.content),
    )
    return data_uri


# ── OpenRouter Image Fallback ─────────────────────────────────────────────

def _call_openrouter_image(prompt: str) -> str:
    """Call OpenRouter image generation endpoint as fallback.

    Args:
        prompt: The image prompt text.

    Returns:
        URL string of the generated image.

    Raises:
        RuntimeError: On API failure.
    """
    headers = {
        "Authorization": f"Bearer {OPENROUTER_IMAGE_KEY}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "model": IMAGE_MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }

    resp = requests.post(
        f"{OPENROUTER_BASE_URL}/chat/completions",
        headers=headers,
        json=payload,
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()

    message = data["choices"][0]["message"]
    content = message.get("content", "")

    logger.info("OpenRouter image API response (first 500): %s...", str(content)[:500])

    if isinstance(content, str):
        # Try markdown image syntax: ![alt](url)
        md_match = re.search(r"!\[.*?\]\((https?://[^\s)]+)\)", content)
        if md_match:
            return md_match.group(1).strip()

        # Try direct image URL
        url_match = re.search(
            r"https?://[^\s\"'<>)]+\.(?:png|jpg|jpeg|gif|webp)(?:\?[^\s\"'<>)]*)?",
            content,
        )
        if url_match:
            return url_match.group(0).strip()

        # Try data URI
        if "data:image" in content:
            return content.strip()

        # Fallback: any URL
        url_match = re.search(r"https?://[^\s\"'<>)]+", content)
        if url_match:
            return url_match.group(0).strip()

    raise RuntimeError(
        f"Could not extract image URL from OpenRouter response. "
        f"Content preview: {str(content)[:300]}"
    )


# ── Public API ────────────────────────────────────────────────────────────

def generate_image(prompt: str) -> str:
    """Generate a hero image with retry logic.

    Tries Pollinations.ai first (free, no key). Falls back to
    OpenRouter image API if Pollinations is unavailable.

    Args:
        prompt: The image generation prompt.

    Returns:
        Base64 data URI or URL of the generated image, or empty string on failure.
    """
    last_exception: Exception | None = None

    for attempt in range(1, IMAGE_RETRIES + 1):
        try:
            logger.info("Image generation attempt %d/%d via Pollinations", attempt, IMAGE_RETRIES)
            result = _call_pollinations(prompt)
            if result:
                logger.info("Image ready via Pollinations (len=%d)", len(result))
                return result
        except Exception as exc:
            last_exception = exc
            logger.warning("Pollinations attempt %d failed: %s", attempt, exc)
            if attempt < IMAGE_RETRIES:
                backoff = RETRY_BACKOFF[min(attempt - 1, len(RETRY_BACKOFF) - 1)]
                time.sleep(backoff)

    # Fallback: try OpenRouter image API if a dedicated image key is set
    if OPENROUTER_IMAGE_KEY:
        try:
            logger.info("Trying OpenRouter image API fallback...")
            result = _call_openrouter_image(prompt)
            if result:
                logger.info("Image ready via OpenRouter image API")
                return result
        except Exception as exc:
            logger.error("OpenRouter image API also failed: %s", exc)
            last_exception = exc

    logger.error(
        "Image generation failed after %d retries. Last error: %s",
        IMAGE_RETRIES,
        last_exception,
    )
    return ""
