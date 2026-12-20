.PHONY: setup serve web test build package
setup:
	python -m pip install -e ./backend
	cd frontend && npm install
serve:
	cd backend && PYTHONPATH=. uvicorn mulelens.api:app --host 0.0.0.0 --port 8000
web:
	cd frontend && npm run dev
build:
	cd frontend && npm run build
test:
	cd backend && PYTHONPATH=. pytest -q
package:
	zip -qr mulelens-source.zip README.md .env.example .gitignore Makefile Dockerfile render.yaml backend frontend docs -x '*/node_modules/*' '*/dist/*' '*/__pycache__/*' '*/.pytest_cache/*' '*/.venv/*' '*/.egg-info/*'
