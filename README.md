# AI Website Builder

An intelligent website generator that transforms natural language descriptions into fully functional, responsive, multi-page websites. Powered by local ML models and a local LLM — **no external API keys required**.

## How It Works

1. **Describe** your website in plain English
2. **AI generates** a structured plan (sections, style, color scheme, images)
3. **Preview** a live, fully styled website in your browser
4. **Download** a complete ZIP with separate HTML, CSS, and JavaScript files

## Features

- **Two Generation Modes**
  - **Fast Mode (⚡)** — Uses a trained Random Forest classifier for instant results (~2s)
  - **Smart Mode (🎨)** — Uses a local LLM (Qwen2.5-Coder) for detailed, context-aware generation (~30s)

- **16 Section Templates** — Home, About, Services, Portfolio, Contact, Testimonials, Products, Pricing, Team, FAQ, Blog, Stats, Features, Newsletter, Login, Register

- **6 Color Presets** — Light, Vibrant, Minimal, Professional, Modern, Dark — all with curated light themes

- **Smart Image Matching** — Keyword-based detection scans your business description to pull relevant images (jewelry, fashion, tech, restaurant, fitness, health, education, etc.)

- **Multi-Page Export** — Downloads as a ZIP with separate HTML files per section, shared CSS, shared JS, and a README

- **Live Customization** — Edit business name, tagline, style, and services with instant preview

- **Fully Responsive** — Mobile-first design with hamburger nav, responsive grids, and smooth animations

## Prerequisites

- **Python 3.8+**
- **16 GB RAM** (minimum 4 GB free for LLM)
- **Ollama** installed and running locally
- No GPU required — runs on CPU

## Installation

### 1. Install Python Dependencies

```bash
pip install flask requests scikit-learn numpy pandas spacy textblob nltk
python -m spacy download en_core_web_sm
```

### 2. Install Ollama

