from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class ComponentDefinition(BaseModel):
    name: str = Field(..., description="Unique name of the UI component")
    type: str = Field(..., description="Component type: 'table', 'form', 'chart', 'nav', 'card', 'button', 'input', 'list'")
    props: Dict[str, Any] = Field(default_factory=dict, description="Component props (e.g. headers, title, fields, placeholders)")
    events: Dict[str, str] = Field(default_factory=dict, description="Event mapping: event_name -> action (e.g. {'click': 'submitForm', 'change': 'filterData'})")

class PageDefinition(BaseModel):
    name: str = Field(..., description="Name of the page")
    route: str = Field(..., description="Frontend routing path")
    components: List[ComponentDefinition] = Field(..., description="Components rendering in this page")

class UISchema(BaseModel):
    pages: List[PageDefinition] = Field(..., description="List of pages rendering in the web application")
