start:
	@echo "Starting the application..."
	@docker compose up --build --force-recreate
	@echo "Application started successfully!"

stop:
	@echo "Stopping the application..."
	@docker-compose down
	@echo "Application stopped successfully!"

restart:
	@echo "Restarting the application..."
	@docker-compose down
	@docker-compose up -d
	@echo "Application restarted successfully!"

build:
	@echo "Building the application..."
	@docker-compose build
	@echo "Application built successfully!"
