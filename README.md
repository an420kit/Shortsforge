# ShortsForge

A Google Apps Script dashboard with a Python video-processing worker.

## Current MVP
- Submit YouTube/Twitch URLs from the dashboard.
- Track jobs and clip links.
- Download source videos with yt-dlp (only use videos you own or are authorized to use).
- Render vertical 9:16 MP4 clips with FFmpeg.
- Store job history in SQLite on the VPS and mirror job status to Google Sheets.

## Architecture
Google Apps Script provides the dashboard. A VPS runs the Python worker because Apps Script is not suitable for long-running yt-dlp/FFmpeg jobs.

## Deploy the worker on a Linux VPS

The worker listens on port 8000. The Compose file binds it to localhost only; put it behind HTTPS using Caddy or Nginx before connecting Apps Script.

1. Install Docker Engine and the Docker Compose plugin for your Linux distribution.
2. Clone the repository:
   ```bash
   git clone https://github.com/an420kit/Shortsforge.git
   cd Shortsforge/backend
   ```
3. Create the environment file and generate a strong API key:
   ```bash
   cp .env.example .env
   openssl rand -hex 32
   nano .env
   ```
   Set the generated value after `APP_API_KEY=`. Keep `.env` secret; never commit it to GitHub.
4. Build and start the worker:
   ```bash
   docker compose up -d --build
   docker compose ps
   curl http://127.0.0.1:8000/health
   ```
5. Configure HTTPS on your domain and reverse proxy to `127.0.0.1:8000`. Do not expose port 8000 directly to the public internet.
6. Keep the VPS firewall enabled. Only expose SSH (preferably key-based) and HTTPS.

## Deploy the Google Apps Script dashboard

1. Open https://script.google.com and create a project.
2. Add `Code.gs` and `Index.html` from the repository's `gas/` folder.
3. In Project Settings → Script Properties, set:
   - `API_BASE_URL`: your worker's HTTPS base URL, without a trailing slash
   - `APP_API_KEY`: exactly the same secret used in the VPS `.env`
4. Run `setup` once from the Apps Script editor and approve Google Sheets access.
5. Deploy → New deployment → Web app. Execute as yourself; initially restrict access to yourself.
6. Open the Web App URL and submit a video URL you own or are authorized to use.

## API endpoints
- `GET /health` — health check
- `POST /jobs` — submit a job (requires `X-API-Key`)
- `GET /jobs` — list jobs (requires `X-API-Key`)
- `GET /files/{job_id}/{filename}` — download a generated MP4 clip

## Known MVP limitations
The current worker makes evenly sampled clips; it does not yet detect viral moments using AI. Hindi/English transcription, subtitles, smart face tracking, and automatic Instagram/YouTube publishing are not implemented yet. Postiz integration still needs its API credentials and a verified endpoint/payload for the installed version.

The current file-download endpoint is not separately authenticated, so keep the API behind HTTPS and do not share generated clip URLs publicly. Before opening the service to public users, add per-user authentication, quotas, signed download links, and stronger URL/network restrictions.

Only download, edit, and publish videos you own or have permission to use. Follow YouTube, Twitch, Instagram, and YouTube platform terms.
