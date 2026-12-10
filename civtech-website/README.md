# Civtech Multiservices Company Website

Modern, lightweight corporate website built with Python FastAPI, HTML5,
Tailwind CSS, and vanilla JavaScript.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload
```

Open http://127.0.0.1:8000

## Production settings

On Vercel the site runs in production mode automatically and HTTPS is
forced by Vercel itself, so no environment variables are needed just to
go live. The one value to add is:

- `SMTP_PASSWORD` set to a Gmail App Password for civtechmultiservicescompany@gmail.com so contact inquiries are emailed (host, port, user, and recipient already default to the company Gmail account; see `.env.example` for the App Password steps). Without it, the production contact form returns a clear WhatsApp fallback instead of silently dropping inquiries.

Recommended, but not required for the site to run: `SECRET_KEY` set to a
long random secret. On a non-Vercel server, also set
`ENVIRONMENT=production` and `FORCE_HTTPS=true` when HTTPS is active.

In production mode, Swagger/OpenAPI docs are disabled. Security headers,
CSRF verification, honeypot anti-spam, input sanitization, and IP rate
limiting are enabled in `main.py`.

## Deploy on Vercel

1. Push this project to a Git repository.
2. Import the repository in Vercel.
3. Add the production environment variables above in Vercel project settings.
4. Deploy. `vercel.json` and `api/index.py` expose the FastAPI app.

Note: Vercel's filesystem is ephemeral, so configure SMTP for reliable
contact-form delivery in production.

## Project structure

```text
main.py
templates/index.html
static/css/style.css
static/js/cursor.js
static/js/main.js
static/images/ceo-muhammad-shoaib-yasin.jpg
requirements.txt
.env.example
api/index.py
vercel.json
```
