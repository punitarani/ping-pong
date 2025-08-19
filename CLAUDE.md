# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture

This is a **Turborepo monorepo** with a React + Vite frontend and FastAPI Python backend:

- **Frontend**: `apps/frontend/` - React 19 + TypeScript + Vite app running on port 5173
- **Backend**: `apps/backend/` - FastAPI Python app running on port 8000
- **Package Manager**: Bun (v1.1.34) with workspaces configuration
- **Build System**: Turbo for coordinated builds across apps

## Common Development Commands

### Root Level (uses Turbo)
- `bun dev` - Start all apps in development mode
- `bun build` - Build all apps
- `bun lint` - Lint all apps
- `bun format` - Format all apps
- `bun clean` - Clean all build artifacts

### Frontend (`apps/frontend/`)
- `bun dev` - Start Vite dev server on http://localhost:5173
- `bun build` - Build for production (TypeScript compilation + Vite build)
- `bun lint` - Check code with Biome
- `bun format` - Format code with Biome
- `bun preview` - Preview production build

### Backend (`apps/backend/`)
- `bun dev` - Start FastAPI server on http://localhost:8000 with auto-reload
- `bun install` - Install Python dependencies with `uv sync`
- `bun lint` - Run Black, isort, and mypy checks
- `bun format` - Format with Black and isort
- `bun test` - Run pytest

### Python Dependency Management
- Uses **uv** for Python package management
- Install dependencies: `uv sync` (from backend directory)
- Add dependencies: Add to `pyproject.toml` then run `uv sync`

## Key Technologies

**Frontend Stack:**
- React 19 with TypeScript
- Vite for build tool and dev server
- Biome for linting and formatting

**Backend Stack:**
- FastAPI with Python 3.11+
- uvicorn for ASGI server
- Black, isort, mypy for code quality
- pytest for testing
- python-dotenv for environment variables

## CORS Configuration

Backend is configured to accept requests from:
- `http://localhost:5173` (Vite dev server)
- `http://localhost:3000` (alternative frontend port)

## Environment Setup

Backend uses `.env` file in `apps/backend/` with:
```
PORT=8000
DEBUG=True
```

## API Endpoints

Current backend endpoints:
- `GET /` - Root welcome message
- `GET /health` - Health check
- `GET /api/hello` - Hello API endpoint

## Testing

Run individual tests:
- Frontend: No test setup currently configured
- Backend: `uv run pytest` from `apps/backend/` directory