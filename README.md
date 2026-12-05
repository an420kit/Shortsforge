# ShortsForge

A Google Apps Script dashboard with a Python video-processing worker.

## Included
- Submit YouTube/Twitch URLs from one dashboard.
- Track jobs and clip links.
- Download permitted source videos with yt-dlp.
- Render vertical 9:16 clips with FFmpeg.
- Log job history in a Google Sheet.

## Architecture
Google Apps Script is the online dashboard. A VPS runs the Python worker because Apps Script is not suitable for long-running yt-dlp/FFmpeg jobs.

## Deploy the worker on a Linux VPS

The worker listens on localhost port 8000. Put it behind HTTPS (for example, Caddy or Nginx) before connecting Apps Script.

1. Install Docker Engine and the Docker Compose plugin on the VPS.
2. Clone this repository and enter its folder:
   ```bash
   git clone https://github.com/an420kit/Shortsforge.git
   cd Shortsforge
   ```
3. Create the environment file and a strong API key:
   ```bash
   cp .env.example .env
   openssl rand -hex 32
   nano .env
   ```
   Paste the generated value after `APP_API_KEY=`. Keep this secret; do not commit `.env` to GitHub.
4. Build and start the worker:
   ```bash
   docker compose up -d --build
   docker compose ps
   curl http://127.0.0.1:8000/health
   ```
5. Configure HTTPS on your domain and reverse proxy it to `127.0.0.1:8000`. Do not expose port 8000 directly to the public internet.
6. Your public API base URL will be the HTTPS origin, for example `https://api.your-domain.example` (without a trailing slash).

## Deploy the Google Apps Script dashboard

1. Open https://script.google.com and create a project.
2. Add `Code.gs` and `Index.html` from the `gas/` folder.
3. In Project Settings → Script Properties, set:
   - `API_BASE_URL`: your worker's HTTPS base URL
   - `APP_API_KEY`: exactly the same secret used in the VPS `.env`
4. Run `setup` once from the Apps Script editor and approve Google Sheets access.
5. Deploy → New deployment → Web app. Execute as yourself; initially restrict access to yourself.
6. Open the Web App URL and submit a video URL you own or are authorized to use.

## API endpoints
- `GET /health` — health check
- `POST /jobs` — submit a job (requires `X-API-Key`)
- `GET /jobs` — list jobs (requires `X-API-Key`)
- `GET /files/{job_id}/{filename}` — download a generated MP4 clip

## Current limitations
This MVP makes evenly sampled clips; it does not yet detect viral moments using AI. Hindi/English transcription, subtitles, smart face tracking, and automatic Postiz publishing are not enabled yet. Postiz API routes/payloads must be validated against your installed version before publishing is activated.

Only download, edit, and publish videos you own or have permission to use. Follow YouTube, Twitch, and destination-platform terms.
