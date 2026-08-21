import time
import hashlib
import os
import asyncio
import logging
from typing import Dict, Optional, Tuple
import httpx
from fastapi import Request, HTTPException
from .config import settings

logger = logging.getLogger("wizang_eyes.auth")

# In-memory TTL cache for verified API keys: key_hash -> (is_valid, user_id, api_key_id, expires_at)
KEY_CACHE: Dict[str, Tuple[bool, Optional[str], Optional[str], float]] = {}
CACHE_TTL = 300  # 5 minutes

# Memory tracking usage
api_key_usage: Dict[str, Dict] = {}

# Sliding window rate limit: key -> [timestamps]
rate_limits: Dict[str, list[float]] = {}

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", os.getenv("SUPABASE_KEY", ""))


async def verify_key_with_supabase(key_hash: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """Verifies API key hash against Supabase database."""
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        return False, None, None

    headers = {
        "apikey": SUPABASE_SERVICE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        "Content-Type": "application/json"
    }
    
    url = f"{SUPABASE_URL.rstrip('/')}/rest/v1/api_keys?key_hash=eq.{key_hash}&is_active=eq.true&select=id,user_id"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                if data and len(data) > 0:
                    return True, data[0].get("user_id"), data[0].get("id")
    except Exception as e:
        logger.warning(f"Supabase auth lookup failed: {e}")
        
    return False, None, None


async def verify_api_key(request: Request) -> str:
    auth = request.headers.get("Authorization")
    valid_static_keys = [k.strip() for k in settings.EYES_API_KEYS.split(",") if k.strip()]
    
    # 1. Allow Dev Mode if no keys are configured anywhere
    if not valid_static_keys and not SUPABASE_URL:
        api_key = "dev_mode"
    else:
        if not auth or not auth.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization header. Format: Bearer <API_KEY>")
        
        api_key = auth.split(" ")[1].strip()
        
        # 2. Check Static Env Keys (Dev/Test override)
        if valid_static_keys and api_key in valid_static_keys:
            pass  # Valid static key
        elif api_key == "ey_live_demo":
            pass  # Demo playground key
        else:
            # 3. Check Supabase DB Keys via In-Memory TTL Cache
            key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
            now = time.time()
            
            cached = KEY_CACHE.get(key_hash)
            if cached and cached[3] > now:
                is_valid, user_id, key_id, _ = cached
            else:
                is_valid, user_id, key_id = await verify_key_with_supabase(key_hash)
                KEY_CACHE[key_hash] = (is_valid, user_id, key_id, now + CACHE_TTL)
                
            if not is_valid:
                raise HTTPException(status_code=401, detail="Invalid or revoked API key")

    # Rate limiting
    now = time.time()
    minute_ago = now - 60
    
    if api_key not in rate_limits:
        rate_limits[api_key] = []
        
    rate_limits[api_key] = [t for t in rate_limits[api_key] if t > minute_ago]
    
    if len(rate_limits[api_key]) >= settings.EYES_RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Default limit is 60 requests/min.")
        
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
