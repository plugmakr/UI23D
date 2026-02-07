# PlugMakr 3D SaaS

> Transform UI images into production-ready 3D product device models

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- Blender 4.0+ (for geometry generation and rendering)
- Redis (for job queue)

### Development Setup

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -e ".[dev]"
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Redis (Docker)
docker run -d -p 6379:6379 redis:alpine

# Worker
cd backend
celery -A app.workers.celery_app worker --loglevel=info
```

### Generate a Model (CLI)

```bash
blender --background --python blender/scripts/generate.py -- \
  --spec path/to/device_spec.json \
  --ui-texture path/to/ui.png \
  --output-dir ./output
```

## Architecture

```
frontend/     - Next.js web application
backend/      - FastAPI service + job queue
blender/      - Parametric geometry engine
shared/       - Common schemas
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload UI image |
| GET | `/api/job/{id}` | Get job status |
| POST | `/api/job/{id}/spec` | Update DeviceSpec |
| POST | `/api/job/{id}/generate` | Trigger generation |
| GET | `/api/job/{id}/download/{asset}` | Download output |

## License

Proprietary - All rights reserved
