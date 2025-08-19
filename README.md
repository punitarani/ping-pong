## Run the Backend

```bash
cd apps/backend
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

## Run the Frontend

```bash
cd apps/frontend
bun run dev
```