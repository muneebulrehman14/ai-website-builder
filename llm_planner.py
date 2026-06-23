import requests
import json
import time
import re

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5-coder:1.5b"

FEW_SHOT_EXAMPLES = """Description: I need a modern photography portfolio for Sarah's Creative Studio with a dark theme.
JSON: {"business_name": "Sarah's Creative Studio", "style": "dark", "website_type": "portfolio", "tagline": "Capturing Moments That Matter", "services": ["Wedding Photography", "Portrait Sessions"], "hero_description": "Specializing in capturing life's most beautiful moments with creativity and passion.", "sections": ["home", "about", "services", "portfolio", "contact"], "features": ["gallery", "contact_form"]}

Description: Build a business website for a consulting firm called McKinley Group, professional style.
JSON: {"business_name": "McKinley Group", "style": "professional", "website_type": "business", "tagline": "Strategic Solutions for Modern Business", "services": ["Management Consulting", "Strategic Planning", "Market Analysis"], "hero_description": "We help businesses navigate complexity and achieve sustainable growth.", "sections": ["home", "about", "services", "testimonials", "contact"], "features": ["contact_form"]}

Description: Ecommerce store selling handmade crafts, colorful style.
JSON: {"business_name": "Craft Haven", "style": "vibrant", "website_type": "ecommerce", "tagline": "Handmade with Love", "services": ["Home Decor", "Jewelry", "Ceramics"], "hero_description": "Discover unique handmade treasures crafted with care.", "sections": ["home", "products", "about", "contact"], "features": []}

Description: I need a food blog with recipe posts, warm design.
JSON: {"business_name": "Tasty Tales", "style": "vibrant", "website_type": "blog", "tagline": "Delicious Recipes for Every Day", "services": ["Baking", "Healthy Meals", "Quick Recipes"], "hero_description": "Your daily dose of delicious recipes and cooking inspiration.", "sections": ["home", "recipes", "about", "newsletter", "contact"], "features": ["blog_posts", "newsletter"]}

Description: Build a portfolio website for designer Alex Chen with minimal style and gallery.
JSON: {"business_name": "Alex Chen Design", "style": "minimal", "website_type": "portfolio", "tagline": "Design That Speaks", "services": ["UI Design", "Branding", "Illustration"], "hero_description": "Creating meaningful digital experiences through thoughtful design.", "sections": ["home", "portfolio", "about", "contact"], "features": ["gallery"]}

Description: Create a landing page for a fitness app called FitLife with vibrant style.
JSON: {"business_name": "FitLife", "style": "vibrant", "website_type": "landing", "tagline": "Transform Your Body, Transform Your Life", "services": ["Personal Training", "Meal Plans", "Workout Programs"], "hero_description": "Your journey to a healthier, stronger you starts here.", "sections": ["home", "features", "pricing", "contact"], "features": []}"""


def generate_plan(user_description: str, timeout: int = 60) -> dict:
    prompt = f"""{FEW_SHOT_EXAMPLES}

Description: {user_description}
JSON:"""

    start = time.time()
    r = requests.post(OLLAMA_URL, json={
        'model': MODEL_NAME,
        'prompt': prompt,
        'stream': False,
        'options': {
            'num_predict': 300,
            'temperature': 0.1,
            'stop': ['\n\n']
        }
    }, timeout=timeout)

    if r.status_code != 200:
        raise RuntimeError(f"Ollama request failed: {r.status_code} {r.text}")

    text = r.json()['response'].strip()

    if '```json' in text:
        text = text.split('```json')[1].split('```')[0].strip()
    elif '```' in text:
        text = text.split('```')[1].split('```')[0].strip()

    parsed = json.loads(text)
    elapsed = time.time() - start
    print(f"  LLM plan generated in {elapsed:.1f}s")
    return parsed


def generate_html(user_description: str, timeout: int = 180) -> str:
    prompt = f"""Create a complete single-file HTML page based on this description. The HTML must include ALL CSS and JavaScript embedded. Make it modern, responsive, and professional.

Description: {user_description}

Requirements:
- One self-contained HTML file with embedded <style> and <script>
- Responsive design with CSS media queries
- Navigation with smooth scrolling
- Hero section with headline and call-to-action
- Content sections relevant to the description
- Working contact form
- Footer
- Modern color scheme appropriate for the content
- Font Awesome CDN for icons
- Clean, accessible HTML5 structure

Return ONLY the complete HTML code starting with <!DOCTYPE html>"""

    r = requests.post(OLLAMA_URL, json={
        'model': MODEL_NAME,
        'prompt': prompt,
        'stream': False,
        'options': {
            'num_predict': 1500,
            'temperature': 0.2
        }
    }, timeout=timeout)

    if r.status_code != 200:
        raise RuntimeError(f"Ollama request failed: {r.status_code} {r.text}")

    text = r.json()['response']

    if '```html' in text:
        text = text.split('```html')[1].split('```')[0].strip()
    elif '```' in text:
        text = text.split('```')[1].split('```')[0].strip()

    if not text.startswith('<!DOCTYPE'):
        text = '<!DOCTYPE html>\n<html>\n' + text

    return text


def is_ollama_running() -> bool:
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        return r.status_code == 200
    except:
        return False


def list_models() -> list:
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code == 200:
            return [m['name'] for m in r.json().get('models', [])]
    except:
        pass
    return []
