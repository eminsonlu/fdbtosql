"""
Basic usage example for FDB to SQL converter
"""

from fdbtosql.firebird_reader import FirebirdReader
from fdbtosql.postgres_writer import PostgreSQLWriter
from fdbtosql.converter import DatabaseConverter


def main():
    # Configure Firebird connection
    fdb_config = {
        'db_path': '../DOSYA.FDB',
        'user': 'SYSDBA',
        'password': 'masterkey'
    }

    # Configure PostgreSQL connection
    pg_config = {
        'host': 'localhost',
        'database': 'fdbtosql',
        'user': 'postgres',
        'password': 'postgres',
        'port': 5432
    }

    # Create reader and writer instances
    fb_reader = FirebirdReader(**fdb_config)
    pg_writer = PostgreSQLWriter(**pg_config)

    # Use context managers for automatic connection handling
    with fb_reader, pg_writer:
        # Create converter
        converter = DatabaseConverter(fb_reader, pg_writer)

        # Example 1: Analyze the source database
        print("Analyzing source database...")
        table_info = converter.analyze_database()
        for info in table_info:
            print(f"Table: {info['table']}, Rows: {info['rows']}, Columns: {info['columns']}")

        # Example 2: Convert specific tables
        print("\nConverting specific tables...")
        tables_to_convert = ['CUSTOMERS', 'ORDERS']
        stats = converter.full_conversion(
            tables=None,
            drop_if_exists=True,
            batch_size=1000
        )

        # Example 3: Show statistics
        print(f"\nConversion Statistics:")
        print(f"  Tables processed: {stats['tables_processed']}")
        print(f"  Rows copied: {stats['rows_copied']}")

        if stats['errors']:
            print(f"\n  Errors: {len(stats['errors'])}")
            for error in stats['errors']:
                print(f"    - {error}")


if __name__ == '__main__':
    main()
