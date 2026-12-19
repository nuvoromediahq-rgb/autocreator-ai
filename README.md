# AutoCreator AI 🤖

Open-source AI social-media automation for **YouTube + Instagram only**.
Budget: **₹0** — Python/FastAPI + SQLite + FFmpeg + edge-tts + GitHub Actions, all free/open-source.

Pipeline: Research → Script → Video → Hindi/English Voice → Subtitles → Thumbnail → Schedule → Publish → Analytics.

## ▶ Preview the website locally (exact commands)
```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# FFmpeg must be installed:  Ubuntu: sudo apt install ffmpeg fonts-noto-core
uvicorn backend.app:app --host 0.0.0.0 --port 8000
```
Then open http://localhost:8000 in your browser — dashboard with all 17 sections works immediately
(research, scripts, voice, subtitles, thumbnails, video rendering, scheduling).
Publishing needs your own OAuth apps (below) — until then posts stay **queued**, never faked.

## What works free, honestly
| Feature | Status |
|---|---|
| Research (Google Trends RSS + Wikipedia) | ✅ free, no key, dedupe + source links |
| Script generator | ✅ local templates (Hindi/English). Not a big LLM — add your own key later if you want |
| Video render 9:16 / 16:9 | ✅ FFmpeg + animated scene cards (not AI text-to-video; that needs GPU/paid APIs) |
| Voice Hindi/English | ✅ edge-tts (free). Needs internet; falls back to silence + logs the failure |
| Subtitles .srt + burn-in | ✅ generated from script timing |
| Background music | ✅ generated royalty-free ambient tone, or your uploaded file |
| Thumbnail | ✅ Pillow, 1280×720 / 1080×1920 |
| YouTube publishing | ⚠ needs YOUR Google OAuth app (free, steps below). Unverified apps upload as **private** until Google verifies your app |
| Instagram publishing | ⚠ needs YOUR Meta app + Professional account + **App Review** for public use; video must be at a public HTTPS URL |
| Analytics | Local counts now; real views/likes need the connected account APIs |

## Step 1 — New GitHub repo
1. github.com → **+** (top right) → **New repository** → name `autocreator-ai` → **Create**.
2. Upload this whole folder (GitHub web: **uploading an existing file**, drag all files —
   include the hidden `.github` folder; or use git: `git init && git add . && git commit -m init && git branch -M main && git remote add origin <repo-url> && git push -u origin main`).
3. Repo → **Settings → Secrets and variables → Actions → New repository secret** — add
   `FERNET_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `INSTAGRAM_CLIENT_ID`,
   `INSTAGRAM_CLIENT_SECRET`, `PUBLIC_VIDEO_BASE_URL` (values from steps below).
   **Never commit secrets to code** — `.gitignore` already blocks `.env`, DBs and tokens.

## Step 2 — Google Cloud OAuth for YouTube (your brand-new channel)
1. console.cloud.google.com → create a **new project** (e.g. `autocreator-ai`).
2. **APIs & Services → Library** → search **YouTube Data API v3** → **Enable**.
3. **APIs & Services → OAuth consent screen** → External → fill app name/email → save.
   Add your new channel's Google account under **Test users** (works immediately for test users;
   public use needs Google verification).
4. **APIs & Services → Credentials → Create credentials → OAuth client ID → Web application**.
5. Authorized redirect URI: `https://YOUR-SITE/api/oauth/youtube/callback`
   (local test: `http://localhost:8000/api/oauth/youtube/callback`).
6. Copy Client ID + Secret into env vars / GitHub Secrets. Set `APP_BASE_URL=https://YOUR-SITE`.
7. In the dashboard → **Account Connections → Connect new account** — Google always shows the
   **account picker** (`prompt=select_account consent`), so you choose the brand-new account.
   Old accounts/tokens are never reused; Disconnect revokes + deletes tokens.

