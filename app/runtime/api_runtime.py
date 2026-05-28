import logging
import re
from typing import Dict, Any, List, Optional, Type
from fastapi import APIRouter, FastAPI, Request, HTTPException, Depends, Header
from pydantic import create_model, BaseModel
from app.runtime.db_runtime import DBRuntime
from app.pipeline.schema_generator import GeneratedSchemas
from app.schemas.api_schema import RouteDefinition
from app.schemas.auth_business_schema import AuthRule

logger = logging.getLogger("api_runtime")

class APIRuntime:
    def __init__(self, db_runtime: DBRuntime):
        self.db_runtime = db_runtime
        self.router: Optional[APIRouter] = None
        self.active_schemas: Optional[GeneratedSchemas] = None

    def _check_authorization(self, path: str, method: str, user_role: str = "guest") -> None:
        """
        Enforces Role-Based Access Control (RBAC) rules.
        """
        if not self.active_schemas:
            return

        auth_schema = self.active_schemas.auth
        # Normalize method
        method = method.upper()

        # Find matching rule
        allowed_roles = None
        for rule in auth_schema.rules:
            # Simple direct path match, or match template parameters (e.g. /contacts/{id} matches /contacts/1)
            # Replace {param} placeholders with a wildcard regex equivalent or do a simple split comparison
            rule_path_parts = rule.path.strip("/").split("/")
            actual_path_parts = path.strip("/").split("/")

            if len(rule_path_parts) == len(actual_path_parts):
                match = True
                for rp, ap in zip(rule_path_parts, actual_path_parts):
                    if rp.startswith("{") and rp.endswith("}"):
                        continue  # Dynamic parameter matches anything
                    if rp != ap:
                        match = False
                        break
                if match:
                    if rule.method == "*" or rule.method.upper() == method:
                        allowed_roles = rule.roles_allowed
                        break

        # If a rule matches, user_role must be authorized
        if allowed_roles is not None:
            if user_role not in allowed_roles:
                logger.warning(f"Access DENIED for role '{user_role}' on {method} {path}. Allowed: {allowed_roles}")
                raise HTTPException(
                    status_code=403, 
                    detail=f"Permission Denied. Role '{user_role}' is not authorized to access this resource."
                )
        else:
            # Default fallback: if auth schema contains rules but this endpoint is completely unmapped, 
            # we allow it, or if it is authentication, we allow it.
            pass

    def build_router(self, schemas: GeneratedSchemas) -> APIRouter:
        """
        Dynamically constructs an APIRouter containing routes defined in the API Schema.
        """
        self.active_schemas = schemas
        router = APIRouter(prefix="/compiled")
        
        type_map = {
            "str": str, 
            "int": int, 
            "float": float, 
            "bool": bool, 
            "dict": dict, 
            "list": list
        }

        # Table lookup map for business logic constraints validation
        business_validations = {}
        for val in schemas.business.validations:
            if val.table not in business_validations:
                business_validations[val.table] = []
            business_validations[val.table].append(val)

        def apply_business_validations(table_name: str, data: Dict[str, Any]):
            """Programmatically runs validation constraints defined in the Business Schema."""
            rules = business_validations.get(table_name, [])
            for r in rules:
                field = r.field
                if field not in data:
                    continue
                val = data[field]
                
                if r.rule_type == "min_length" and val is not None:
                    # Expect string min length, or numeric min value
                    min_val = r.params.get("value", 0)
                    if isinstance(val, str) and len(val) < min_val:
                        raise HTTPException(status_code=422, detail=f"Validation failed: Field '{field}' must be at least {min_val} characters.")
                    elif (isinstance(val, int) or isinstance(val, float)) and val < min_val:
                        raise HTTPException(status_code=422, detail=f"Validation failed: Field '{field}' must be at least {min_val}.")
                        
                elif r.rule_type == "max_value" and val is not None:
                    max_val = r.params.get("value", 0)
                    if (isinstance(val, int) or isinstance(val, float)) and val > max_val:
                        raise HTTPException(status_code=422, detail=f"Validation failed: Field '{field}' cannot exceed {max_val}.")
                        
                elif r.rule_type == "email" and val:
                    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
                    if not re.match(pattern, str(val)):
                        raise HTTPException(status_code=422, detail=f"Validation failed: Field '{field}' must be a valid email address.")
                        
                elif r.rule_type == "regex" and val:
                    pattern = r.params.get("pattern", "")
                    if pattern and not re.match(pattern, str(val)):
                        raise HTTPException(status_code=422, detail=f"Validation failed: Field '{field}' does not match pattern {pattern}.")

        # Register each route
        for route in schemas.api.routes:
            path = route.path
            method = route.method.upper()
            target_table = route.target_table
            hint = route.handler_code_hint
            
            # 1. Create Pydantic model for Request Body if specified
            RequestModel = None
            if route.request_body:
                fields = {}
                for k, v in route.request_body.items():
                    # Map string type representation to python type
                    py_type = type_map.get(v.lower(), str)
                    fields[k] = (Optional[py_type], None) # Allow nullable/optional fields
                RequestModel = create_model(f"Body_{target_table}_{hint}", **fields)

            # Factory function to generate clean closure-bound API handlers
            def create_handler(
                t_table: str = target_table, 
                h_hint: str = hint, 
                req_model: Optional[Type[BaseModel]] = RequestModel,
                route_path: str = path
            ):
                # We define handler parameters dynamically based on needs.
                # All handlers accept Request (to read paths, methods), and X-User-Role header for RBAC
                async def dynamic_handler(
                    request: Request,
                    id: Optional[int] = None,
                    x_user_role: str = Header("guest", alias="X-User-Role"),
                    body: Any = None
                ):
                    # Enforce RBAC
                    self._check_authorization(request.url.path, request.method, x_user_role)

                    # Extract query parameters for filters
                    filters = {}
                    if request.query_params:
                        for k, v in request.query_params.items():
                            filters[k] = v

                    # Handle CRUD Operations
                    try:
                        if h_hint == "create":
                            body_data = body or {}
                            if hasattr(body_data, "model_dump"):
                                body_data = body_data.model_dump()
                            elif isinstance(body_data, BaseModel):
                                body_data = body_data.dict()
                            
                            # Clean up None values
                            body_data = {k: v for k, v in body_data.items() if v is not None}
                            
                            # Apply Business validations
                            apply_business_validations(t_table, body_data)
                            
                            new_id = self.db_runtime.insert_record(t_table, body_data)
                            return self.db_runtime.get_record_by_id(t_table, new_id)

                        elif h_hint == "read_all":
                            return self.db_runtime.get_records(t_table, filters)

                        elif h_hint == "read_one":
                            # Extract 'id' parameter from path
                            path_id = request.path_params.get("id") or id
                            if path_id is None:
                                raise HTTPException(status_code=400, detail="Missing required ID parameter in route path.")
                            rec = self.db_runtime.get_record_by_id(t_table, int(path_id))
                            if not rec:
                                raise HTTPException(status_code=404, detail=f"Record not found in table '{t_table}' for ID {path_id}.")
                            return rec

                        elif h_hint == "update":
                            path_id = request.path_params.get("id") or id
                            if path_id is None:
                                raise HTTPException(status_code=400, detail="Missing required ID parameter in route path.")
                            
                            body_data = body or {}
                            if hasattr(body_data, "model_dump"):
                                body_data = body_data.model_dump()
                            
                            # Clean updates
                            body_data = {k: v for k, v in body_data.items() if v is not None}
                            
                            # Apply validations
                            apply_business_validations(t_table, body_data)
                            
                            updated = self.db_runtime.update_record(t_table, int(path_id), body_data)
                            if not updated:
                                raise HTTPException(status_code=404, detail=f"Record not found or no changes made in table '{t_table}' for ID {path_id}.")
                            return self.db_runtime.get_record_by_id(t_table, int(path_id))

                        elif h_hint == "delete":
                            path_id = request.path_params.get("id") or id
                            if path_id is None:
                                raise HTTPException(status_code=400, detail="Missing required ID parameter in route path.")
                            
                            deleted = self.db_runtime.delete_record(t_table, int(path_id))
                            if not deleted:
                                raise HTTPException(status_code=404, detail=f"Record not found in table '{t_table}' for ID {path_id}.")
                            return {"status": "deleted", "id": int(path_id)}
                        
                        else:
                            raise HTTPException(status_code=500, detail=f"Unrecognized CRUD operation: {h_hint}")

                    except HTTPException as he:
                        raise he
                    except Exception as e:
                        logger.error(f"CRUD execution error on {h_hint} table {t_table}: {str(e)}")
                        raise HTTPException(status_code=400, detail=f"Database execution error: {str(e)}")

                return dynamic_handler

            # Register route based on HTTP method
            # In order to make FastAPI path matching work properly with paths like /contacts/{id},
            # we need to translate the path string into a valid endpoint parameter signature.
            # We can register the route directly, passing our created dynamic handler.
            handler = create_handler()
            
            # Construct a dynamic signature for FastAPI using a wrapper if body or params exist
            # So FastAPI can perform automatic request validation.
            if method == "GET":
                router.add_api_route(path, handler, methods=["GET"], summary=route.summary, description=route.description)
            elif method == "POST":
                # Inject body parameter schema into the signature so dynamic validation takes place
                # We can write a wrapper function that binds the body parameter type
                if RequestModel:
                    async def post_wrapper(
                        request: Request,
                        body: RequestModel, # type annotation matches dynamic Pydantic model
                        x_user_role: str = Header("guest", alias="X-User-Role")
                    ):
                        return await handler(request=request, body=body, x_user_role=x_user_role)
                    router.add_api_route(path, post_wrapper, methods=["POST"], summary=route.summary, description=route.description)
                else:
                    router.add_api_route(path, handler, methods=["POST"], summary=route.summary, description=route.description)
            elif method == "PUT":
                if RequestModel:
                    async def put_wrapper(
                        request: Request,
                        id: int,
                        body: RequestModel,
                        x_user_role: str = Header("guest", alias="X-User-Role")
                    ):
                        return await handler(request=request, id=id, body=body, x_user_role=x_user_role)
                    router.add_api_route(path, put_wrapper, methods=["PUT"], summary=route.summary, description=route.description)
                else:
                    router.add_api_route(path, handler, methods=["PUT"], summary=route.summary, description=route.description)
            elif method == "DELETE":
                router.add_api_route(path, handler, methods=["DELETE"], summary=route.summary, description=route.description)
                
            logger.info(f"Dynamically registered route: {method} /compiled{path}")
            
        self.router = router
        return router
