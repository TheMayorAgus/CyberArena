# Cybersecurity AI Simulation Environment Makefile

.PHONY: help build up down logs clean restart status

# Default target
help:
	@echo "Cybersecurity AI Simulation Environment"
	@echo "======================================"
	@echo ""
	@echo "Available commands:"
	@echo "  build     - Build all Docker images"
	@echo "  up        - Start all services"
	@echo "  down      - Stop all services"
	@echo "  logs      - Show logs from all services"
	@echo "  clean     - Remove all containers, networks, and volumes"
	@echo "  restart   - Restart all services"
	@echo "  status    - Show status of all services"
	@echo "  arena     - Start only arena service"
	@echo "  red       - Start only red bot service"
	@echo "  blue      - Start only blue bot service"
	@echo "  mlflow    - Start only MLflow service"
	@echo "  db        - Start only database service"

# Build all images
build:
	docker-compose build

# Start all services
up:
	docker-compose up -d

# Start all services with logs
up-logs:
	docker-compose up

# Stop all services
down:
	docker-compose down

# Show logs
logs:
	docker-compose logs -f

# Clean everything (WARNING: removes all data)
clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

# Restart all services
restart:
	docker-compose restart

# Show status
status:
	docker-compose ps

# Individual services
arena:
	docker-compose up -d arena mlflow postgres

red:
	docker-compose up -d red_bot mlflow postgres

blue:
	docker-compose up -d blue_bot mlflow postgres

mlflow:
	docker-compose up -d mlflow

db:
	docker-compose up -d postgres

# Development commands
dev-setup:
	cp .env.example .env
	@echo "Environment file created. Please edit .env with your settings."

# Backup database
backup-db:
	docker-compose exec postgres pg_dump -U cybersec_user cybersec_db > backup_$(shell date +%Y%m%d_%H%M%S).sql

# Restore database
restore-db:
	@read -p "Enter backup file path: " backup_file; \
	docker-compose exec -T postgres psql -U cybersec_user cybersec_db < $$backup_file

# View specific service logs
logs-arena:
	docker-compose logs -f arena

logs-red:
	docker-compose logs -f red_bot

logs-blue:
	docker-compose logs -f blue_bot

logs-mlflow:
	docker-compose logs -f mlflow

logs-db:
	docker-compose logs -f postgres

# Health checks
health:
	@echo "Checking service health..."
	@curl -f http://localhost:8000/health || echo "Arena: DOWN"
	@curl -f http://localhost:5000/health || echo "MLflow: DOWN"
	@docker-compose exec postgres pg_isready -U cybersec_user || echo "Database: DOWN"

# Install development dependencies
install-dev:
	pip install -r arena_project/requirements.txt
	pip install -r red_project/requirements.txt
	pip install -r blue_project/requirements.txt

