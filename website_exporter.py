import os
import zipfile
import re
from io import BytesIO
from typing import Dict, Any, List

STYLE_PRESETS = {
    'dark': {
        'bg': '#0b1121', 'card': '#152036', 'text': '#e2e8f0',
        'text-muted': '#94a3b8', 'accent': '#3b82f6', 'secondary': '#22c55e',
        'gradient': 'linear-gradient(135deg, #3b82f6, #22c55e)',
        'card-border': 'rgba(148, 163, 184, 0.1)',
        'hero-overlay': 'radial-gradient(ellipse at top, rgba(59,130,246,0.15), transparent 60%)'
    },
    'light': {
        'bg': '#f8fafc', 'card': '#ffffff', 'text': '#0f172a',
        'text-muted': '#64748b', 'accent': '#4f46e5', 'secondary': '#22c55e',
        'gradient': 'linear-gradient(135deg, #4f46e5, #22c55e)',
        'card-border': 'rgba(0,0,0,0.08)',
        'hero-overlay': 'radial-gradient(ellipse at top, rgba(79,70,229,0.08), transparent 60%)'
    },
    'vibrant': {
        'bg': '#fdf4ff', 'card': '#ffffff', 'text': '#581c87',
        'text-muted': '#a855f7', 'accent': '#d946ef', 'secondary': '#8b5cf6',
        'gradient': 'linear-gradient(135deg, #d946ef, #8b5cf6)',
        'card-border': 'rgba(168,85,247,0.15)',
        'hero-overlay': 'radial-gradient(ellipse at top, rgba(217,70,239,0.12), transparent 60%)'
    },
    'minimalist': {
        'bg': '#fafafa', 'card': '#ffffff', 'text': '#171717',
        'text-muted': '#a3a3a3', 'accent': '#171717', 'secondary': '#a3a3a3',
        'gradient': 'linear-gradient(135deg, #171717, #a3a3a3)',
        'card-border': 'rgba(0,0,0,0.06)',
        'hero-overlay': 'none'
    },
    'professional': {
        'bg': '#f1f5f9', 'card': '#ffffff', 'text': '#0f172a',
        'text-muted': '#64748b', 'accent': '#0369a1', 'secondary': '#475569',
        'gradient': 'linear-gradient(135deg, #0369a1, #475569)',
        'card-border': 'rgba(0,0,0,0.08)',
        'hero-overlay': 'radial-gradient(ellipse at top, rgba(3,105,161,0.08), transparent 60%)'
    },
    'modern': {
        'bg': '#020617', 'card': '#0f172a', 'text': '#f1f5f9',
        'text-muted': '#94a3b8', 'accent': '#38bdf8', 'secondary': '#8b5cf6',
        'gradient': 'linear-gradient(135deg, #38bdf8, #8b5cf6)',
        'card-border': 'rgba(148,163,184,0.1)',
        'hero-overlay': 'radial-gradient(ellipse at top, rgba(56,189,248,0.12), transparent 60%)'
    }
}

SECTION_ICONS = {
    'home': '🚀', 'about': '💫', 'services': '⚡', 'portfolio': '🎨',
    'blog': '📝', 'testimonials': '💬', 'pricing': '💰', 'contact': '📬',
    'faq': '❓', 'newsletter': '✉️', 'products': '🛍️', 'features': '✨',
    'cart': '🛒', 'checkout': '💳'
}

PLACEHOLDER_IMAGES = [
    'https://images.unsplash.com/photo-1558591710-4b4a1ae0f04d?w=600&h=400&fit=crop',
    'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=600&h=400&fit=crop',
    'https://images.unsplash.com/photo-1573164713988-8665fc963095?w=600&h=400&fit=crop',
    'https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?w=600&h=400&fit=crop',
    'https://images.unsplash.com/photo-1559136555-9303baea8ebd?w=600&h=400&fit=crop',
    'https://images.unsplash.com/photo-1542744173-8e7e53415bb0?w=600&h=400&fit=crop'
]


