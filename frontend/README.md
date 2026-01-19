# Study Agent Frontend

## Deployment on Vercel

1. Push this repo to GitHub
2. Go to [vercel.com](https://vercel.com) and import your project
3. Set the **Root Directory** to `frontend`
4. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL`: Your Render backend URL (e.g., `https://study-agent-api.onrender.com`)
5. Deploy!

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | `https://study-agent-api.onrender.com` |
