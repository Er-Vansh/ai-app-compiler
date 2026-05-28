from pydantic import BaseModel, Field
from typing import Optional
from app.llm_client import LLMClient
from app.pipeline.architect import SystemArchitecture
from app.schemas.db_schema import DBSchema
from app.schemas.api_schema import APISchema
from app.schemas.ui_schema import UISchema
from app.schemas.auth_business_schema import AuthSchema, BusinessLogicSchema

class GeneratedSchemas(BaseModel):
    db: DBSchema = Field(..., description="Database schema definition (tables, columns, foreign keys)")
    api: APISchema = Field(..., description="API schema definition (routes, methods, requests, responses)")
    ui: UISchema = Field(..., description="UI view components and page definitions")
    auth: AuthSchema = Field(..., description="Authentication & authorization access control rules")
    business: BusinessLogicSchema = Field(..., description="Business validation constraints and logic hooks")

class SchemaGenerator:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def generate(self, architecture: SystemArchitecture, api_key: Optional[str] = None, use_fallback: bool = True) -> GeneratedSchemas:
        system_instruction = """
        You are the Schema Generator layer of an AI App Compiler.
        Your task is to take a System Architecture and generate a comprehensive suite of 5 validated, structurally typed schemas:
        1. db: SQLite schemas. For columns, include data types (TEXT, INTEGER, REAL), nullable status, unique, primary keys, and foreign keys. Foreign keys MUST refer to valid fields in target tables (format: 'table_name.column_name', e.g., 'users.id').
        2. api: FastAPI API routes. Routes should specify: path (e.g. '/contacts' or '/contacts/{id}'), method, query_params, request_body fields, response_model representation (like 'Contact' or 'Contact[]'), target_table in DB, and handler_code_hint ('create', 'read_all', 'read_one', 'update', 'delete').
        3. ui: UI pages matching the architect's list. Each page contains a list of UI components. Components have a name, type ('table', 'form', 'chart', 'card'), props, and event handlers.
        4. auth: RBAC authorization mapping. Specify which paths/methods are allowed for which roles.
        5. business: Custom field level constraints (min_length, max_value, regex) mapping to database fields.

        Ensure absolute cross-layer consistency:
        - DB table columns referenced in API routes or UI fields MUST exist in the DB schema.
        - API paths in Auth Rules MUST match registered routes.
        - Roles in Auth Rules MUST exist in the system architecture.
        """
        
        prompt = architecture.model_dump_json()
        
        schemas = self.llm_client.generate_json(
            prompt=prompt,
            system_instruction=system_instruction,
            response_model=GeneratedSchemas,
            custom_api_key=api_key,
            use_fallback=use_fallback
        )
        
        return schemas
