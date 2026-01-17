"""
SEO Content Dashboard - Web Interface for AI Content Workflow

A Flask web application that provides a visual interface for:
- Managing keywords and tracking workflow status
- Running SEO research with Tavily + Claude
- Generating content briefs
- Enriching blog content with YouTube videos and SEO optimization
- Publishing to Shopify

Environment Variables:
    - DATABASE_TYPE: 'cloud' (Supabase) or 'local'
    - SUPABASE_URL: Supabase project URL
    - SUPABASE_ANON_KEY: Supabase anon key
    - ANTHROPIC_API_KEY: Claude API key
    - TAVILY_API_KEY: Tavily search API key
    - YOUTUBE_API_KEY: YouTube Data API key
    - SHOPIFY_STORE: Shopify store name (e.g., 'mystore')
    - SHOPIFY_ACCESS_TOKEN: Shopify Admin API access token
    - SHOPIFY_BLOG_ID: Shopify blog ID for publishing
"""

import os
import json
import re
import requests
from flask import Flask, render_template, request, jsonify
from datetime import datetime
import anthropic

app = Flask(__name__)

# ========================================================================
# CONFIGURATION
# ========================================================================

DATABASE_TYPE = os.getenv('DATABASE_TYPE', 'cloud')

# API Keys
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY', '')
YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY', '')
SHOPIFY_STORE = os.getenv('SHOPIFY_STORE', '')
SHOPIFY_ACCESS_TOKEN = os.getenv('SHOPIFY_ACCESS_TOKEN', '')
SHOPIFY_BLOG_ID = os.getenv('SHOPIFY_BLOG_ID', '')

# Initialize storage
cloud_db = None

if DATABASE_TYPE == 'cloud':
    try:
        from cloud_database import CloudDatabase
        cloud_db = CloudDatabase()
        if cloud_db.is_available():
            print("✅ Using Cloud Database (Supabase)")
        else:
            print("⚠️  Cloud database not available")
    except ImportError as e:
        print(f"⚠️  Cloud database module not found: {e}")

# Initialize Anthropic client
claude_client = None
if ANTHROPIC_API_KEY:
    claude_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    print("✅ Claude API initialized")
else:
    print("⚠️  ANTHROPIC_API_KEY not set")


# ========================================================================
# HELPER FUNCTIONS
# ========================================================================

def tavily_search(query: str, search_depth: str = "advanced", max_results: int = 5) -> dict:
    """Perform web search using Tavily API"""
    if not TAVILY_API_KEY:
        return {"error": "TAVILY_API_KEY not configured"}

    try:
        response = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "search_depth": search_depth,
                "max_results": max_results,
                "include_answer": True
            },
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def youtube_search(query: str, max_results: int = 10) -> dict:
    """Search YouTube for relevant videos"""
    if not YOUTUBE_API_KEY:
        return {"error": "YOUTUBE_API_KEY not configured", "items": []}

    try:
        response = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": max_results,
                "videoEmbeddable": "true",
                "videoDuration": "medium",
                "relevanceLanguage": "en",
                "safeSearch": "strict",
                "key": YOUTUBE_API_KEY
            },
            timeout=15
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e), "items": []}


def filter_youtube_videos(search_results: dict, main_keyword: str, topic_summary: str = "") -> list:
    """Filter and score YouTube videos for relevance"""
    items = search_results.get("items", [])
    if not items:
        return []

    # Extract core terms for matching
    combined = (main_keyword + " " + topic_summary).lower()
    stop_words = ['the', 'a', 'an', 'is', 'are', 'for', 'to', 'of', 'and', 'or', 'in', 'on', 'with', 'how', 'what', 'why', 'best', 'top', 'guide', 'tips']
    core_terms = [w for w in combined.split() if len(w) > 2 and w not in stop_words]
    core_terms = list(set(core_terms))

    scored_videos = []

    for item in items:
        snippet = item.get("snippet", {})
        title = snippet.get("title", "").lower()
        description = snippet.get("description", "").lower()
        full_text = title + " " + description

        score = 0
        matched_terms = []

        # Topic relevance
        for term in core_terms:
            if term in full_text:
                score += 25
                matched_terms.append(term)

        if not matched_terms:
            score -= 100

        # Content type bonuses
        if "review" in title:
            score += 40
        if "how to" in title or "tutorial" in title:
            score += 35
        if "guide" in title or "tips" in title:
            score += 30

        # Negative signals
        if any(term in title for term in ["funny", "fail", "reaction", "prank"]):
            score -= 50

        if score >= 30 and matched_terms:
            scored_videos.append({
                "video_id": item.get("id", {}).get("videoId"),
                "title": snippet.get("title"),
                "channel": snippet.get("channelTitle"),
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url"),
                "score": score,
                "matched_terms": matched_terms
            })

    # Sort by score and return top 2
    scored_videos.sort(key=lambda x: x["score"], reverse=True)
    return scored_videos[:2]


