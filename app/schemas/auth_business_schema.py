from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class AuthRule(BaseModel):
    path: str = Field(..., description="API path patterns matching the rule (e.g. /contacts or /contacts/{id})")
    method: str = Field(..., description="HTTP method e.g. GET, POST, or '*' for all")
    roles_allowed: List[str] = Field(..., description="List of user roles authorized to invoke this endpoint")

class AuthSchema(BaseModel):
    rules: List[AuthRule] = Field(..., description="Authorization rules mapping endpoints to roles")

class ValidationRule(BaseModel):
    table: str = Field(..., description="Target database table")
    field: str = Field(..., description="Target table field")
    rule_type: str = Field(..., description="Rule type: 'min_length', 'max_value', 'regex', 'email', 'required'")
    params: Dict[str, Any] = Field(default_factory=dict, description="Rule constraints parameters (e.g. {'value': 10} or {'pattern': '^\\\\d+$'})")

class BusinessLogicSchema(BaseModel):
    validations: List[ValidationRule] = Field(..., description="Data validation rules for database entries")
    triggers: List[Dict[str, Any]] = Field(default_factory=list, description="Automated event triggers or action hooks")
