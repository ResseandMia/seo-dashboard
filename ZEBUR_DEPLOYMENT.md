# 🚀 SEO Dashboard - Zeabur 云端部署完整指南

## 📋 部署前准备

### 1. 创建 Supabase 云端数据库

**为什么需要 Supabase?**
- 本地 Obsidian 无法在云端访问
- Supabase 提供免费的 PostgreSQL 数据库
- 提供 RESTful API，易于集成
- 500MB 免费存储，足够使用

**步骤:**

1. **注册 Supabase**
   - 访问 [supabase.com](https://supabase.com)
   - 点击 "Start your project"
   - 使用 GitHub 账号登录（推荐）

2. **创建新项目**
   - 项目名称: `seo-dashboard`
   - 数据库密码: 设置一个强密码并保存
   - 区域: 选择离你最近的区域（例如 Northeast Asia (Singapore)）

3. **创建数据表**

   在 Supabase Dashboard → SQL Editor 中运行以下 SQL：

```sql
-- Keywords 表
CREATE TABLE keywords (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'seed',
    source TEXT NOT NULL DEFAULT '01-seed-keywords',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Research Data 表
CREATE TABLE research_data (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    search_intent TEXT,
    topic_summary TEXT,
    long_tail_keywords JSONB,
    competitor_analysis JSONB,
    content_outline JSONB,
    estimated_word_count INTEGER,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Content Briefs 表
CREATE TABLE content_briefs (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    topic TEXT,
    wordcounts INTEGER,
    specific TEXT,
    status TEXT DEFAULT 'draft',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Blog Results 表
CREATE TABLE blog_results (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    topic TEXT,
    shopify_blog_id TEXT,
    shopify_url TEXT,
    word_count INTEGER,
    status TEXT DEFAULT 'published',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 创建索引
CREATE INDEX idx_keywords_status ON keywords(status);
CREATE INDEX idx_keywords_source ON keywords(source);
CREATE INDEX idx_research_keyword ON research_data(keyword);
CREATE INDEX idx_briefs_keyword ON content_briefs(keyword);
CREATE INDEX idx_results_keyword ON blog_results(keyword);

-- API Settings 表 (用于保存用户配置的 API Keys)
CREATE TABLE api_settings (
    id SERIAL PRIMARY KEY,
    setting_key TEXT NOT NULL UNIQUE,
    setting_value TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

4. **获取 API 凭证**
   - 在 Supabase Dashboard → Settings → API
   - 复制以下两个值:
     - `Project URL` (例如: `https://xxxxx.supabase.co`)
     - `anon public` key (以 `eyJ...` 开头)

---

### 2. 准备代码仓库

#### 方法 A: 命令行（推荐）

1. **创建 GitHub 仓库**
   - 访问 [GitHub.com](https://github.com)
   - 点击 "New repository"
   - 仓库名称: `seo-dashboard`
   - 设置为 Public
   - 不要初始化 README

2. **上传代码**
```bash
cd F:\Claude\seo-dashboard
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/seo-dashboard.git
git branch -M main
git push -u origin main
```

---

### 3. 在 Zeabur 部署

1. **访问 [zeabur.com](https://zeabur.com)**
   - 使用 GitHub 账号登录

2. **创建新项目**
   - 点击 "New Project"
   - 选择 "Deploy from GitHub"
   - 选择 `seo-dashboard` 仓库

3. **配置环境变量**

在 Zeabur 添加：
```bash
DATABASE_TYPE=cloud
SUPABASE_URL=your_project_url
SUPABASE_ANON_KEY=your_anon_key
FLASK_ENV=production
PORT=8080
```

4. **启动部署**
   - 点击 "Deploy"
   - 等待 2-3 分钟
   - 获得公网 URL

---

## 🎯 部署后使用

- 访问你的 Zeabur URL
- 数据自动保存到 Supabase
- 从任何设备访问

---

## 💰 成本

- Zeabur: $5 免费额度/月
- Supabase: 免费额度充足
- **总成本: 完全免费！**
