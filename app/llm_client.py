import os
import json
import logging
from typing import Optional, Type, Any
from pydantic import BaseModel
from openai import OpenAI
from app.pipeline.fallback_registry import find_matching_template

logger = logging.getLogger("llm_client")
logging.basicConfig(level=logging.INFO)

class LLMClient:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.groq.com/openai/v1"):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self.base_url = base_url
        self.model = "llama-3.3-70b-specdec"

    def generate_json(
        self, 
        prompt: str, 
        system_instruction: str, 
        response_model: Type[BaseModel], 
        custom_api_key: Optional[str] = None,
        use_fallback: bool = True
    ) -> BaseModel:
        """
        Queries the Groq API (via OpenAI abstraction layer) to generate structured output.
        Falls back to local pre-baked schemas if no key is present or on API failure.
        """
        api_key = custom_api_key or self.api_key
        
        # If API key is available, attempt real LLM call
        if api_key and api_key.strip():
            try:
                client = OpenAI(api_key=api_key.strip(), base_url=self.base_url)
                logger.info(f"Querying Groq API using model {self.model}")
                
                # Append instruction about returning valid JSON matching schema
                messages = [
                    {"role": "system", "content": system_instruction + "\nReturn ONLY a valid JSON object matching the requested schema structure."},
                    {"role": "user", "content": prompt}
                ]
                
                response = client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    temperature=0.1
                )
                
                content = response.choices[0].message.content
                logger.info(f"Groq API Response content: {content[:300]}...")
                
                # Load response into Pydantic model
                parsed_json = json.loads(content)
                return response_model.model_validate(parsed_json)
                
            except Exception as e:
                logger.error(f"Groq API call failed: {str(e)}")
                if not use_fallback:
                    raise e
                logger.info("Falling back to local pre-baked registry due to API failure.")
        else:
            logger.info("No Groq API Key found. Using local template fallback.")

        # Fallback Strategy: Resolve from local template
        template = find_matching_template(prompt)
        schema_name = response_model.__name__
        
        # Match Pydantic class to corresponding fallback dictionary key
        if schema_name == "IntentRepresentation":
            return response_model.model_validate(template["intent"])
        elif schema_name == "SystemArchitecture":
            return response_model.model_validate(template["architect"])
        elif schema_name == "DBSchema":
            return response_model.model_validate(template["schemas"]["db"])
        elif schema_name == "APISchema":
            return response_model.model_validate(template["schemas"]["api"])
        elif schema_name == "AuthSchema":
            return response_model.model_validate(template["schemas"]["auth"])
        elif schema_name == "BusinessLogicSchema":
            return response_model.model_validate(template["schemas"]["business"])
        elif schema_name == "UISchema":
            return response_model.model_validate(template["schemas"]["ui"])
        elif schema_name == "GeneratedSchemas":
            return response_model.model_validate(template["schemas"])
        else:
            # Catch-all: raise or construct a default instance
            logger.warning(f"Unknown response model class: {schema_name}. Attempting empty initialization.")
            try:
                return response_model()
            except Exception:
                # If required parameters prevent empty init, return template fields direct
                if "db" in schema_name.lower():
                    return response_model.model_validate(template["schemas"]["db"])
                elif "api" in schema_name.lower():
                    return response_model.model_validate(template["schemas"]["api"])
                elif "ui" in schema_name.lower():
                    return response_model.model_validate(template["schemas"]["ui"])
                raise ValueError(f"Could not map fallback schema for {schema_name}")
