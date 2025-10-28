# FDB to SQL - Firebird to PostgreSQL Converter

A robust Python tool for migrating Firebird databases to PostgreSQL with schema and data conversion support.

## Features

- **Complete Schema Migration**: Converts tables, columns, primary keys, and foreign keys
- **Data Type Mapping**: Automatic mapping between Firebird and PostgreSQL data types
- **Batch Processing**: Efficient bulk data transfer with configurable batch sizes
- **Progress Tracking**: Real-time progress bars for long-running operations
- **Selective Migration**: Convert specific tables or entire databases
- **Foreign Key Handling**: Proper handling of referential integrity
- **Index Creation**: Automatic index creation for foreign keys
- **Analysis Tools**: Inspect database structure before migration
- **CLI Interface**: Easy-to-use command-line interface

## Requirements

- Python 3.8 or higher
- Firebird database (2.5 or higher)
- PostgreSQL database (9.6 or higher)
- Network access to both databases

## Installation

### Option 1: Install from source

```bash
# Clone the repository
git clone https://github.com/yourusername/fdbtosql.git
cd fdbtosql

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

### Option 2: Install dependencies only

```bash
pip install -r requirements.txt
```

### Option 3: Using Docker for PostgreSQL

If you don't have PostgreSQL installed, you can use Docker:

```bash
# Start PostgreSQL and pgAdmin
docker-compose up -d

# Check if containers are running
docker-compose ps

# Stop containers
docker-compose down

# Stop and remove data
docker-compose down -v
```

The docker-compose setup includes:
- **PostgreSQL 16** on port `5432`
  - Database: `fdbtosql`
  - User: `postgres`
  - Password: `postgres`
- **pgAdmin** on port `5050` (optional web interface)
  - Email: `admin@admin.com`
  - Password: `admin`

Copy the Docker environment file:
```bash
cp .env.docker .env
```

## Quick Start

### 1. Analyze your Firebird database

```bash
fdbtosql analyze --fdb-path /path/to/database.fdb
```

### 2. Convert the entire database

```bash
fdbtosql convert \
  --fdb-path /path/to/database.fdb \
  --pg-host localhost \
  --pg-database mydb \
  --pg-user postgres \
  --pg-password postgres
```

### 3. Convert specific tables

```bash
fdbtosql convert \
  --fdb-path /path/to/database.fdb \
  --pg-host localhost \
  --pg-database mydb \
  --pg-user postgres \
  --pg-password postgres \
  --tables "CUSTOMERS,ORDERS,PRODUCTS"
```

## Usage

### Configuration File

Create a `.env` file for easier configuration:

```bash
fdbtosql config
```

Edit the generated `.env` file with your connection details:

```env
# Firebird Configuration
FDB_PATH=/path/to/database.fdb
FDB_USER=SYSDBA
FDB_PASSWORD=masterkey

# PostgreSQL Configuration
PG_HOST=localhost
PG_PORT=5432
PG_DATABASE=mydb
PG_USER=postgres
PG_PASSWORD=postgres
```

### Commands

#### Analyze Database

Inspect your Firebird database structure and get statistics:

```bash
fdbtosql analyze --fdb-path /path/to/database.fdb
```

Output shows:
- Table names
- Row counts
- Number of columns
- Primary keys
- Foreign keys

#### Inspect Table

Get detailed information about a specific table:

```bash
fdbtosql inspect --fdb-path /path/to/database.fdb --table CUSTOMERS
```

Shows:
- Column names and types
- Nullable columns
- Primary keys
- Foreign key relationships

#### Convert Database

Full database conversion (schema + data):

```bash
fdbtosql convert \
  --fdb-path /path/to/database.fdb \
  --pg-host localhost \
  --pg-database mydb \
  --pg-user postgres \
  --pg-password postgres \
  --drop-existing \
  --batch-size 1000
