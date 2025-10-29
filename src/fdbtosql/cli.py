"""
Command Line Interface for Firebird to PostgreSQL Converter
"""

import click
import os
from dotenv import load_dotenv
from .firebird_reader import FirebirdReader
from .postgres_writer import PostgreSQLWriter
from .converter import DatabaseConverter


@click.group()
@click.version_option(version='0.1.0')
def cli():
    """Firebird to PostgreSQL Database Converter"""
    pass


@cli.command()
@click.option('--fdb-path', required=True, help='Path to Firebird .fdb file')
@click.option('--fdb-user', default='SYSDBA', help='Firebird username')
@click.option('--fdb-password', default='masterkey', help='Firebird password')
def analyze(fdb_path, fdb_user, fdb_password):
    """Analyze Firebird database and show statistics"""
    try:
        with FirebirdReader(fdb_path, fdb_user, fdb_password) as fb:
            converter = DatabaseConverter(fb, None)
            table_info = converter.analyze_database()

            from tabulate import tabulate
            print("\nDatabase Analysis:")
            print(tabulate(table_info, headers='keys', tablefmt='grid'))

            total_rows = sum(t['rows'] for t in table_info)
            print(f"\nTotal Tables: {len(table_info)}")
            print(f"Total Rows: {total_rows}")

    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--fdb-path', required=True, help='Path to Firebird .fdb file')
@click.option('--fdb-user', default='SYSDBA', help='Firebird username')
@click.option('--fdb-password', default='masterkey', help='Firebird password')
@click.option('--pg-host', default='localhost', help='PostgreSQL host')
@click.option('--pg-database', required=True, help='PostgreSQL database name')
@click.option('--pg-user', required=True, help='PostgreSQL username')
@click.option('--pg-password', required=True, help='PostgreSQL password')
@click.option('--pg-port', default=5432, help='PostgreSQL port')
@click.option('--tables', help='Comma-separated list of tables to convert')
@click.option('--drop-existing', is_flag=True, help='Drop existing tables before creating')
@click.option('--truncate-existing', is_flag=True, help='Truncate existing tables before inserting data')
@click.option('--batch-size', default=1000, help='Batch size for data insertion')
@click.option('--schema-only', is_flag=True, help='Convert only schema (no data)')
@click.option('--data-only', is_flag=True, help='Convert only data (assumes schema exists)')
def convert(fdb_path, fdb_user, fdb_password, pg_host, pg_database,
           pg_user, pg_password, pg_port, tables, drop_existing, truncate_existing,
           batch_size, schema_only, data_only):
    """Convert Firebird database to PostgreSQL"""

    try:
        # Parse tables list
        table_list = [t.strip() for t in tables.split(',')] if tables else None

        # Connect to databases
        click.echo("Connecting to databases...")

        with FirebirdReader(fdb_path, fdb_user, fdb_password) as fb_reader:
            with PostgreSQLWriter(pg_host, pg_database, pg_user, pg_password, pg_port) as pg_writer:

                converter = DatabaseConverter(fb_reader, pg_writer)

                if data_only:
                    # Data only conversion
                    click.echo("\nConverting data only...")
                    stats = converter.convert_data(table_list, batch_size, truncate_existing=truncate_existing)

                elif schema_only:
                    # Schema only conversion
                    click.echo("\nConverting schema only...")
                    created_tables = converter.convert_schema(table_list, drop_existing)
                    click.echo(f"\nSuccessfully created {len(created_tables)} tables")

                else:
                    # Full conversion
                    stats = converter.full_conversion(table_list, drop_existing, batch_size, truncate_existing)

                click.echo("\nConversion completed successfully!")

    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--fdb-path', required=True, help='Path to Firebird .fdb file')
@click.option('--fdb-user', default='SYSDBA', help='Firebird username')
@click.option('--fdb-password', default='masterkey', help='Firebird password')
@click.option('--table', required=True, help='Table name to inspect')
def inspect(fdb_path, fdb_user, fdb_password, table):
    """Inspect a specific table schema"""
    try:
        with FirebirdReader(fdb_path, fdb_user, fdb_password) as fb:
            schema = fb.get_table_schema(table)

            click.echo(f"\nTable: {schema.name}")
            click.echo("\nColumns:")
            from tabulate import tabulate
            columns_data = [
                {
                    'Name': col['name'],
                    'Type': col['type'],
                    'Nullable': 'YES' if col['nullable'] else 'NO'
                }
                for col in schema.columns
            ]
            print(tabulate(columns_data, headers='keys', tablefmt='grid'))

            if schema.primary_keys:
                click.echo(f"\nPrimary Keys: {', '.join(schema.primary_keys)}")

            if schema.foreign_keys:
                click.echo("\nForeign Keys:")
                for fk in schema.foreign_keys:
                    click.echo(f"  - {fk['column']} -> {fk['ref_table']}.{fk['ref_column']}")

    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        raise click.Abort()


@cli.command()
def config():
    """Generate a sample .env configuration file"""
    env_content = """# Firebird Configuration
FDB_PATH=/path/to/database.fdb
FDB_USER=SYSDBA
FDB_PASSWORD=masterkey

# PostgreSQL Configuration
PG_HOST=localhost
PG_PORT=5432
PG_DATABASE=mydb
PG_USER=postgres
PG_PASSWORD=postgres

# Conversion Options
BATCH_SIZE=1000
DROP_EXISTING=false
"""

    if os.path.exists('.env'):
        click.confirm('.env file already exists. Overwrite?', abort=True)

    with open('.env', 'w') as f:
        f.write(env_content)

    click.echo(".env file created successfully!")
    click.echo("Please edit .env with your database connection details.")


def main():
    """Main entry point"""
    load_dotenv()
    cli()


if __name__ == '__main__':
    main()
