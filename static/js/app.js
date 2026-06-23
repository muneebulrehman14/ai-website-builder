
// Generation mode
let generationMode = 'llm';
let currentPlan = null;
let currentHtml = null;

function setMode(mode) {
    if (mode !== 'rf' && !window.llmAvailable) {
        alert('LLM not available (Ollama/qwen2.5-coder not running). Use Fast mode.');
        return;
    }
    generationMode = mode;
    document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
    const btn = document.getElementById('mode-' + mode);
    if (btn) btn.classList.add('active');
}

(async () => {
    try {
        const r = await fetch('/api/status');
        const data = await r.json();
        window.llmAvailable = data.llm_available;
        if (!window.llmAvailable) {
            const el = document.getElementById('mode-llm');
            if (el) { el.title = 'LLM not available'; el.style.opacity = '0.5'; }
            setMode('rf');
        }
    } catch (e) {
        window.llmAvailable = false;
    }
})();

// Theme Toggle
document.getElementById('theme-toggle').addEventListener('click', () => {
    const html = document.documentElement;
    html.setAttribute('data-theme', html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
});

// Example Prompts
const examples = {
    1: "I need a modern photography portfolio for John's Wedding Photography with a dark theme, gallery section, and contact form. I offer wedding photography, engagement shoots, and album design.",
    2: "Create a professional business website for my consulting firm. I need sections for services, about us, team members, and a contact form. Make it look corporate and clean.",
    3: "I want to start a food blog with recipe posts, categories, and a newsletter signup form. Design should be warm and inviting with lots of images.",
    4: "Build an e-commerce store selling handmade jewelry with product categories, shopping cart, and secure checkout. Need user accounts and product reviews."
};

function useExample(id) {
    document.getElementById('prompt-input').value = examples[id];
    document.getElementById('prompt-input').focus();
}

// Tab Switching
function switchTab(tabId) {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
    const btn = document.getElementById(`tab-btn-${tabId}`);
    if (btn) btn.classList.add('active');
    const pane = document.getElementById(`tab-content-${tabId}`);
    if (pane) pane.classList.add('active');
    if (tabId === 'preview' && currentPlan) refreshPreview();
}

// Generate
const generateBtn = document.getElementById('btn-generate');
const promptInput = document.getElementById('prompt-input');
const welcomePanel = document.getElementById('output-welcome');
const resultsPanel = document.getElementById('output-results');

generateBtn.addEventListener('click', async () => {
    const description = promptInput.value.trim();
    if (!description) { alert("Please enter a website description first!"); return; }

    generateBtn.disabled = true;
    promptInput.disabled = true;
    generateBtn.querySelector('.btn-loader').classList.remove('hidden');

    const mode = generationMode;
    const labels = {rf: 'Generating...', llm: 'Designing (~45s)...'};
    generateBtn.querySelector('.btn-text').textContent = labels[mode] || 'Generating...';

    try {
        let resp, data;

        if (mode === 'rf') {
            resp = await fetch('/api/generate', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({description})
            });
            data = await resp.json();
            if (resp.ok) displayResults(data, null);
            else alert('Error: ' + (data.error || 'Failed'));
        } else {
            resp = await fetch('/api/generate-llm', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({description, mode: 'css'})
            });
            data = await resp.json();
            if (resp.ok) {
                currentHtml = null;
                displayResults(data.plan, null);
            } else {
                alert('Error: ' + (data.error || 'Failed'));
            }
        }
    } catch (err) {
        alert('Request failed: ' + err.message);
    } finally {
        generateBtn.disabled = false;
        promptInput.disabled = false;
        generateBtn.querySelector('.btn-loader').classList.add('hidden');
        generateBtn.querySelector('.btn-text').textContent = "Generate Website";
    }
});

