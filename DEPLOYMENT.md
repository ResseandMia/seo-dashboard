# SEO Dashboard - 部署指南

## 🚀 部署选项

### 方案 1: Cloudflare Tunnel (推荐 - 免费且安全)

**优点:**
- ✅ 完全免费
- ✅ 访问本地 Obsidian 数据
- ✅ HTTPS 加密
- ✅ 无需修改代码
- ✅ 随时可以在本地运行

**步骤:**

1. **安装 Cloudflare Tunnel**
```bash
# Windows 下载
https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe

# 重命名为 cloudflared.exe 并放到 PATH 中
```

2. **启动本地服务器**
```bash
cd F:\Claude\seo-dashboard
python app.py
```

3. **创建 Tunnel**
```bash
cloudflared tunnel --url http://localhost:5000
```

4. **获取公网 URL**
   - 命令会输出一个类似 `https://xxx-xxx-xxx.trycloudflare.com` 的 URL
   - 这个 URL 可以从任何地方访问你的本地服务

5. **设置为开机启动 (可选)**
   - 创建一个批处理文件 `start-dashboard.bat`:
   ```bat
   @echo off
   cd F:\Claude\seo-dashboard
   start /min python app.py
   cloudflared tunnel --url http://localhost:5000
   ```

---

### 方案 2: Zeabur (云端部署)

**优点:**
- ✅ 自动部署
- ✅ 始终在线
- ✅ 独立域名

**缺点:**
- ❌ 无法访问本地 Obsidian 数据
- ❌ 需要迁移数据到云端

**步骤:**

1. **准备部署文件**
   - 确保所有文件在 `F:\Claude\seo-dashboard` 中

2. **推送到 GitHub**
```bash
cd F:\Claude\seo-dashboard
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/seo-dashboard.git
git push -u origin main
```

3. **在 Zeabur 部署**
   - 访问 [zeabur.com](https://zeabur.com)
   - 点击 "New Project"
   - 选择 "Deploy from GitHub"
   - 选择你的仓库
   - Zeabur 会自动检测 Flask 并部署

4. **配置环境变量**
   在 Zeabur 控制台添加:
   ```
   PORT=8080
   FLASK_ENV=production
   ```

**注意:** 云端部署无法访问本地 Obsidian，需要修改代码使用云端数据库。

---

### 方案 3: 虚拟机 VPS

**优点:**
- ✅ 完全控制
- ✅ 可以访问数据
- ✅ 24/7 在线

**推荐提供商:**
- [DigitalOcean](https://www.digitalocean.com) - $6/月
- [Linode](https://www.linode.com) - $5/月
- [Vultr](https://www.vultr.com) - $5/月

**基本步骤:**

1. **创建 VPS**
   - 选择: Ubuntu 22.04
   - 规格: 1GB RAM, 1 CPU (最小配置)

2. **连接到 VPS**
```bash
ssh root@your-vps-ip
```

3. **安装依赖**
```bash
apt update
apt install -y python3-pip python3-venv nginx git
```

4. **上传代码**
```bash
git clone https://github.com/YOUR_USERNAME/seo-dashboard.git
cd seo-dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

5. **配置 systemd 服务**
```bash
nano /etc/systemd/system/seo-dashboard.service
```

内容:
```ini
[Unit]
Description=SEO Dashboard Flask App
After=network.target

[Service]
User=root
WorkingDirectory=/root/seo-dashboard
ExecStart=/root/seo-dashboard/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

6. **启动服务**
```bash
systemctl start seo-dashboard
systemctl enable seo-dashboard
```

---

### 方案 4: 本地网络访问 (最简单)

如果你只需要在家里/办公室访问：

1. **获取本地 IP**
```bash
ipconfig
# 查找 "IPv4 地址" 例如: 192.168.1.100
```

2. **访问 dashboard**
```
http://192.168.1.100:5000
```

3. **保持服务器运行**
   - 不要关闭命令行窗口
   - 或者使用 `nohup` 在后台运行

---

## 📋 部署前检查清单

### 必需文件
- [x] `app.py` - Flask 应用
- [x] `requirements.txt` - Python 依赖
- [x] `templates/` - HTML 模板
  - [x] `index.html`
  - [x] `keywords.html`
  - [x] `settings.html`
  - [x] `workflow.html` (可选)
  - [x] `assets.html` (可选)

### 配置检查
- [x] OpenRouter API Key 已配置
- [x] Tavily API Key 已配置
- [x] Obsidian Vault 路径正确
- [x] 端口 5000 未被占用

### 测试检查
- [x] `http://localhost:5000` 可以访问
- [x] `/api/keywords` 返回数据
- [x] 可以添加关键词
- [x] 可以运行研究

---

## 🔧 生产环境优化

### 1. 使用 Gunicorn (推荐)

**安装:**
```bash
pip install gunicorn
```

**运行:**
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### 2. 配置 Nginx 反向代理

**创建配置:**
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 3. 环境变量

创建 `.env` 文件:
```bash
FLASK_ENV=production
SECRET_KEY=your-secret-key
OBSIDIAN_VAULT_PATH=d:/Users/Administrator/Documents/Obsidian Vault/SEO
```

---

## 🌐 自定义域名

### 使用 Cloudflare Tunnel + 自定义域名

1. **在 Cloudflare 添加域名**
   - 登录 [Cloudflare Dashboard](https://dash.cloudflare.com)
   - 添加你的域名

2. **创建 Tunnel**
```bash
cloudflared tunnel create seo-dashboard
```

3. **配置路由**
```bash
cloudflared tunnel route dns seo-dashboard your-domain.com
```

4. **运行 Tunnel**
```bash
cloudflared tunnel run seo-dashboard
```

---

## 📊 监控和日志

### 查看日志
```bash
# 使用 systemd (VPS)
journalctl -u seo-dashboard -f

# 本地运行
# 日志直接输出到终端
```

### 监控服务状态
```bash
systemctl status seo-dashboard
```

---

## 🔒 安全建议

1. **添加密码保护**
   - 使用 Flask-HTTPAuth
   - 或者配置 Nginx 基本认证

2. **使用 HTTPS**
   - Cloudflare Tunnel 自动提供 HTTPS
   - 或者使用 Let's Encrypt

3. **限制访问**
   - 配置防火墙规则
   - 使用 VPN

---

## 🎯 推荐方案总结

| 场景 | 推荐方案 | 成本 | 难度 |
|------|---------|------|------|
| 个人使用，随时随地访问 | Cloudflare Tunnel | 免费 | 简单 |
| 团队协作，需要 24/7 在线 | VPS (DigitalOcean) | $5/月 | 中等 |
| 演示给客户看 | Zeabur | 免费额度 | 简单 |
| 仅本地使用 | 本地网络访问 | 免费 | 最简单 |

---

## 快速开始

### 最简单的方式 (现在就用):

1. **保持当前窗口运行**
   ```bash
   cd F:\Claude\seo-dashboard
   python app.py
   ```

2. **打开新终端，启动 Cloudflare Tunnel**
   ```bash
   cloudflared tunnel --url http://localhost:5000
   ```

3. **使用生成的 URL**
   - 复制输出的 URL (例如 `https://abc123.trycloudflare.com`)
   - 分享给任何人，他们都可以访问你的 Dashboard

就这么简单！🎉
