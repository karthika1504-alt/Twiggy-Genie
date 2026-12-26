# Stage 1: Build the React/Vite frontend
FROM node:20-alpine AS frontend-build

WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm install

COPY frontend/ ./
# Remove duplicate raw public/index.html inside the build container only
# so Vite does not overwrite the compiled dist/index.html bundle.
RUN rm -f public/index.html && npm run build

# Stage 2: Python 3.12 runtime serving FastAPI API + compiled React frontend
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ ./backend/
COPY 1797832421911-twiggy_genie_v1/ ./1797832421911-twiggy_genie_v1/
COPY --from=frontend-build /frontend/dist ./frontend/dist

WORKDIR /app/backend

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
