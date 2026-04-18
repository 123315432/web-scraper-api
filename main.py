"""
Universal Web Scraper with REST API
Scrape any URL and expose results via a local FastAPI endpoint.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, HttpUrl
import requests
from bs4 import BeautifulSoup
import sqlite3
import uuid
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Web Scraper API", version="1.0.0")
DB = "jobs.db"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    )
}


def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            url TEXT,
            status TEXT DEFAULT 'pending',
            result TEXT,
            created_at TEXT,
            finished_at TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


class ScrapeRequest(BaseModel):
    url: HttpUrl
    selectors: dict[str, str]  # {"field_name": "css_selector"}
    wait_seconds: int = 0


class ScrapeJob(BaseModel):
    job_id: str
    status: str
    url: str


def do_scrape(job_id: str, url: str, selectors: dict):
    import time
    conn = sqlite3.connect(DB)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        result = {}
        for field, selector in selectors.items():
            elements = soup.select(selector)
            result[field] = [el.get_text(strip=True) for el in elements]

        conn.execute(
            "UPDATE jobs SET status='done', result=?, finished_at=? WHERE job_id=?",
            (str(result), datetime.utcnow().isoformat(), job_id)
        )
    except Exception as e:
        conn.execute(
            "UPDATE jobs SET status='error', result=?, finished_at=? WHERE job_id=?",
            (str(e), datetime.utcnow().isoformat(), job_id)
        )
    finally:
        conn.commit()
        conn.close()


@app.post("/scrape", response_model=ScrapeJob, summary="Submit a scrape job")
async def submit_scrape(req: ScrapeRequest, bg: BackgroundTasks):
    job_id = str(uuid.uuid4())
    url = str(req.url)
    conn = sqlite3.connect(DB)
    conn.execute(
        "INSERT INTO jobs (job_id, url, status, created_at) VALUES (?,?,?,?)",
        (job_id, url, "pending", datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()
    bg.add_task(do_scrape, job_id, url, req.selectors)
    return ScrapeJob(job_id=job_id, status="pending", url=url)


@app.get("/jobs/{job_id}", summary="Get job result")
async def get_job(job_id: str):
    conn = sqlite3.connect(DB)
    row = conn.execute(
        "SELECT job_id, url, status, result, created_at, finished_at FROM jobs WHERE job_id=?",
        (job_id,)
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": row[0], "url": row[1], "status": row[2],
        "result": row[3], "created_at": row[4], "finished_at": row[5]
    }


@app.get("/jobs", summary="List all jobs")
async def list_jobs(limit: int = 20):
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        "SELECT job_id, url, status, created_at FROM jobs ORDER BY created_at DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [{"job_id": r[0], "url": r[1], "status": r[2], "created_at": r[3]} for r in rows]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
