.PHONY: setup data train serve web test static package all
setup:
	python -m pip install -e ./backend
	cd frontend && npm install

data:
	cd backend && PYTHONPATH=. python -c 'from mulelens.data_gen import generate; print("seed 11/42 datasets reproducible",len(generate(42)[1]))'
train: data
serve:
	cd backend && PYTHONPATH=. uvicorn mulelens.api:app --host 0.0.0.0 --port 8000
web:
	cd frontend && npm run dev
test:
	cd backend && PYTHONPATH=. pytest -q
static:
	mkdir -p frontend/public/demo
package:
	zip -qr mulelens-submission.zip README.md Makefile docs backend frontend/src frontend/index.html frontend/package.json submission scripts Dockerfile render.yaml vercel.json -x '*/node_modules/*'
all: test
