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

## Deploy the worker
1. Copy the `backend` folder to a Linux VPS with Docker.
2. Run `cp .env.example .env`.
3. Set a long random `APP_API_KEY` in `.env`.
4. Run `docker compose up -d --build`.
5. Put the API behind HTTPS and verify `/health`.

## Deploy the Google Apps Script dashboard
1. Create a project at https://script.google.com.
2. Add `Code.gs` and `Index.html` from `gas/`.
3. In Project Settings → Script Properties, set:
   - `API_BASE_URL`: your worker's HTTPS base URL
   - `APP_API_KEY`: the same secret used by the worker
4. Run `setup` once and approve Google Sheets access.
5. Deploy as a Web App (initially restrict access to yourself).

## Current limitations
This MVP makes evenly sampled clips; it does not yet detect viral moments using AI. Hindi/English transcription, subtitles, smart face tracking, and automatic Postiz publishing are not enabled yet. Postiz API routes/payloads must be validated against your installed version before publishing is activated.

Only download, edit, and publish videos you own or have permission to use. Follow YouTube, Twitch, and destination-platform terms.
