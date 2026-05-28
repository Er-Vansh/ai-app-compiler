import re
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from app.pipeline.architect import SystemArchitecture
from app.pipeline.schema_generator import GeneratedSchemas

class ValidationError(BaseModel):
    type: str = Field(..., description="Error classification: missing_table, missing_column, missing_route, invalid_role, invalid_fk")
    location: str = Field(..., description="Specific location of the error, e.g. db.tables[contacts].columns[assigned_to]")
    message: str = Field(..., description="Detailed description of the inconsistency or error")

class ValidationResult(BaseModel):
    valid: bool = Field(..., description="True if no errors were found")
    errors: List[ValidationError] = Field(default_factory=list, description="List of detected errors")

class Validator:
    def __init__(self):
        pass

    def validate(self, schemas: GeneratedSchemas, architecture: SystemArchitecture) -> ValidationResult:
        errors = []

        # Extract schemas for easy access
        db_schema = schemas.db
        api_schema = schemas.api
        ui_schema = schemas.ui
        auth_schema = schemas.auth
        business_schema = schemas.business

        # Pre-build lookup maps for validation efficiency
        # 1. DB Tables and Columns Map
        db_tables = {}
        for table in db_schema.tables:
            db_tables[table.name] = {col.name: col for col in table.columns}

        # 2. API Routes Map (by path and method)
        api_routes = {}
        for route in api_schema.routes:
            api_routes[(route.path, route.method.upper())] = route

        # 3. Roles list from architecture
        defined_roles = set(architecture.permissions.keys())

        # ----------------------------------------------------
        # Rule 1: Database Foreign Key integrity
        # ----------------------------------------------------
        for table in db_schema.tables:
            for col in table.columns:
                if col.foreign_key:
                    fk_ref = col.foreign_key
                    # Foreign keys should have format 'table_name.column_name'
                    parts = fk_ref.split('.')
                    if len(parts) != 2:
                        errors.append(ValidationError(
                            type="invalid_fk_format",
                            location=f"db.tables[{table.name}].columns[{col.name}].foreign_key",
                            message=f"Foreign key reference '{fk_ref}' must be formatted as 'table.column'."
                        ))
                        continue
                    
                    target_table_name, target_column_name = parts
                    if target_table_name not in db_tables:
                        errors.append(ValidationError(
                            type="invalid_fk_target_table",
                            location=f"db.tables[{table.name}].columns[{col.name}].foreign_key",
                            message=f"Foreign key references non-existent table '{target_table_name}'."
                        ))
                    elif target_column_name not in db_tables[target_table_name]:
                        errors.append(ValidationError(
                            type="invalid_fk_target_column",
                            location=f"db.tables[{table.name}].columns[{col.name}].foreign_key",
                            message=f"Foreign key references table '{target_table_name}' but the column '{target_column_name}' does not exist."
                        ))

        # ----------------------------------------------------
        # Rule 2: API Route to Database Mapping Consistency
        # ----------------------------------------------------
        for i, route in enumerate(api_schema.routes):
            target_table = route.target_table
            route_loc = f"api.routes[{i}] ({route.method} {route.path})"
            
            # Check if target table exists
            if target_table not in db_tables:
                errors.append(ValidationError(
                    type="missing_table",
                    location=f"{route_loc}.target_table",
                    message=f"API route maps to database table '{target_table}', which is not defined in the DB schema."
                ))
                continue
                
            # Check that request body parameters map to columns of target table
            if route.request_body:
                table_cols = db_tables[target_table]
                for body_field in route.request_body.keys():
                    # Ignore standard password/id checks that don't match literally
                    if body_field not in table_cols and body_field != "password":
                        # Note: Check if id is passed in request body, typically it's auto-generated
                        errors.append(ValidationError(
                            type="missing_column",
                            location=f"{route_loc}.request_body.{body_field}",
                            message=f"Request body field '{body_field}' does not correspond to any column in DB table '{target_table}'."
                        ))

        # ----------------------------------------------------
        # Rule 3: UI Pages referencing API Endpoints
        # ----------------------------------------------------
        for p_idx, page in enumerate(ui_schema.pages):
            for c_idx, comp in enumerate(page.components):
                comp_loc = f"ui.pages[{page.name}].components[{comp.name}]"
                api_endpoint = comp.props.get("api_endpoint")
                
                if api_endpoint:
                    # Resolve route params. E.g. /contacts/{id} matches /contacts/1 or API definition /contacts/{id}
                    # We look for matches in api_routes. To be simple and robust:
                    # Find if any route path matches the api_endpoint (either exactly or when parameterized)
                    matched_route = False
                    
                    # Normalize dynamic params e.g. /contacts/{id} -> /contacts/\{\w+\}
                    for (route_path, route_method) in api_routes.keys():
                        pattern = re.sub(r'\{[a-zA-Z_]+\}', r'[^/]+', route_path)
                        if re.match(f"^{pattern}$", api_endpoint):
                            matched_route = True
                            break
                            
                    if not matched_route:
                        errors.append(ValidationError(
                            type="missing_route",
                            location=f"{comp_loc}.props.api_endpoint",
                            message=f"UI component '{comp.name}' references API endpoint '{api_endpoint}', which is not defined in the API schema."
                        ))

                # Check Form Component fields map to DB or Request Body
                if comp.type == "form" and "fields" in comp.props:
                    for field in comp.props["fields"]:
                        f_name = field.get("name")
                        # For forms, if we have a table or endpoint, verify the columns
                        # Forms often submit to API routes. Find matching POST/PUT route if api_endpoint is set.
                        if api_endpoint:
                            target_table = None
                            for (route_path, route_method), route in api_routes.items():
                                if route_path == api_endpoint and route_method in ("POST", "PUT"):
                                    target_table = route.target_table
                                    break
                            
                            if target_table and target_table in db_tables:
                                if f_name not in db_tables[target_table] and f_name != "password":
                                    errors.append(ValidationError(
                                        type="missing_column",
                                        location=f"{comp_loc}.fields[{f_name}]",
                                        message=f"Form field '{f_name}' is not supported by target table '{target_table}' or POST API body."
                                    ))

        # ----------------------------------------------------
        # Rule 4: Auth Rules referencing valid Routes and Roles
        # ----------------------------------------------------
        for r_idx, rule in enumerate(auth_schema.rules):
            rule_loc = f"auth.rules[{r_idx}] ({rule.method} {rule.path})"
            
            # Check Roles
            for role in rule.roles_allowed:
                if role not in defined_roles:
                    errors.append(ValidationError(
                        type="invalid_role",
                        location=f"{rule_loc}.roles_allowed[{role}]",
                        message=f"Auth rule permits role '{role}' which is not defined in the System Architecture."
                    ))

            # Check matching API Route
            matched_api_path = False
            for (route_path, route_method) in api_routes.keys():
                # Allow wildcard matching or direct matching
                if route_path == rule.path:
                    if rule.method == "*" or route_method == rule.method.upper():
                        matched_api_path = True
                        break
            if not matched_api_path:
                errors.append(ValidationError(
                    type="missing_route",
                    location=f"{rule_loc}.path",
                    message=f"Auth rule targets endpoint '{rule.method} {rule.path}' which is not defined in the API Schema."
                ))

        # ----------------------------------------------------
        # Rule 5: Business Logic referencing valid Tables and Fields
        # ----------------------------------------------------
        for b_idx, rule in enumerate(business_schema.validations):
            rule_loc = f"business.validations[{b_idx}]"
            table = rule.table
            field = rule.field
            
            if table not in db_tables:
                errors.append(ValidationError(
                    type="missing_table",
                    location=f"{rule_loc}.table",
                    message=f"Business validation targets non-existent database table '{table}'."
                ))
            elif field not in db_tables[table]:
                errors.append(ValidationError(
                    type="missing_column",
                    location=f"{rule_loc}.field",
                    message=f"Business validation targets table '{table}' but column '{field}' does not exist in it."
                ))

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors
        )