class WebsiteExporter:
    def __init__(self, plan: Dict[str, Any], overrides: Dict[str, Any] = None):
        self.plan = plan
        self.website_type = plan.get('website_type', 'general')
        self.style = overrides.get('style', plan.get('style', 'modern')) if overrides else plan.get('style', 'modern')
        self.sections = plan.get('sections', ['home', 'about', 'contact'])
        self.features = plan.get('requested_features', plan.get('features', []))
        content = dict(plan.get('content', {}))
        for key in ('business_name', 'tagline', 'services', 'hero_description', 'color_preference'):
            if key in plan and key not in content:
                content[key] = plan[key]
        self.content = content
        if overrides:
            if 'business_name' in overrides:
                self.content['business_name'] = overrides['business_name']
            if 'tagline' in overrides:
                self.content['tagline'] = overrides['tagline']
            if 'services' in overrides:
                self.content['services'] = overrides['services']
            if 'hero_description' in overrides:
                self.content['hero_description'] = overrides['hero_description']
            if 'sections' in overrides:
                self.sections = overrides['sections']
        self.colors = STYLE_PRESETS.get(self.style, STYLE_PRESETS['modern'])

    def generate_full_html(self) -> str:
        C = self.colors
        business_name = self.content.get('business_name', 'My Website')
        tagline = self.content.get('tagline', 'Welcome')
        hero_desc = self.content.get('hero_description', 'Creating amazing digital experiences.')
        services = self.content.get('services', ['Service 1', 'Service 2', 'Service 3'])

        tagline_html = f'<p style="font-size:20px;color:{C["text-muted"]};margin-bottom:12px;font-weight:500">{tagline}</p>' if tagline and tagline != 'Welcome' else ''

        nav_links = ''.join(
            f'<li><a href="#{s}" onclick="closeMenu()">{SECTION_ICONS.get(s, "📄")} {s.title()}</a></li>'
            for s in self.sections
        )
        sections_html = self._generate_sections(services)

        return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{business_name} | {self.website_type.title()} Website</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Segoe UI',system-ui,-apple-system,sans-serif;background:{C['bg']};color:{C['text']};line-height:1.7;overflow-x:hidden}}