## Step 3 — Meta app for Instagram (your brand-new Professional account)
1. Make the new Instagram account **Professional** (Instagram app → Settings → Account type → Business/Creator).
2. Open the **Meta for Developers** portal → **My Apps → Create App** → use case **Other** → type **Business**.
3. In the app dashboard add the **Instagram** product → **API setup with Instagram login**.
4. Add redirect URI: `https://YOUR-SITE/api/oauth/instagram/callback`.
5. Copy the **Instagram App ID + App Secret** into `INSTAGRAM_CLIENT_ID/SECRET`.
6. Add your new Instagram account as a **tester** (App roles → Instagram testers), accept the invite
   in Instagram → Settings → Apps and websites → Tester invites.
7. Dashboard → **Account Connections → Connect new account** (re-authentication is forced, so you
   pick the new account). Set `PUBLIC_VIDEO_BASE_URL=https://YOUR-SITE` — Instagram's API fetches
   the video from a public URL.
8. **Honest limit:** publishing for accounts other than your own testers needs **Meta App Review**
   for `instagram_business_content_publish`. Your own tester account works without review.

## Step 4 — Deploy free (pick one)
- **Render free** (`render.yaml` included): render.com → New → Blueprint → pick repo → set env vars.
  Limits: sleeps after ~15 min idle (first visit slow, scheduler pauses), ephemeral disk
  (SQLite + videos lost on redeploy — re-render/reconnect after).
- **Railway / Fly.io / Koyeb free tiers**: deploy the `Dockerfile`; check current free limits —
  they change often and usually need no card for trial credits only.
- **Your own PC / a cheap VPS**: `docker build -t autocreator . && docker run -p 8000:8000 --env-file .env autocreator`.
- **Vercel/Netlify: not suitable** — serverless functions time out and have no FFmpeg/long renders.

## What runs when your phone/laptop is OFF?
- **Hosted server (Render etc.)**: scheduler, daily research, publishing queue keep running
  (Render free sleeps when idle — a free uptime pinger can wake it, within their terms).
- **GitHub Actions**: daily research + manual video renders run in the cloud
  (`.github/workflows/`). Limits: public repos get free minutes, private repos ~2,000 min/month;
  cron can be delayed under load; scheduled workflows in forks are disabled after 60 days of
  repo inactivity. Actions runners are stateless — they don't share your dashboard's DB/videos
  unless you restore artifacts, so publishing is best done from the hosted server.
- **Local laptop**: everything stops when it sleeps/shuts down.

## Security
Official OAuth only · no social passwords stored · tokens encrypted with Fernet
(`FERNET_KEY` env; generate: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)
· secrets only in env/GitHub Secrets · disconnect deletes tokens (+ Google revoke).

## Project structure
```
backend/   app.py (API) · db.py (SQLite) · research.py · script_gen.py · video.py (FFmpeg)
           oauth.py · publish.py (queue, retries, dedupe) · scheduler.py · crypto_util.py
frontend/  index.html · styles.css · app.js   (no build step, mobile + dark/light)
.github/workflows/  daily-research.yml · video-processing.yml · publish.yml
Dockerfile · render.yaml · requirements.txt · .env.example
```

## Autopilot (AI social media manager)
- Automation Settings page: daily autopilot toggle, publish time (IST), niche,
  language, YouTube privacy, auto comment replies, "Run autopilot now".
- Daily flow: research -> fresh idea (never repeats) -> script -> 720p render ->
  SEO title/description/tags/hashtags -> publish queue. Comment replies every 30 min.
- YouTube scope now includes youtube.force-ssl (comment replies): reconnect the
  channel once after upgrading. Access tokens auto-refresh.
- Public uploads stay private until Google completes a YouTube API audit of your app.
- Set MONGODB_URI (free MongoDB Atlas) on the host so connected accounts, settings
  and autopilot state survive restarts/redeploys on ephemeral free hosting.
  Database name defaults to `autocreator` (override with MONGODB_DB).
