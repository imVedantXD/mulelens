FROM python:3.11-slim
WORKDIR /app
COPY backend/pyproject.toml ./backend/pyproject.toml
COPY backend/mulelens ./backend/mulelens
RUN pip install --no-cache-dir ./backend
EXPOSE 8000
CMD ["uvicorn","mulelens.api:app","--app-dir","backend","--host","0.0.0.0","--port","8000"]
