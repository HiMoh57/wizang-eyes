import logging
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.config import settings
from api.models import (
    HealthResponse, UsageResponse, PerceiveRequest, PerceiveResponse,
    GroundRequest, GroundResponse, ValidateRequest, ValidateResponse,
    RecoverRequest, RecoverResponse, ErrorResponse
)
from api.auth import verify_api_key, get_usage
from api.browser_pool import BrowserPool
from api.security import validate_target_url
from api.engines.perceive import perceive
from api.engines.ground import ground_intent
from api.engines.validate import validate_action
from api.engines.recover import recover_from_failure

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [req_id=%(request_id)s] %(name)s: %(message)s"
)
logger = logging.getLogger("wizang_eyes.api")

# Global metrics tracking
METRICS = {
    "requests_total": 0,
    "requests_perceive": 0,
    "requests_ground": 0,
    "requests_validate": 0,
    "requests_recover": 0,
    "errors_total": 0,
    "total_latency_ms": 0.0,
}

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


@app.middleware("http")
async def request_id_and_logging_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = req_id
    start_time = time.time()

    response = await call_next(request)

    elapsed_ms = round((time.time() - start_time) * 1000, 2)
    response.headers["X-Request-ID"] = req_id

    METRICS["requests_total"] += 1
    METRICS["total_latency_ms"] += elapsed_ms

    logger.info(
        f"{request.method} {request.url.path} -> status={response.status_code} ({elapsed_ms}ms)",
        extra={"request_id": req_id}
    )

    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    METRICS["errors_total"] += 1
    req_id = getattr(request.state, "request_id", "unknown")
    error_payload = ErrorResponse(
        code=f"HTTP_{exc.status_code}",
        message=exc.detail if isinstance(exc.detail, str) else "HTTP Request Error",
        detail=str(exc.detail),
        request_id=req_id
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload.model_dump(),
        headers={"X-Request-ID": req_id}
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    METRICS["errors_total"] += 1
    req_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"Unhandled server exception: {exc}", exc_info=True, extra={"request_id": req_id})
    error_payload = ErrorResponse(
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected server error occurred.",
        detail=str(exc),
        request_id=req_id
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_payload.model_dump(),
        headers={"X-Request-ID": req_id}
    )


@app.get("/health", response_model=HealthResponse)
async def health():
    pool_status = await browser_pool.status()
    health_status = "ok" if pool_status.get("healthy", False) else "degraded"
    return HealthResponse(
        status=health_status,
        version="1.0.0",
        pool_size=browser_pool.size,
        pool_available=browser_pool.available
    )


@app.get("/metrics")
async def metrics():
    avg_latency = (
        round(METRICS["total_latency_ms"] / METRICS["requests_total"], 2)
        if METRICS["requests_total"] > 0 else 0.0
    )
    return {
        "service": "wizang-eyes",
        "version": "1.0.0",
        "browser_pool": await browser_pool.status(),
        "telemetry": {
            "requests_total": METRICS["requests_total"],
            "requests_perceive": METRICS["requests_perceive"],
            "requests_ground": METRICS["requests_ground"],
            "requests_validate": METRICS["requests_validate"],
            "requests_recover": METRICS["requests_recover"],
            "errors_total": METRICS["errors_total"],
            "avg_latency_ms": avg_latency,
        }
    }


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
async def perceive_endpoint(
    request_data: PerceiveRequest,
    req: Request,
    api_key: str = Depends(verify_api_key)
):
    METRICS["requests_perceive"] += 1
    # Validate URL against SSRF / private IP access
    valid_url = validate_target_url(request_data.url)

    result = await perceive(
        url=valid_url,
        browser_pool=browser_pool,
        viewport_width=request_data.viewport_width,
        viewport_height=request_data.viewport_height,
        include_frames=request_data.include_frames,
        extra_wait_ms=request_data.extra_wait_ms,
        max_text_length=request_data.max_text_length,
        block_media=request_data.block_media,
        wait_until=request_data.wait_until,
        include_screenshot=request_data.include_screenshot,
        include_aria=request_data.include_aria
    )
    return result



@app.post("/v1/ground", response_model=GroundResponse)
async def ground_endpoint(
    request_data: GroundRequest,
    req: Request,
    api_key: str = Depends(verify_api_key)
):
    METRICS["requests_ground"] += 1
    elements = request_data.elements
    if request_data.url and not elements:
        valid_url = validate_target_url(request_data.url)
        perceive_result = await perceive(url=valid_url, browser_pool=browser_pool)
        elements = perceive_result.elements

    if not elements:
        elements = []

    result = ground_intent(elements=elements, intent=request_data.intent)
    return result


@app.post("/v1/validate", response_model=ValidateResponse)
async def validate_endpoint(
    request_data: ValidateRequest,
    req: Request,
    api_key: str = Depends(verify_api_key)
):
    METRICS["requests_validate"] += 1
    valid_url = validate_target_url(request_data.url)
    result = await validate_action(
        url=valid_url,
        expected_element=request_data.expected_element,
        action=request_data.action,
        mode=request_data.mode,
        browser_pool=browser_pool,
        expected_state=request_data.expected_state
    )
    return result


@app.post("/v1/recover", response_model=RecoverResponse)
async def recover_endpoint(
    request_data: RecoverRequest,
    req: Request,
    api_key: str = Depends(verify_api_key)
):
    METRICS["requests_recover"] += 1
    valid_url = validate_target_url(request_data.url)
    result = await recover_from_failure(
        url=valid_url,
        failed_action=request_data.failed_action,
        original_intent=request_data.original_intent,
        error=request_data.error,
        browser_pool=browser_pool,
        ground_fn=ground_intent
    )
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=getattr(settings, 'EYES_HOST', '0.0.0.0'),
        port=getattr(settings, 'EYES_PORT', 8000),
        reload=getattr(settings, 'EYES_DEBUG', False)
    )


