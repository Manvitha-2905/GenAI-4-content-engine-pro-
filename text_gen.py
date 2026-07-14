"""
text_gen.py — Text generation module for Content Engine Pro.

Handles taglines, blog introductions, social media posts, and voiceover
scripts via OpenRouter chat completions.

Key improvements over the base version:
- Free-model fallback chain (tries up to 5 models automatically)
- Critic feedback injection for self-critique regeneration
- Smarter JSON parsing with boundary detection
"""

import json
import logging
import time
from typing import Any

import requests

from config import (
    FEW_SHOT_EXAMPLES,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    RETRY_BACKOFF,
    TEXT_MODEL,
    TEXT_RETRIES,
)

logger = logging.getLogger(__name__)

# ── Free-Model Fallback Chain ─────────────────────────────────────────────
# If the primary model is rate-limited or unavailable, the next one is tried
# automatically without any user intervention.
FREE_MODEL_CHAIN: list[str] = [
    TEXT_MODEL,                                # from config / .env (primary)
    "google/gemma-4-31b-it:free",              # fallback 1
    "google/gemma-4-26b-a4b-it:free",          # fallback 2
    "openai/gpt-oss-20b:free",                 # fallback 3
    "nvidia/nemotron-3-nano-30b-a3b:free",     # fallback 4
]
# De-duplicate while preserving order
_seen: set[str] = set()
FREE_MODEL_CHAIN = [
    m for m in FREE_MODEL_CHAIN if not (m in _seen or _seen.add(m))  # type: ignore[func-returns-value]
]


# ── Core API Caller ───────────────────────────────────────────────────────

def _call_model(
    system_prompt: str,
    user_prompt: str,
    model: str,
    max_retries: int = TEXT_RETRIES,
) -> str:
    """Attempt one specific model with retry + exponential backoff.

    Args:
        system_prompt: System instruction for the LLM.
        user_prompt: User message.
        model: Model identifier.
        max_retries: Max retry attempts.

    Raises:
        RuntimeError: If all retries fail.
    """
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 1024,
    }

    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("API attempt %d/%d model=%s", attempt, max_retries, model)
            resp = requests.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()

            if "error" in data:
                raise ValueError(f"API error body: {data['error']}")

            choices = data.get("choices")
            if not choices:
                raise ValueError(f"Empty choices in response: {str(data)[:200]}")

            content = choices[0]["message"]["content"]
            if not content or not content.strip():
                raise ValueError("Empty content in response")

            logger.info("Success on attempt %d model=%s", attempt, model)
            return content.strip()

        except Exception as exc:
            last_exc = exc
            logger.warning("Attempt %d failed (model=%s): %s", attempt, model, exc)
            if attempt < max_retries:
                is_rate_limit = "429" in str(exc) or "Too Many Requests" in str(exc)
                backoff = 8 if is_rate_limit else RETRY_BACKOFF[min(attempt - 1, len(RETRY_BACKOFF) - 1)]
                logger.info("Waiting %ds before retry (rate_limit=%s)", backoff, is_rate_limit)
                time.sleep(backoff)

    raise RuntimeError(
        f"Model {model} failed after {max_retries} retries: {last_exc}"
    ) from last_exc


def _call_openrouter(
    system_prompt: str,
    user_prompt: str,
    max_retries: int = TEXT_RETRIES,
    model: str = TEXT_MODEL,
) -> str:
    """Call OpenRouter with automatic fallback across the free model chain.

    Tries the requested model first, then each fallback in order.
    Raises RuntimeError only if every model in the chain fails.

    Args:
        system_prompt: System instruction for the LLM.
        user_prompt: User message.
        max_retries: Max retries per model.
        model: Preferred model identifier.

    Returns:
        Generated text response.

    Raises:
        RuntimeError: If all models fail.
    """
    chain = [model] + [m for m in FREE_MODEL_CHAIN if m != model]

    last_exc: Exception | None = None
    for m in chain:
        try:
            return _call_model(system_prompt, user_prompt, m, max_retries)
        except RuntimeError as exc:
            logger.warning("Model %s exhausted, trying next fallback. Error: %s", m, exc)
            last_exc = exc

    raise RuntimeError(
        f"All models in the free chain failed. Last error: {last_exc}"
    ) from last_exc


# ── Tagline Generation ────────────────────────────────────────────────────

def generate_tagline(
    product: str,
    tone: str,
    critic_feedback: str | None = None,
) -> str:
    """Generate a campaign tagline using dynamic few-shot prompting.

    Args:
        product: Product name.
        tone: Brand tone (e.g. 'premium', 'playful').
        critic_feedback: Optional critic feedback for regeneration.

    Returns:
        Generated tagline string.
    """
    examples = FEW_SHOT_EXAMPLES.get(tone.lower(), FEW_SHOT_EXAMPLES["premium"])
    few_shot_block = "\n\n".join(
        f"Product: {ex[0]}\nTagline: {ex[1]}" for ex in examples
    )

    feedback_section = ""
    if critic_feedback:
        feedback_section = (
            f"\n\nCritic Feedback (address these issues):\n{critic_feedback}\n"
        )

    system_prompt = (
        "You are a Creative Director.\n\nGenerate ONE memorable campaign tagline.\n\n"
        "Requirements:\n"
        "- Maximum 10 words\n- No hashtags\n- No quotation marks\n"
        "- Emotionally engaging\n- Easy to remember\n"
        "- Match the requested brand tone perfectly.\n"
        "- Output ONLY the tagline, nothing else.\n\n"
        f"Examples:\n{few_shot_block}"
        f"{feedback_section}"
    )
    return _call_openrouter(
        system_prompt,
        f"Product: {product}\nTone: {tone}\n\nTagline:",
    )


