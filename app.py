"""
SEO Content Dashboard - Web Interface for AI Content Workflow

A Flask web application that provides a visual interface for:
- Managing keywords and tracking workflow status
- Running seo-research and blog-enricher skills
- Viewing results from cloud/local storage
- Managing the enrichment asset bank

Usage:
    python app.py
    Then open http://localhost:5000

Environment Variables:
    - DATABASE_TYPE: 'local' (Obsidian) or 'cloud' (Supabase)
    - SUPABASE_URL: Supabase project URL (for cloud)
    - SUPABASE_ANON_KEY: Supabase anon key (for cloud)
"""

import os
import json
import re
from flask import Flask, render_template, request, jsonify, redirect, url_for
from pathlib import Path
import sys

# Add shared module to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'skills', 'shared'))

app = Flask(__name__)

# Configuration
DATABASE_TYPE = os.getenv('DATABASE_TYPE', 'local')  # 'local' or 'cloud'
VAULT_PATH = os.getenv('OBSIDIAN_VAULT_PATH', r"d:\Users\Administrator\Documents\Obsidian Vault\SEO")

# Initialize storage based on DATABASE_TYPE
storage = None
asset_bank = None
cloud_db = None

if DATABASE_TYPE == 'cloud':
    # Cloud database (Supabase)
    try:
        from cloud_database import CloudDatabase
        cloud_db = CloudDatabase()
        if cloud_db.is_available():
            print("✅ Using Cloud Database (Supabase)")
        else:
            print("⚠️  Cloud database not available, falling back to local")
            DATABASE_TYPE = 'local'
    except ImportError:
        print("⚠️  Cloud database module not found, using local storage")
        DATABASE_TYPE = 'local'

if DATABASE_TYPE == 'local':
    # Local Obsidian storage
    try:
        from obsidian_storage import ObsidianStorage
        from asset_bank import AssetBank
        storage = ObsidianStorage(VAULT_PATH)
        asset_bank = AssetBank(VAULT_PATH)
        print("✅ Using Local Database (Obsidian)")
    except Exception as e:
        print(f"⚠️  Could not initialize local storage: {e}")
        print("Running in demo mode - data endpoints will return empty results")


# ========================================================================
# ROUTES
# ========================================================================

@app.route('/')
def index():
    """Dashboard homepage"""
    return render_template('index.html')


@app.route('/keywords')
def keywords():
    """Keyword management page"""
    return render_template('keywords.html')


@app.route('/api/keywords', methods=['GET', 'POST'])
def api_keywords():
    """Get all keywords or add a new keyword"""
    if request.method == 'POST':
        return api_add_keyword()

    # Use cloud database if available
    if DATABASE_TYPE == 'cloud' and cloud_db:
        return jsonify(cloud_db.get_all_keywords())

    # Fallback to local Obsidian storage
    if not storage:
        return jsonify([])

    keywords = []

    # Get seed keywords
    for file in storage.folders['seed'].glob("*.md"):
        if file.name.startswith("_"):
            continue
        content = file.read_text(encoding='utf-8')
        match = re.search(r'seed_keywords:\s*(.+)', content)
        if match:
            keywords.append({
                'keyword': match.group(1),
                'status': 'seed',
                'source': '01-seed-keywords'
            })

    # Get research data
    for file in storage.folders['research'].glob("*.md"):
        if file.name.startswith("_"):
            continue
        content = file.read_text(encoding='utf-8')
        match = re.search(r'main_keyword:\s*(.+)', content)
        status_match = re.search(r'status:\s*(.+)', content)
        if match:
            keywords.append({
                'keyword': match.group(1),
                'status': status_match.group(1) if status_match else 'researched',
                'source': '02-research-data'
            })

    # Get upload templates
    for file in storage.folders['upload'].glob("*.md"):
        if file.name.startswith("_"):
            continue
        content = file.read_text(encoding='utf-8')
        match = re.search(r'main_keyword:\s*(.+)', content)
        if match:
            keywords.append({
                'keyword': match.group(1),
                'status': 'ready_for_content',
                'source': '03-upload-template'
            })

    # Get blog results
    for file in storage.folders['results'].glob("*.md"):
        if file.name.startswith("_"):
            continue
        content = file.read_text(encoding='utf-8')
        match = re.search(r'main_keyword:\s*(.+)', content)
        if match:
            keywords.append({
                'keyword': match.group(1),
                'status': 'published',
                'source': '04-blog-results'
            })

    return jsonify(keywords)


