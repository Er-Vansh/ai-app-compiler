import pytest
import os
import sys

# Adjust path to import from app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.llm_client import LLMClient
from app.pipeline.intent_extractor import IntentExtractor, IntentRepresentation
from app.pipeline.architect import Architect, SystemArchitecture
from app.pipeline.schema_generator import SchemaGenerator, GeneratedSchemas
from app.pipeline.validator import Validator, ValidationError
from app.pipeline.repair_engine import RepairEngine
from app.runtime.db_runtime import DBRuntime
from app.runtime.api_runtime import APIRuntime
from app.schemas.db_schema import DBSchema, TableDefinition, ColumnDefinition
from app.schemas.api_schema import APISchema, RouteDefinition
from app.schemas.ui_schema import UISchema
from app.schemas.auth_business_schema import AuthSchema, AuthRule, BusinessLogicSchema, ValidationRule

@pytest.fixture
def db_runtime():
    # Setup test DB
    test_db_path = "test_runtime.db"
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except Exception:
            pass
            
    runtime = DBRuntime(test_db_path)
    yield runtime
    
    # Teardown test DB
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except Exception:
            pass

@pytest.fixture
def mock_architecture():
    return SystemArchitecture(
        entities=["users", "contacts"],
        pages=["Dashboard", "Contacts"],
        permissions={
            "admin": ["view_dashboard", "manage_contacts"],
            "user": ["view_dashboard"]
        },
        relationships=[],
        flows=[],
        modules=[]
    )

@pytest.fixture
def mock_schemas():
    return GeneratedSchemas(
        db=DBSchema(
            tables=[
                TableDefinition(
                    name="users",
                    columns=[
                        ColumnDefinition(name="id", type="INTEGER", primary_key=True),
                        ColumnDefinition(name="email", type="TEXT", nullable=False, unique=True)
                    ]
                ),
                TableDefinition(
                    name="contacts",
                    columns=[
                        ColumnDefinition(name="id", type="INTEGER", primary_key=True),
                        ColumnDefinition(name="name", type="TEXT", nullable=False),
                        ColumnDefinition(name="assigned_to", type="INTEGER", foreign_key="users.id")
                    ]
                )
            ]
        ),
        api=APISchema(
            routes=[
                RouteDefinition(
                    path="/contacts",
                    method="GET",
                    description="Get contacts list",
                    summary="Get contacts",
                    response_model="Contact[]",
                    handler_code_hint="read_all",
                    target_table="contacts"
                ),
                RouteDefinition(
                    path="/contacts",
                    method="POST",
                    description="Create contact profile",
                    summary="Create contact",
                    request_body={"name": "str", "assigned_to": "int"},
                    response_model="Contact",
                    handler_code_hint="create",
                    target_table="contacts"
                )
            ]
        ),
        ui=UISchema(pages=[]),
        auth=AuthSchema(
            rules=[
                AuthRule(path="/contacts", method="GET", roles_allowed=["admin", "user"]),
                AuthRule(path="/contacts", method="POST", roles_allowed=["admin"])
            ]
        ),
        business=BusinessLogicSchema(
            validations=[
                ValidationRule(table="contacts", field="name", rule_type="min_length", params={"value": 1})
            ]
        )
    )

def test_db_runtime_initialization_and_crud(db_runtime, mock_schemas):
    # Initialize DB tables from schemas
    db_runtime.init_db(mock_schemas.db)
    
    # Verify tables created by performing inserts
    user_id = db_runtime.insert_record("users", {"email": "test@user.com"})
    assert user_id > 0
    
    contact_id = db_runtime.insert_record("contacts", {"name": "Alice Smith", "assigned_to": user_id})
    assert contact_id > 0
    
    # Test Query
    users = db_runtime.get_records("users")
    assert len(users) == 1
    assert users[0]["email"] == "test@user.com"
    
    contacts = db_runtime.get_records("contacts", {"assigned_to": user_id})
    assert len(contacts) == 1
    assert contacts[0]["name"] == "Alice Smith"

    # Test Update
    updated = db_runtime.update_record("contacts", contact_id, {"name": "Alice Johnson"})
    assert updated is True
    
    updated_contact = db_runtime.get_record_by_id("contacts", contact_id)
    assert updated_contact["name"] == "Alice Johnson"

    # Test Delete
    deleted = db_runtime.delete_record("contacts", contact_id)
    assert deleted is True
    assert db_runtime.get_record_by_id("contacts", contact_id) is None

def test_validator_detects_inconsistencies(mock_schemas, mock_architecture):
    validator = Validator()
    
    # 1. Test clean schemas validation
    res = validator.validate(mock_schemas, mock_architecture)
    assert res.valid is True
    assert len(res.errors) == 0
    
    # 2. Inject DB mismatch in API schema (API references non-existent table)
    bad_api_schema = mock_schemas.model_copy(deep=True)
    bad_api_schema.api.routes[0].target_table = "non_existent_table"
    
    res = validator.validate(bad_api_schema, mock_architecture)
    assert res.valid is False
    assert any(err.type == "missing_table" for err in res.errors)

    # 3. Inject Foreign Key target error (FK points to invalid table)
    bad_db_schema = mock_schemas.model_copy(deep=True)
    bad_db_schema.db.tables[1].columns[2].foreign_key = "non_existent_table.id"
    
    res = validator.validate(bad_db_schema, mock_architecture)
    assert res.valid is False
    assert any(err.type == "invalid_fk_target_table" for err in res.errors)

    # 4. Inject invalid Role error in Auth Schema
    bad_auth_schema = mock_schemas.model_copy(deep=True)
    bad_auth_schema.auth.rules[0].roles_allowed.append("hacker_role")
    
    res = validator.validate(bad_auth_schema, mock_architecture)
    assert res.valid is False
    assert any(err.type == "invalid_role" for err in res.errors)

def test_api_runtime_rbac_restrictions(mock_schemas, db_runtime):
    api_runtime = APIRuntime(db_runtime)
    
    # Build dynamic router mapping schemas
    router = api_runtime.build_router(mock_schemas)
    
    # Test internal authorization checks directly
    # /contacts GET allows 'admin' and 'user'
    try:
        api_runtime._check_authorization("/contacts", "GET", "admin")
        api_runtime._check_authorization("/contacts", "GET", "user")
    except Exception:
        pytest.fail("Valid roles admin/user were incorrectly blocked from /contacts GET.")
        
    # /contacts GET denies 'guest'
    with pytest.raises(Exception) as excinfo:
        api_runtime._check_authorization("/contacts", "GET", "guest")
    assert "Permission Denied" in str(excinfo.value)
    
    # /contacts POST allows 'admin'
    try:
        api_runtime._check_authorization("/contacts", "POST", "admin")
    except Exception:
        pytest.fail("Admin role was incorrectly blocked from /contacts POST.")
        
    # /contacts POST denies 'user'
    with pytest.raises(Exception) as excinfo:
        api_runtime._check_authorization("/contacts", "POST", "user")
    assert "Permission Denied" in str(excinfo.value)
