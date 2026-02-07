"""
Middleware para validar el origen de las peticiones.
Bloquea peticiones que no vengan de orígenes permitidos en producción.
"""

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import os
import logging

logger = logging.getLogger(__name__)

class OriginValidatorMiddleware(BaseHTTPMiddleware):
    """
    Middleware que valida el origen de las peticiones para prevenir
    acceso no autorizado a la API desde orígenes desconocidos.
    """
    
    def __init__(self, app, **kwargs):
        super().__init__(app, **kwargs)
        self.is_production = os.getenv("DEBUG", "True").lower() == "false"
        
        # Orígenes permitidos en producción
        self.allowed_origins = {
            "https://trilceperu.com",
            "https://www.trilceperu.com",
            "trilceperu.com",
            "www.trilceperu.com"
        }
        
        # Rutas públicas que no requieren validación de origen
        self.public_paths = {
            "/",
            "/health",
            "/docs",
            "/openapi.json",
            "/redoc"
        }
        
        # Rutas de uploads (archivos estáticos)
        self.static_prefixes = [
            "/uploads/",
            "/api/stream/"
        ]
    
    async def dispatch(self, request: Request, call_next):
        # En desarrollo, permitir todo
        if not self.is_production:
            return await call_next(request)
        
        path = request.url.path
        
        # Permitir rutas públicas
        if path in self.public_paths:
            return await call_next(request)
        
        # Permitir archivos estáticos
        for prefix in self.static_prefixes:
            if path.startswith(prefix):
                return await call_next(request)
        
        # Obtener origen de la petición
        origin = request.headers.get("origin", "")
        referer = request.headers.get("referer", "")
        host = request.headers.get("host", "")
        
        # Si la petición viene del mismo servidor (server-side), permitir
        if host in ["trilceperu.com", "www.trilceperu.com", "localhost", "127.0.0.1"]:
            if not origin and not referer:
                # Petición interna del servidor
                return await call_next(request)
        
        # Validar origen
        origin_valid = False
        
        # Verificar header Origin
        if origin:
            origin_domain = origin.replace("https://", "").replace("http://", "").split("/")[0]
            if origin in self.allowed_origins or origin_domain in self.allowed_origins:
                origin_valid = True
        
        # Verificar header Referer como respaldo
        if not origin_valid and referer:
            referer_domain = referer.replace("https://", "").replace("http://", "").split("/")[0]
            if referer_domain in self.allowed_origins:
                origin_valid = True
        
        # Si es una petición OPTIONS (preflight), permitir
        if request.method == "OPTIONS":
            return await call_next(request)
        
        # Si el origen no es válido, bloquear
        if not origin_valid and origin:  # Solo bloquear si hay un origen y no es válido
            client_ip = request.client.host if request.client else "unknown"
            logger.warning(
                f"🚫 Petición bloqueada - Origen no permitido: {origin} | "
                f"IP: {client_ip} | Path: {path} | Method: {request.method}"
            )
            return JSONResponse(
                status_code=403,
                content={
                    "detail": "Acceso no autorizado",
                    "error": "origin_not_allowed"
                }
            )
        
        return await call_next(request)