.container{{max-width:1140px;margin:0 auto;padding:0 24px}}
/* Scrollbar */
::-webkit-scrollbar{{width:8px}}
::-webkit-scrollbar-track{{background:{C['bg']}}}
::-webkit-scrollbar-thumb{{background:{C['text-muted']};border-radius:4px}}
/* Header */
header{{position:fixed;top:0;left:0;right:0;z-index:1000;padding:18px 0;transition:all .3s ease;background:rgba({self._hex_to_rgb(C['bg'])},0.85);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid transparent}}
header.scrolled{{padding:10px 0;background:rgba({self._hex_to_rgb(C['bg'])},0.95);border-bottom-color:{C['card-border']};box-shadow:0 4px 30px rgba(0,0,0,0.1)}}
nav{{display:flex;justify-content:space-between;align-items:center}}
.logo{{font-size:26px;font-weight:800;background:{C['gradient']};-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;text-decoration:none}}
.nav-links{{display:flex;list-style:none;gap:8px}}
.nav-links a{{color:{C['text']};text-decoration:none;font-weight:500;font-size:14px;padding:8px 16px;border-radius:8px;transition:all .3s;position:relative}}
.nav-links a:hover{{background:rgba({self._hex_to_rgb(C['accent'])},0.1);color:{C['accent']}}}
.hamburger{{display:none;flex-direction:column;cursor:pointer;gap:5px;background:none;border:none;padding:4px}}
.hamburger span{{width:28px;height:3px;background:{C['text']};border-radius:2px;transition:all .3s}}
.hamburger.active span:nth-child(1){{transform:translateY(8px) rotate(45deg)}}
.hamburger.active span:nth-child(2){{opacity:0}}
.hamburger.active span:nth-child(3){{transform:translateY(-8px) rotate(-45deg)}}
/* Hero */
.hero{{min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:120px 24px 80px;position:relative;overflow:hidden;background:{C['hero-overlay']}}}
.hero::before{{content:'';position:absolute;top:-50%;left:-50%;width:200%;height:200%;background:{C['hero-overlay']};z-index:-1}}
.hero h1{{font-size:clamp(40px,8vw,72px);font-weight:800;line-height:1.1;margin-bottom:20px}}
.hero h1 span{{background:{C['gradient']};-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
.hero p{{font-size:clamp(16px,2.5vw,22px);color:{C['text-muted']};max-width:700px;margin:0 auto 36px}}
.btn{{display:inline-flex;align-items:center;gap:10px;padding:16px 36px;background:{C['gradient']};color:#fff;text-decoration:none;border-radius:12px;font-weight:700;font-size:16px;border:none;cursor:pointer;transition:all .3s}}
.btn:hover{{transform:translateY(-3px);box-shadow:0 12px 40px rgba({self._hex_to_rgb(C['accent'])},0.35)}}
.btn-outline{{background:transparent;color:{C['text']};border:2px solid {C['card-border']}}}
.btn-outline:hover{{border-color:{C['accent']};color:{C['accent']};box-shadow:none}}
/* Sections */
section{{padding:100px 0}}
.section-title{{font-size:clamp(32px,5vw,44px);font-weight:800;text-align:center;margin-bottom:16px}}
.section-subtitle{{text-align:center;color:{C['text-muted']};font-size:18px;margin-bottom:48px;display:block}}
/* Cards */
.cards-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:28px}}
.card{{background:{C['card']};padding:36px;border-radius:20px;border:1px solid {C['card-border']};transition:all .4s;position:relative;overflow:hidden}}
.card::before{{content:'';position:absolute;top:0;left:0;right:0;height:4px;background:{C['gradient']};opacity:0;transition:opacity .4s}}
.card:hover{{transform:translateY(-8px);box-shadow:0 20px 60px rgba(0,0,0,0.15)}}
.card:hover::before{{opacity:1}}
.card-icon{{font-size:40px;margin-bottom:16px;display:block}}
.card h3{{font-size:22px;margin-bottom:12px;font-weight:700}}
.card p{{color:{C['text-muted']};font-size:15px}}
/* Gallery */
.gallery-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}}
.gallery-item{{position:relative;border-radius:16px;overflow:hidden;aspect-ratio:3/2;background:{C['card']};cursor:pointer;transition:all .4s}}
.gallery-item:hover{{transform:scale(1.03);box-shadow:0 16px 48px rgba(0,0,0,0.2)}}
.gallery-item img{{width:100%;height:100%;object-fit:cover;transition:all .6s}}
.gallery-item:hover img{{transform:scale(1.1)}}
.gallery-item .overlay{{position:absolute;bottom:0;left:0;right:0;padding:24px;background:linear-gradient(transparent,rgba(0,0,0,0.8));color:#fff;opacity:0;transform:translateY(20px);transition:all .4s}}
.gallery-item:hover .overlay{{opacity:1;transform:translateY(0)}}
/* Testimonials */
.testimonial-card{{background:{C['card']};padding:36px;border-radius:20px;border:1px solid {C['card-border']};border-left:4px solid {C['accent']};transition:all .3s}}
.testimonial-card:hover{{transform:translateX(6px)}}
.testimonial-text{{font-style:italic;font-size:17px;margin-bottom:20px;line-height:1.8;color:{C['text-muted']}}}
.testimonial-author{{font-weight:700;font-size:15px;color:{C['accent']}}}
.testimonial-role{{font-size:13px;color:{C['text-muted']}}}
/* Pricing */
.pricing-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px;align-items:start}}
.pricing-card{{background:{C['card']};padding:40px;border-radius:24px;border:1px solid {C['card-border']};text-align:center;transition:all .4s;position:relative}}
.pricing-card:hover{{transform:translateY(-6px);box-shadow:0 16px 48px rgba(0,0,0,0.12)}}
.pricing-card.popular{{border-color:{C['accent']};transform:scale(1.05)}}
.pricing-card.popular:hover{{transform:scale(1.05) translateY(-6px)}}
.pricing-card.popular .badge-popular{{position:absolute;top:-12px;left:50%;transform:translateX(-50%);background:{C['gradient']};color:#fff;padding:4px 20px;border-radius:20px;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1px}}
.price{{font-size:48px;font-weight:800;color:{C['accent']};margin:16px 0}}
.price span{{font-size:16px;opacity:.6;font-weight:400}}
.plan-name{{font-size:20px;font-weight:700;margin-bottom:8px}}
.plan-features{{list-style:none;margin:28px 0}}
.plan-features li{{padding:10px 0;border-bottom:1px solid {C['card-border']};font-size:15px;color:{C['text-muted']}}}
/* Contact Form */
.contact-form{{max-width:600px;margin:0 auto;display:flex;flex-direction:column;gap:20px}}
.form-group{{display:flex;flex-direction:column;gap:6px}}
.form-group label{{font-weight:600;font-size:14px;color:{C['text-muted']}}}
.contact-form input,.contact-form textarea{{width:100%;padding:16px 20px;border:2px solid {C['card-border']};border-radius:12px;background:{C['card']};color:{C['text']};font-size:16px;font-family:inherit;transition:all .3s;outline:none}}
.contact-form input:focus,.contact-form textarea:focus{{border-color:{C['accent']};box-shadow:0 0 0 4px rgba({self._hex_to_rgb(C['accent'])},0.15)}}
.contact-form textarea{{resize:vertical;min-height:140px}}
.form-success{{display:none;text-align:center;padding:40px;background:{C['card']};border-radius:20px;border:2px solid {C['secondary']};margin-top:20px}}
.form-success.show{{display:block}}
.form-success .check{{font-size:48px;margin-bottom:12px}}
/* Blog */
.blog-card{{background:{C['card']};padding:32px;border-radius:16px;border:1px solid {C['card-border']};margin-bottom:20px;transition:all .3s;cursor:pointer}}
.blog-card:hover{{transform:translateX(8px);border-color:{C['accent']}}}
.blog-card h3{{margin-bottom:8px;font-size:22px}}
.blog-meta{{font-size:13px;color:{C['text-muted']};margin-bottom:12px}}
.blog-card p{{color:{C['text-muted']};font-size:15px}}
/* Blog Detail Modal */
.modal-overlay{{display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:2000;align-items:center;justify-content:center;padding:24px}}
.modal-overlay.show{{display:flex}}
.modal-content{{background:{C['card']};border-radius:24px;padding:40px;max-width:700px;width:100%;max-height:80vh;overflow-y:auto;border:1px solid {C['card-border']}}}
.modal-close{{float:right;background:none;border:none;color:{C['text']};font-size:28px;cursor:pointer;line-height:1}}
/* FAQ */
.faq-item{{background:{C['card']};border-radius:16px;border:1px solid {C['card-border']};margin-bottom:12px;overflow:hidden}}
.faq-question{{padding:20px 24px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;font-weight:600;font-size:16px;transition:all .3s;background:none;border:none;color:{C['text']};width:100%;text-align:left;font-family:inherit}}
.faq-question:hover{{background:rgba({self._hex_to_rgb(C['accent'])},0.05)}}
.faq-question .arrow{{transition:transform .3s;font-size:14px}}
.faq-question.active .arrow{{transform:rotate(180deg)}}
.faq-answer{{max-height:0;overflow:hidden;transition:max-height .4s ease,padding .4s ease;padding:0 24px;color:{C['text-muted']};font-size:15px}}
.faq-answer.open{{max-height:300px;padding:0 24px 20px}}
/* Newsletter */
.newsletter-box{{max-width:500px;margin:0 auto;text-align:center}}
.newsletter-box form{{display:flex;gap:12px;margin-top:24px}}
.newsletter-box input{{flex:1;padding:16px 20px;border:2px solid {C['card-border']};border-radius:12px;background:{C['card']};color:{C['text']};font-size:16px;outline:none;transition:all .3s;font-family:inherit}}
.newsletter-box input:focus{{border-color:{C['accent']}}}
/* Footer */
footer{{background:{C['card']};padding:48px 0 32px;text-align:center;border-top:1px solid {C['card-border']};margin-top:60px}}
.footer-content{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:16px}}
.social-links{{display:flex;gap:12px}}
.social-link{{width:40px;height:40px;border-radius:50%;background:rgba({self._hex_to_rgb(C['text'])},0.05);display:flex;align-items:center;justify-content:center;text-decoration:none;font-size:18px;transition:all .3s;color:{C['text-muted']}}}
.social-link:hover{{background:{C['gradient']};color:#fff;transform:translateY(-3px)}}
/* Animations */
.fade-in{{opacity:0;transform:translateY(30px);transition:all .7s ease}}
.fade-in.visible{{opacity:1;transform:translateY(0)}}
/* Mobile */
@media(max-width:768px){{
.nav-links{{display:none;position:fixed;top:70px;left:0;right:0;background:rgba({self._hex_to_rgb(C['bg'])},0.98);backdrop-filter:blur(12px);flex-direction:column;padding:20px;gap:4px;border-bottom:1px solid {C['card-border']};z-index:999}}
.nav-links.open{{display:flex}}
.hamburger{{display:flex}}
.hero h1{{font-size:36px}}
.pricing-card.popular{{transform:none}}
.pricing-card.popular:hover{{transform:translateY(-6px)}}
.newsletter-box form{{flex-direction:column}}
.footer-content{{flex-direction:column;text-align:center}}
}}
</style>
</head>
<body>
<header id="header">
<div class="container">
<nav>
<a href="#" class="logo">{business_name}</a>
<button class="hamburger" id="hamburger" onclick="toggleMenu()" aria-label="Toggle menu">
<span></span><span></span><span></span>
</button>
<ul class="nav-links" id="navLinks">
{nav_links}
</ul>
</nav>
</div>
</header>

<main>
<section id="home" class="hero">
<div class="container">
<h1>Welcome to <span>{business_name}</span></h1>
{tagline_html}
<p>{hero_desc}</p>
<div style="display:flex;gap:16px;justify-content:center;flex-wrap:wrap">
<a href="#contact" class="btn">Get Started →</a>
<a href="#{'portfolio' if self.website_type == 'portfolio' else 'services'}" class="btn btn-outline">View Our Work</a>
</div>
</div>
</section>

{sections_html}
</main>

<footer>
<div class="container">
<div class="footer-content">
<div class="logo" style="-webkit-text-fill-color:unset;background:none;color:{C['text']};font-size:22px">{business_name}</div>
<div class="social-links">
<a href="#" class="social-link" aria-label="Facebook">f</a>
<a href="#" class="social-link" aria-label="Twitter">𝕏</a>
<a href="#" class="social-link" aria-label="Instagram">◻</a>
<a href="#" class="social-link" aria-label="LinkedIn">in</a>
</div>
</div>
<p style="margin-top:24px;color:{C['text-muted']};font-size:14px">© 2026 {business_name}. All rights reserved.</p>
</div>
</footer>

<div class="modal-overlay" id="blogModal">
<div class="modal-content">
<button class="modal-close" onclick="closeBlogModal()">×</button>
<h2 id="modalTitle" style="margin-bottom:12px"></h2>
<div class="blog-meta" id="modalMeta"></div>
<div id="modalBody" style="color:{C['text-muted']};line-height:1.8"></div>
</div>
</div>

<script>
// Mobile menu
function toggleMenu(){{document.getElementById('hamburger').classList.toggle('active');document.getElementById('navLinks').classList.toggle('open')}}
function closeMenu(){{document.getElementById('hamburger').classList.remove('active');document.getElementById('navLinks').classList.remove('open')}}
// Header scroll effect
window.addEventListener('scroll',function(){{document.getElementById('header').classList.toggle('scrolled',window.scrollY>50)}})
// Smooth scroll
document.querySelectorAll('a[href^="#"]').forEach(a=>{{a.addEventListener('click',function(e){{e.preventDefault();var t=document.querySelector(this.getAttribute('href'));if(t){{t.scrollIntoView({{behavior:'smooth',block:'start'}});closeMenu()}}}})}})
// Intersection Observer animations
new IntersectionObserver(function(e){{e.forEach(function(e){{if(e.isIntersecting){{e.target.classList.add('visible')}}}})}},{{threshold:0.1}}).observe(document.querySelector('.hero'));
document.querySelectorAll('.card,.testimonial-card,.pricing-card,.blog-card,.gallery-item,.faq-item,.section-title,.section-subtitle').forEach(function(e,i){{e.classList.add('fade-in');new IntersectionObserver(function(t){{t.forEach(function(t){{if(t.isIntersecting){{setTimeout(function(){{e.classList.add('visible')}},i*100)}}}})}},{{threshold:0.15}}).observe(e)}})
// Contact form
document.querySelector('.contact-form')?.addEventListener('submit',function(e){{e.preventDefault();var t=this.querySelector('input[name="name"]'),n=this.querySelector('input[name="email"]'),r=this.querySelector('textarea');if(t&&!t.value.trim())return void alert('Please enter your name');if(n&&!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(n.value))return void alert('Please enter a valid email');if(r&&!r.value.trim())return void alert('Please enter a message');this.style.display='none';var o=this.nextElementSibling;o&&o.classList.add('show')}})
// FAQ accordion
document.querySelectorAll('.faq-question').forEach(function(e){{e.addEventListener('click',function(){{this.classList.toggle('active');var t=this.nextElementSibling;t.classList.toggle('open')}})}})
// Blog modal
function openBlogModal(e,t,n){{document.getElementById('modalTitle').textContent=e;document.getElementById('modalMeta').textContent=t;document.getElementById('modalBody').innerHTML=n||'<p>Full article content would be displayed here. This is a dynamically loaded blog post preview.</p>';document.getElementById('blogModal').classList.add('show');document.body.style.overflow='hidden'}}
function closeBlogModal(){{document.getElementById('blogModal').classList.remove('show');document.body.style.overflow=''}}
document.getElementById('blogModal')?.addEventListener('click',function(e){{if(e.target===this)closeBlogModal()}})
</script>
</body>
</html>'''

    def _generate_sections(self, services: List[str]) -> str:
        sections_html = ''
        for s in self.sections:
            gen = getattr(self, f'_section_{s}', None)
            if gen:
                sections_html += gen(services)
            else:
                sections_html += self._section_default(s)
        return sections_html

    def _section_home(self, services: List[str]) -> str:
        return ''

    def _section_about(self, services: List[str]) -> str:
        C = self.colors
        business = self.content.get('business_name', 'Our Company')
        return f'''
<section id="about">
<div class="container">
<span class="section-subtitle">About Us</span>
<h2 class="section-title">Who We Are</h2>
<p style="text-align:center;max-width:800px;margin:0 auto 48px;color:{C['text-muted']};font-size:17px">{business} is dedicated to delivering exceptional quality and service. We believe in pushing boundaries and creating meaningful experiences that make a difference.</p>
<div class="cards-grid">
<div class="card"><span class="card-icon">🎯</span><h3>Our Mission</h3><p>To deliver outstanding results that exceed expectations through innovation, dedication, and unparalleled expertise in every project we undertake.</p></div>
<div class="card"><span class="card-icon">🌟</span><h3>Our Vision</h3><p>To become a recognized leader in our field, known for creativity, reliability, and the transformative impact we bring to our clients and community.</p></div>
<div class="card"><span class="card-icon">💎</span><h3>Our Values</h3><p>Integrity, excellence, and customer-centricity guide everything we do. We build lasting relationships based on trust and mutual success.</p></div>
</div>
</div>
</section>'''

    def _section_services(self, services: List[str]) -> str:
        C = self.colors
        icons = ['⚡', '🎨', '💡', '🔧']
        service_items = ''.join(
            f'<div class="card"><span class="card-icon">{icons[i % len(icons)]}</span><h3>{s}</h3><p>Professional {s.lower()} services tailored to your needs. We deliver high-quality results with attention to detail and customer satisfaction guaranteed.</p></div>'
            for i, s in enumerate(services)
        )
        return f'''
<section id="services">
<div class="container">
<span class="section-subtitle">What We Offer</span>
<h2 class="section-title">Our Services</h2>
<div class="cards-grid">{service_items}</div>
</div>
</section>'''

    def _section_portfolio(self, services: List[str]) -> str:
        C = self.colors
        imgs = PLACEHOLDER_IMAGES
        items = ''.join(
            f'<div class="gallery-item"><img src="{imgs[i % len(imgs)]}" alt="Project {i+1}" loading="lazy"><div class="overlay"><h3>Project {i+1}</h3><p style="font-size:14px;opacity:.8">Creative Design</p></div></div>'
            for i in range(6)
        )
        return f'''
<section id="portfolio">
<div class="container">
<span class="section-subtitle">Our Work</span>
<h2 class="section-title">Portfolio</h2>
<div class="gallery-grid">{items}</div>
</div>
</section>'''

    def _section_blog(self, services: List[str]) -> str:
        C = self.colors
        business = self.content.get('business_name', 'Our Blog')
        return f'''
<section id="blog">
<div class="container">
<span class="section-subtitle">Latest Updates</span>
<h2 class="section-title">From Our Blog</h2>
<div class="blog-card" onclick="openBlogModal('Getting Started with {business}','June 18, 2026 • 5 min read','<p>Discover how {business} can transform your workflow and help you achieve more. This comprehensive guide covers everything you need to know to get started on your journey with us.</p><p>We believe in making complex things simple. Our approach combines years of industry experience with cutting-edge techniques to deliver results that matter.</p>')">
<h3>Getting Started with {business}</h3>
<div class="blog-meta">June 18, 2026 • 5 min read</div>
<p>Learn how {business} can help you achieve your goals with our proven approach and expert guidance every step of the way.</p>
</div>
<div class="blog-card" onclick="openBlogModal('Top Trends Shaping Our Industry','June 15, 2026 • 4 min read','<p>The industry is evolving rapidly. Stay ahead of the curve with our analysis of the latest trends and innovations that are reshaping the landscape.</p><p>From emerging technologies to changing consumer behaviors, we explore what matters most for your success in 2026 and beyond.</p>')">
<h3>Top Trends Shaping Our Industry</h3>
<div class="blog-meta">June 15, 2026 • 4 min read</div>
<p>Stay ahead of the curve with insights into the latest trends and innovations transforming the industry landscape.</p>
</div>
</div>
</section>'''

    def _section_testimonials(self, services: List[str]) -> str:
        C = self.colors
        return f'''
<section id="testimonials">
<div class="container">
<span class="section-subtitle">Client Feedback</span>
<h2 class="section-title">What Our Clients Say</h2>
<div class="cards-grid">
<div class="testimonial-card"><p class="testimonial-text">"Absolutely incredible experience! The team went above and beyond our expectations. The quality of work and attention to detail was outstanding."</p><div class="testimonial-author">Sarah Johnson</div><div class="testimonial-role">CEO, TechVentures</div></div>
<div class="testimonial-card"><p class="testimonial-text">"Working with them was a pleasure from start to finish. Professional, responsive, and truly talented. Would highly recommend to anyone."</p><div class="testimonial-author">Michael Chen</div><div class="testimonial-role">Founder, DesignStudio</div></div>
<div class="testimonial-card"><p class="testimonial-text">"They transformed our online presence completely. Our traffic increased by 200% and customer engagement has never been better. Exceptional work!"</p><div class="testimonial-author">Emily Rodriguez</div><div class="testimonial-role">Marketing Director, GrowthCo</div></div>
</div>
</div>
</section>'''

    def _section_pricing(self, services: List[str]) -> str:
        C = self.colors
        return f'''
<section id="pricing">
<div class="container">
<span class="section-subtitle">Simple Pricing</span>
<h2 class="section-title">Choose Your Plan</h2>
<div class="pricing-grid">
<div class="pricing-card"><div class="plan-name">Starter</div><div class="price">$29<span>/mo</span></div><ul class="plan-features"><li>Basic Features</li><li>Email Support</li><li>1 Project</li></ul><a href="#contact" class="btn" style="width:100%">Get Started</a></div>
<div class="pricing-card popular"><div class="badge-popular">Most Popular</div><div class="plan-name">Professional</div><div class="price">$79<span>/mo</span></div><ul class="plan-features"><li>All Features</li><li>Priority Support</li><li>Unlimited Projects</li><li>Advanced Analytics</li></ul><a href="#contact" class="btn" style="width:100%">Get Started</a></div>
<div class="pricing-card"><div class="plan-name">Enterprise</div><div class="price">$199<span>/mo</span></div><ul class="plan-features"><li>Custom Solutions</li><li>24/7 Support</li><li>Dedicated Manager</li><li>Everything in Pro</li></ul><a href="#contact" class="btn" style="width:100%">Get Started</a></div>
</div>
</div>
</section>'''

    def _section_contact(self, services: List[str]) -> str:
        C = self.colors
        business = self.content.get('business_name', 'Us')
        return f'''
<section id="contact">
<div class="container">
<span class="section-subtitle">Get In Touch</span>
<h2 class="section-title">Contact {business}</h2>
<form class="contact-form" onsubmit="return false">
<div class="form-group"><label for="name">Your Name</label><input type="text" name="name" placeholder="John Doe" required></div>
<div class="form-group"><label for="email">Email Address</label><input type="email" name="email" placeholder="john@example.com" required></div>
<div class="form-group"><label for="message">Message</label><textarea name="message" placeholder="Tell us about your project..." required></textarea></div>
<button type="submit" class="btn" style="align-self:flex-start">Send Message →</button>
</form>
<div class="form-success"><div class="check">✓</div><h3 style="margin-bottom:8px">Message Sent!</h3><p style="color:{C['text-muted']}">Thank you for reaching out. We will get back to you within 24 hours.</p></div>
</div>
</section>'''

    def _section_faq(self, services: List[str]) -> str:
        return f'''
<section id="faq">
<div class="container">
<span class="section-subtitle">Common Questions</span>
<h2 class="section-title">Frequently Asked Questions</h2>
<div class="faq-item"><button class="faq-question">What services do you offer? <span class="arrow">▼</span></button><div class="faq-answer"><p>We offer a comprehensive range of services tailored to meet your specific needs. Contact us for a detailed consultation and personalized quote.</p></div></div>
<div class="faq-item"><button class="faq-question">How long does a project typically take? <span class="arrow">▼</span></button><div class="faq-answer"><p>Project timelines vary based on scope and complexity. We provide detailed timelines during our initial consultation and keep you updated throughout.</p></div></div>
<div class="faq-item"><button class="faq-question">What is your pricing structure? <span class="arrow">▼</span></button><div class="faq-answer"><p>We offer flexible pricing options to suit different budgets and requirements. Check our pricing section for standard plans or contact us for custom solutions.</p></div></div>
<div class="faq-item"><button class="faq-question">Do you offer ongoing support? <span class="arrow">▼</span></button><div class="faq-answer"><p>Yes, we provide ongoing support and maintenance for all our clients. Our support team is available to assist you with any questions or concerns.</p></div></div>
</div>
</section>'''

    def _section_newsletter(self, services: List[str]) -> str:
        return f'''
<section id="newsletter">
<div class="container">
<div class="newsletter-box">
<span class="section-subtitle">Stay Updated</span>
<h2 class="section-title">Subscribe to Our Newsletter</h2>
<p style="color:{self.colors['text-muted']};margin-bottom:8px">Get the latest updates, tips, and insights delivered to your inbox.</p>
<form onsubmit="event.preventDefault();var i=this.querySelector('input');if(i&&i.value&&/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(i.value)){{alert('Thanks for subscribing!');i.value=''}}else{{alert('Please enter a valid email')}}">
<input type="email" placeholder="Enter your email address" required>
<button type="submit" class="btn">Subscribe</button>
</form>
</div>
</div>
</section>'''

    def _section_products(self, services: List[str]) -> str:
        C = self.colors
        return f'''
<section id="products">
<div class="container">
<span class="section-subtitle">Our Shop</span>
<h2 class="section-title">Featured Products</h2>
<div class="cards-grid">
<div class="card"><span class="card-icon">🛍️</span><h3>Premium Starter Pack</h3><p>Everything you need to get started. High-quality essentials at an affordable price point.</p><div style="font-size:28px;font-weight:800;color:{C['accent']};margin:12px 0">$49<span style="font-size:14px;opacity:.6">.99</span></div><a href="#" class="btn" style="width:100%">Add to Cart</a></div>
<div class="card"><span class="card-icon">✨</span><h3>Professional Bundle</h3><p>Our most popular package with advanced features and premium components for serious professionals.</p><div style="font-size:28px;font-weight:800;color:{C['accent']};margin:12px 0">$99<span style="font-size:14px;opacity:.6">.99</span></div><a href="#" class="btn" style="width:100%">Add to Cart</a></div>
<div class="card"><span class="card-icon">👑</span><h3>Ultimate Collection</h3><p>The complete experience with exclusive features, priority support, and VIP access to all products.</p><div style="font-size:28px;font-weight:800;color:{C['accent']};margin:12px 0">$149<span style="font-size:14px;opacity:.6">.99</span></div><a href="#" class="btn" style="width:100%">Add to Cart</a></div>
</div>
</div>
</section>'''

    def _section_cart(self, services: List[str]) -> str:
        return ''

    def _section_checkout(self, services: List[str]) -> str:
        return ''

    def _section_features(self, services: List[str]) -> str:
        C = self.colors
        return f'''
<section id="features">
<div class="container">
<span class="section-subtitle">Why Choose Us</span>
<h2 class="section-title">Amazing Features</h2>
<div class="cards-grid">
<div class="card"><span class="card-icon">⚡</span><h3>Lightning Fast</h3><p>Optimized for speed and performance to deliver the best possible user experience across all devices.</p></div>
<div class="card"><span class="card-icon">🎨</span><h3>Beautiful Design</h3><p>Stunning visuals and intuitive interfaces crafted with attention to every detail and design principle.</p></div>
<div class="card"><span class="card-icon">🔒</span><h3>Secure & Reliable</h3><p>Enterprise-grade security measures to keep your data safe and your business running smoothly.</p></div>
</div>
</div>
</section>'''

    def _section_default(self, section: str) -> str:
        C = self.colors
        return f'''
<section id="{section}">
<div class="container">
<span class="section-subtitle">{section.title()}</span>
<h2 class="section-title">{section.title()} Section</h2>
<p style="text-align:center;color:{C['text-muted']};max-width:700px;margin:0 auto">Content for this section is being prepared. Stay tuned for updates and exciting information about our {section} offerings.</p>
</div>
</section>'''

    def _hex_to_rgb(self, hex_color: str) -> str:
        hex_color = hex_color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        return f'{r},{g},{b}'

    def generate_html(self) -> str:
        return self.generate_full_html()

    def export_zip(self) -> BytesIO:
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            html = self.generate_full_html()
            # Fix CSS string formatting artifacts from the .css import
            zf.writestr('index.html', html)
            zf.writestr('README.txt', f'''Generated Website
===============
Type: {self.website_type}
Style: {self.style}
Business: {self.content.get('business_name', 'N/A')}

Features: {', '.join(self.features) if self.features else 'Standard'}
Sections: {', '.join(self.sections)}

This website was generated by AI Website Builder.
Open index.html in any modern browser to view.

To deploy:
1. Upload all files to your web hosting
2. Ensure index.html is the main page
3. No server-side setup required
''')
        zip_buffer.seek(0)
        return zip_buffer