function displayResults(plan, pregeneratedHtml) {
    currentPlan = plan;
    currentHtml = pregeneratedHtml || null;
    welcomePanel.classList.add('hidden');
    resultsPanel.classList.remove('hidden');
    document.getElementById('customize-panel').classList.add('hidden');

    const isLLM = plan.generator === 'llm';
    const bizName = isLLM ? (plan.business_name || '-') : ((plan.content && plan.content.business_name) || '-');
    document.getElementById('result-business').textContent = bizName;

    const typeVal = plan.website_type || 'general';
    const typeConf = Math.round((plan.type_confidence || 0) * 100);
    document.getElementById('result-type').textContent = typeVal;
    document.getElementById('type-confidence-bar').style.width = Math.max(typeConf, isLLM ? 95 : 0) + '%';
    document.getElementById('result-type-confidence').textContent = isLLM ? 'LLM generated' : typeConf + '% confidence';

    const styleVal = (plan.style || 'modern').trim().toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '');
    const styleConf = Math.round((plan.style_confidence || 0) * 100);
    document.getElementById('result-style').textContent = styleVal;
    document.getElementById('result-style-confidence').textContent = isLLM ? 'LLM generated' : styleConf + '% confidence';

    const wireframeBox = document.getElementById('wireframe-preview');
    wireframeBox.className = 'wireframe-container';
    if (styleVal) wireframeBox.classList.add('style-' + styleVal);
    updatePalettePreview(styleVal);

    const featuresList = plan.requested_features || plan.features || [];
    const fc = document.getElementById('result-features');
    fc.innerHTML = '';
    if (!featuresList || featuresList.length === 0) {
        fc.innerHTML = '<span class="badge">No specific features requested</span>';
    } else {
        featuresList.forEach(f => {
            const s = document.createElement('span');
            s.className = 'badge';
            s.textContent = f.replace(/_/g, ' ');
            fc.appendChild(s);
        });
    }

    renderWireframe(plan.sections);
    document.getElementById('json-output').textContent = JSON.stringify(plan, null, 2);

    const content = plan.content || plan;
    document.getElementById('edit-business').value = content.business_name || bizName;
    document.getElementById('edit-tagline').value = content.tagline || '';
    document.getElementById('edit-style').value = plan.style || 'dark';
    document.getElementById('edit-services').value = (content.services || []).join('\n');

    // If we have pre-generated HTML, show it immediately
    if (pregeneratedHtml) {
        const iframe = document.getElementById('preview-iframe');
        iframe.srcdoc = pregeneratedHtml;
    }

    switchTab('preview');
}

function updatePalettePreview(style) {
    const palettes = {
        dark: { primary: '#3b82f6', secondary: '#10b981', bg: '#111827' },
        light: { primary: '#4f46e5', secondary: '#10b981', bg: '#ffffff' },
        vibrant: { primary: '#ec4899', secondary: '#8b5cf6', bg: '#faf5ff' },
        minimalist: { primary: '#000000', secondary: '#737373', bg: '#fafafa' },
        professional: { primary: '#1e3a8a', secondary: '#475569', bg: '#f8fafc' },
        modern: { primary: '#14b8a6', secondary: '#f43f5e', bg: '#09090b' }
    };
    const colors = palettes[style] || palettes.dark;
    const pw = document.querySelector('.sw-primary');
    const sw = document.querySelector('.sw-secondary');
    const bw = document.querySelector('.sw-bg');
    if (pw) pw.style.backgroundColor = colors.primary;
    if (sw) sw.style.backgroundColor = colors.secondary;
    if (bw) bw.style.backgroundColor = colors.bg;
}

function renderWireframe(sections) {
    const container = document.getElementById('wireframe-preview');
    container.innerHTML = '';

    const headerBlock = document.createElement('div');
    headerBlock.className = 'wf-block';
    headerBlock.innerHTML = '<div class="wf-block-title">Navigation Header</div><div style="display:flex;justify-content:space-between;align-items:center"><div style="font-weight:bold;font-family:var(--font-heading)">LogoBrand</div><div style="display:flex;gap:1rem;font-size:0.8rem;opacity:0.7">' + sections.filter(s => s !== 'home').map(s => '<span>' + s.charAt(0).toUpperCase() + s.slice(1) + '</span>').join('') + '</div></div>';
    container.appendChild(headerBlock);

    sections.forEach(section => {
        const block = document.createElement('div');
        block.className = 'wf-block';
        block.innerHTML = '<div class="wf-block-title">' + section + '</div>';
        const mockups = {
            home: '<div class="mock-hero"><div class="mock-title"></div><div class="mock-desc"></div><div class="mock-desc" style="width:40%"></div><div class="mock-button"></div></div>',
            about: '<div style="display:flex;gap:1rem;align-items:center"><div style="width:80px;height:80px;border-radius:50%;background:var(--preview-text);opacity:0.1"></div><div style="flex:1"><div class="mock-title" style="width:50%"></div><div class="mock-desc" style="width:90%"></div></div></div>',
            services: '<div class="mock-grid"><div class="mock-grid-item"></div><div class="mock-grid-item"></div><div class="mock-grid-item"></div></div>',
            portfolio: '<div class="mock-gallery"><div class="mock-photo">📷</div><div class="mock-photo">📷</div><div class="mock-photo">📷</div></div>',
            blog: '<div class="mock-posts"><div class="mock-post-item"><div class="mock-post-thumb"></div><div class="mock-post-content"><div class="mock-post-title"></div><div class="mock-post-excerpt"></div></div></div></div>',
            testimonials: '<div class="mock-testimonials"><div class="mock-bubble"><div class="mock-desc" style="width:90%"></div></div><div class="mock-bubble"><div class="mock-desc" style="width:80%"></div></div></div>',
            contact: '<div class="mock-form"><div class="mock-input"></div><div class="mock-input"></div><div class="mock-input textarea"></div><div class="mock-button" style="margin:0 auto;width:100%"></div></div>',
            pricing: '<div class="mock-pricing"><div class="mock-price-card"><div class="mock-desc" style="width:60%"></div><div class="mock-price-val"></div></div><div class="mock-price-card featured"><div class="mock-desc" style="width:60%"></div><div class="mock-price-val"></div></div><div class="mock-price-card"><div class="mock-desc" style="width:60%"></div><div class="mock-price-val"></div></div></div>'
        };
        block.innerHTML += mockups[section] || '<div class="mock-title"></div><div class="mock-desc"></div>';
        container.appendChild(block);
    });

    const footerBlock = document.createElement('div');
    footerBlock.className = 'wf-block';
    footerBlock.innerHTML = '<div class="wf-block-title">Footer</div><div style="font-size:0.75rem;opacity:0.5;text-align:center">&copy; 2026. All rights reserved.</div>';
    container.appendChild(footerBlock);
}

