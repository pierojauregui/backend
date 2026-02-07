import logging
import os
import json
from datetime import datetime
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time

# Configurar logging de seguridad
def setup_security_logger():
    """Configura el logger de seguridad"""
    logger = logging.getLogger("security")
    logger.setLevel(getattr(logging, os.getenv("LOG_LEVEL", "INFO")))
    
    # Crear directorio de logs si no existe
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    
    # Handler para archivo de logs de seguridad
    security_handler = logging.FileHandler(
        os.path.join(log_dir, "security.log"),
        encoding='utf-8'
    )
    
    # Formato de logs de seguridad
    security_formatter = logging.Formatter(
        '%(asctime)s - SECURITY - %(levelname)s - %(message)s'
    )
    security_handler.setFormatter(security_formatter)
    
    logger.addHandler(security_handler)
    return logger

security_logger = setup_security_logger()

class SecurityLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware para logging de seguridad y monitoreo de accesos
    """
    
    def __init__(self, app, **kwargs):
        super().__init__(app, **kwargs)
        self.sensitive_endpoints = [
            "/api/login",
            "/api/users/create",
            "/api/superadmin/change-password"
        ]
        self.suspicious_patterns = [
            "admin", "root", "test", "hack", "exploit",
            "script", "alert", "javascript:", "vbscript:",
            "../", "..\\", "etc/passwd", "cmd.exe"
        ]
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Obtener información del cliente
        client_ip = self.get_client_ip(request)
        user_agent = request.headers.get("user-agent", "Unknown")
        method = request.method
        path = str(request.url.path)
        
        # Log de acceso básico
        access_info = {
            "timestamp": datetime.now().isoformat(),
            "client_ip": client_ip,
            "method": method,
            "path": path,
            "user_agent": user_agent
        }
        
        # Detectar patrones sospechosos
        if self.is_suspicious_request(request, path):
            security_logger.warning(
                f"Suspicious request detected: {json.dumps(access_info)}"
            )
        
        # Log especial para endpoints sensibles
        if any(endpoint in path for endpoint in self.sensitive_endpoints):
            security_logger.info(
                f"Sensitive endpoint access: {json.dumps(access_info)}"
            )
        
        # Procesar la solicitud
        response = await call_next(request)
        
        # Calcular tiempo de respuesta
        process_time = time.time() - start_time
        
        # Log de respuesta
        response_info = {
            **access_info,
            "status_code": response.status_code,
            "process_time": round(process_time, 4)
        }
        
        # Log de errores de autenticación
        if response.status_code in [401, 403]:
            security_logger.warning(
                f"Authentication/Authorization failure: {json.dumps(response_info)}"
            )
        
        # Log de rate limiting
        elif response.status_code == 429:
            security_logger.warning(
                f"Rate limit exceeded: {json.dumps(response_info)}"
            )
        
        # Log de errores del servidor
        elif response.status_code >= 500:
            security_logger.error(
                f"Server error: {json.dumps(response_info)}"
            )
        
        return response
    
    def get_client_ip(self, request: Request) -> str:
        """Obtiene la IP real del cliente considerando proxies"""
        # Verificar headers de proxy
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # IP directa
        return request.client.host if request.client else "unknown"
    
    def is_suspicious_request(self, request: Request, path: str) -> bool:
        """Detecta patrones sospechosos en las solicitudes"""
        # Verificar patrones sospechosos en la URL
        path_lower = path.lower()
        if any(pattern in path_lower for pattern in self.suspicious_patterns):
            return True
        
        # Verificar parámetros de consulta sospechosos
        query_params = str(request.url.query).lower()
        if any(pattern in query_params for pattern in self.suspicious_patterns):
            return True
        
        # Verificar User-Agent sospechoso
        user_agent = request.headers.get("user-agent", "").lower()
        suspicious_agents = ["sqlmap", "nikto", "nmap", "masscan", "zap"]
        if any(agent in user_agent for agent in suspicious_agents):
            return True
        
        return False