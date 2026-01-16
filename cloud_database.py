"""
云数据库适配器 - 用于 Zeabur 部署
支持 Supabase PostgreSQL 数据库
"""

import os
from typing import List, Dict, Optional
from supabase import create_client, Client
from datetime import datetime

class CloudDatabase:
    """云端数据库操作类"""

    def __init__(self):
        """初始化 Supabase 客户端"""
        self.supabase_url = os.getenv('SUPABASE_URL')
        self.supabase_key = os.getenv('SUPABASE_ANON_KEY')

        if not self.supabase_url or not self.supabase_key:
            print("Warning: Supabase credentials not found. Cloud database not available.")
            self.client = None
        else:
            self.client = create_client(self.supabase_url, self.supabase_key)
            print("Cloud database initialized successfully")

    def is_available(self) -> bool:
        """检查数据库是否可用"""
        return self.client is not None

    # ========================================================================
    # KEYWORDS 操作
    # ========================================================================

    def get_all_keywords(self) -> List[Dict]:
        """获取所有关键词"""
        if not self.client:
            return []

        try:
            response = self.client.table('keywords').select('*').execute()
            return response.data if response.data else []
        except Exception as e:
            print(f"Error fetching keywords: {e}")
            return []

    def add_keyword(self, keyword: str, source: str = '01-seed-keywords') -> Dict:
        """添加关键词"""
        if not self.client:
            raise Exception("Cloud database not available")

        try:
            data = {
                'keyword': keyword,
                'status': 'seed',
                'source': source
            }
            response = self.client.table('keywords').insert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            raise Exception(f"Failed to add keyword: {e}")

    def update_keyword_status(self, keyword: str, status: str) -> bool:
        """更新关键词状态"""
        if not self.client:
            return False

        try:
            self.client.table('keywords').update({'status': status}).eq('keyword', keyword).execute()
            return True
        except Exception as e:
            print(f"Error updating keyword status: {e}")
            return False

    # ========================================================================
    # RESEARCH DATA 操作
    # ========================================================================

    def save_research(self, keyword: str, research_data: Dict) -> Dict:
        """保存研究数据"""
        if not self.client:
            raise Exception("Cloud database not available")

        try:
            data = {
                'keyword': keyword,
                'search_intent': research_data.get('search_intent', ''),
                'topic_summary': research_data.get('topic_summary', ''),
                'long_tail_keywords': research_data.get('long_tail_keywords', []),
                'competitor_analysis': research_data.get('competitor_analysis', {}),
                'content_outline': research_data.get('content_outline', {}),
                'estimated_word_count': research_data.get('estimated_word_count', 2000),
                'status': 'completed'
            }
            response = self.client.table('research_data').upsert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            raise Exception(f"Failed to save research: {e}")

    def get_research(self, keyword: str) -> Optional[Dict]:
        """获取研究数据"""
        if not self.client:
            return None

        try:
            response = self.client.table('research_data').select('*').eq('keyword', keyword).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error fetching research: {e}")
            return None

    # ========================================================================
    # CONTENT BRIEFS 操作
    # ========================================================================

    def save_content_brief(self, keyword: str, brief_data: Dict) -> Dict:
        """保存内容简报"""
        if not self.client:
            raise Exception("Cloud database not available")

        try:
            data = {
                'keyword': keyword,
                'topic': brief_data.get('topic', ''),
                'wordcounts': brief_data.get('wordcounts', 2200),
                'specific': brief_data.get('specific', ''),
                'status': 'ready'
            }
            response = self.client.table('content_briefs').upsert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            raise Exception(f"Failed to save content brief: {e}")

    def get_content_brief(self, keyword: str) -> Optional[Dict]:
        """获取内容简报"""
        if not self.client:
            return None

        try:
            response = self.client.table('content_briefs').select('*').eq('keyword', keyword).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error fetching content brief: {e}")
            return None

    # ========================================================================
    # BLOG RESULTS 操作
    # ========================================================================

    def save_blog_result(self, keyword: str, result_data: Dict) -> Dict:
        """保存博客结果"""
        if not self.client:
            raise Exception("Cloud database not available")

        try:
            data = {
                'keyword': keyword,
                'topic': result_data.get('topic', ''),
                'shopify_blog_id': result_data.get('shopify_blog_id', ''),
                'shopify_url': result_data.get('shopify_url', ''),
                'word_count': result_data.get('word_count', 0),
                'status': 'published'
            }
            response = self.client.table('blog_results').upsert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            raise Exception(f"Failed to save blog result: {e}")

    def get_blog_result(self, keyword: str) -> Optional[Dict]:
        """获取博客结果"""
        if not self.client:
            return None

        try:
            response = self.client.table('blog_results').select('*').eq('keyword', keyword).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error fetching blog result: {e}")
            return None

    # ========================================================================
    # API SETTINGS 操作
    # ========================================================================

    def save_api_setting(self, key: str, value: str) -> bool:
        """保存 API 设置"""
        if not self.client:
            return False

        try:
            self.client.table('api_settings').upsert({
                'setting_key': key,
                'setting_value': value
            }).execute()
            return True
        except Exception as e:
            print(f"Error saving API setting: {e}")
            return False

    def get_api_setting(self, key: str) -> Optional[str]:
        """获取 API 设置"""
        if not self.client:
            return None

        try:
            response = self.client.table('api_settings').select('setting_value').eq('setting_key', key).execute()
            if response.data:
                return response.data[0].get('setting_value')
            return None
        except Exception as e:
            print(f"Error fetching API setting: {e}")
            return None

    def get_all_api_settings(self) -> Dict[str, str]:
        """获取所有 API 设置"""
        if not self.client:
            return {}

        try:
            response = self.client.table('api_settings').select('*').execute()
            return {item['setting_key']: item['setting_value'] for item in response.data} if response.data else {}
        except Exception as e:
            print(f"Error fetching API settings: {e}")
            return {}

    # ========================================================================
    # 统计数据
    # ========================================================================

    def get_stats(self) -> Dict:
        """获取统计数据"""
        if not self.client:
            return {
                'total': 0,
                'researched': 0,
                'ready': 0,
                'published': 0
            }

        try:
            keywords = self.get_all_keywords()

            stats = {
                'total': len(keywords),
                'seed': sum(1 for k in keywords if k['status'] == 'seed'),
                'researched': sum(1 for k in keywords if k['status'] in ['research completed', 'completed']),
                'ready': sum(1 for k in keywords if k['status'] in ['ready_for_content', 'ready']),
                'published': sum(1 for k in keywords if k['status'] == 'published')
            }

            return stats
        except Exception as e:
            print(f"Error calculating stats: {e}")
            return {
                'total': 0,
                'researched': 0,
                'ready': 0,
                'published': 0
            }
