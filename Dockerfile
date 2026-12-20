# Build the React UI into static assets, then serve it from the same FastAPI service.
FROM node:20-alpine AS frontend-build
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Leave VITE_API_URL unset: the browser calls same-origin /api routes.
RUN npm run build

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/pyproject.toml ./backend/pyproject.toml
COPY backend/mulelens ./backend/mulelens
RUN pip install --no-cache-dir ./backend
COPY --from=frontend-build /web/dist ./frontend/dist
EXPOSE 8000
CMD ["sh", "-c", "uvicorn mulelens.api:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000}"]
