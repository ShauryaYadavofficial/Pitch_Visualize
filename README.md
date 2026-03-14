# 🎬 Pitch Visualizer

Transform any sales narrative into a stunning visual storyboard — **completely free**. 
No OpenAI credits needed. Powered by Hugging Face's free inference APIs.

![Demo](https://img.shields.io/badge/demo-live-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10+-blue)

## ✨ Features

| Feature | Description |
|---------|-------------|
| **🆓 100% Free** | Uses Hugging Face's free tier — no credit card required |
| **🎨 6 Visual Styles** | Digital Art, Photorealistic, Cinematic, Watercolor, Comic, Corporate |
| **⚡ Smart Prompt Engineering** | Dual-mode: LLM-powered OR rule-based keyword enhancement |
| **📊 Narrative Segmentation** | Automatically splits text into 3+ logical scenes |
| **🌊 Streaming UI** | Panels appear one-by-one as images generate |
| **💾 Persistent Images** | Saved locally — no expiration, no hotlinking |
| **🔧 Zero-Config Fallback** | Works even without chat model access |

## 🚀 Quick Start

### 1. Clone & setup

```bash
git clone https://github.com/your-username/pitch-visualizer.git
cd pitch-visualizer
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Get your free Hugging Face token

1. Go to **[huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)**
2. Click **"New token"**
3. Role: `read`
4. Copy the full token (starts with `hf_`)

### 3. Configure

```bash
cp .env.example .env
```

Edit `.env`:
```text
HF_API_TOKEN=hf_your_actual_token_here

# Optional: set a chat model if your token supports it
# Leave blank to use rule-based enhancement (works great!)
CHAT_MODEL=
```

### 4. Verify setup

```bash
python test_key.py
```

Expected output:
```text
============================================================
  Pitch Visualizer — HF Token Diagnostic
============================================================
✓ Token found  : hf_qkoNQdMKkYIlL...
✓ Token length : 37 chars

── Testing chat models ─────────────────────────────────────
✗ No working chat model found.  ← This is OK!

── Testing image model ─────────────────────────────────────
✓ SDXL: OK (921 KB)

✓ The app will use rule-based prompt enhancement.
  This works perfectly — images will still be generated!
```

### 5. Run the app

```bash
uvicorn app.main:app --reload
```

Open **[http://localhost:8000](http://localhost:8000)**

---

## 🖼️ Usage

1. **Paste your narrative** (3–10 sentences work best)
2. **Pick a visual style**
3. **Click "Generate Storyboard"**
4. **Watch panels stream in** — each scene appears as it's ready

### Example input

> A small marketing team was drowning in spreadsheets and missed deadlines. They adopted our project management platform and unified all their campaigns in one dashboard. Within two months, they launched 50% more campaigns and their team finally started leaving the office before sunset.

### Example output

| Scene 1 | Scene 2 | Scene 3 |
|---------|---------|---------|
| Stressed team, cluttered desks, multiple glowing screens with spreadsheets, dim fluorescent lighting, frustrated expressions, chaotic office environment | Clean modern dashboard on large monitor, team gathered around smiling, bright natural light, organized workspace, collaborative energy, colorful campaign cards | Team walking out of office into golden sunset, relaxed happy faces, work-life balance achieved, warm evening light, city skyline in background |

---

## 🛠️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   User Input    │────▶│  NLTK Segmenter │────▶│ 3+ Text Scenes  │
│  (narrative)    │     │ (sentence/clause│     │                 │
└─────────────────┘     │    splitting)   │     └─────────────────┘
                        └─────────────────┘              │
                                                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Final Images   │◀────│  SDXL via HF    │◀────│ Enhanced Prompt │
│  (saved local)  │     │  Router (free)  │     │ + style suffix  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                         ▲
                              ┌────────────────────────┐
                              │  Prompt Engineering    │
                              │  ├─ LLM mode (optional)│
                              │  └─ Rule-based (always)│
                              │     • keyword matching │
                              │     • mood detection   │
                              │     • scene building   │
                              └────────────────────────┘
```

---

## 🎨 Visual Styles

| Style | Best For | Keywords Injected |
|-------|----------|-------------------|
| **Digital Art** | Tech products, startups | vibrant colors, concept art, ArtStation, 4k |
| **Photorealistic** | Enterprise, manufacturing | 8k UHD, professional photography, dramatic lighting |
| **Cinematic** | Emotional stories, healthcare | movie still, anamorphic flare, 35mm film grain |
| **Watercolor** | Small business, creative | soft brushstrokes, pastel tones, dreamy atmosphere |
| **Comic** | Training, education, B2C | bold ink outlines, cel-shading, graphic novel |
| **Corporate** | B2B pitches, SaaS | flat illustration, minimal design, vector style |

---

## 🔧 Prompt Engineering Methodology

### Dual-Mode System

The app intelligently chooses the best available method:

#### Mode 1: LLM Enhancement (when `CHAT_MODEL` is set and working)
- Uses Mistral/Llama via Hugging Face router
- Converts metaphors to concrete visuals
- Generates 50–80 word descriptive prompts
- Handles abstract concepts intelligently

#### Mode 2: Rule-Based Enhancement (always works)
- **Keyword detection**: 50+ patterns for mood, setting, action
- **Regex-based scene building**: extracts key nouns and verbs
- **Automatic visual vocabulary**: adds lighting, composition, atmosphere
- **Style-consistent output**: same quality, zero API dependency

### Example transformation

| Input | Rule-Based Output |
|-------|-------------------|
| *"The team celebrated their success"* | A scene showing team celebrated their success, bright warm lighting, smiling faces, triumphant mood, vibrant colors, dramatic lighting, rich colors, detailed environment, cinematic composition, digital art, vibrant colors... |

---

## 📁 Project Structure

```
pitch-visualizer/
├── app/
│   ├── config.py                 # Token & settings loader
│   ├── main.py                   # FastAPI app entry
│   ├── routes/
│   │   └── storyboard.py         # SSE streaming endpoint
│   ├── services/
│   │   ├── segmenter.py          # NLTK text segmentation
│   │   ├── prompt_engineer.py    # LLM + rule-based enhancement
│   │   └── image_generator.py    # SDXL via HF router
│   ├── templates/
│   │   └── index.html            # Single-page UI
│   └── static/
│       ├── css/style.css         # Dark theme, animations
│       ├── js/app.js             # SSE client, dynamic UI
│       └── generated/            # Saved images (gitignored)
├── .env                          # Your HF token (gitignored)
├── .env.example                  # Template
├── requirements.txt              # Python dependencies
├── test_key.py                   # Diagnostic script
└── README.md                     # This file
```

---

## 🐛 Troubleshooting

### "Model is loading" error
The HF router cold-starts models. Wait 20–30 seconds and click **Generate Again**.

### "401 Unauthorized"
Your token is invalid or expired. Generate a new one at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).

