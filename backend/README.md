# Study Agent Backend API

## Deployment on Render

1. Fork or push this repo to GitHub
2. Go to [render.com](https://render.com) and connect your GitHub
3. Create a new **Web Service**
4. Select the `backend` directory as root
5. Render will auto-detect Python and use the settings

### Manual Settings (if needed)

- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Plan**: Free tier available

### Environment Variables

- `DATABASE_URL`: SQLite will be used by default (note: free tier resets on deploy)

For persistent data, consider upgrading to use PostgreSQL.
