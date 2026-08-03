import time
from fastapi import Request, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .config import settings
from typing import Dict, Tuple

security = HTTPBearer()

# Tracking usage
api_key_usage: Dict[str, Dict] = {}

# Sliding window rate limit
# key -> [(timestamp, count)]
rate_limits: Dict[str, list[float]] = {}

async def verify_api_key(request: Request) -> str:
    auth = request.headers.get("Authorization")
    valid_keys = [k.strip() for k in settings.EYES_API_KEYS.split(",") if k.strip()]
    
    if not valid_keys:
        # Dev mode
        api_key = "dev_mode"
    else:
        if not auth or not auth.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization header")
        api_key = auth.split(" ")[1]
        if api_key not in valid_keys:
            raise HTTPException(status_code=401, detail="Invalid API key")

    # Rate limiting
    now = time.time()
    minute_ago = now - 60
    
    if api_key not in rate_limits:
        rate_limits[api_key] = []
        
    rate_limits[api_key] = [t for t in rate_limits[api_key] if t > minute_ago]
    
    if len(rate_limits[api_key]) >= settings.EYES_RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
    rate_limits[api_key].append(now)
    
    if api_key not in api_key_usage:
        api_key_usage[api_key] = {"total_requests": 0, "total_elements": 0}
        
    api_key_usage[api_key]["total_requests"] += 1
    
    return api_key

def track_elements(api_key: str, count: int):
    if api_key in api_key_usage:
        api_key_usage[api_key]["total_elements"] += count

def get_usage(api_key: str):
    now = time.time()
    minute_ago = now - 60
    recent = len([t for t in rate_limits.get(api_key, []) if t > minute_ago])
    return {
        "requests_this_minute": recent,
        "total_requests": api_key_usage.get(api_key, {}).get("total_requests", 0),
        "total_elements_extracted": api_key_usage.get(api_key, {}).get("total_elements", 0)
    }