def call_claude(prompt: str, system_prompt: str = "", max_tokens: int = 4000) -> str:
    """Call Claude API for text generation"""
    if not claude_client:
        raise Exception("Claude API not initialized - check ANTHROPIC_API_KEY")

    messages = [{"role": "user", "content": prompt}]

    kwargs = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": max_tokens,
        "messages": messages
    }

    if system_prompt:
        kwargs["system"] = system_prompt

    response = claude_client.messages.create(**kwargs)
    return response.content[0].text


def markdown_to_html(content: str) -> str:
    """Convert Markdown to HTML for Shopify"""
    html = content

    # Headers (h2-h5, avoiding h1 as title handles that)
    html = re.sub(r'^#### (.+)$', r'<h5>\1</h5>', html, flags=re.MULTILINE)
    html = re.sub(r'^### (.+)$', r'<h4>\1</h4>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'^# (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)

    # Bold and italic
    html = re.sub(r'\*\*\*(.+?)\*\*\*', r'<strong><em>\1</em></strong>', html)
    html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)

    # Links
    html = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2" target="_blank">\1</a>', html)

    # Images
    html = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<figure><img src="\2" alt="\1" style="max-width:100%;"></figure>', html)

    # Lists
    lines = html.split('\n')
    result = []
    in_list = False
    list_type = None

    for line in lines:
        bullet_match = re.match(r'^[-*]\s+(.+)$', line)
        number_match = re.match(r'^\d+\.\s+(.+)$', line)

        if bullet_match:
            if list_type != 'ul':
                if in_list:
                    result.append(f'</{list_type}>')
                result.append('<ul>')
                list_type = 'ul'
                in_list = True
            result.append(f'<li>{bullet_match.group(1)}</li>')
        elif number_match:
            if list_type != 'ol':
                if in_list:
                    result.append(f'</{list_type}>')
                result.append('<ol>')
                list_type = 'ol'
                in_list = True
            result.append(f'<li>{number_match.group(1)}</li>')
        else:
            if in_list:
                result.append(f'</{list_type}>')
                in_list = False
                list_type = None
            result.append(line)

    if in_list:
        result.append(f'</{list_type}>')

    html = '\n'.join(result)

    # Paragraphs - wrap loose text
    paragraphs = html.split('\n\n')
    processed = []
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if not re.match(r'^<(h[1-6]|ul|ol|p|div|blockquote|figure|pre|table)', p, re.IGNORECASE):
            p = f'<p style="margin:15px 0;line-height:1.8;">{p}</p>'
        processed.append(p)

    return '\n\n'.join(processed)


def generate_video_embed(video_id: str, title: str = "") -> str:
    """Generate YouTube embed code"""
    safe_title = title.replace('"', '&quot;') if title else "Video"
    return f'''
<div class="video-section" style="margin: 35px 0;">
  <p style="font-weight: 600; color: #333; margin-bottom: 12px;">Related Video</p>
  <div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
    <iframe
      src="https://www.youtube.com/embed/{video_id}?rel=0"
      style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border: 0;"
      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
      allowfullscreen
      title="{safe_title}"
    ></iframe>
  </div>
</div>'''


# ========================================================================
# PAGE ROUTES
# ========================================================================

@app.route('/')
def index():
    """Dashboard homepage"""
    return render_template('index.html')


@app.route('/keywords')
def keywords():
    """Keyword management page"""
    return render_template('keywords.html')


@app.route('/workflow')
def workflow():
    """Workflow page"""
    return render_template('workflow.html')