def api_add_keyword():
    """Add a new keyword"""
    data = request.json
    keyword = data.get('keyword', '').strip()

    if not keyword:
        return jsonify({'error': 'Keyword is required'}), 400

    try:
        # Use cloud database if available
        if DATABASE_TYPE == 'cloud' and cloud_db:
            result = cloud_db.add_keyword(keyword)
            if result:
                return jsonify({'success': True, 'keyword': result})
            else:
                return jsonify({'error': 'Failed to add keyword'}), 500

        # Fallback to local storage
        if storage:
            storage.add_seed_keyword(keyword)
            return jsonify({'success': True, 'keyword': keyword})

        return jsonify({'error': 'No storage available'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/keyword/<keyword>')
def api_keyword_detail(keyword):
    """Get detailed data for a keyword"""
    data = {
        'keyword': keyword,
        'seed': None,
        'research': None,
        'brief': None,
        'result': None
    }

    # Check each folder
    safe_name = storage._sanitize_filename(keyword)

    # Seed
    seed_file = storage.folders['seed'] / f"{safe_name}.md"
    if seed_file.exists():
        data['seed'] = True

    # Research
    research_file = storage.folders['research'] / f"{safe_name}.md"
    if research_file.exists():
        content = research_file.read_text(encoding='utf-8')
        data['research'] = {
            'search_intent': re.search(r'search_intent:\s*(.+)', content).group(1) if re.search(r'search_intent:\s*(.+)', content) else '',
            'topic_summary': re.search(r'topic_summary:\s*(.+)', content).group(1) if re.search(r'topic_summary:\s*(.+)', content) else '',
            'estimated_word_count': re.search(r'estimated_word_count:\s*(\d+)', content).group(1) if re.search(r'estimated_word_count:\s*(\d+)', content) else '2000'
        }

    # Brief
    brief_file = storage.folders['upload'] / f"{safe_name}.md"
    if brief_file.exists():
        content = brief_file.read_text(encoding='utf-8')
        data['brief'] = {
            'topic': re.search(r'topic:\s*(.+)', content).group(1) if re.search(r'topic:\s*(.+)', content) else '',
            'wordcounts': re.search(r'wordcounts:\s*(\d+)', content).group(1) if re.search(r'wordcounts:\s*(\d+)', content) else '2200',
            'specific': re.search(r'specific:\s*(.+)', content).group(1) if re.search(r'specific:\s*(.+)', content) else ''
        }

    # Result
    result_file = storage.folders['results'] / f"{safe_name}.md"
    if result_file.exists():
        content = result_file.read_text(encoding='utf-8')
        data['result'] = {
            'topic': re.search(r'topic:\s*(.+)', content).group(1) if re.search(r'topic:\s*(.+)', content) else '',
            'shopify_id': re.search(r'shopify_blog_id:\s*(.+)', content).group(1) if re.search(r'shopify_blog_id:\s*(.+)', content) else '',
            'shopify_url': re.search(r'shopify_url:\s*(.+)', content).group(1) if re.search(r'shopify_url:\s*(.+)', content) else '',
            'word_count': re.search(r'word_count:\s*(\d+)', content).group(1) if re.search(r'word_count:\s*(\d+)', content) else '0'
        }

    return jsonify(data)


@app.route('/api/research', methods=['POST'])
def api_research():
    """Run SEO research on a keyword"""
    data = request.json
    keyword = data.get('keyword')
    model = data.get('model', 'anthropic/claude-3.5-sonnet')  # Default model

    if not keyword:
        return jsonify({'error': 'Keyword is required'}), 400

    try:
        # Import here to avoid circular dependency
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'seo-research'))
        from seo_research import SEOResearcher

        researcher = SEOResearcher(obsidian_vault_path=VAULT_PATH)
        result = researcher.research(keyword, save_to_obsidian=True, model=model)

        return jsonify({
            'success': True,
            'result': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/enrich', methods=['POST'])
def api_enrich():
    """Run blog enrichment on content"""
    data = request.json
    keyword = data.get('keyword')
    content = data.get('content')
    model = data.get('model', 'anthropic/claude-3.5-sonnet')  # Default model

    if not keyword or not content:
        return jsonify({'error': 'Keyword and content are required'}), 400

    try:
        # Import here to avoid circular dependency
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'blog-enricher'))
        from blog_enricher import BlogEnricher

        enricher = BlogEnricher(obsidian_vault_path=VAULT_PATH)

        # Load brief from template if available
        result = enricher.enrich_from_template(
            keyword=keyword,
            content=content,
            save_to_obsidian=True,
            title=data.get('title'),
            model=model,
            dry_run=data.get('dry_run', False)  # For testing without Shopify
        )

        return jsonify({
            'success': True,
            'result': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/assets')
def api_assets():
    """Get all assets from the asset bank"""
    assets = {
        'images': [],
        'youtube': [],
        'faq': []
    }

    # Get images
    for file in asset_bank.folders['images'].glob("*.md"):
        if file.name.startswith("_"):
            continue
        content = file.read_text(encoding='utf-8')
        assets['images'].append({
            'id': re.search(r'id:\s*(\d+)', content).group(1),
            'keyword': re.search(r'keyword:\s*(.+)', content).group(1),
            'prompt': re.search(r'prompt:\s*(.+)', content).group(1),
            'url': re.search(r'url:\s*(.+)', content).group(1),
            'tags': re.search(r'tags:\s*(.+)', content).group(1),
            'created': re.search(r'created:\s*(.+)', content).group(1)
        })

    # Get YouTube videos
    for file in asset_bank.folders['youtube'].glob("*.md"):
        if file.name.startswith("_"):
            continue
        content = file.read_text(encoding='utf-8')
        assets['youtube'].append({
            'id': re.search(r'id:\s*(\d+)', content).group(1),
            'keyword': re.search(r'keyword:\s*(.+)', content).group(1),
            'video_id': re.search(r'video_id:\s*(.+)', content).group(1),
            'title': re.search(r'title:\s*(.+)', content).group(1),
            'thumbnail': re.search(r'thumbnail:\s*(.+)', content).group(1),
            'created': re.search(r'created:\s*(.+)', content).group(1)
        })

    return jsonify(assets)


@app.route('/api/settings', methods=['GET'])
def api_get_settings():
    """Get API settings from cloud database"""
    if DATABASE_TYPE == 'cloud' and cloud_db:
        return jsonify(cloud_db.get_all_api_settings())
    return jsonify({})


@app.route('/api/settings', methods=['POST'])
def api_save_settings():
    """Save API settings to cloud database"""
    if DATABASE_TYPE != 'cloud' or not cloud_db:
        return jsonify({'error': 'Cloud database not available'}), 400

    data = request.json
    success = True

    for key, value in data.items():
        if not cloud_db.save_api_setting(key, value):
            success = False

    return jsonify({'success': success})


@app.route('/workflow')
def workflow():
    """Workflow page"""
    return render_template('workflow.html')


@app.route('/assets')
def assets():
    """Assets page"""
    return render_template('assets.html')


@app.route('/settings')
def settings():
    """Settings page - model selection"""
    return render_template('settings.html')


@app.route('/api/settings', methods=['GET', 'POST'])
def api_settings():
    """Get or update settings"""
    if request.method == 'POST':
        data = request.json
        # Save settings (in production, save to database)
        return jsonify({'success': True, 'settings': data})
    return jsonify({
        'researchModel': 'anthropic/claude-3.5-sonnet',
        'enrichModel': 'anthropic/claude-3.5-sonnet'
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    app.run(debug=debug, host='0.0.0.0', port=port)
