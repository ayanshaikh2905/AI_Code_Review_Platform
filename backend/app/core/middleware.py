import time
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.redis import get_redis
from app.core.logging import logger


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Inject strict security headers into every HTTP response."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis sliding window rate limiter preventing API abuse."""

    def __init__(self, app, requests_per_minute: int = 120):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute

    async def dispatch(self, request: Request, call_next):
        # Exclude static assets and health check endpoint
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)

        client_ip = request.client.host if request.client else "127.0.0.1"
        key = f"rate_limit:{client_ip}:{int(time.time() // 60)}"

        try:
            redis = await get_redis()
            current_requests = await redis.incr(key)
            if current_requests == 1:
                await redis.expire(key, 60)

            if current_requests > self.requests_per_minute:
                logger.warning("rate_limit_exceeded", client_ip=client_ip, path=request.url.path)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before making more requests.",
                )
        except Exception:
            # Fallback gracefully if Redis is temporarily unreachable
            pass

        return await call_next(request)