@app.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html')


# ========================================================================
# KEYWORD API ENDPOINTS
# ========================================================================

@app.route('/api/keywords', methods=['GET', 'POST'])
def api_keywords():
    """Get all keywords or add a new keyword"""
    if request.method == 'POST':
        data = request.json
        keyword = data.get('keyword', '').strip()

        if not keyword:
            return jsonify({'error': 'Keyword is required'}), 400

        try:
            if cloud_db and cloud_db.is_available():
                result = cloud_db.add_keyword(keyword)
                if result:
                    return jsonify({'success': True, 'keyword': result})
                return jsonify({'error': 'Failed to add keyword'}), 500
            return jsonify({'error': 'Database not available'}), 500
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # GET - return all keywords
    if cloud_db and cloud_db.is_available():
        return jsonify(cloud_db.get_all_keywords())
    return jsonify([])


@app.route('/api/keyword/<keyword>')
def api_keyword_detail(keyword):
    """Get detailed data for a keyword"""
    if not cloud_db or not cloud_db.is_available():
        return jsonify({'error': 'Database not available'}), 500

    data = {
        'keyword': keyword,
        'research': cloud_db.get_research(keyword),
        'brief': cloud_db.get_content_brief(keyword),
        'result': cloud_db.get_blog_result(keyword)
    }
    return jsonify(data)


# ========================================================================
# SEO RESEARCH API ENDPOINT
# ========================================================================