// Preview
async function refreshPreview() {
    if (!currentPlan) return;
    const iframe = document.getElementById('preview-iframe');
    const loading = document.getElementById('preview-loading');
    loading.classList.remove('hidden');

    try {
        const overrides = getCurrentOverrides();
        const isLLM = currentPlan.generator === 'llm';
        const hasHtml = !!currentHtml;

        let html;
        if (hasHtml && !overridesHaveChanges(overrides)) {
            html = currentHtml;
        } else {
            const resp = await fetch('/api/preview', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ plan: currentPlan, overrides })
            });
            html = resp.ok ? await resp.text() : null;
        }

        if (html) iframe.srcdoc = html;
    } catch (e) {
        console.error('Preview error:', e);
    } finally {
        loading.classList.add('hidden');
    }
}

function overridesHaveChanges(overrides) {
    const c = currentPlan.content || currentPlan;
    return overrides.business_name !== (c.business_name || '') ||
           overrides.tagline !== (c.tagline || '') ||
           overrides.style !== (currentPlan.style || '');
}

function getCurrentOverrides() {
    return {
        business_name: document.getElementById('edit-business').value,
        tagline: document.getElementById('edit-tagline').value,
        style: document.getElementById('edit-style').value,
        services: document.getElementById('edit-services').value.split('\n').filter(s => s.trim())
    };
}

// Customize panel
function toggleCustomize() {
    const panel = document.getElementById('customize-panel');
    panel.classList.toggle('hidden');
}

async function applyCustomizations() {
    if (!currentPlan) return;
    const overrides = getCurrentOverrides();
    const isLLM = currentPlan.generator === 'llm';

    if (isLLM) {
        currentPlan.business_name = overrides.business_name;
        currentPlan.tagline = overrides.tagline;
        currentPlan.style = overrides.style;
        currentPlan.services = overrides.services;
    } else {
        if (!currentPlan.content) currentPlan.content = {};
        currentPlan.content.business_name = overrides.business_name;
        currentPlan.content.tagline = overrides.tagline;
        currentPlan.style = overrides.style;
        currentPlan.content.services = overrides.services;
    }

    document.getElementById('result-business').textContent = overrides.business_name || '-';
    document.getElementById('result-style').textContent = overrides.style;
    updatePalettePreview(overrides.style);

    // Clear cached HTML since overrides changed
    currentHtml = null;

    await refreshPreview();
    switchTab('preview');
}

// Export
document.getElementById('btn-export').addEventListener('click', async () => {
    if (!currentPlan) { alert('Generate a website first!'); return; }
    try {
        const btn = document.getElementById('btn-export');
        btn.disabled = true;
        btn.textContent = 'Building...';
        const resp = await fetch('/api/export', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ plan: currentPlan })
        });
        if (resp.ok) {
            const blob = await resp.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'website.zip';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            alert('Export failed');
        }
    } catch (e) {
        alert('Error: ' + e.message);
    } finally {
        document.getElementById('btn-export').disabled = false;
        document.getElementById('btn-export').textContent = '📥 Export ZIP';
    }
});

// Download customized
async function downloadCustomized() {
    if (!currentPlan) return;
    const overrides = getCurrentOverrides();
    try {
        const resp = await fetch('/api/export', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({plan: currentPlan, overrides})
        });
        if (resp.ok) {
            const blob = await resp.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url; a.download = 'customized-website.zip';
            document.body.appendChild(a); a.click();
            window.URL.revokeObjectURL(url); document.body.removeChild(a);
        } else alert('Download failed');
    } catch (e) { alert('Error: ' + e.message); }
}
