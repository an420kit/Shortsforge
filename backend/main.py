import os, uuid, time, sqlite3, threading, subprocess, json
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, HttpUrl

DATA = Path(os.getenv("DATA_DIR", "/data")).resolve()
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "jobs.sqlite3"
API_KEY = os.getenv("APP_API_KEY", "")
app = FastAPI(title="ShortsForge Worker API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def connect():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    return c

with connect() as c:
    c.execute("""CREATE TABLE IF NOT EXISTS jobs (
      id TEXT PRIMARY KEY, url TEXT NOT NULL, status TEXT NOT NULL,
      created INTEGER NOT NULL, clips TEXT NOT NULL DEFAULT '[]',
      error TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '')""")

def auth(key):
    if not API_KEY or key != API_KEY:
        raise HTTPException(401, "Invalid or unconfigured API key")

class JobRequest(BaseModel):
    url: HttpUrl
    clips: int = 3
    clip_seconds: int = 30

def read_job(jid):
    with connect() as c:
        row = c.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone()
    if not row:
        return None
    return {"id": row["id"], "url": row["url"], "status": row["status"],
            "created": row["created"], "clips": json.loads(row["clips"]),
            "error": row["error"], "note": row["note"]}

def update_job(jid, **values):
    if "clips" in values:
        values["clips"] = json.dumps(values["clips"])
    assignments = ", ".join(k + "=?" for k in values)
    with connect() as c:
        c.execute("UPDATE jobs SET " + assignments + " WHERE id=?",
                  list(values.values()) + [jid])

def process_job(jid, url, count, seconds):
    folder = (DATA / jid).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        update_job(jid, status="downloading", note="Downloading source video")
        template = str(folder / "source.%(ext)s")
        subprocess.run(["yt-dlp", "--no-playlist", "-f", "bv*+ba/b",
                        "--merge-output-format", "mp4", "-o", template, url],
                       check=True, timeout=7200, capture_output=True, text=True)
        sources = list(folder.glob("source.*"))
        if not sources:
            raise RuntimeError("Downloaded source file not found")
        source = sources[0]
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                "format=duration", "-of",
                                "default=noprint_wrappers=1:nokey=1", str(source)],
                               check=True, capture_output=True, text=True)
        duration = max(1, int(float(probe.stdout.strip())))
        n = max(1, min(int(count), 20))
        length = max(5, min(int(seconds), 90))
        output = []
        update_job(jid, status="rendering", note="Rendering vertical clips")
        for i in range(n):
            start = max(0, int((duration - length) * (i + 1) / (n + 1)))
            name = "clip_%02d.mp4" % (i + 1)
            target = folder / name
            subprocess.run(["ffmpeg", "-y", "-ss", str(start), "-i", str(source),
                "-t", str(length), "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-movflags", "+faststart", str(target)],
                check=True, timeout=2400, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, text=True)
            output.append({"name": name, "url": "/files/%s/%s" % (jid, name),
                           "start_seconds": start})
        update_job(jid, status="completed", clips=output,
                   note="Evenly sampled clips. AI highlight detection is not enabled.")
    except Exception as exc:
        update_job(jid, status="failed", error=str(exc)[:1500],
                   note="Processing failed")

@app.get("/health")
def health():
    return {"ok": True, "service": "ShortsForge Worker API"}

@app.post("/jobs")
def create_job(body: JobRequest, x_api_key: str = Header(default="")):
    auth(x_api_key)
    jid = uuid.uuid4().hex[:12]
    with connect() as c:
        c.execute("INSERT INTO jobs(id,url,status,created) VALUES(?,?,?,?)",
                  (jid, str(body.url), "queued", int(time.time())))
    threading.Thread(target=process_job,
                     args=(jid, str(body.url), body.clips, body.clip_seconds),
                     daemon=True).start()
    return read_job(jid)

@app.get("/jobs")
def list_jobs(x_api_key: str = Header(default="")):
    auth(x_api_key)
    with connect() as c:
        ids = [r["id"] for r in c.execute(
            "SELECT id FROM jobs ORDER BY created DESC LIMIT 100")]
    return [read_job(jid) for jid in ids]

@app.get("/files/{jid}/{name}")
def get_file(jid: str, name: str):
    target = (DATA / jid / name).resolve()
    if DATA not in target.parents or not target.is_file() or target.suffix != ".mp4":
        raise HTTPException(404, "Clip not found")
    return FileResponse(target, filename=name, media_type="video/mp4")
