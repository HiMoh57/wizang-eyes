# Wizang EYES Python SDK

Python SDK for Wizang EYES — AI agent perception & grounding infrastructure.

## Installation

```bash
pip install -e .
```

## Usage

### Synchronous Client

```python
from wizang_eyes import WizangEyes

# Initialize client
client = WizangEyes(api_key="your_api_key_here")

# 1. Perceive a page
semantic_map = client.perceive("https://example.com")
print(semantic_map)

# 2. Ground an intent
ground_res = client.ground("Click on the login button", url="https://example.com")
print(ground_res)

# 3. Validate an action
validate_res = client.validate(
    url="https://example.com",
    expected_element={"text": "Login", "type": "button"},
    action="click",
    mode="pre"
)
print(validate_res)

# 4. Recover from a failure
recover_res = client.recover(
    url="https://example.com",
    failed_action={"type": "click", "target": "login"},
    original_intent="Login to the application",
    error="Element not found"
)
print(recover_res)
```

### Asynchronous Client

```python
import asyncio
from wizang_eyes import WizangEyesAsync

async def main():
    async with WizangEyesAsync(api_key="your_api_key_here") as client:
        res = await client.perceive("https://example.com")
        print(res)

asyncio.run(main())
```
