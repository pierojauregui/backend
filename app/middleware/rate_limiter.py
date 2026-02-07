from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, HTTPException
import os

# Configurar el limitador de velocidad
limiter = Limiter(key_func=get_remote_address)

# Configurar límites desde variables de entorno
RATE_LIMIT_LOGIN = os.getenv("RATE_LIMIT_LOGIN", "5/minute")
RATE_LIMIT_API = os.getenv("RATE_LIMIT_API", "100/minute")
RATE_LIMIT_UPLOAD = os.getenv("RATE_LIMIT_UPLOAD", "10/minute")

# Manejador personalizado para errores de rate limiting
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    response = HTTPException(
        status_code=429,
        detail={
            "error": "Demasiadas solicitudes",
            "message": f"Límite de velocidad excedido: {exc.detail}",
            "retry_after": exc.retry_after
        }
    )
    return response