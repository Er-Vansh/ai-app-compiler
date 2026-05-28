import sqlite3
import os
import logging
from typing import List, Dict, Any, Optional
from app.schemas.db_schema import DBSchema, TableDefinition

logger = logging.getLogger("db_runtime")

class DBRuntime:
    def __init__(self, db_path: str = "runtime.db"):
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        # Enable foreign key constraint enforcement in SQLite
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self, schema: DBSchema) -> None:
        """
        Dynamically builds the database tables according to the DB Schema definition.
        Drops existing tables first to ensure a clean state.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Disable foreign keys temporarily to drop tables in any order
            cursor.execute("PRAGMA foreign_keys = OFF;")
            
            # Retrieve list of current tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            existing_tables = [row['name'] for row in cursor.fetchall() if not row['name'].startswith('sqlite_')]
            
            for t in existing_tables:
                cursor.execute(f"DROP TABLE IF EXISTS {t};")
                logger.info(f"Dropped existing table '{t}'")
                
            cursor.execute("PRAGMA foreign_keys = ON;")
            
            # Create new tables
            for table in schema.tables:
                sql = self._build_create_table_sql(table)
                logger.info(f"Executing SQL: {sql}")
                cursor.execute(sql)
                
                # Create indexes
                for idx_col in table.indexes:
                    idx_name = f"idx_{table.name}_{idx_col}"
                    cursor.execute(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table.name} ({idx_col});")
                    logger.info(f"Created index on {table.name}({idx_col})")
                    
            conn.commit()
            logger.info("Database runtime initialized successfully.")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to initialize database: {str(e)}")
            raise e
        finally:
            conn.close()

    def _build_create_table_sql(self, table: TableDefinition) -> str:
        column_defs = []
        fk_defs = []
        
        for col in table.columns:
            def_str = f"{col.name} {col.type}"
            if col.primary_key:
                def_str += " PRIMARY KEY"
                # Autoincrement for INTEGER primary keys in SQLite
                if col.type.upper() == "INTEGER":
                    def_str += " AUTOINCREMENT"
            if not col.nullable:
                def_str += " NOT NULL"
            if col.unique:
                def_str += " UNIQUE"
            if col.default is not None:
                # Handle string defaults
                if isinstance(col.default, str):
                    def_str += f" DEFAULT '{col.default}'"
                else:
                    def_str += f" DEFAULT {col.default}"
                    
            column_defs.append(def_str)
            
            if col.foreign_key:
                # format is target_table.target_column (e.g. users.id)
                ref_parts = col.foreign_key.split('.')
                if len(ref_parts) == 2:
                    ref_table, ref_col = ref_parts
                    fk_defs.append(
                        f"FOREIGN KEY ({col.name}) REFERENCES {ref_table} ({ref_col}) ON DELETE CASCADE"
                    )
                    
        all_defs = column_defs + fk_defs
        sql = f"CREATE TABLE IF NOT EXISTS {table.name} (\n  " + ",\n  ".join(all_defs) + "\n);"
        return sql

    # CRUD HELPERS

    def insert_record(self, table_name: str, record: Dict[str, Any]) -> int:
        """Inserts a record and returns the primary key ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Filter out id if None (allow autoincrement)
        record = {k: v for k, v in record.items() if not (k == 'id' and v is None)}
        
        columns = ", ".join(record.keys())
        placeholders = ", ".join(["?" for _ in record])
        values = list(record.values())
        
        sql = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders});"
        
        try:
            cursor.execute(sql, values)
            conn.commit()
            last_id = cursor.lastrowid
            return last_id or 0
        except Exception as e:
            conn.rollback()
            logger.error(f"Insert error in table '{table_name}': {str(e)}")
            raise e
        finally:
            conn.close()

    def get_records(self, table_name: str, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Queries records from a table with optional filter dictionary."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        sql = f"SELECT * FROM {table_name}"
        values = []
        
        if filters:
            conditions = []
            for k, v in filters.items():
                conditions.append(f"{k} = ?")
                values.append(v)
            sql += " WHERE " + " AND ".join(conditions)
            
        try:
            cursor.execute(sql, values)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Query error in table '{table_name}': {str(e)}")
            raise e
        finally:
            conn.close()

    def get_record_by_id(self, table_name: str, record_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves a single record by its primary key ID."""
        records = self.get_records(table_name, {"id": record_id})
        return records[0] if records else None

    def update_record(self, table_name: str, record_id: int, updates: Dict[str, Any]) -> bool:
        """Updates columns in a table for a given record ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Filter out primary key updates
        updates = {k: v for k, v in updates.items() if k != 'id'}
        if not updates:
            return False
            
        set_clause = ", ".join([f"{k} = ?" for k in updates])
        values = list(updates.values()) + [record_id]
        
        sql = f"UPDATE {table_name} SET {set_clause} WHERE id = ?;"
        
        try:
            cursor.execute(sql, values)
            conn.commit()
            affected = cursor.rowcount
            return affected > 0
        except Exception as e:
            conn.rollback()
            logger.error(f"Update error in table '{table_name}' id {record_id}: {str(e)}")
            raise e
        finally:
            conn.close()

    def delete_record(self, table_name: str, record_id: int) -> bool:
        """Deletes a record by its ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        sql = f"DELETE FROM {table_name} WHERE id = ?;"
        
        try:
            cursor.execute(sql, [record_id])
            conn.commit()
            affected = cursor.rowcount
            return affected > 0
        except Exception as e:
            conn.rollback()
            logger.error(f"Delete error in table '{table_name}' id {record_id}: {str(e)}")
            raise e
        finally:
            conn.close()
