from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class RouteDefinition(BaseModel):
    path: str = Field(..., description="API endpoint path (e.g. /contacts or /contacts/{id})")
    method: str = Field(..., description="HTTP method: GET, POST, PUT, DELETE, PATCH")
    description: str = Field(..., description="Description of endpoint functionality")
    summary: str = Field(..., description="Brief summary of endpoint")
    request_body: Optional[Dict[str, str]] = Field(None, description="Request body fields mapping: field_name -> python type (e.g. {'name': 'str', 'email': 'str'})")
    query_params: Optional[Dict[str, str]] = Field(None, description="Query parameters mapping: param_name -> python type")
    response_model: str = Field(..., description="Response model type (e.g. Contact, Contact[], User)")
    handler_code_hint: str = Field(..., description="CRUD operation type: 'create', 'read_all', 'read_one', 'update', 'delete'")
    target_table: str = Field(..., description="Target database table for CRUD operations")

class APISchema(BaseModel):
    routes: List[RouteDefinition] = Field(..., description="List of API routes to expose in the runtime")
