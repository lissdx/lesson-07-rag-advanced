# The developer's commands. Run them from the repository root.
#
#   make setup           bring the project into working order; ends with the doctor's report
#   make doctor          say whether the project is ready to run; changes nothing
#   make weaviate-down   stop the local Weaviate; its data volume stays
#
# No target runs "migrate --recreate" or builds the settings module.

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
	uv run migrate

doctor:
	uv run doctor

weaviate-down:
	$(COMPOSE) down
