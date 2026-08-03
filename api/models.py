from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from enum import Enum

class ElementResponse(BaseModel):
    t: str
    tx: str
    x: int
    y: int

class PerceiveRequest(BaseModel):
    url: str
    viewport_width: int = 1280
    viewport_height: int = 800
    include_frames: bool = True
    extra_wait_ms: int = 3000
    max_text_length: int = 80

class PerceiveResponse(BaseModel):
    url: str
    elements: List[ElementResponse]
    element_count: int
    frame_count: int = 1
    tokens: int
    extraction_time_ms: float
    errors: List[str] = []

class GroundRequest(BaseModel):
    intent: str
    url: Optional[str] = None
    elements: Optional[List[Dict[str, Any]]] = None

class GroundResponse(BaseModel):
    target: Optional[ElementResponse] = None
    action: str
    x: Optional[int] = None
    y: Optional[int] = None
    confidence: float
    fallback_selector: str
    alternatives: List[Dict[str, Any]] = []
    reasoning: str

class ValidateRequest(BaseModel):
    url: str
    expected_element: Optional[Dict[str, Any]] = None
    action: str
    mode: str = "pre"
    expected_state: Optional[Dict[str, Any]] = None

class ValidateResponse(BaseModel):
    valid: bool
    element_found: bool = True
    element_interactable: bool = True
    state_changed: bool = False
    warnings: List[str] = []

class RecoveryType(str, Enum):
    dismiss_popup = "dismiss_popup"
    wait_for_load = "wait_for_load"
    scroll_to_element = "scroll_to_element"
    retry_with_selector = "retry_with_selector"
    re_perceive = "re_perceive"
    failed = "failed"

class RecoverRequest(BaseModel):
    url: str
    failed_action: Optional[Dict[str, Any]] = None
    original_intent: str
    error: str

class RecoverResponse(BaseModel):
    recovery_action: Optional[Dict[str, Any]] = None
    recovery_type: str
    new_elements: Optional[List[ElementResponse]] = None
    confidence: float

class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    pool_size: int
    pool_available: int

class ErrorResponse(BaseModel):
    error: str
    detail: str

class UsageResponse(BaseModel):
    api_key_prefix: str
    requests_this_minute: int
    rate_limit: int
    total_requests: int
    total_elements_extracted: int

