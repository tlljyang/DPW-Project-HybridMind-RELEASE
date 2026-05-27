#!/usr/bin/env python3
"""
AI Summary
Configuration is loaded from AIGC.yaml (bundled with Electron) or environment variables.
"""

import sys
import os
import json
import base64
import time
import glob
from datetime import datetime
from urllib import request, error
from fpdf import FPDF


def _load_config():
    config = {
        'api_url': '',
        'api_key': '',
        'model_endpoint': '',
        'model_display_name': '',
        'prompt': '',
    }

    yaml_paths = []
    script_dir = os.path.dirname(os.path.abspath(__file__))
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    yaml_paths.append(os.path.join(exe_dir, 'AIGC.yaml'))
    portable_dir = os.environ.get('PORTABLE_EXECUTABLE_DIR', '')
    if portable_dir:
        yaml_paths.append(os.path.join(portable_dir, 'AIGC.yaml'))
    yaml_paths.append(os.path.join(script_dir, 'AIGC.yaml'))
    if os.path.exists(os.path.join(script_dir, '..', 'Program', 'src', 'AIGC.yaml')):
        yaml_paths.append(os.path.join(script_dir, '..', 'Program', 'src', 'AIGC.yaml'))
    try:
        resources_yaml = os.path.join(os.environ.get('PORTABLE_EXECUTABLE_DIR', ''), 'resources', 'AIGC.yaml')
        yaml_paths.append(resources_yaml)
    except Exception:
        pass

    for yaml_path in yaml_paths:
        if not os.path.exists(yaml_path):
            continue
        try:
            import yaml as _yaml
            with open(yaml_path, 'r', encoding='utf-8') as f:
                data = _yaml.safe_load(f)
            if data and 'aigc' in data:
                cfg = data['aigc']
                for key in ('api_url', 'api_key', 'model_endpoint', 'model_display_name', 'prompt'):
                    if cfg.get(key):
                        config[key] = cfg[key]
            return config
        except ImportError:
            pass
        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                text = f.read()
            in_prompt = False
            prompt_lines = []
            for line in text.splitlines():
                stripped = line.strip()
                if in_prompt:
                    if stripped == '' or (not stripped[0].isspace() and stripped.endswith(':')):
                        in_prompt = False
                        if prompt_lines:
                            config['prompt'] = '\n'.join(prompt_lines)
                    else:
                        prompt_lines.append(stripped)
                    continue
                if stripped.startswith('api_url:'):
                    config['api_url'] = stripped.split(':', 1)[1].strip().strip('"').strip("'")
                elif stripped.startswith('api_key:'):
                    config['api_key'] = stripped.split(':', 1)[1].strip().strip('"').strip("'")
                elif stripped.startswith('model_endpoint:'):
                    config['model_endpoint'] = stripped.split(':', 1)[1].strip().strip('"').strip("'")
                elif stripped.startswith('model_display_name:'):
                    config['model_display_name'] = stripped.split(':', 1)[1].strip().strip('"').strip("'")
                elif stripped.startswith('prompt:'):
                    rest = stripped[len('prompt:'):].strip()
                    if rest and rest != '|':
                        config['prompt'] = rest.strip('"').strip("'")
                    else:
                        in_prompt = True
                        prompt_lines = []
            if prompt_lines and not config.get('prompt'):
                config['prompt'] = '\n'.join(prompt_lines)
            return config
        except Exception:
            continue

    return config


_CFG = _load_config()
API_URL = _CFG['api_url']
API_KEY = _CFG['api_key']
MODEL_ENDPOINT = _CFG['model_endpoint']
MODEL_DISPLAY_NAME = _CFG['model_display_name']
PROMPT = _CFG['prompt']

