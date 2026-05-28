import logging
from typing import Optional, Dict, Any, List
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.llm_client import LLMClient
from app.pipeline.intent_extractor import IntentExtractor, IntentRepresentation
from app.pipeline.architect import Architect, SystemArchitecture
from app.pipeline.schema_generator import SchemaGenerator, GeneratedSchemas
from app.pipeline.validator import Validator, ValidationResult, ValidationError
from app.pipeline.repair_engine import RepairEngine
from app.runtime.db_runtime import DBRuntime
from app.runtime.api_runtime import APIRuntime

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main")

app = FastAPI(
    title="AI App Compiler API",
    description="Compiles Natural Language Prompts into Executable SQLite DBs & FastAPI routes.",
    version="1.0.0"
)

# CORS middleware for cross-origin local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate Core Engines
llm_client = LLMClient()
intent_extractor = IntentExtractor(llm_client)
architect = Architect(llm_client)
schema_generator = SchemaGenerator(llm_client)
validator = Validator()
repair_engine = RepairEngine(llm_client, validator)

db_runtime = DBRuntime(db_path="runtime.db")
api_runtime = APIRuntime(db_runtime)

# Active compiled state
current_compiled_state: Dict[str, Any] = {
    "prompt": None,
    "intent": None,
    "architecture": None,
    "schemas": None,
    "validation_result": None,
    "repair_logs": [],
    "status": "idle"
}

class CompileRequest(BaseModel):
    prompt: str
    api_key: Optional[str] = None
    use_fallback: bool = True

@app.post("/api/compile")
async def compile_app(req: CompileRequest):
    """
    Executes the complete multi-stage AI compilation pipeline.
    """
    if not req.prompt or not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Application prompt cannot be empty.")

    logger.info(f"Starting compilation for prompt: '{req.prompt}'")
    current_compiled_state["prompt"] = req.prompt
    current_compiled_state["repair_logs"] = []
    current_compiled_state["status"] = "compiling"

    try:
        # Step 1: Intent Extraction
        logger.info("Pipeline Step 1: Extracting Intent")
        intent = intent_extractor.extract(req.prompt, api_key=req.api_key, use_fallback=req.use_fallback)
        current_compiled_state["intent"] = intent.dict()

        # Step 2: System Architecture Design
        logger.info("Pipeline Step 2: Architecture Design")
        arch = architect.design(intent, api_key=req.api_key, use_fallback=req.use_fallback)
        current_compiled_state["architecture"] = arch.dict()

        # Step 3: Schema Generation
        logger.info("Pipeline Step 3: Generating Schemas")
        schemas = schema_generator.generate(arch, api_key=req.api_key, use_fallback=req.use_fallback)
        
        # Step 4: Validation
        logger.info("Pipeline Step 4: Validating Schemas")
        val_result = validator.validate(schemas, arch)
        
        # Step 5: Repair Engine (Iterative Repair if validation failed)
        repair_needed = not val_result.valid
        repaired_schemas = schemas
        
        if repair_needed:
            logger.info("Pipeline Step 5: Schema Inconsistencies Found. Triggering Repair Engine...")
            current_compiled_state["repair_logs"].append({
                "message": f"Validator detected {len(val_result.errors)} cross-layer inconsistencies. Repairing...",
                "errors": [err.dict() for err in val_result.errors]
            })
            
            repaired_schemas = repair_engine.repair(
                schemas=schemas,
                validation_result=val_result,
                architecture=arch,
                api_key=req.api_key,
                use_fallback=req.use_fallback
            )
            # Recheck validation after repair
            val_result = validator.validate(repaired_schemas, arch)
            
            current_compiled_state["repair_logs"].append({
                "message": "Repair engine execution completed.",
                "valid_after_repair": val_result.valid,
                "errors_remaining": [err.dict() for err in val_result.errors]
            })

        current_compiled_state["schemas"] = repaired_schemas.dict()
        current_compiled_state["validation_result"] = val_result.dict()

        # Fail compilation if validation remains failed after repairs
        if not val_result.valid:
            current_compiled_state["status"] = "failed"
            logger.error("Compilation failed: Schemas remain invalid after repair attempts.")
            return {
                "success": False,
                "stage": "validation",
                "state": current_compiled_state
            }

        # Step 6: Runtime Execution Layer Setup
        logger.info("Pipeline Step 6: Initializing DB Runtime SQLite tables")
        db_runtime.init_db(repaired_schemas.db)

        logger.info("Pipeline Step 7: Hot-swapping FastAPI Route Registry")
        # Deregister any previously registered dynamically-generated compiled routes
        app.router.routes = [r for r in app.router.routes if not r.path.startswith("/compiled")]
        
        # Build and register the new routes router
        new_router = api_runtime.build_router(repaired_schemas)
        app.include_router(new_router)

        current_compiled_state["status"] = "running"
        logger.info("Application compiled and mounted successfully.")

        return {
            "success": True,
            "state": current_compiled_state
        }

    except Exception as e:
        logger.error(f"Compilation pipeline crashed: {str(e)}")
        current_compiled_state["status"] = "failed"
        return {
            "success": False,
            "error": str(e),
            "state": current_compiled_state
        }

@app.post("/api/reset-db")
async def reset_db():
    """Resets the sqlite DB to empty structure matching active schemas."""
    if current_compiled_state["schemas"]:
        schemas_obj = GeneratedSchemas.model_validate(current_compiled_state["schemas"])
        db_runtime.init_db(schemas_obj.db)
        return {"status": "success", "message": "Database reset to clean compiled schemas."}
    raise HTTPException(status_code=400, detail="No active app compiled to reset database for.")

@app.get("/api/status")
async def get_status():
    """Returns compiler's active deployment state."""
    return current_compiled_state

# Serve static web files for the React/HTML interface
# HTML dashboard entry point
@app.get("/")
async def serve_dashboard():
    return FileResponse("app/static/index.html")

# Create path for static directory to store custom javascript, styles, etc.
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return HTMLResponse(content="", status_code=204)