### "429 Rate Limit"
You've hit the free tier limit. Wait 60 seconds and retry.

### Images look generic
The rule-based enhancer is working! For more creative prompts, try setting a `CHAT_MODEL` if your token supports it. Run `python test_key.py` to find working models.

### No chat models work
This is **normal and expected** for many free tokens. The app works perfectly with rule-based enhancement — no functionality is lost.

---

## 💰 Cost Comparison

| Service | Cost per 1K images | Free Tier |
|---------|-------------------|-----------|
| **OpenAI DALL-E 3** | ~$40 | None |
| **Stability AI** | ~$10 | 25 credits |
| **Hugging Face (this app)** | **$0** | **Unlimited** ✓ |

---

## 🎯 Example Test Cases

Copy-paste these into the app:

**Customer Success**
> Our manufacturing client struggled with unexpected machine failures. We installed IoT sensors connected to our predictive analytics engine. The system now alerts engineers 48 hours before failures occur. Last quarter, they prevented 12 major breakdowns and saved $2.4 million.

**Healthcare**
> When the pandemic hit, our rural hospital's nurses were making life-or-death decisions with outdated paper records. Our EHR system deployed in 72 hours. Dr. Chen later told us they identified three critical drug allergies that paper charts had missed — saving three lives in seven days.

**Abstract/Metaphor**
> The company felt like they were sailing into a hurricane without a compass. Our solution became their North Star, cutting through the chaos. By quarter's end, they had navigated to calm waters and record profits.

---

## 🤝 Contributing

Pull requests welcome! Areas for improvement:
- [ ] Add more visual styles
- [ ] Support for custom aspect ratios
- [ ] Export storyboard as PDF/PPTX
- [ ] Character consistency across panels (LoRA fine-tuning)

---

## 📄 License

MIT License — free for personal and commercial use.

---

## 🙏 Acknowledgments

- [Hugging Face](https://huggingface.co) for free inference APIs
- [Stability AI](https://stability.ai) for SDXL
- [Mistral AI](https://mistral.ai) for open language models
- [NLTK](https://www.nltk.org) for natural language processing

---

**Made with 💜 for sales teams who deserve better pitch decks.**