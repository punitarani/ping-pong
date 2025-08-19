# Backend

FastAPI backend application for Ping Pong.

## Setup

1. Install dependencies:
   ```bash
   uv sync
   ```

2. Run the development server:
   ```bash
   uv run python -m uvicorn src.backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

## Environment Variables

Create a `.env` file in this directory with:

```
PORT=8000
DEBUG=True
```

## API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check
- `GET /api/hello` - Hello API endpoint

## Development

- **Lint**: `uv run black --check src && uv run isort --check-only src && uv run mypy src`
- **Format**: `uv run black src && uv run isort src`
- **Test**: `uv run pytest`
