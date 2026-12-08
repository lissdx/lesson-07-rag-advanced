# The developer's commands. Run them from the repository root.
#
#   make setup           bring the project into working order; ends with the doctor's report
#   make doctor          say whether the project is ready to run; changes nothing
#   make weaviate-down   stop the local Weaviate; its data volume stays
#   make ui-setup        install the web page's packages from src/ui/package-lock.json
#   make dev             start the web page at http://127.0.0.1:5173
#   make build           type-check the web page and build it into src/ui/dist/
#   make backend-setup   install the server's packages, the extra server of pyproject.toml
#   make dev-backend     run doctor chunks and doctor subjects, then, when both are ready, start the
#                        server at http://127.0.0.1:9300 with the real pipeline, reloading on a change
#   make test-backend    run the server's tests, which uv run pytest leaves out
#   make start           start Weaviate, the server (after doctor chunks and doctor subjects) and the web page
#                        in this terminal; Ctrl+C, or make stop in another terminal, stops all of them
#   make stop            stop what make start started, Weaviate included
#
# A later uv sync without --extra server, such as the one of make setup, removes the
# server's packages; run make backend-setup again.
#
# make migrate and make doctor work on the production chunk collection
# (migrate chunks, doctor chunks); the subject collection is prepared and
# checked by hand: uv run migrate subjects, uv run doctor subjects.
# No target runs "migrate <kind> --recreate" or builds the settings module.

COMPOSE := docker compose -f devenv/docker/compose.yaml

.PHONY: setup bootstrap weaviate-up weaviate-ready migrate doctor weaviate-down

# The steps run as recipe lines, so they keep their order and stop at the first failure, even under make -j.
setup:
	$(MAKE) --no-print-directory bootstrap
	$(MAKE) --no-print-directory weaviate-up
	$(MAKE) --no-print-directory weaviate-ready
	$(MAKE) --no-print-directory migrate
	$(MAKE) --no-print-directory doctor

bootstrap:
	uv sync

weaviate-up:
	$(COMPOSE) up -d

weaviate-ready:
	scripts/weaviate-ready.sh

migrate:
	uv run migrate chunks

doctor:
	uv run doctor chunks

weaviate-down:
	$(COMPOSE) down

# The web page in src/ui/. Only ui-setup installs packages; dev and build stop when they are missing.
UI_DIR := src/ui

.PHONY: ui-setup ui-installed dev build

ui-setup:
	npm --prefix $(UI_DIR) ci

ui-installed:
	@test -d $(UI_DIR)/node_modules || { echo "The web page's packages are not installed: run make ui-setup." >&2; exit 1; }

dev: ui-installed
	npm --prefix $(UI_DIR) run dev

build: ui-installed
	npm --prefix $(UI_DIR) run build

# The server in src/rag_advanced/server/. Only backend-setup installs the extra server;
# dev-backend and test-backend install nothing and stop when it is missing.
# dev-backend starts the server only when doctor chunks and doctor subjects are ready;
# the server makes no start checks of its own.
# The address is also the proxy target of src/ui/vite.config.ts (decision server-address A).
BACKEND_HOST := 127.0.0.1
BACKEND_PORT := 9300

.PHONY: backend-setup backend-installed dev-backend test-backend

backend-setup:
	uv sync --extra server

backend-installed:
	@uv run --no-sync python -c 'import fastapi, uvicorn, httpx' 2>/dev/null || { echo "The server's packages are not installed: run make backend-setup." >&2; exit 1; }

dev-backend: backend-installed
	uv run --no-sync doctor chunks
	uv run --no-sync doctor subjects
	uv run --no-sync fastapi dev --host $(BACKEND_HOST) --port $(BACKEND_PORT)

test-backend: backend-installed
	uv run --no-sync pytest tests/server

# The whole page in one terminal: scripts/start.sh starts weaviate-up, dev-backend and dev, and when it ends
# stops all of them, Weaviate included; scripts/stop.sh asks it to end.
.PHONY: start stop

start: backend-installed ui-installed
	scripts/start.sh

stop:
	scripts/stop.sh
