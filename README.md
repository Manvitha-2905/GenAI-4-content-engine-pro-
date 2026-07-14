# ⚡ PulseForge AI — Content Engine Pro

> **End-to-end AI campaign engine** — generate taglines, blog copy, social posts, hero images, video concepts, AI self-critique, voiceovers, and multi-channel adaptation in one automated pipeline. **100% free. No paid API credits required.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.40-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![OpenRouter](https://img.shields.io/badge/OpenRouter-Free_Models-6B8F47?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## ✨ What it does

Fill in a single product brief and PulseForge Pro runs a **9-step pipeline** that produces campaign-ready assets — one by one, live in your browser.

### Original Pipeline (Steps 1–6)

| Step | Asset | Description |
|------|-------|-------------|
| 1 | 🏷️ **Tagline** | Punchy, tone-matched campaign tagline (≤ 10 words) |
| 2 | 📝 **Blog Intro** | ~200-word SEO-friendly blog introduction |
| 3 | 📱 **Social Posts** | Optimised copy for Twitter/X, Instagram, and LinkedIn |
| 4 | 🎨 **Visual Prompt** | Detailed image generation prompt from your brand tone |
| 5 | 🖼️ **Hero Image** | AI-generated campaign visual (Pollinations Flux · free) |
| 6 | 🎬 **Video Concept** | Full production brief — scenes, camera, audio, CTA |

### Pro Features (Steps 7–9)

| Step | Feature | Description |
|------|---------|-------------|
| 7 | 🔍 **AI Self-Critique** | Senior content strategist LLM reviews all assets. PASS/FAIL cards. Auto-regenerates failed assets with critic feedback (max 2 retries). |
| 8 | 🎙️ **Voiceover** | Blog intro → narration script → TTS audio. Audio player + MP3 download. |
| 9 | 📡 **Channel Adaptation** | Rewrites tagline/blog/social for **B2B LinkedIn**, **Gen-Z TikTok**, or **Parents Facebook**. |

---

## 🚀 Quick Start

### 1. Clone and install

```bash
git clone https://github.com/Manvitha-2905/GenAI-4-content-engine-pro-.git
cd GenAI-4-content-engine-pro-

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

### 2. Add your API key

```bash
cp .env.example .env
```

Open `.env` and paste your [OpenRouter API key](https://openrouter.ai/keys):

```env
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_IMAGE_KEY=sk-or-v1-your-key-here
```

> A **free OpenRouter account** is all you need — no credits, no payment required for text generation.
> Image generation uses [Pollinations.ai](https://pollinations.ai) which requires **no key at all**.

### 3. Run

```bash
python -m streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## 🧪 Try it with this example

| Field | Value |
|-------|-------|
| **Product Name** | EcoGrip Yoga Mat |
| **Product Description** | Comfortable, sustainable, long lasting |
| **Target Audience** | Millennials |
| **Brand Tone** | Minimal |

Hit **⚡ Generate Campaign** and watch each asset appear one by one.

---

## 📁 Project Structure

```
content_engine_pro/
├── app.py              # Streamlit UI — full Pro pipeline with army-green theme
├── text_gen.py         # Tagline, blog, social post generation + critic feedback injection
├── image_gen.py        # Image prompt builder + Pollinations/OpenRouter image generation
├── video_gen.py        # Video concept document generation
├── critic.py           # AI self-critique loop — PASS/FAIL evaluation + auto-regeneration
├── voiceover_gen.py    # Blog → narration script → TTS audio (MP3)
├── adapter.py          # Multi-channel adaptation (LinkedIn, TikTok, Facebook)
├── config.py           # All constants, models, retry settings, style maps, few-shot examples
├── utils.py            # Logging helpers, timing decorator, safe_execute
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template (copy to .env)
└── .gitignore          # Excludes .env and other secrets
```

---

## 🔍 Self-Critique Details

- **Critic Prompt**: Acts as a "Senior content strategist" evaluating brand tone, audience alignment, product accuracy, originality, and length.
- **Fail Criteria**: Brand tone mismatch · audience ignored · product contradiction · generic wording · length violation.
- **Regeneration**: Failed asset is regenerated with critic feedback injected into the prompt.
- **Max Retries**: 2 attempts per asset. Shows "⚠ Failed after 2 retries" for persistent failures.
- **Display**: Green PASS cards / Red FAIL cards with issue descriptions and retry history.

---

## 🎙️ Voiceover Details

1. Blog intro → LLM rewrites as narration script (short sentences ≤ 15 words, commas for breathing, ellipses for drama)
2. Script → OpenAI TTS (`openai/tts-1`) via OpenRouter
3. Output: Audio player embedded in UI + download button for `voiceover.mp3`

> **Note:** TTS via OpenRouter may require a small amount of credits. The narration script is always generated and displayed even if audio fails.

---

## 📡 Channel Adaptation Details

| Channel | Tone | Vocabulary | Emoji |
|---------|------|------------|-------|
| B2B LinkedIn | Professional, data-driven | ROI, metrics, solutions | Minimal |
| Gen-Z TikTok | Casual, energetic | Slang, trends, viral | Heavy |
| Parents Facebook | Warm, trustworthy | Family, safety, value | Moderate |

Hero image and video concept are **not** changed — they show "Reused from original campaign".

---

## 🧠 Models Used

| Task | Default Model | Cost |
|------|--------------|------|
| Text generation (all tasks) | `google/gemma-4-31b-it:free` | Free |
| Image generation | Pollinations Flux (1024×576) | Free |
| Self-critique | `google/gemma-4-31b-it:free` | Free |
| Channel adaptation | `google/gemma-4-31b-it:free` | Free |
| Text-to-Speech | `openai/tts-1` via OpenRouter | Minimal credits |

The app has a **5-model free fallback chain** for text — if the primary model is rate-limited, it automatically tries the next one.

---

## ⚙️ Model Overrides (optional)

You can override any model in `.env`:

```env
OPENROUTER_TEXT_MODEL=deepseek/deepseek-chat
OPENROUTER_CRITIC_MODEL=deepseek/deepseek-chat
OPENROUTER_ADAPTATION_MODEL=deepseek/deepseek-chat
OPENROUTER_VIDEO_MODEL=deepseek/deepseek-chat
OPENROUTER_IMAGE_MODEL=google/gemini-3.1-flash-image
```

---

## 🛡️ Error Handling

- Empty product/audience → Streamlit warnings before running
- Invalid API responses → Graceful fallbacks with error messages
- JSON parsing failures → Retry + empty defaults
- TTS failures → Warning shown, narration script still displayed
- Critic failures → Assets treated as passed (non-blocking)
- Rate limits (429) → Automatic model fallback chain

---

## 🔧 Troubleshooting

**Pipeline error on first step** — Your free model may be rate-limited. Wait 30 seconds and try again. The fallback chain will kick in automatically.

**Image not appearing** — Pollinations can occasionally be slow. The app retries automatically. Try again in a minute.

**Voiceover audio missing** — TTS requires OpenRouter credits. The script will still be shown.

**`OPENROUTER_API_KEY` not found** — Make sure you copied `.env.example` to `.env` and filled in your key.

---

## 🏗️ Tech Stack

| Tool | Purpose |
|------|---------|
| [Streamlit](https://streamlit.io) | UI framework |
| [OpenRouter](https://openrouter.ai) | Free LLM API routing with fallback |
| [Pollinations.ai](https://pollinations.ai) | Free image generation (no key needed) |
| [python-dotenv](https://pypi.org/project/python-dotenv/) | Environment variable management |
| [Requests](https://docs.python-requests.org/) | HTTP client for all API calls |

---

## 📄 License

MIT — free to use, modify, and distribute.
