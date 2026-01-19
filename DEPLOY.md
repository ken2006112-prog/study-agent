# Study Agent - Cloud Deployment Guide

## 快速部署步驟

### Step 1: 準備 GitHub Repository

```bash
cd /Users/ken/.gemini/antigravity/scratch/study-agent
git init
git add .
git commit -m "Initial commit - Study Agent Phase 1.5"
```

然後推送到 GitHub（需先在 GitHub 建立空 repo）:
```bash
git remote add origin https://github.com/YOUR_USERNAME/study-agent.git
git push -u origin main
```

---

### Step 2: 部署後端 (Render)

1. 前往 [render.com](https://render.com) 並用 GitHub 登入
2. 點擊 **New** → **Web Service**
3. 連接你的 `study-agent` repo
4. 設定:
   - **Name**: `study-agent-api`
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. 點擊 **Create Web Service**
6. 等待部署完成，記下 URL（例如 `https://study-agent-api.onrender.com`）

---

### Step 3: 部署前端 (Vercel)

1. 前往 [vercel.com](https://vercel.com) 並用 GitHub 登入
2. 點擊 **Add New** → **Project**
3. 選擇你的 `study-agent` repo
4. 設定:
   - **Root Directory**: `frontend`
   - **Framework Preset**: Next.js
5. 在 **Environment Variables** 加入:
   - `NEXT_PUBLIC_API_URL` = `https://study-agent-api.onrender.com`（你的 Render URL）
6. 點擊 **Deploy**

---

## 完成！

部署完成後，你會得到:
- ✅ 前端 URL: `https://your-app.vercel.app`
- ✅ 後端 URL: `https://study-agent-api.onrender.com`

> ⚠️ 注意：Render 免費方案會在 15 分鐘無活動後休眠，首次訪問可能需要 30-60 秒喚醒。