```

**Options:**
- `--fdb-path`: Path to Firebird .fdb file (required)
- `--fdb-user`: Firebird username (default: SYSDBA)
- `--fdb-password`: Firebird password (default: masterkey)
- `--pg-host`: PostgreSQL host (default: localhost)
- `--pg-database`: PostgreSQL database name (required)
- `--pg-user`: PostgreSQL username (required)
- `--pg-password`: PostgreSQL password (required)
- `--pg-port`: PostgreSQL port (default: 5432)
- `--tables`: Comma-separated list of tables to convert
- `--drop-existing`: Drop existing tables before creating
- `--batch-size`: Batch size for data insertion (default: 1000)
- `--schema-only`: Convert only schema (no data)
- `--data-only`: Convert only data (assumes schema exists)

#### Schema Only

Convert only the database structure:

```bash
fdbtosql convert \
  --fdb-path /path/to/database.fdb \
  --pg-host localhost \
  --pg-database mydb \
  --pg-user postgres \
  --pg-password postgres \
  --schema-only
```

#### Data Only

Convert only the data (assumes tables already exist):

```bash
fdbtosql convert \
  --fdb-path /path/to/database.fdb \
  --pg-host localhost \
  --pg-database mydb \
  --pg-user postgres \
  --pg-password postgres \
  --data-only
```

## Data Type Mapping

| Firebird Type | PostgreSQL Type |
|---------------|-----------------|
| SMALLINT | SMALLINT |
| INTEGER | INTEGER |
| BIGINT | BIGINT |
| FLOAT | FLOAT |
| DOUBLE PRECISION | DOUBLE PRECISION |
| NUMERIC(p,s) | NUMERIC(p,s) |
| CHAR(n) | CHAR(n) |
| VARCHAR(n) | VARCHAR(n) |
| DATE | DATE |
| TIME | TIME |
| TIMESTAMP | TIMESTAMP |
| BLOB (text) | TEXT |

## Programmatic Usage

You can also use the library programmatically in your Python code:

```python
from fdbtosql.firebird_reader import FirebirdReader
from fdbtosql.postgres_writer import PostgreSQLWriter
from fdbtosql.converter import DatabaseConverter

# Initialize connections
fb_reader = FirebirdReader(
    db_path='/path/to/database.fdb',
    user='SYSDBA',
    password='masterkey'
)

pg_writer = PostgreSQLWriter(
    host='localhost',
    database='mydb',
    user='postgres',
    password='postgres'
)

# Create converter and run migration
with fb_reader, pg_writer:
    converter = DatabaseConverter(fb_reader, pg_writer)
    stats = converter.full_conversion(
        tables=None,  # None for all tables
        drop_if_exists=True,
        batch_size=1000
    )

    print(f"Tables processed: {stats['tables_processed']}")
    print(f"Rows copied: {stats['rows_copied']}")
```

## Architecture

The project consists of three main modules:

### 1. firebird_reader.py
- Connects to Firebird databases
- Extracts schema information
- Reads data in batches
- Maps Firebird data types to PostgreSQL

### 2. postgres_writer.py
- Connects to PostgreSQL databases
- Creates tables and constraints
- Handles bulk data insertion
- Manages indexes and foreign keys

### 3. converter.py
- Orchestrates the migration process
- Handles foreign key dependencies
- Provides progress tracking
- Generates migration statistics

## Best Practices

1. **Backup First**: Always backup your databases before migration
2. **Test on Sample**: Test the conversion on a copy of your database first
3. **Check Compatibility**: Review data type mappings for your specific schema
4. **Monitor Progress**: Use the progress bars to track long-running migrations
5. **Verify Results**: After migration, verify row counts and spot-check data
6. **Handle Errors**: Review any errors reported in the conversion summary

## Troubleshooting

### Connection Issues

**Firebird:**
- Ensure the .fdb file path is correct
- Check username and password
- Verify Firebird server is running (if using remote database)

**PostgreSQL:**
- Verify PostgreSQL is running
- Check host, port, database name
- Ensure user has CREATE TABLE permissions

### Data Type Mismatches

If you encounter data type issues:
1. Review the type mapping in `firebird_reader.py:_map_firebird_type()`
2. Consider using custom type mappings
3. Pre-process data if necessary

### Performance Optimization

For large databases:
- Increase `--batch-size` (try 5000-10000)
- Use `--data-only` for re-runs after schema is created
- Consider disabling indexes during import and rebuilding after

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License.

## Support

For issues, questions, or contributions, please open an issue on GitHub.

## Acknowledgments

- Built with [fdb](https://pypi.org/project/fdb/) for Firebird connectivity
- Uses [psycopg2](https://pypi.org/project/psycopg2/) for PostgreSQL operations
- CLI powered by [Click](https://click.palletsprojects.com/)
