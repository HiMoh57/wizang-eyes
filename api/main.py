from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import time

from api.config import settings
from api.models import (
    HealthResponse, UsageResponse, PerceiveRequest, PerceiveResponse,
    GroundRequest, GroundResponse, ValidateRequest, ValidateResponse,
    RecoverRequest, RecoverResponse, ErrorResponse
)
from api.auth import verify_api_key, get_usage
from api.browser_pool import BrowserPool
from api.engines.perceive import perceive
from api.engines.ground import ground_intent
from api.engines.validate import validate_action
from api.engines.recover import recover_from_failure

browser_pool = BrowserPool(size=getattr(settings, 'EYES_POOL_SIZE', 3))

@asynccontextmanager
async def lifespan(app: FastAPI):
    await browser_pool.start()
    yield
    await browser_pool.stop()

app = FastAPI(
    title="Wizang EYES API",
    description="Wizang EYES V1 — AI agent perception & grounding infrastructure",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if getattr(settings, 'DEBUG', True) else [getattr(settings, 'ALLOWED_ORIGIN', "*")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        version="1.0.0",
        pool_size=browser_pool.size,
        pool_available=browser_pool.available
    )

@app.get("/v1/usage", response_model=UsageResponse)
async def usage(api_key: str = Depends(verify_api_key)):
    info = get_usage(api_key)
    return UsageResponse(
        api_key_prefix=api_key[:8] + "...",
        requests_this_minute=info["requests_this_minute"],
        rate_limit=getattr(settings, 'EYES_RATE_LIMIT', 60),
        total_requests=info["total_requests"],
        total_elements_extracted=info["total_elements_extracted"]
    )

@app.post("/v1/perceive", response_model=PerceiveResponse)
async def perceive_endpoint(request: PerceiveRequest, api_key: str = Depends(verify_api_key)):
    start_time = time.time()
    try:
        result = await perceive(
            url=request.url,
            browser_pool=browser_pool,
            viewport_width=request.viewport_width,
            viewport_height=request.viewport_height,
            include_frames=request.include_frames,
            extra_wait_ms=request.extra_wait_ms,
            max_text_length=request.max_text_length,
            include_screenshot=request.include_screenshot,
            include_aria=request.include_aria
        )
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        prefix = api_key[:8] if api_key else "unknown"
        print(f"[{prefix}] {request.url} -> {result.element_count} elements, {result.tokens} tokens, {elapsed_ms} ms")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/ground", response_model=GroundResponse)
async def ground_endpoint(request: GroundRequest, api_key: str = Depends(verify_api_key)):
    start_time = time.time()
    try:
        elements = request.elements
        if request.url and not elements:
            perceive_result = await perceive(url=request.url, browser_pool=browser_pool)
            elements = perceive_result.elements
        
        if not elements:
            elements = []

        result = ground_intent(elements=elements, intent=request.intent)
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        prefix = api_key[:8] if api_key else "unknown"
        print(f"[{prefix}] Grounding '{request.intent}' -> {elapsed_ms} ms")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/validate", response_model=ValidateResponse)
async def validate_endpoint(request: ValidateRequest, api_key: str = Depends(verify_api_key)):
    start_time = time.time()
    try:
        result = await validate_action(
            url=request.url,
            expected_element=request.expected_element,
            action=request.action,
            mode=request.mode,
            browser_pool=browser_pool,
            expected_state=request.expected_state
        )
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        prefix = api_key[:8] if api_key else "unknown"
        print(f"[{prefix}] Validate {request.url} -> {elapsed_ms} ms")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/recover", response_model=RecoverResponse)
async def recover_endpoint(request: RecoverRequest, api_key: str = Depends(verify_api_key)):
    start_time = time.time()
    try:
        result = await recover_from_failure(
            url=request.url,
            failed_action=request.failed_action,
            original_intent=request.original_intent,
            error=request.error,
            browser_pool=browser_pool,
            ground_fn=ground_intent
        )
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        prefix = api_key[:8] if api_key else "unknown"
        print(f"[{prefix}] Recover {request.url} -> {elapsed_ms} ms")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host=getattr(settings, 'EYES_HOST', '0.0.0.0'), port=getattr(settings, 'EYES_PORT', 8000), reload=getattr(settings, 'EYES_DEBUG', False))

