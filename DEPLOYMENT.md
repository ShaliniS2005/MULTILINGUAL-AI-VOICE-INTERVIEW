# Deployment Guide — Get Your Official Public URL (Vercel + Render + MongoDB Atlas)

## 1. Push Clean Code to GitHub
This repository's `clean-main` branch is already prepared without `node_modules`, `venv`, or `.env`.
Run inside the project root:
```powershell
git push -u origin clean-main
```

## 2. Create Free MongoDB Atlas Database
1. Sign in at https://www.mongodb.com/atlas and create a free **M0** cluster.
2. In **Database Access**, create a username and password.
3. In **Network Access**, add `0.0.0.0/0` so Render can connect.
4. Click **Connect → Drivers** and copy your `mongodb+srv://...` URI.

## 3. Deploy Backend on Render (Free)
1. Sign in at https://render.com with GitHub → **New + → Web Service** (or **Blueprint** using `render.yaml`).
2. Select your repo `ShaliniS2005/MULTILINGUAL-AI-VOICE-INTERVIEW` and branch `clean-main`.
3. Set **Root Directory** = `backend`, **Build Command** = `pip install -r requirements.txt`, **Start Command** = `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
4. Add Environment Variables:
   - `MONGODB_URI`: your MongoDB Atlas `mongodb+srv://...` URI
   - `MONGODB_DB_NAME`: `multilingual_voice_interview`
   - `JWT_SECRET`: any long random string
   - `CORS_ORIGINS`: your Vercel URL (e.g. `https://voxhire-ai.vercel.app`)
   - Optional: `GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENAI_API_KEY`
5. Copy your live Render URL (e.g. `https://voxhire-ai-backend.onrender.com`).

## 4. Deploy Frontend on Vercel (Free)
1. Sign in at https://vercel.com with GitHub → **Add New → Project** → import `MULTILINGUAL-AI-VOICE-INTERVIEW` (branch `clean-main`).
2. Set **Root Directory** = `frontend` (Framework: **Vite**). `frontend/vercel.json` is already included for React Router SPA routing.
3. Add Environment Variable:
   - `VITE_API_URL`: your Render URL (e.g. `https://voxhire-ai-backend.onrender.com`)
4. Click **Deploy** to get your official public `https://...vercel.app` link!
5. Update `CORS_ORIGINS` on Render to match your exact `https://...vercel.app` link.
