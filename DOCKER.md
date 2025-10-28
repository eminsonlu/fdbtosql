# Docker Setup Guide

This guide explains how to use Docker Compose to run PostgreSQL for the FDB to SQL converter.

## Prerequisites

- Docker installed ([Install Docker](https://docs.docker.com/get-docker/))
- Docker Compose installed ([Install Docker Compose](https://docs.docker.com/compose/install/))

## Quick Start

### 1. Start PostgreSQL

```bash
docker-compose up -d
```

This will start:
- PostgreSQL 16 on port 5432
- pgAdmin 4 on port 5050 (optional web interface)

### 2. Verify Services are Running

```bash
docker-compose ps
```

You should see both `fdbtosql-postgres` and `fdbtosql-pgadmin` running.

### 3. Configure Environment

```bash
cp .env.docker .env
```

Edit `.env` if needed to update your Firebird database path:

```env
FDB_PATH=/path/to/your/database.fdb
```

### 4. Run Conversion

```bash
fdbtosql convert \
  --fdb-path /path/to/database.fdb \
  --pg-host localhost \
  --pg-database fdbtosql \
  --pg-user postgres \
  --pg-password postgres
```

## Docker Compose Services

### PostgreSQL

**Connection Details:**
- Host: `localhost`
- Port: `5432`
- Database: `fdbtosql`
- Username: `postgres`
- Password: `postgres`

**Connect with psql:**

```bash
docker exec -it fdbtosql-postgres psql -U postgres -d fdbtosql
```

**View logs:**

```bash
docker-compose logs -f postgres
```

### pgAdmin (Web Interface)

**Access pgAdmin:**

1. Open browser to http://localhost:5050
2. Login with:
   - Email: `admin@admin.com`
   - Password: `admin`

3. Add PostgreSQL server:
   - Right-click "Servers" → "Register" → "Server"
   - General tab:
     - Name: `FDB to SQL`
   - Connection tab:
     - Host: `postgres` (use container name)
     - Port: `5432`
     - Database: `fdbtosql`
     - Username: `postgres`
     - Password: `postgres`

## Data Persistence

Data is persisted in Docker volumes:
- `postgres_data` - PostgreSQL database files
- `pgadmin_data` - pgAdmin configuration

### Backup Data

```bash
# Export database
docker exec fdbtosql-postgres pg_dump -U postgres fdbtosql > backup.sql

# Or create a compressed backup
docker exec fdbtosql-postgres pg_dump -U postgres fdbtosql | gzip > backup.sql.gz
```

### Restore Data

```bash
# Restore from backup
docker exec -i fdbtosql-postgres psql -U postgres fdbtosql < backup.sql

# Or from compressed backup
gunzip -c backup.sql.gz | docker exec -i fdbtosql-postgres psql -U postgres fdbtosql
```

### Remove All Data

```bash
# Stop containers and remove volumes
docker-compose down -v
```

## Managing Containers

### Start Services

```bash
# Start in background
docker-compose up -d

# Start with logs visible
docker-compose up
```

### Stop Services

```bash
# Stop containers (keeps data)
docker-compose stop

# Stop and remove containers (keeps data)
docker-compose down

# Stop, remove containers, and delete data
docker-compose down -v
```

### Restart Services

```bash
docker-compose restart
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f postgres
docker-compose logs -f pgadmin
```

### Execute Commands in Container

```bash
# Open bash shell in PostgreSQL container
docker exec -it fdbtosql-postgres bash

# Run psql directly
docker exec -it fdbtosql-postgres psql -U postgres -d fdbtosql

# Run SQL command
docker exec fdbtosql-postgres psql -U postgres -d fdbtosql -c "SELECT COUNT(*) FROM your_table;"
```

## Customization

### Change PostgreSQL Version

Edit `docker-compose.yaml`:

```yaml
services:
  postgres:
    image: postgres:15-alpine  # Change version here
```

### Change Ports

Edit `docker-compose.yaml`:

```yaml
services:
  postgres:
    ports:
      - "5433:5432"  # Use port 5433 on host
```

Then update your connection:

```bash
fdbtosql convert ... --pg-port 5433
```

### Change Database Credentials

Edit `docker-compose.yaml`:

```yaml
services:
  postgres:
    environment:
      POSTGRES_DB: mydb
      POSTGRES_USER: myuser
      POSTGRES_PASSWORD: mypassword
```

### Add Initialization Scripts

Place SQL scripts in `init-scripts/` directory. They will run automatically when the database is first created:

```bash
# Example: init-scripts/02-create-schema.sql
CREATE SCHEMA IF NOT EXISTS imported_data;
GRANT ALL ON SCHEMA imported_data TO postgres;
```

Scripts run in alphabetical order (01-, 02-, etc.).

## Troubleshooting

### Port Already in Use

If port 5432 is already in use:

```bash
# Check what's using the port
lsof -i :5432

# Stop local PostgreSQL
sudo service postgresql stop  # Linux
brew services stop postgresql  # macOS

# Or change the port in docker-compose.yaml
```

### Connection Refused

```bash
# Check if container is running
docker-compose ps

# Check container logs
docker-compose logs postgres

# Wait for database to be ready
docker-compose up -d
sleep 5  # Wait a few seconds
```

### Reset Everything

```bash
# Complete reset
docker-compose down -v
docker volume prune
docker-compose up -d
```

### Performance Issues

For better performance with large datasets:

```yaml
services:
  postgres:
    command:
      - "postgres"
      - "-c"
      - "shared_buffers=256MB"
      - "-c"
      - "max_connections=200"
      - "-c"
      - "work_mem=10MB"
```

## Production Considerations

For production use:

1. **Change default passwords** in `docker-compose.yaml`
2. **Use environment variables** or Docker secrets
3. **Set up regular backups**
4. **Configure resource limits**:

```yaml
services:
  postgres:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

5. **Use a specific PostgreSQL version** (not `latest`)
6. **Configure SSL/TLS** for secure connections
7. **Set up monitoring** and alerting

## Useful Commands

```bash
# View container stats
docker stats fdbtosql-postgres

# Inspect container
docker inspect fdbtosql-postgres

# View PostgreSQL configuration
docker exec fdbtosql-postgres cat /var/lib/postgresql/data/postgresql.conf

# Create a new database
docker exec fdbtosql-postgres createdb -U postgres mynewdb

# List databases
docker exec fdbtosql-postgres psql -U postgres -c "\l"

# List tables in database
docker exec fdbtosql-postgres psql -U postgres -d fdbtosql -c "\dt"
```

## Additional Resources

- [PostgreSQL Docker Official Image](https://hub.docker.com/_/postgres)
- [pgAdmin Docker Documentation](https://www.pgadmin.org/download/pgadmin-4-container/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
