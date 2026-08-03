import httpx

class WizangEyes:
    def __init__(self, api_key: str, base_url: str = "https://api.wizang.com"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=30.0,
        )
    
    def perceive(self, url: str, **kwargs) -> dict:
        """Extract a semantic map from a URL."""
        resp = self._client.post("/v1/perceive", json={"url": url, **kwargs})
        resp.raise_for_status()
        return resp.json()
    
    def ground(self, intent: str, url: str = None, elements: list = None, **kwargs) -> dict:
        """Map an intent to exact coordinates."""
        body = {"intent": intent}
        if url: body["url"] = url
        if elements: body["elements"] = elements
        resp = self._client.post("/v1/ground", json={**body, **kwargs})
        resp.raise_for_status()
        return resp.json()
    
    def validate(self, url: str, expected_element: dict, action: str, mode: str = "pre", **kwargs) -> dict:
        """Validate an action before or after execution."""
        resp = self._client.post(
            "/v1/validate", 
            json={"url": url, "expected_element": expected_element, "action": action, "mode": mode, **kwargs}
        )
        resp.raise_for_status()
        return resp.json()
    
    def recover(self, url: str, failed_action: dict, original_intent: str, error: str) -> dict:
        """Recover from a failed action."""
        resp = self._client.post(
            "/v1/recover", 
            json={"url": url, "failed_action": failed_action, "original_intent": original_intent, "error": error}
        )
        resp.raise_for_status()
        return resp.json()
    
    def health(self) -> dict:
        """Check API health."""
        return self._client.get("/health").json()
    
    def close(self):
        self._client.close()
    
    def __enter__(self): 
        return self
        
    def __exit__(self, *args): 
        self.close()

class WizangEyesAsync:
    def __init__(self, api_key: str, base_url: str = "https://api.wizang.com"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=30.0,
        )
    
    async def perceive(self, url: str, **kwargs) -> dict:
        """Extract a semantic map from a URL."""
        resp = await self._client.post("/v1/perceive", json={"url": url, **kwargs})
        resp.raise_for_status()
        return resp.json()
    
    async def ground(self, intent: str, url: str = None, elements: list = None, **kwargs) -> dict:
        """Map an intent to exact coordinates."""
        body = {"intent": intent}
        if url: body["url"] = url
        if elements: body["elements"] = elements
        resp = await self._client.post("/v1/ground", json={**body, **kwargs})
        resp.raise_for_status()
        return resp.json()
    
    async def validate(self, url: str, expected_element: dict, action: str, mode: str = "pre", **kwargs) -> dict:
        """Validate an action before or after execution."""
        resp = await self._client.post(
            "/v1/validate", 
            json={"url": url, "expected_element": expected_element, "action": action, "mode": mode, **kwargs}
        )
        resp.raise_for_status()
        return resp.json()
    
    async def recover(self, url: str, failed_action: dict, original_intent: str, error: str) -> dict:
        """Recover from a failed action."""
        resp = await self._client.post(
            "/v1/recover", 
            json={"url": url, "failed_action": failed_action, "original_intent": original_intent, "error": error}
        )
        resp.raise_for_status()
        return resp.json()
    
    async def health(self) -> dict:
        """Check API health."""
        resp = await self._client.get("/health")
        return resp.json()
    
    async def close(self):
        await self._client.aclose()
    
    async def __aenter__(self): 
        return self
        
    async def __aexit__(self, *args): 
        await self.close()