def load_or_get_cache(cache_dir, img_name):
    cache_path = os.path.join(cache_dir, img_name.replace('.png', '.json'))
    if os.path.exists(cache_path):
        with open(cache_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def save_cache(cache_dir, img_name, data):
    cache_path = os.path.join(cache_dir, img_name.replace('.png', '.json'))
    with open(cache_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def encode_image_base64(image_path):
    with open(image_path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')


def call_ark_api(api_key, image_base64, prompt, model=MODEL_ENDPOINT):
    payload = {
        "model": model,
        "input": [{
            "role": "user",
            "content": [
                {"type": "input_image", "image_url": f"data:image/png;base64,{image_base64}"},
                {"type": "input_text", "text": prompt}
            ]
        }]
    }
    data = json.dumps(payload).encode('utf-8')
    req = request.Request(API_URL, data=data, headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }, method='POST')
    try:
        with request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode('utf-8'))
            for item in result.get('output', []):
                if item.get('type') == 'message':
                    for c in item.get('content', []):
                        if c.get('type') == 'output_text':
                            return c.get('text', '')
            return json.dumps(result, ensure_ascii=False)[:500]
    except error.HTTPError as e:
        body = e.read().decode('utf-8', errors='replace')
        raise Exception(f"API HTTP {e.code}: {body[:300]}")
    except error.URLError as e:
        raise Exception(f"Network error: {e.reason}")


def generate_pdf(report_dir, summaries, output_path):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=25)
    pdf.set_margins(20, 20, 20)

    # Cover page
    pdf.add_page()
    pdf.ln(80)
    pdf.set_font('Times', 'B', 28)
    pdf.set_text_color(79, 70, 229)
    pdf.cell(0, 15, 'AI Analysis Summary Report', new_x="LMARGIN", new_y="NEXT", align='C')
    pdf.ln(5)
    pdf.set_font('Times', '', 14)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 10, 'Movie Dataset - DPW Project', new_x="LMARGIN", new_y="NEXT", align='C')
    pdf.ln(20)
    pdf.set_font('Times', '', 12)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pdf.cell(0, 8, f'AI Model: {MODEL_DISPLAY_NAME}', new_x="LMARGIN", new_y="NEXT", align='C')
    pdf.cell(0, 8, f'Generated: {now}', new_x="LMARGIN", new_y="NEXT", align='C')
    pdf.cell(0, 8, f'Total Figures: {len(summaries)}', new_x="LMARGIN", new_y="NEXT", align='C')

    # Figure pages
    for img_name, summary in summaries:
        img_path = os.path.join(report_dir, img_name)
        title = img_name.replace('.png', '').replace('_', ' ').title()

        pdf.add_page()
        pdf.set_font('Times', 'B', 14)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(238, 242, 255)
        pdf.set_line_width(0.8)
        pdf.line(20, pdf.get_y(), 190, pdf.get_y())
        pdf.ln(6)
        pdf.image(img_path, x=20, w=170)
        pdf.ln(8)
        pdf.set_font('Times', 'B', 11)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(0, 8, 'AI Analysis', new_x="LMARGIN", new_y="NEXT")
        pdf.set_font('Times', '', 12)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 7, summary)

    pdf.output(output_path)


def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'Usage: ai_summary.py <report_dir> [api_key]'}))
        sys.exit(1)

    report_dir = os.path.abspath(sys.argv[1])
    api_key = sys.argv[2] if len(sys.argv) >= 3 and sys.argv[2] else API_KEY
    if not api_key:
        print(json.dumps({'error': 'No API key provided. Set it in AIGC.yaml or pass as argument.'}))
        sys.exit(1)

    if not os.path.isdir(report_dir):
        print(json.dumps({'error': f'Report dir not found: {report_dir}'}))
        sys.exit(1)

    png_files = sorted(glob.glob(os.path.join(report_dir, '*.png')))
    if not png_files:
        print(json.dumps({'error': 'No PNG files found'}))
        sys.exit(1)

    pdf_dir = os.path.join(report_dir, 'pdf')
    cache_dir = os.path.join(pdf_dir, 'cache')
    os.makedirs(cache_dir, exist_ok=True)
    output_pdf = os.path.join(pdf_dir, f'ai_summary_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf')

    summaries = []
    total = len(png_files)

    print(json.dumps({'progress': 1, 'current': 0, 'total': total,
                      'status': 'processing', 'image': 'Starting...'}), flush=True)

    for i, img_path in enumerate(png_files):
        img_name = os.path.basename(img_path)
        pct = max(1, int((i / total) * 95))
        print(json.dumps({'progress': pct, 'current': i + 1, 'total': total,
                          'status': 'processing', 'image': img_name}), flush=True)

        cached = load_or_get_cache(cache_dir, img_name)
        if cached and cached.get('summary') and not cached.get('error'):
            summaries.append((img_name, cached['summary']))
            continue

        try:
            b64 = encode_image_base64(img_path)
            summary = call_ark_api(api_key, b64, PROMPT)
            summaries.append((img_name, summary))
            save_cache(cache_dir, img_name, {'summary': summary, 'timestamp': datetime.now().isoformat()})
            time.sleep(1)
        except Exception as e:
            err = str(e)
            summaries.append((img_name, f'[Error: {err}]'))
            save_cache(cache_dir, img_name, {'summary': f'[Error: {err}]', 'timestamp': datetime.now().isoformat(), 'error': True})
            print(json.dumps({'progress': int(i / total * 100), 'current': i + 1, 'total': total,
                              'status': 'error', 'image': img_name, 'error': err}), flush=True)

    print(json.dumps({'progress': 95, 'status': 'generating_pdf'}), flush=True)

    generate_pdf(report_dir, summaries, output_pdf)

    print(json.dumps({'progress': 100, 'status': 'done', 'pdf_path': output_pdf,
                      'figures_analyzed': len(summaries)}), flush=True)


if __name__ == '__main__':
    main()
