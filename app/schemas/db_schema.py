from pydantic import BaseModel, Field
from typing import List, Optional, Any

class ColumnDefinition(BaseModel):
    name: str = Field(..., description="Name of the column")
    type: str = Field(..., description="SQLite data type: TEXT, INTEGER, REAL, BLOB")
    primary_key: bool = Field(False, description="Is this column a primary key?")
    nullable: bool = Field(True, description="Is this column nullable?")
    unique: bool = Field(False, description="Is this column unique?")
    default: Optional[Any] = Field(None, description="Default value for the column")
    foreign_key: Optional[str] = Field(None, description="Foreign key reference, format: table_name.column_name")

class TableDefinition(BaseModel):
    name: str = Field(..., description="Name of the table")
    columns: List[ColumnDefinition] = Field(..., description="List of columns in the table")
    indexes: List[str] = Field(default_factory=list, description="Columns to index")

class DBSchema(BaseModel):
    tables: List[TableDefinition] = Field(..., description="List of tables in the database schema")
