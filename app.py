import os
import sys
from flask import Flask, request, jsonify, render_template, send_file, Response
import website_generator_model
from website_generator_model import WebsiteGeneratorModel, ModelConfig
from website_exporter import WebsiteExporter
import llm_exporter

sys.modules['__main__'].WebsiteTypePredictor = website_generator_model.WebsiteTypePredictor
sys.modules['__main__'].StylePredictor = website_generator_model.StylePredictor
sys.modules['__main__'].ModelConfig = website_generator_model.ModelConfig
sys.modules['__main__'].WebsiteFeatureExtractor = website_generator_model.WebsiteFeatureExtractor
sys.modules['__main__'].ContentExtractor = website_generator_model.ContentExtractor

app = Flask(__name__)

config = ModelConfig()
model = WebsiteGeneratorModel(config)
model_path = os.path.join(config.model_dir, 'website_generator.pkl')
if not os.path.exists(model_path):
    print("Training model...")
    from website_generator_model import create_training_data
    td = create_training_data()
    model.train([d[0] for d in td], [d[1] for d in td], [d[2] for d in td])
    model.save_model()
else:
    model.load_model(model_path)

LLM_AVAILABLE = llm_exporter.is_available()
print(f"LLM available: {LLM_AVAILABLE}")

# In-memory cache: description_hash -> {'plan': dict, 'html': str}
_generated_cache = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate():
    data = request.get_json()
    desc = data.get('description', '').strip() if data else ''
    if not desc:
        return jsonify({'error': 'Missing description'}), 400
    try:
        plan = model.generate_website_plan(desc)
        plan['generator'] = 'rf'
        return jsonify(plan)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate-llm', methods=['POST'])
def generate_llm():
    data = request.get_json()
    desc = data.get('description', '').strip() if data else ''
    if not desc:
        return jsonify({'error': 'Missing description'}), 400
    if not LLM_AVAILABLE:
        return jsonify({'error': 'LLM not available'}), 503
    cache_key = f"{desc}"
    if cache_key in _generated_cache:
        return jsonify(_generated_cache[cache_key])

    try:
        plan = llm_exporter.generate_plan(desc)
        plan['generator'] = 'llm'
        plan['_desc'] = desc

        _generated_cache[cache_key] = {'plan': plan, 'html': None}
        return jsonify({'plan': plan})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/preview', methods=['POST'])
def preview():
    data = request.get_json()
    if not data or 'plan' not in data:
        return jsonify({'error': 'Missing plan'}), 400

    plan = data.get('plan', {})
    if not isinstance(plan, dict):
        return jsonify({'error': 'Invalid plan format'}), 400
    overrides = data.get('overrides', {})

    try:
        nplan = dict(plan)
        if overrides:
            if 'business_name' in overrides: nplan['business_name'] = overrides['business_name']
            if 'tagline' in overrides: nplan['tagline'] = overrides['tagline']
            if 'services' in overrides: nplan['services'] = overrides['services']
            if 'style' in overrides: nplan['style'] = overrides['style']

        if nplan.get('_html'):
            html = nplan['_html']
        elif nplan.get('generator') == 'llm':
            html = llm_exporter.template_html(nplan)
        else:
            exporter = WebsiteExporter(nplan, overrides)
            html = exporter.generate_html()

        return Response(html, mimetype='text/html')
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/export', methods=['POST'])
def export():
    data = request.get_json()
    if not data or 'plan' not in data:
        return jsonify({'error': 'Missing plan'}), 400

    plan = data.get('plan', {})
    if not isinstance(plan, dict):
        return jsonify({'error': 'Invalid plan format'}), 400
    overrides = data.get('overrides', {})
    if overrides:
        plan = dict(plan)
        if 'business_name' in overrides: plan['business_name'] = overrides['business_name']
        if 'tagline' in overrides: plan['tagline'] = overrides['tagline']
        if 'services' in overrides: plan['services'] = overrides['services']
        if 'style' in overrides: plan['style'] = overrides['style']

    try:
        if plan.get('_html'):
            buf = llm_exporter.export_zip(plan['_html'], plan.get('business_name', 'Website'))
        elif plan.get('generator') == 'llm':
            buf = llm_exporter.export_zip(plan)
        else:
            buf = llm_exporter.export_zip(plan)
        return send_file(buf, mimetype='application/zip', as_attachment=True, download_name='website.zip')
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({
        'llm_available': LLM_AVAILABLE,
        'models': llm_exporter.list_models()
    })

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
