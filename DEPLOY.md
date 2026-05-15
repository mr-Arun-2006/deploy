# MarketDx — Deployment Guide

## Prerequisites
- Docker Desktop (Windows/Mac) or Docker Engine + Compose (Linux)
- Port 80 and 5432 free on your machine

---

## Step 1 — Clone / Extract
```bash
unzip marketdx-prod.zip
cd market-diagnosis
```

## Step 2 — Configure Environment
```bash
cp .env.example .env
```
Edit `.env` to change passwords if deploying to a server (recommended).

## Step 3 — Build & Launch
```bash
docker compose up --build -d
```
First build takes ~3–5 minutes (downloads Python + Node images, installs deps).

## Step 4 — Access
| URL | Purpose |
|-----|---------|
| http://localhost | Main application |
| http://localhost/docs | FastAPI Swagger UI |
| http://localhost:8000/api/health | Backend health check |

## Step 5 — Default Login
- **Email:** admin@marketdx.com  
- **Password:** Admin@123

---

## Useful Commands

```bash
# View logs
docker compose logs -f backend

# Stop everything
docker compose down

# Stop and remove data
docker compose down -v

# Rebuild after code changes
docker compose up --build -d

# Access DB directly
docker exec -it marketdx_db psql -U marketdx_user -d marketdx
```

---

## Production Checklist
- [ ] Change `SECRET_KEY` in `.env` to a random 64-char string
- [ ] Change all default passwords
- [ ] Set `APP_ENV=production`
- [ ] Configure a reverse proxy (Nginx/Traefik) with HTTPS
- [ ] Set `CORS_ORIGINS` to your actual domain
