import ipaddress
import socket
from urllib.parse import urlparse
from fastapi import HTTPException, status

BLOCKED_HOSTNAMES = {
    "localhost",
    "127.0.0.1",
    "::1",
    "0.0.0.0",
    "169.254.169.254",  # AWS IMDS
    "metadata.google.internal",  # GCP Metadata
}

PRIVATE_IP_RANGES = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def is_ip_private(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
        return any(ip in net for net in PRIVATE_IP_RANGES)
    except ValueError:
        return False


def validate_target_url(url: str) -> str:
    """
    Validates target URL against SSRF attacks, protocol restriction, and private IP navigation.
    Raises HTTPException(400) if URL is unsafe or invalid.
    """
    if not url or not isinstance(url, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="URL parameter is required and must be a string."
        )

    clean_url = url.strip()
    if not clean_url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid URL scheme. Only http:// and https:// URLs are allowed."
        )

    try:
        parsed = urlparse(clean_url)
        hostname = parsed.hostname
        if not hostname:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not parse valid hostname from URL."
            )

        hostname_lower = hostname.lower()

        # Check blocked hostnames directly
        if hostname_lower in BLOCKED_HOSTNAMES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Access to restricted hostname '{hostname}' is blocked."
            )

        # Check if direct IP address
        if is_ip_private(hostname_lower):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Access to private IP address '{hostname}' is blocked."
            )

        # DNS resolution check to prevent DNS rebinding / internal domain resolution
        try:
            resolved_ips = socket.getaddrinfo(hostname_lower, None)
            for res in resolved_ips:
                ip_str = res[4][0]
                if is_ip_private(ip_str):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Hostname '{hostname}' resolves to private IP address '{ip_str}' and is blocked."
                    )
        except socket.gaierror:
            # If DNS resolution fails, allow execution to proceed (Playwright will handle unreachable host gracefully)
            pass

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid target URL: {str(e)}"
        )

    return clean_url
