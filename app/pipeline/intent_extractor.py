from pydantic import BaseModel, Field
from typing import List, Optional
from app.llm_client import LLMClient

class IntentRepresentation(BaseModel):
    app_type: str = Field(..., description="Normalized type of the application, e.g. CRM, E-Commerce, School Management")
    features: List[str] = Field(..., description="List of business features extracted, e.g. ['authentication', 'dashboard', 'payments']")
    roles: List[str] = Field(..., description="Roles identified for the application, e.g. ['admin', 'sales_rep', 'customer']")
    assumptions: List[str] = Field(default_factory=list, description="Any assumptions made to resolve ambiguities")
    missing_requirements: List[str] = Field(default_factory=list, description="List of missing features or requirements that were identified")
    ambiguities: List[str] = Field(default_factory=list, description="Unclear requirements or potential conflicts in the prompt")

class IntentExtractor:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def extract(self, prompt: str, api_key: Optional[str] = None, use_fallback: bool = True) -> IntentRepresentation:
        system_instruction = """
        You are the Intent Extraction layer of an AI App Compiler.
        Your task is to analyze the user's natural language application prompt and extract:
        1. Normalized application type (app_type).
        2. Key business features (features).
        3. User roles required (roles).
        4. Any critical assumptions you make (assumptions).
        5. Identified missing requirements (missing_requirements).
        6. Ambiguities or conflicting rules in the request (ambiguities).

        Normalize terms (e.g., 'login' or 'signup' should map to 'authentication').
        If the prompt is vague (e.g. 'Build a school app'), list assumptions and missing requirements clearly.
        """
        
        # Invoke LLM
        intent_data = self.llm_client.generate_json(
            prompt=prompt,
            system_instruction=system_instruction,
            response_model=IntentRepresentation,
            custom_api_key=api_key,
            use_fallback=use_fallback
        )
        
        return intent_data