# ── Social Posts Generation ───────────────────────────────────────────────

def _validate_social_json(raw: str) -> dict[str, str] | None:
    """Parse and validate social media JSON response.

    Args:
        raw: Raw response string from the LLM.

    Returns:
        Parsed dict with twitter/instagram/linkedin keys, or None on failure.
    """
    try:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        # Find JSON object boundaries in case model adds commentary
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start == -1 or end == 0:
            return None
        cleaned = cleaned[start:end]
        data: dict[str, Any] = json.loads(cleaned)
        for key in ("twitter", "instagram", "linkedin"):
            if key not in data or not isinstance(data[key], str):
                return None
        return {k: data[k] for k in ("twitter", "instagram", "linkedin")}
    except (json.JSONDecodeError, TypeError):
        return None


def generate_social_posts(
    product: str,
    audience: str,
    tone: str,
    critic_feedback: str | None = None,
) -> dict[str, str]:
    """Generate platform-specific social posts with structured JSON output.

    Args:
        product: Product name.
        audience: Target audience description.
        tone: Brand tone.
        critic_feedback: Optional critic feedback for regeneration.

    Returns:
        Dict with keys 'twitter', 'instagram', 'linkedin'.
    """
    feedback_section = ""
    if critic_feedback:
        feedback_section = (
            f"\n\nCritic Feedback (address these issues):\n{critic_feedback}\n"
        )

    system_prompt = (
        "Generate platform-specific social media posts.\n\n"
        "Return ONLY valid JSON.\nNo markdown.\nNo explanations.\nNo code fences.\n\n"
        'Schema:\n{\n "twitter": "",\n "instagram": "",\n "linkedin": ""\n}\n\n'
        "Rules:\n"
        "- Twitter: max 280 characters\n"
        "- Instagram: max 2200 characters\n"
        "- LinkedIn: max 700 characters"
        f"{feedback_section}"
    )
    user_prompt = (
        f"Product: {product}\nTone: {tone}\nAudience: {audience}\n\n"
        "Social Media Posts (JSON):"
    )

    for attempt in range(1, 4):
        raw = _call_openrouter(system_prompt, user_prompt)
        parsed = _validate_social_json(raw)
        if parsed is not None:
            return parsed
        logger.warning("Social JSON parse failed on attempt %d. Raw: %s", attempt, raw[:200])

    logger.error("Social JSON parse failed after 3 attempts, returning empty.")
    return {"twitter": "", "instagram": "", "linkedin": ""}


# ── Blog Introduction Generation ──────────────────────────────────────────

def generate_blog_intro(
    product: str,
    audience: str,
    tagline: str,
    tone: str,
    critic_feedback: str | None = None,
) -> str:
    """Write a ~200 word blog introduction using role prompting.

    Args:
        product: Product name.
        audience: Target audience.
        tagline: Campaign tagline to weave in.
        tone: Brand tone.
        critic_feedback: Optional critic feedback for regeneration.

    Returns:
        Blog introduction text.
    """
    feedback_section = ""
    if critic_feedback:
        feedback_section = (
            f"\n\nCritic Feedback (address these issues):\n{critic_feedback}\n"
        )

    system_prompt = (
        "You are an experienced Content Strategist.\n\n"
        "Write an engaging blog introduction.\n\nRequirements:\n"
        "- Approximately 200 words.\n"
        "- Naturally weave the campaign tagline into the narrative.\n"
        "- No headings.\n- No markdown.\n- No bullet points.\n"
        "- Output ONLY the blog text, nothing else."
        f"{feedback_section}"
    )
    user_prompt = (
        f"Audience: {audience}\nProduct: {product}\n"
        f"Campaign Tagline: {tagline}\nTone: {tone}\n\nBlog Introduction:"
    )
    return _call_openrouter(system_prompt, user_prompt)


# ── Voiceover Script Generation ───────────────────────────────────────────

def generate_voiceover_script(blog_intro: str) -> str:
    """Rewrite blog introduction into a professional narration script.

    Args:
        blog_intro: The blog introduction text to convert.

    Returns:
        Voiceover narration script text.
    """
    system_prompt = (
        "Rewrite this blog introduction into a professional narration script.\n\n"
        "Rules:\n"
        "- Short sentences.\n"
        "- Maximum 15 words each.\n"
        "- Add commas for breathing pauses.\n"
        "- Add ellipses for dramatic pauses.\n"
        "- Remove references to images or visuals.\n"
        "- Output only narration text.\n"
        "- No markdown.\n- No labels."
    )
    user_prompt = f"Blog Introduction:\n\n{blog_intro}\n\nNarration Script:"
    return _call_openrouter(system_prompt, user_prompt)
