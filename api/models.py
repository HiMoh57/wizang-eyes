from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from enum import Enum

class ElementResponse(BaseModel):
    t: str
    tx: str
    x: int
    y: int

class TimingBreakdown(BaseModel):
    acquire_ms: float = 0
    navigate_ms: float = 0
    wait_ms: float = 0
    extract_ms: float = 0
    screenshot_ms: float = 0
    aria_ms: float = 0
    total_ms: float = 0

class PerceiveRequest(BaseModel):
    url: str
    viewport_width: int = 1280
    viewport_height: int = 800
    include_frames: bool = True
    extra_wait_ms: int = 0
    max_text_length: int = 80
    block_media: bool = True
    wait_until: str = "domcontentloaded"
    include_screenshot: bool = False
    include_aria: bool = False


class PerceiveResponse(BaseModel):
    url: str
    elements: List[ElementResponse]
    element_count: int
    frame_count: int = 1
    tokens: int
    extraction_time_ms: float
    errors: List[str] = []
    timing: Optional[TimingBreakdown] = None
    screenshot_base64: Optional[str] = None
    aria_snapshot: Optional[str] = None
    aria_tokens: Optional[int] = None
    comparison: Optional[Dict[str, Any]] = None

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
    code: str = Field(..., description="Standardized error code (e.g. INVALID_URL, SSRF_BLOCKED, TIMEOUT)")
    message: str = Field(..., description="Human readable summary of the error")
    detail: Optional[str] = Field(None, description="Detailed stack or cause info")
    request_id: Optional[str] = Field(None, description="Trace ID for debugging")


class UsageResponse(BaseModel):
    api_key_prefix: str
    requests_this_minute: int
    rate_limit: int
    total_requests: int
    total_elements_extracted: int

