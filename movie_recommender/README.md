# 🎬 CineMatch AI — Movie Recommendation System

A full-stack ML-powered movie recommender using the TMDB 5000 dataset, with user authentication and history dashboard.

---

## 📁 Project Structure

```
movie_recommender/
├── app.py                  # Flask backend (routes, ML, auth — Vercel-ready)
├── wsgi.py                 # Vercel WSGI entry point
├── vercel.json             # Vercel deployment config
├── requirements.txt
├── model/
│   ├── movies_df.pkl       # Cleaned movie dataframe (2.2 MB)
│   └── cosine_sim.pkl      # TF-IDF cosine similarity matrix (~44 MB, float16)
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   └── dashboard.html
└── static/
    ├── css/style.css
    └── js/main.js
```

---

## 🚀 Run Locally

```bash
pip install -r requirements.txt
python app.py
# Open: http://localhost:5000
```

---

## ☁️ Deploy to Vercel (Step-by-Step)

### Step 1 — Get a free PostgreSQL database (Neon recommended)
1. Go to https://neon.tech → Sign up free
2. Create a new project → copy the **Connection String** (starts with `postgresql://...`)

### Step 2 — Push code to GitHub
```bash
git init
git add .
git commit -m "CineMatch AI"
git remote add origin https://github.com/YOUR_USERNAME/cinematch-ai.git
git push -u origin main
```

### Step 3 — Deploy on Vercel
1. Go to https://vercel.com → Import your GitHub repo
2. Framework Preset: **Other**
3. Add Environment Variables:
   - `DATABASE_URL` → paste your Neon connection string
   - `SECRET_KEY` → any random string (e.g. `my_super_secret_xyz_2024`)
4. Click **Deploy**

> ✅ That's it! Vercel auto-detects `vercel.json` and deploys Flask.

---

## ⚠️ Important Notes for Vercel

| Issue | Solution Applied |
|-------|-----------------|
| SQLite read-only filesystem | Auto-switches to PostgreSQL via `DATABASE_URL` env var |
| 176MB pkl file too large | Compressed cosine_sim to float16 → ~44MB |
| No persistent `/tmp` | History saved to PostgreSQL, not local disk |
| Cold start speed | Model loaded lazily and cached in memory |

---

## 🤖 ML Approach

| Step | Details |
|------|---------|
| **EDA & Cleaning** | Dropped null overviews, filled runtime/date nulls, parsed JSON fields |
| **Feature Engineering** | Combined overview + genres + keywords + cast + director into `tags` |
| **Vectorization** | TF-IDF (5000 features, English stopwords removed) |
| **Similarity** | Cosine similarity on 4800×4800 matrix (float16 compressed) |
| **Recommendation** | Top-10 most similar movies sorted by score |

---

## 👤 User Features

- ✅ **Sign Up / Login** — SHA-256 hashed passwords, Flask session
- ✅ **Dashboard** — full search history (query → top 5 recommendations)
- ✅ **Autocomplete** — live title suggestions as you type
- ✅ **History saved** — PostgreSQL on Vercel, SQLite locally

