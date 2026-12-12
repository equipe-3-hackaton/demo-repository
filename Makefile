PYTHON ?= $(shell for p in python3.13 python3.12 python3.11 python3 /opt/homebrew/Caskroom/miniforge/base/bin/python3; do if $$p -c 'import sys; assert sys.version_info >= (3,11)' 2>/dev/null; then echo $$p; break; fi; done)
PY=.venv/bin/python
export PYTHONPATH := $(CURDIR)/backend
.PHONY: setup seed doctor dev serve test build stop smoke
setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r backend/requirements.txt -c backend/requirements.lock
	npm --prefix frontend ci --no-fund --no-audit
seed doctor stop smoke:
	$(PY) -m app.cli $@
dev:
	bash scripts/dev.sh
serve:
	$(PY) -m uvicorn app.main:app --host 127.0.0.1 --port 8000
test:
	$(PY) -m pytest -q backend/tests
	npm --prefix frontend test
build:
	npm --prefix frontend run build

.PHONY: e2e
e2e: build
	@$(PY) scripts/e2e.py & api=$$!; trap 'kill $$api 2>/dev/null || true' EXIT; \
	for i in 1 2 3 4 5 6 7 8; do curl -fs http://127.0.0.1:8132/api/health >/dev/null && break; sleep 1; done; \
	kill -0 $$api && node frontend/tests/browser.js

.PHONY: jury demo
jury:
	PLUME_LOCAL_DB=true TEXT_PROVIDER=antigravity VISION_PROVIDER=demo IMAGE_PROVIDER=demo ALLOW_PAID_FALLBACK=false DEMO_MODE=false $(MAKE) seed serve
demo:
	PLUME_LOCAL_DB=true DEMO_MODE=true ALLOW_PAID_FALLBACK=false $(MAKE) seed serve
