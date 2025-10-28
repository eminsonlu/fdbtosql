.PHONY: help install dev docker-up docker-down docker-restart docker-logs clean test

# Default target
help:
	@echo "Available commands:"
	@echo "  make install        - Install the package and dependencies"
	@echo "  make dev            - Install in development mode"
	@echo "  make docker-up      - Start PostgreSQL with Docker"
	@echo "  make docker-down    - Stop Docker containers"
	@echo "  make docker-restart - Restart Docker containers"
	@echo "  make docker-logs    - View Docker logs"
	@echo "  make docker-psql    - Connect to PostgreSQL with psql"
	@echo "  make clean          - Remove build artifacts"
	@echo "  make clean-docker   - Remove Docker containers and volumes"

# Installation
install:
	pip install -r requirements.txt
	pip install .

dev:
	pip install -r requirements.txt
	pip install -e .

# Docker commands
docker-up:
	docker-compose up -d
	@echo "Waiting for PostgreSQL to be ready..."
	@sleep 3
	@docker-compose ps

docker-down:
	docker-compose down

docker-restart:
	docker-compose restart

docker-logs:
	docker-compose logs -f

docker-psql:
	docker exec -it fdbtosql-postgres psql -U postgres -d fdbtosql

docker-pgdump:
	docker exec fdbtosql-postgres pg_dump -U postgres fdbtosql > backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Backup created: backup_$$(date +%Y%m%d_%H%M%S).sql"

# Cleanup
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
	find . -type f -name '*.pyo' -delete

clean-docker:
	docker-compose down -v
	docker volume prune -f

# Quick test (requires .env file)
test-analyze:
	@if [ -f .env ]; then \
		source .env && fdbtosql analyze --fdb-path "$$FDB_PATH"; \
	else \
		echo "Error: .env file not found. Run 'make config' first."; \
	fi

config:
	cp .env.docker .env
	@echo ".env file created. Please edit it with your database paths."
