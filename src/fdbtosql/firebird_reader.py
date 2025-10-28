"""
Firebird Database Reader Module
Handles connection and data extraction from Firebird databases
"""

import fdb
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class TableSchema:
    """Represents a table schema"""
    name: str
    columns: List[Dict[str, Any]]
    primary_keys: List[str]
    foreign_keys: List[Dict[str, Any]]


class FirebirdReader:
    """Reads data and schema from Firebird databases"""

    def __init__(self, db_path: str, user: str = 'SYSDBA', password: str = 'masterkey', charset: str = 'UTF8'):
        """
        Initialize Firebird connection

        Args:
            db_path: Path to the .fdb file
            user: Database username
            password: Database password
            charset: Character encoding
        """
        self.db_path = db_path
        self.user = user
        self.password = password
        self.charset = charset
        self.connection = None

    def connect(self):
        """Establish connection to Firebird database"""
        try:
            self.connection = fdb.connect(
                dsn=self.db_path,
                user=self.user,
                password=self.password,
                charset=self.charset
            )
            return True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Firebird database: {str(e)}")

    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def get_tables(self) -> List[str]:
        """Get list of all user tables"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT TRIM(RDB$RELATION_NAME)
            FROM RDB$RELATIONS
            WHERE RDB$SYSTEM_FLAG = 0 AND RDB$VIEW_BLR IS NULL
            ORDER BY RDB$RELATION_NAME
        """)
        return [row[0] for row in cursor.fetchall()]

    def get_table_schema(self, table_name: str) -> TableSchema:
        """
        Get complete schema for a table

        Args:
            table_name: Name of the table

        Returns:
            TableSchema object with columns, primary keys, and foreign keys
        """
        cursor = self.connection.cursor()

        # Get columns
        cursor.execute("""
            SELECT
                TRIM(rf.RDB$FIELD_NAME) as field_name,
                TRIM(f.RDB$FIELD_TYPE) as field_type,
                f.RDB$FIELD_LENGTH as field_length,
                f.RDB$FIELD_SCALE as field_scale,
                f.RDB$FIELD_PRECISION as field_precision,
                rf.RDB$NULL_FLAG as not_null,
                TRIM(f.RDB$FIELD_SUB_TYPE) as field_subtype
            FROM RDB$RELATION_FIELDS rf
            JOIN RDB$FIELDS f ON rf.RDB$FIELD_SOURCE = f.RDB$FIELD_NAME
            WHERE rf.RDB$RELATION_NAME = ?
            ORDER BY rf.RDB$FIELD_POSITION
        """, (table_name,))

        columns = []
        for row in cursor.fetchall():
            columns.append({
                'name': row[0],
                'type': self._map_firebird_type(row[1], row[2], row[3], row[4], row[6]),
                'nullable': row[5] is None,
                'length': row[2],
                'scale': row[3],
                'precision': row[4]
            })

        # Get primary keys
        cursor.execute("""
            SELECT TRIM(sg.RDB$FIELD_NAME)
            FROM RDB$RELATION_CONSTRAINTS rc
            JOIN RDB$INDEX_SEGMENTS sg ON rc.RDB$INDEX_NAME = sg.RDB$INDEX_NAME
            WHERE rc.RDB$RELATION_NAME = ? AND rc.RDB$CONSTRAINT_TYPE = 'PRIMARY KEY'
            ORDER BY sg.RDB$FIELD_POSITION
        """, (table_name,))

        primary_keys = [row[0] for row in cursor.fetchall()]

        # Get foreign keys
        cursor.execute("""
            SELECT
                TRIM(rc.RDB$CONSTRAINT_NAME) as fk_name,
                TRIM(idx.RDB$FIELD_NAME) as column_name,
                TRIM(rc2.RDB$RELATION_NAME) as ref_table,
                TRIM(idx2.RDB$FIELD_NAME) as ref_column
            FROM RDB$RELATION_CONSTRAINTS rc
            JOIN RDB$REF_CONSTRAINTS ref ON rc.RDB$CONSTRAINT_NAME = ref.RDB$CONSTRAINT_NAME
            JOIN RDB$RELATION_CONSTRAINTS rc2 ON ref.RDB$CONST_NAME_UQ = rc2.RDB$CONSTRAINT_NAME
            JOIN RDB$INDEX_SEGMENTS idx ON rc.RDB$INDEX_NAME = idx.RDB$INDEX_NAME
            JOIN RDB$INDEX_SEGMENTS idx2 ON rc2.RDB$INDEX_NAME = idx2.RDB$INDEX_NAME
            WHERE rc.RDB$RELATION_NAME = ? AND rc.RDB$CONSTRAINT_TYPE = 'FOREIGN KEY'
        """, (table_name,))

        foreign_keys = []
        for row in cursor.fetchall():
            foreign_keys.append({
                'name': row[0],
                'column': row[1],
                'ref_table': row[2],
                'ref_column': row[3]
            })

        return TableSchema(
            name=table_name,
            columns=columns,
            primary_keys=primary_keys,
            foreign_keys=foreign_keys
        )

    def get_table_data(self, table_name: str, batch_size: int = 1000):
        """
        Get all data from a table in batches

        Args:
            table_name: Name of the table
            batch_size: Number of rows to fetch at a time

        Yields:
            Batches of rows as lists of tuples
        """
        cursor = self.connection.cursor()
        cursor.execute(f'SELECT * FROM {table_name}')

        while True:
            rows = cursor.fetchmany(batch_size)
            if not rows:
                break
            yield rows

    def get_table_row_count(self, table_name: str) -> int:
        """Get total number of rows in a table"""
        cursor = self.connection.cursor()
        cursor.execute(f'SELECT COUNT(*) FROM {table_name}')
        return cursor.fetchone()[0]

    def _map_firebird_type(self, fb_type: int, length: Optional[int],
                          scale: Optional[int], precision: Optional[int],
                          subtype: Optional[int]) -> str:
        """
        Map Firebird data types to PostgreSQL types

        Args:
            fb_type: Firebird type code
            length: Field length
            scale: Field scale
            precision: Field precision
            subtype: Field subtype

        Returns:
            PostgreSQL type name
        """
        type_map = {
            7: 'SMALLINT',
            8: 'INTEGER',
            10: 'FLOAT',
            12: 'DATE',
            13: 'TIME',
            14: 'CHAR',
            16: 'BIGINT',
            27: 'DOUBLE PRECISION',
            35: 'TIMESTAMP',
            37: 'VARCHAR',
            261: 'TEXT',  # BLOB text
        }

        pg_type = type_map.get(fb_type, 'TEXT')

        # Handle special cases
        if fb_type == 14 and length:  # CHAR
            pg_type = f'CHAR({length})'
        elif fb_type == 37 and length:  # VARCHAR
            pg_type = f'VARCHAR({length})'
        elif fb_type in (7, 8, 16) and scale and scale < 0:  # Numeric with scale
            pg_type = f'NUMERIC({precision or 18}, {abs(scale)})'

        return pg_type

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