Download from [ollama.ai](https://ollama.ai) and install.

### 3. Pull the LLM Model

```bash
ollama pull qwen2.5-coder:3b
```

### 4. Start the Server

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## Upgrade to Better Models

The default model (`qwen2.5-coder:3b`) is optimized for systems with limited RAM (16 GB). For **significantly better results**, upgrade to a larger model:

### Recommended Models (Best → Good)

| Model | Size | RAM Needed | Quality | Speed |
|-------|------|-----------|---------|-------|
| `qwen2.5-coder:3b` | 1.9 GB | ~3 GB | Good | ~30s |
| `qwen2.5-coder:7b` | 4.4 GB | ~6 GB | Better | ~60s |
| `qwen2.5-coder:14b` | 8.9 GB | ~10 GB | Great | ~120s |
| `deepseek-coder-v2:16b` | 8.9 GB | ~10 GB | Great | ~120s |
| `codellama:13b` | 7.4 GB | ~9 GB | Great | ~100s |
| `llama3.1:8b` | 4.7 GB | ~6 GB | Better | ~50s |
| `mistral:7b` | 4.1 GB | ~5 GB | Better | ~45s |

### How to Upgrade

```bash
# Step 1: Pull a better model
ollama pull qwen2.5-coder:7b

# Step 2: Change MODEL in llm_exporter.py (line 4)
# Edit: MODEL = "qwen2.5-coder:7b"

# Step 3: Restart the server
python app.py
```

### For Best Results (16 GB+ RAM)

```bash
# Pull the 7B model (recommended upgrade)
ollama pull qwen2.5-coder:7b
```

Then change line 4 in `llm_exporter.py`:
```python
MODEL = "qwen2.5-coder:7b"
```

### For Systems with 32 GB+ RAM

```bash
# Pull the 14B model for maximum quality
ollama pull qwen2.5-coder:14b
```

Then change line 4 in `llm_exporter.py`:
```python
MODEL = "qwen2.5-coder:14b"
```

### Quick Model Swap Command

To quickly test a different model without editing files:

```bash
# Check available models
ollama list

# Test a model directly
ollama run qwen2.5-coder:7b "Generate a JSON plan for a restaurant website"

# Pull additional models as needed
ollama pull llama3.1:8b
ollama pull mistral:7b
```

### Why Larger Models Are Better

| Aspect | 3B Model | 7B Model | 14B Model |
|--------|----------|----------|-----------|
| Plan quality | Basic structure | Detailed sections | Rich, context-aware |
| Service names | Generic | Relevant | Highly specific |
| Hero descriptions | Short | Descriptive | Compelling |
| Section selection | Standard | Smart | Tailored |
| Style matching | Occasional errors | Consistent | Excellent |

### Check Your System Resources

Before upgrading, verify available RAM:

```bash
# Windows (PowerShell)
Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize, FreePhysicalMemory

# Linux
free -h

# macOS
sysctl hw.memsize
```

**Rule of thumb**: Model size × 1.5 = minimum RAM needed (e.g., 7B model ≈ 6 GB RAM).

## Usage

### Basic Usage

1. Enter a website description (e.g., "Build a modern jewelry store with product showcase and pricing")
2. Select **Fast (⚡)** or **Smart (🎨)** mode
3. Click **Generate Website**
4. Preview the result and click **Download ZIP**

### Example Descriptions

| Description | Type Detected | Style |
|---|---|---|
| "Photography portfolio with gallery" | portfolio | dark |
| "Restaurant with menu and reservations" | restaurant | vibrant |
| "Jewelry store with product showcase" | ecommerce | vibrant |
| "SaaS landing page with pricing" | technology | professional |
| "Gym website with classes and trainers" | fitness | modern |
| "Law firm with team bios and services" | business | professional |

### Customization

After generation, click **Customize** to:
- Change business name and tagline
- Switch color themes
- Edit services list
- Regenerate preview instantly

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FLASK WEB SERVER                         │
│                     (app.py — Port 5000)                        │
├─────────────┬───────────────────────────┬───────────────────────┤
│  Frontend   │        API Layer          │    Backend Models     │
│  (HTML/JS)  │                           │                       │
│             │  POST /api/generate       │  ┌─────────────────┐  │
│  - Toggle   │  POST /api/generate-llm   │  │ RF Classifier   │  │
│  - Preview  │  POST /api/preview        │  │ (Fast Mode)     │  │
│  - Export   │  POST /api/export         │  │ ~35 MB model    │  │
│  - Customize│  GET  /api/status         │  └─────────────────┘  │
│             │                           │                       │
│             │                           │  ┌─────────────────┐  │
│             │                           │  │ LLM (Ollama)    │  │
│             │                           │  │ qwen2.5-coder   │  │
│             │                           │  │ :3b (1.9 GB)    │  │
│             │                           │  └─────────────────┘  │
└─────────────┴───────────────────────────┴───────────────────────┘
```

## Project Structure

```
ai-website-builder/
├── app.py                    # Flask web server & API endpoints
├── llm_exporter.py           # LLM plan generation, templates, image matching, ZIP export
├── llm_planner.py            # LLM planning utilities
├── website_generator_model.py # RF model training & prediction (Fast Mode)
├── website_exporter.py       # HTML/CSS/JS generation for RF mode
├── templates/
│   └── index.html            # Main UI (toggle, prompt, preview, export)
├── static/
│   ├── css/style.css         # Application UI styles
│   └── js/app.js             # Frontend logic (preview, customize, export)
├── models/
│   └── website_generator.pkl # Trained RF model (~35 MB)
└── output/                   # Generated test files
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/generate` | Fast mode — RF model prediction (~2s) |
| `POST` | `/api/generate-llm` | Smart mode — LLM plan generation (~30s) |
| `POST` | `/api/preview` | Render HTML preview from plan |
| `POST` | `/api/export` | Download multi-page ZIP |
| `GET` | `/api/status` | Check available models |

## Image Matching System

The generator uses a **keyword-based image selector** that scans the business name, tagline, and description to pick relevant images:

| Keywords | Image Category | Example Images |
|----------|---------------|----------------|
| jewelry, ring, necklace, gold | Jewelry | Rings, necklaces, bracelets |
| fashion, clothing, boutique | Fashion | Dresses, apparel, outfits |
| restaurant, food, cafe | Restaurant | Interior, plated dishes |
| gym, fitness, workout | Fitness | Equipment, training |
| tech, software, saas | Technology | Code, servers, dashboards |
| clinic, medical, health | Healthcare | Medical, wellness |
| school, education, course | Education | Classroom, books |

## Model Details

### Fast Mode (Random Forest)
- **Training data**: 860+ synthetic website descriptions
- **Features**: TF-IDF vectorized text + engineered features (word count, sentence count, keyword counts)
- **Website type classifier**: 6 classes (portfolio, business, ecommerce, landing, blog, general)
- **Style predictor**: 6 classes (dark, light, vibrant, minimalist, professional, modern)
- **Feature detector**: Multi-label (gallery, contact_form, blog_posts, testimonials, pricing, newsletter)

### Smart Mode (LLM)
- **Model**: Qwen2.5-Coder 3B (1.9 GB, runs on Ollama)
- **Generation time**: ~17-30s for plan, instant HTML via templates
- **Output**: JSON plan with business name, style, sections, services, hero description
- **HTML generation**: Built-in templates with 16 section types, curated images, responsive CSS

## Performance

| Metric | Fast Mode | Smart Mode |
|--------|-----------|------------|
| Generation time | ~2s | ~30s |
| RAM usage | ~500 MB | ~2.5 GB |
| Output quality | Template-based | Context-aware |
| Customization | Limited | Full |

## License

This project was built as part of an internship task. For educational purposes.
