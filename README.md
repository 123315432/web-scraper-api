# Web Scraper API

A production-ready async web scraping service with a REST API. Submit scrape jobs, get results via polling — no blocking, no timeouts.

## Features
- **Async job queue**: Submit jobs and poll for results
- **Flexible selectors**: Define multiple CSS selectors per job
- **SQLite job store**: Full job history with timestamps
- **FastAPI**: Auto-generated Swagger docs at `/docs`
- **Background tasks**: Non-blocking scraping via FastAPI background tasks

## Setup

```bash
pip install -r requirements.txt
python main.py
```

API docs available at: `http://localhost:8000/docs`

## Usage

**Submit a job:**
```bash
curl -X POST http://localhost:8000/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://news.ycombinator.com",
    "selectors": {
      "titles": ".titleline > a",
      "scores": ".score"
    }
  }'
```

**Poll for result:**
```bash
curl http://localhost:8000/jobs/{job_id}
```

## Tech Stack
- `FastAPI` — REST API framework
- `requests` + `BeautifulSoup4` — HTTP & HTML parsing
- `sqlite3` — job persistence
- `uvicorn` — ASGI server
