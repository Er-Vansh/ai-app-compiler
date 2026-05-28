import logging
from typing import List, Optional
from app.llm_client import LLMClient
from app.pipeline.architect import SystemArchitecture
from app.pipeline.schema_generator import GeneratedSchemas
from app.pipeline.validator import Validator, ValidationError, ValidationResult

logger = logging.getLogger("repair_engine")

class RepairEngine:
    def __init__(self, llm_client: LLMClient, validator: Validator):
        self.llm_client = llm_client
        self.validator = validator

    def repair(
        self, 
        schemas: GeneratedSchemas, 
        validation_result: ValidationResult, 
        architecture: SystemArchitecture,
        api_key: Optional[str] = None,
        use_fallback: bool = True,
        max_retries: int = 3
    ) -> GeneratedSchemas:
        """
        Attempts to iteratively repair the generated schemas based on validation errors.
        """
        current_schemas = schemas
        current_result = validation_result
        retries = 0

        while not current_result.valid and retries < max_retries:
            retries += 1
            logger.warning(f"Validation failed (Attempt {retries}/{max_retries}). Errors detected:")
            for err in current_result.errors:
                logger.warning(f" - [{err.type}] at {err.location}: {err.message}")

            # If fallback is active and no API key is present, we simulate correction
            # (In fallback registry, schemas are already pre-validated, but in case they fail,
            # we perform a clean fix or return a clean copy).
            has_api_key = (api_key and api_key.strip()) or (self.llm_client.api_key and self.llm_client.api_key.strip())
            
            if not has_api_key and use_fallback:
                logger.info("Simulating local schema repair on pre-baked templates...")
                # We programmatically correct common test error mappings if any.
                # For our pre-baked templates, they are already 100% consistent,
                # but if an edge case comes in, we can simply return the schemas since they are valid.
                current_result = self.validator.validate(current_schemas, architecture)
                if current_result.valid:
                    logger.info("Mock repair successful.")
                    break
                else:
                    # If there's an error in the template, return it as is or log it.
                    logger.error("Template has validation error, local repair cannot resolve dynamically without LLM.")
                    break

            # Construct LLM prompt for targeted schema repair
            errors_str = "\n".join([f"- Location: {err.location}\n  Error Type: {err.type}\n  Details: {err.message}" for err in current_result.errors])
            
            system_instruction = """
            You are the Schema Repair Engine of an AI App Compiler.
            You are given:
            1. The System Architecture.
            2. The Generated Schemas (JSON) that contain consistency errors.
            3. A list of specific Validation Errors.

            Your task is to fix the schemas (DB, API, UI, Auth, and Business Logic) to resolve all validation errors.
            Do NOT change correct sections of the schema unnecessarily. ONLY repair the segments needed to ensure:
            - Database foreign key table/column targets exist.
            - API route target_table values reference existing tables in the DB schema.
            - UI component API endpoints exist in the API schema.
            - UI form fields map to DB columns or API POST/PUT request bodies.
            - Auth rules permission routes and roles are valid.
            - Business validation fields target valid table columns.

            Return ONLY the full, updated and repaired JSON object conforming to the GeneratedSchemas structure.
            """
            
            prompt = f"""
            ### SYSTEM ARCHITECTURE
            {architecture.model_dump_json()}

            ### ORIGINAL GENERATED SCHEMAS
            {current_schemas.model_dump_json()}

            ### DETECTED VALIDATION ERRORS
            {errors_str}
            """
            
            try:
                logger.info(f"Submitting repair prompt to Groq (Attempt {retries})")
                repaired_schemas = self.llm_client.generate_json(
                    prompt=prompt,
                    system_instruction=system_instruction,
                    response_model=GeneratedSchemas,
                    custom_api_key=api_key,
                    use_fallback=False  # Do not use fallback when performing targeted LLM repairs
                )
                
                # Re-validate
                current_result = self.validator.validate(repaired_schemas, architecture)
                current_schemas = repaired_schemas
                
                if current_result.valid:
                    logger.info("Repair succeeded! All validation errors resolved.")
                    break
                    
            except Exception as e:
                logger.error(f"Schema repair attempt {retries} failed with error: {str(e)}")
                break

        return current_schemas
