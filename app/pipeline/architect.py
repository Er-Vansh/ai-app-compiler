from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from app.llm_client import LLMClient
from app.pipeline.intent_extractor import IntentRepresentation

class Relationship(BaseModel):
    source: str = Field(..., description="Source entity name, e.g. users")
    target: str = Field(..., description="Target entity name, e.g. contacts")
    type: str = Field(..., description="Relationship type: 'one-to-one', 'one-to-many', 'many-to-many'")

class SystemArchitecture(BaseModel):
    entities: List[str] = Field(..., description="Database entity/table names in lowercase plurals, e.g. ['users', 'contacts', 'transactions']")
    pages: List[str] = Field(..., description="Frontend view pages, e.g. ['Login', 'Dashboard', 'Contacts']")
    permissions: Dict[str, List[str]] = Field(..., description="Role-to-permission mapping, e.g. {'admin': ['view_dashboard', 'manage_contacts']}")
    relationships: List[Relationship] = Field(default_factory=list, description="Relationships between entities")
    flows: List[str] = Field(default_factory=list, description="User or system process flows described in high-level steps")
    modules: List[str] = Field(default_factory=list, description="System components/modules, e.g. ['AuthModule', 'ContactsModule']")

class Architect:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def design(self, intent: IntentRepresentation, api_key: Optional[str] = None, use_fallback: bool = True) -> SystemArchitecture:
        system_instruction = """
        You are the System Design Layer (Architect) of an AI App Compiler.
        Your task is to take a structured Intent Representation and convert it into a concrete system architecture.
        You must produce:
        1. entities: Lowercase plural names of tables/entities needed, e.g., ['users', 'contacts', 'transactions'].
        2. pages: Frontend views/routes needed, e.g., ['Login', 'Dashboard', 'Contacts'].
        3. permissions: Dictionary mapping each role from the intent to a list of allowed permissions (actions/pages).
        4. relationships: Entity links, including source, target, and cardinality type (e.g. users -> contacts is one-to-many).
        5. flows: High-level user journeys.
        6. modules: Logical code blocks/modules.
        """
        
        # We pass intent's JSON string as input to the LLM
        prompt = intent.model_dump_json()
        
        architect_data = self.llm_client.generate_json(
            prompt=prompt,
            system_instruction=system_instruction,
            response_model=SystemArchitecture,
            custom_api_key=api_key,
            use_fallback=use_fallback
        )
        
        return architect_data
