"""
PostgreSQL Database Writer Module
Handles connection and data insertion into PostgreSQL databases
"""

import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_batch
from typing import List, Dict, Any, Optional
from .firebird_reader import TableSchema


class PostgreSQLWriter:
    """Writes data and schema to PostgreSQL databases"""

    def __init__(self, host: str, database: str, user: str, password: str, port: int = 5432):
        """
        Initialize PostgreSQL connection

        Args:
            host: PostgreSQL server host
            database: Database name
            user: Database username
            password: Database password
            port: PostgreSQL server port
        """
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.port = port
        self.connection = None

    def connect(self):
        """Establish connection to PostgreSQL database"""
        try:
            self.connection = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port=self.port
            )
            self.connection.autocommit = False
            return True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to PostgreSQL database: {str(e)}")

    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def create_table(self, schema: TableSchema, drop_if_exists: bool = False):
        """
        Create a table based on the schema

        Args:
            schema: TableSchema object
            drop_if_exists: Whether to drop the table if it already exists
        """
        cursor = self.connection.cursor()

        try:
            # Drop table if requested
            if drop_if_exists:
                cursor.execute(sql.SQL("DROP TABLE IF EXISTS {} CASCADE").format(
                    sql.Identifier(schema.name.lower())
                ))

            # Build CREATE TABLE statement
            column_defs = []
            for col in schema.columns:
                col_def = sql.SQL("{} {}").format(
                    sql.Identifier(col['name'].lower()),
                    sql.SQL(col['type'])
                )

                if not col['nullable']:
                    col_def = sql.SQL("{} NOT NULL").format(col_def)

                column_defs.append(col_def)

            # Add primary key constraint
            if schema.primary_keys:
                pk_def = sql.SQL("PRIMARY KEY ({})").format(
                    sql.SQL(', ').join(sql.Identifier(pk.lower()) for pk in schema.primary_keys)
                )
                column_defs.append(pk_def)

            create_stmt = sql.SQL("CREATE TABLE {} ({})").format(
                sql.Identifier(schema.name.lower()),
                sql.SQL(', ').join(column_defs)
            )

            cursor.execute(create_stmt)
            self.connection.commit()

        except Exception as e:
            self.connection.rollback()
            raise RuntimeError(f"Failed to create table {schema.name}: {str(e)}")

    def create_foreign_keys(self, schema: TableSchema):
        """
        Create foreign key constraints for a table

        Args:
            schema: TableSchema object
        """
        if not schema.foreign_keys:
            return

        cursor = self.connection.cursor()

        try:
            for fk in schema.foreign_keys:
                alter_stmt = sql.SQL(
                    "ALTER TABLE {} ADD CONSTRAINT {} FOREIGN KEY ({}) REFERENCES {} ({})"
                ).format(
                    sql.Identifier(schema.name.lower()),
                    sql.Identifier(fk['name'].lower()),
                    sql.Identifier(fk['column'].lower()),
                    sql.Identifier(fk['ref_table'].lower()),
                    sql.Identifier(fk['ref_column'].lower())
                )
                cursor.execute(alter_stmt)

            self.connection.commit()

        except Exception as e:
            self.connection.rollback()
            raise RuntimeError(f"Failed to create foreign keys for {schema.name}: {str(e)}")

    def insert_data(self, table_name: str, columns: List[str], data: List[tuple], batch_size: int = 1000):
        """
        Insert data into a table in batches

        Args:
            table_name: Name of the table
            columns: List of column names
            data: List of tuples containing row data
            batch_size: Number of rows to insert at a time
        """
        if not data:
            return

        cursor = self.connection.cursor()

        try:
            # Build INSERT statement
            insert_stmt = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table_name.lower()),
                sql.SQL(', ').join(sql.Identifier(col.lower()) for col in columns),
                sql.SQL(', ').join(sql.Placeholder() for _ in columns)
            )

            # Insert in batches
            execute_batch(cursor, insert_stmt, data, page_size=batch_size)
            self.connection.commit()

        except Exception as e:
            self.connection.rollback()
            raise RuntimeError(f"Failed to insert data into {table_name}: {str(e)}")

    def disable_triggers(self, table_name: str):
        """Disable triggers for a table to speed up bulk insert"""
        cursor = self.connection.cursor()
        cursor.execute(sql.SQL("ALTER TABLE {} DISABLE TRIGGER ALL").format(
            sql.Identifier(table_name.lower())
        ))
        self.connection.commit()

    def enable_triggers(self, table_name: str):
        """Re-enable triggers for a table"""
        cursor = self.connection.cursor()
        cursor.execute(sql.SQL("ALTER TABLE {} ENABLE TRIGGER ALL").format(
            sql.Identifier(table_name.lower())
        ))
        self.connection.commit()

    def truncate_table(self, table_name: str):
        """Truncate a table"""
        cursor = self.connection.cursor()
        cursor.execute(sql.SQL("TRUNCATE TABLE {} CASCADE").format(
            sql.Identifier(table_name.lower())
        ))
        self.connection.commit()

    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name = %s
            )
        """, (table_name.lower(),))
        return cursor.fetchone()[0]

    def create_indexes(self, table_name: str, schema: TableSchema):
        """
        Create indexes based on foreign keys and primary keys

        Args:
            table_name: Name of the table
            schema: TableSchema object
        """
        cursor = self.connection.cursor()

        try:
            # Create indexes for foreign key columns
            for fk in schema.foreign_keys:
                index_name = f"idx_{table_name.lower()}_{fk['column'].lower()}"
                cursor.execute(sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} ({})").format(
                    sql.Identifier(index_name),
                    sql.Identifier(table_name.lower()),
                    sql.Identifier(fk['column'].lower())
                ))

            self.connection.commit()

        except Exception as e:
            self.connection.rollback()
            raise RuntimeError(f"Failed to create indexes for {table_name}: {str(e)}")

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
