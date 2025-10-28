"""
Main Converter Module
Orchestrates the migration from Firebird to PostgreSQL
"""

from typing import List, Optional
from tqdm import tqdm
from tabulate import tabulate
from .firebird_reader import FirebirdReader, TableSchema
from .postgres_writer import PostgreSQLWriter


class DatabaseConverter:
    """Manages the conversion process from Firebird to PostgreSQL"""

    def __init__(self, fb_reader: FirebirdReader, pg_writer: PostgreSQLWriter):
        """
        Initialize converter

        Args:
            fb_reader: FirebirdReader instance
            pg_writer: PostgreSQLWriter instance
        """
        self.fb_reader = fb_reader
        self.pg_writer = pg_writer
        self.stats = {
            'tables_processed': 0,
            'rows_copied': 0,
            'errors': []
        }

    def analyze_database(self) -> List[dict]:
        """
        Analyze the Firebird database and return statistics

        Returns:
            List of table information dictionaries
        """
        tables = self.fb_reader.get_tables()
        table_info = []

        for table_name in tables:
            row_count = self.fb_reader.get_table_row_count(table_name)
            schema = self.fb_reader.get_table_schema(table_name)

            table_info.append({
                'table': table_name,
                'rows': row_count,
                'columns': len(schema.columns),
                'primary_keys': len(schema.primary_keys),
                'foreign_keys': len(schema.foreign_keys)
            })

        return table_info

    def convert_schema(self, tables: Optional[List[str]] = None,
                      drop_if_exists: bool = False) -> List[str]:
        """
        Convert database schema (tables structure) from Firebird to PostgreSQL

        Args:
            tables: List of specific tables to convert (None for all)
            drop_if_exists: Whether to drop existing tables

        Returns:
            List of successfully created tables
        """
        all_tables = self.fb_reader.get_tables()

        if tables:
            all_tables = [t for t in all_tables if t in tables]

        created_tables = []
        schemas = {}

        # First pass: Create all tables without foreign keys
        for table_name in tqdm(all_tables, desc="Creating tables"):
            try:
                schema = self.fb_reader.get_table_schema(table_name)
                schemas[table_name] = schema

                self.pg_writer.create_table(schema, drop_if_exists=drop_if_exists)
                created_tables.append(table_name)

            except Exception as e:
                error_msg = f"Failed to create table {table_name}: {str(e)}"
                self.stats['errors'].append(error_msg)
                print(f"\nError: {error_msg}")

        # Second pass: Create foreign keys
        for table_name in tqdm(created_tables, desc="Creating foreign keys"):
            try:
                schema = schemas[table_name]
                if schema.foreign_keys:
                    self.pg_writer.create_foreign_keys(schema)

            except Exception as e:
                error_msg = f"Failed to create foreign keys for {table_name}: {str(e)}"
                self.stats['errors'].append(error_msg)
                print(f"\nWarning: {error_msg}")

        return created_tables

    def convert_data(self, tables: Optional[List[str]] = None,
                    batch_size: int = 1000,
                    disable_triggers: bool = True) -> dict:
        """
        Convert data from Firebird to PostgreSQL

        Args:
            tables: List of specific tables to convert (None for all)
            batch_size: Number of rows to process at a time
            disable_triggers: Whether to disable triggers during insert

        Returns:
            Dictionary with conversion statistics
        """
        all_tables = self.fb_reader.get_tables()

        if tables:
            all_tables = [t for t in all_tables if t in tables]

        for table_name in all_tables:
            try:
                schema = self.fb_reader.get_table_schema(table_name)
                column_names = [col['name'] for col in schema.columns]
                row_count = self.fb_reader.get_table_row_count(table_name)

                if row_count == 0:
                    print(f"\nSkipping {table_name} (no data)")
                    continue

                # Disable triggers for faster insertion
                if disable_triggers:
                    try:
                        self.pg_writer.disable_triggers(table_name)
                    except Exception:
                        pass  # Table might not have triggers

                # Process data in batches
                rows_copied = 0
                with tqdm(total=row_count, desc=f"Copying {table_name}") as pbar:
                    for batch in self.fb_reader.get_table_data(table_name, batch_size):
                        self.pg_writer.insert_data(
                            table_name,
                            column_names,
                            batch,
                            batch_size=batch_size
                        )
                        rows_copied += len(batch)
                        pbar.update(len(batch))

                # Re-enable triggers
                if disable_triggers:
                    try:
                        self.pg_writer.enable_triggers(table_name)
                    except Exception:
                        pass

                # Create indexes
                self.pg_writer.create_indexes(table_name, schema)

                self.stats['tables_processed'] += 1
                self.stats['rows_copied'] += rows_copied

            except Exception as e:
                error_msg = f"Failed to copy data for {table_name}: {str(e)}"
                self.stats['errors'].append(error_msg)
                print(f"\nError: {error_msg}")

        return self.stats

    def full_conversion(self, tables: Optional[List[str]] = None,
                       drop_if_exists: bool = False,
                       batch_size: int = 1000) -> dict:
        """
        Perform complete conversion: schema + data

        Args:
            tables: List of specific tables to convert (None for all)
            drop_if_exists: Whether to drop existing tables
            batch_size: Number of rows to process at a time

        Returns:
            Dictionary with conversion statistics
        """
        print("\n=== Starting Firebird to PostgreSQL Conversion ===\n")

        # Analyze database
        print("Analyzing source database...")
        table_info = self.analyze_database()
        print("\nSource Database Summary:")
        print(tabulate(table_info, headers='keys', tablefmt='grid'))
        print()

        # Convert schema
        print("\n--- Converting Schema ---")
        created_tables = self.convert_schema(tables, drop_if_exists)
        print(f"\nSuccessfully created {len(created_tables)} tables")

        # Convert data
        print("\n--- Converting Data ---")
        stats = self.convert_data(created_tables, batch_size)

        # Print summary
        print("\n=== Conversion Complete ===")
        print(f"Tables processed: {stats['tables_processed']}")
        print(f"Total rows copied: {stats['rows_copied']}")

        if stats['errors']:
            print(f"\nErrors encountered: {len(stats['errors'])}")
            for error in stats['errors']:
                print(f"  - {error}")

        return stats