@app.route('/api/research', methods=['POST'])
def api_research():
    """
    Run SEO research on a keyword using Tavily + Claude
    Replicates the n8n SEO Research Agent flow
    """
    data = request.json
    keyword = data.get('keyword', '').strip()

    if not keyword:
        return jsonify({'error': 'Keyword is required'}), 400

    if not TAVILY_API_KEY:
        return jsonify({'error': 'TAVILY_API_KEY not configured'}), 500

    if not claude_client:
        return jsonify({'error': 'ANTHROPIC_API_KEY not configured'}), 500

    try:
        # Step 1: Perform web searches (like Tavily Search in n8n)
        search_main = tavily_search(keyword)
        search_commercial = tavily_search(f"{keyword} best products")
        search_reddit = tavily_search(f"{keyword} reddit")

        # Combine search results
        search_context = f"""
Search Results for "{keyword}":

Main Search:
{json.dumps(search_main.get('results', [])[:3], indent=2)}

Commercial Search ({keyword} best products):
{json.dumps(search_commercial.get('results', [])[:3], indent=2)}

Reddit Search ({keyword} reddit):
{json.dumps(search_reddit.get('results', [])[:3], indent=2)}
"""

        # Step 2: AI Analysis (like SEO Research Agent in n8n)
        research_prompt = f"""You are an SEO research agent for pet industry content.
Analyze the search results and research data for the keyword.

Keyword: "{keyword}"

{search_context}

### Research Tasks:
1. Analyze the search results to understand the topic
2. Identify commercial angles and product opportunities
3. Find real user concerns from Reddit discussions

### Output JSON (respond with ONLY valid JSON, no markdown):

{{
  "main_keyword": "{keyword}",
  "search_intent": "primary intent type (informational/commercial/transactional) and user goal",
  "topic_summary": "2-3 sentence summary of the topic",
  "long_tail_keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
  "semantic_subtopics": ["subtopic1", "subtopic2", "subtopic3", "subtopic4"],
  "people_also_ask": ["question1?", "question2?", "question3?", "question4?"],
  "top_competitors": ["domain1.com - strength", "domain2.com - strength"],
  "content_gaps": ["gap1", "gap2", "gap3"],
  "estimated_word_count": 2000,
  "suggested_format": "guide/how-to/listicle/comparison"
}}

### Word Count Guidelines:
- Quick how-to or listicle (5-7 items): 1200-1500
- Standard informational guide: 1800-2200
- Comprehensive ultimate guide: 2500-3000
- In-depth comparison or review: 2000-2500
- Commercial/product-focused: 1500-2000

Choose word count based on topic complexity and competitor content length."""

        ai_response = call_claude(research_prompt)

        # Parse JSON from response
        json_match = re.search(r'\{[\s\S]*\}', ai_response)
        if not json_match:
            return jsonify({'error': 'Failed to parse AI response'}), 500

        research_data = json.loads(json_match.group())

        # Step 3: Save research data to database
        if cloud_db and cloud_db.is_available():
            cloud_db.save_research(keyword, research_data)
            cloud_db.update_keyword_status(keyword, 'research completed')

        return jsonify({
            'success': True,
            'result': research_data
        })

    except json.JSONDecodeError as e:
        return jsonify({'error': f'JSON parsing error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================================================================
# CONTENT BRIEF API ENDPOINT
# ========================================================================

@app.route('/api/brief', methods=['POST'])
def api_generate_brief():
    """
    Generate content brief from research data
    Replicates the n8n Generate Content Brief flow
    """
    data = request.json
    keyword = data.get('keyword', '').strip()

    if not keyword:
        return jsonify({'error': 'Keyword is required'}), 400

    if not claude_client:
        return jsonify({'error': 'ANTHROPIC_API_KEY not configured'}), 500

    try:
        # Get research data
        research_data = None
        if cloud_db and cloud_db.is_available():
            research_data = cloud_db.get_research(keyword)

        if not research_data:
            return jsonify({'error': 'No research data found. Run research first.'}), 400

        # Generate content brief using Claude
        brief_prompt = f"""You are a content strategist for a pet products e-commerce brand.

Create a content brief based on this research data:

- Main Keyword: {research_data.get('keyword', keyword)}
- Search Intent: {research_data.get('search_intent', '')}
- Topic Summary: {research_data.get('topic_summary', '')}
- Long-tail Keywords: {', '.join(research_data.get('long_tail_keywords', []))}
- Semantic Subtopics: {', '.join(research_data.get('semantic_subtopics', []))}
- People Also Ask: {', '.join(research_data.get('people_also_ask', []))}
- Competitors: {', '.join(research_data.get('top_competitors', []))}
- Content Gaps: {', '.join(research_data.get('content_gaps', []))}
- Estimated Word Count: {research_data.get('estimated_word_count', 2000)}
- Suggested Format: {research_data.get('suggested_format', 'guide')}

### Generate these 5 fields:

1. **main_keyword**: "{keyword}"
2. **secondary_keyword**: Pick ONE from long-tail keywords with commercial intent
3. **topic**: SEO blog title (50-70 chars, include main keyword, use engaging format)
4. **wordcounts**: NUMBER only based on topic complexity
5. **specific**: Detailed content instructions including:
   - Target Audience
   - Content Differentiation Strategy
   - Questions to Answer
   - Linking Instructions
   - Writing Style
   - SEO Notes

Output JSON only (no markdown):
{{
  "main_keyword": "exact keyword",
  "secondary_keyword": "selected keyword",
  "topic": "Article Title",
  "wordcounts": 2000,
  "specific": "detailed instructions..."
}}"""

        ai_response = call_claude(brief_prompt)

        # Parse JSON
        json_match = re.search(r'\{[\s\S]*\}', ai_response)
        if not json_match:
            return jsonify({'error': 'Failed to parse AI response'}), 500

        brief_data = json.loads(json_match.group())

        # Save to database
        if cloud_db and cloud_db.is_available():
            cloud_db.save_content_brief(keyword, brief_data)
            cloud_db.update_keyword_status(keyword, 'ready_for_content')

        return jsonify({
            'success': True,
            'result': brief_data
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================================================================
# BLOG ENRICHMENT API ENDPOINT
# ========================================================================

@app.route('/api/enrich', methods=['POST'])
def api_enrich():
    """
    Enrich blog content with YouTube videos and SEO optimization
    Replicates the n8n Enrich workflow
    """
    data = request.json
    keyword = data.get('keyword', '').strip()
    content = data.get('content', '').strip()
    title = data.get('title', '')

    if not keyword or not content:
        return jsonify({'error': 'Keyword and content are required'}), 400

    try:
        result = {
            'keyword': keyword,
            'title': title,
            'videos': [],
            'seo_elements': {},
            'html': ''
        }

        # Step 1: Search for YouTube videos
        if YOUTUBE_API_KEY:
            # Generate search query
            search_query = f"{keyword} guide review"
            yt_results = youtube_search(search_query)

            # Get research data for better filtering
            research_data = None
            if cloud_db and cloud_db.is_available():
                research_data = cloud_db.get_research(keyword)

            topic_summary = research_data.get('topic_summary', '') if research_data else ''
            filtered_videos = filter_youtube_videos(yt_results, keyword, topic_summary)
            result['videos'] = filtered_videos

        # Step 2: Convert Markdown to HTML
        html_content = markdown_to_html(content)

        # Step 3: Generate SEO elements using Claude
        if claude_client:
            seo_prompt = f"""You are a SEO/GEO content optimizer for a pet blog.

Article Title: {title}
Main Keyword: {keyword}

Article Content (first 3000 chars):
{content[:3000]}

Generate SEO optimization elements. Output JSON only (no markdown):

{{
  "key_takeaways": [
    {{"point": "takeaway text with statistic if applicable", "has_stat": true/false}}
  ],
  "faq": [
    {{"question": "Question?", "answer": "Direct answer in first sentence. Additional context."}}
  ],
  "definitions": [
    {{"term": "Technical term", "definition": "Simple explanation"}}
  ],
  "meta_description": "SEO meta description 150-160 chars"
}}

Include 4-5 key takeaways, 5-6 FAQ items, and 2-3 definitions."""

            try:
                seo_response = call_claude(seo_prompt)
                json_match = re.search(r'\{[\s\S]*\}', seo_response)
                if json_match:
                    result['seo_elements'] = json.loads(json_match.group())
            except:
                pass  # Continue without SEO elements if parsing fails

        # Step 4: Assemble final HTML
        final_html = html_content

        # Insert Key Takeaways near the top
        if result['seo_elements'].get('key_takeaways'):
            takeaways = result['seo_elements']['key_takeaways']
            bullets = '\n'.join([f'<li>{t["point"]}</li>' for t in takeaways])
            takeaways_html = f'''
<div style="background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%); border-left: 4px solid #4CAF50; padding: 20px; margin: 20px 0; border-radius: 8px;">
  <h3 style="margin-top: 0; color: #2e7d32;">Key Takeaways</h3>
  <ul style="margin-bottom: 0; line-height: 1.8;">
    {bullets}
  </ul>
</div>
'''
            # Insert after first paragraph
            first_p_end = final_html.find('</p>')
            if first_p_end > 0:
                final_html = final_html[:first_p_end+4] + takeaways_html + final_html[first_p_end+4:]

        # Insert YouTube video in the middle
        if result['videos']:
            video = result['videos'][0]
            video_html = generate_video_embed(video['video_id'], video['title'])

            # Find middle of content
            paragraphs = final_html.split('</p>')
            if len(paragraphs) > 2:
                mid = len(paragraphs) // 2
                paragraphs[mid] = paragraphs[mid] + '</p>' + video_html
                final_html = '</p>'.join(paragraphs[:mid+1]) + '</p>'.join(paragraphs[mid+1:])

        # Add FAQ section at the end
        if result['seo_elements'].get('faq'):
            faq_items = result['seo_elements']['faq']
            faq_html_items = '\n'.join([
                f'''<div style="margin-bottom: 20px; padding-bottom: 20px; border-bottom: 1px solid #eee;">
    <h4 style="color: #1a73e8; margin-bottom: 8px;">Q: {item["question"]}</h4>
    <p style="margin: 0; line-height: 1.7;"><strong>A:</strong> {item["answer"]}</p>
</div>''' for item in faq_items
            ])

            faq_html = f'''
<div style="background: #fff; border: 1px solid #e0e0e0; padding: 25px; margin: 30px 0; border-radius: 10px;">
  <h3 style="margin-top: 0; color: #333;">Frequently Asked Questions</h3>
  {faq_html_items}
</div>
'''
            final_html += faq_html

            # Add FAQ Schema
            faq_schema = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": item["question"],
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": item["answer"]
                        }
                    } for item in faq_items
                ]
            }
            final_html += f'\n<script type="application/ld+json">\n{json.dumps(faq_schema, indent=2)}\n</script>'

        result['html'] = final_html

        return jsonify({
            'success': True,
            'result': result
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================================================================
# SHOPIFY PUBLISHING API ENDPOINT
# ========================================================================

@app.route('/api/publish', methods=['POST'])
def api_publish_to_shopify():
    """
    Publish enriched content to Shopify blog
    """
    data = request.json
    keyword = data.get('keyword', '').strip()
    title = data.get('title', '').strip()
    html_content = data.get('html', '').strip()
    tags = data.get('tags', '')

    if not title or not html_content:
        return jsonify({'error': 'Title and HTML content are required'}), 400

    if not SHOPIFY_STORE or not SHOPIFY_ACCESS_TOKEN or not SHOPIFY_BLOG_ID:
        return jsonify({'error': 'Shopify credentials not configured'}), 500

    try:
        # Generate handle from title
        handle = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:80]
        timestamp = datetime.now().strftime('%m%d-%H%M%S')
        handle = f"{handle}-{timestamp}"

        # Prepare Shopify payload
        payload = {
            "article": {
                "title": title,
                "author": "PetzyMart Team",
                "tags": tags,
                "body_html": html_content,
                "handle": handle,
                "published": False  # Create as draft
            }
        }

        # Upload to Shopify
        response = requests.post(
            f"https://{SHOPIFY_STORE}.myshopify.com/admin/api/2024-01/blogs/{SHOPIFY_BLOG_ID}/articles.json",
            headers={
                "X-Shopify-Access-Token": SHOPIFY_ACCESS_TOKEN,
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=30
        )

        if response.status_code == 201:
            article_data = response.json().get('article', {})

            # Save result to database
            if cloud_db and cloud_db.is_available() and keyword:
                cloud_db.save_blog_result(keyword, {
                    'topic': title,
                    'shopify_blog_id': str(article_data.get('id', '')),
                    'shopify_url': f"https://{SHOPIFY_STORE}.myshopify.com/blogs/news/{handle}",
                    'word_count': len(html_content.split())
                })
                cloud_db.update_keyword_status(keyword, 'published')

            return jsonify({
                'success': True,
                'article_id': article_data.get('id'),
                'handle': article_data.get('handle'),
                'admin_url': f"https://{SHOPIFY_STORE}.myshopify.com/admin/articles/{article_data.get('id')}"
            })
        else:
            return jsonify({
                'error': f'Shopify API error: {response.status_code}',
                'details': response.text
            }), response.status_code

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================================================================
# SETTINGS API ENDPOINT
# ========================================================================

@app.route('/api/settings', methods=['GET', 'POST'])
def api_settings():
    """Get or update API settings"""
    if request.method == 'POST':
        if not cloud_db or not cloud_db.is_available():
            return jsonify({'error': 'Cloud database not available'}), 400

        data = request.json
        success = True

        for key, value in data.items():
            if not cloud_db.save_api_setting(key, value):
                success = False

        return jsonify({'success': success})

    # GET
    if cloud_db and cloud_db.is_available():
        settings = cloud_db.get_all_api_settings()
        return jsonify(settings)

    return jsonify({})


# ========================================================================
# STATS API ENDPOINT
# ========================================================================

@app.route('/api/stats')
def api_stats():
    """Get dashboard statistics"""
    if cloud_db and cloud_db.is_available():
        stats = cloud_db.get_stats()
        # Normalize field names for frontend
        return jsonify({
            'total_keywords': stats.get('total', 0),
            'pending_keywords': stats.get('seed', 0) + stats.get('pending', 0),
            'researched_keywords': stats.get('researched', 0) + stats.get('ready', 0),
            'published_keywords': stats.get('published', 0)
        })
    return jsonify({
        'total_keywords': 0,
        'pending_keywords': 0,
        'researched_keywords': 0,
        'published_keywords': 0
    })


# ========================================================================
# HEALTH CHECK
# ========================================================================

@app.route('/api/health')
def api_health():
    """Health check endpoint"""
    status = {
        'supabase': cloud_db.is_available() if cloud_db else False,
        'anthropic': claude_client is not None,
        'tavily': bool(TAVILY_API_KEY),
        'youtube': bool(YOUTUBE_API_KEY),
        'shopify': bool(SHOPIFY_STORE and SHOPIFY_ACCESS_TOKEN)
    }
    return jsonify(status)


# ========================================================================
# MAIN
# ========================================================================

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    app.run(debug=debug, host='0.0.0.0', port=port)
