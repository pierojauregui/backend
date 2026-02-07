from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.routes.auth import router as auth_router
from app.routes.setup import router as setup_router
from app.routes.cursos import router as cursos_router
from app.routes.asignaciones import router as asignaciones_router
from app.routes.asistencias import router as asistencias_router
from app.routes.examenes import router as examenes_router
from app.routes.foros import router as foros_router
from app.routes.inscripciones import router as inscripciones_router
from app.routes.pagos import router as pagos_router
from app.routes import cursos_profesor 
from app.routes import clases_profesor
from app.routes.alumnos import router as alumnos_router
from app.routes.calificaciones import router as calificaciones_router
from app.routes import profesores
from app.routes import pagos
from app.routes import reportes
from app.routes.mensajes_personalizados import router as mensajes_router
from app.routes.noticias import router as noticias_router
from app.routes.upload import router as upload_router
from app.routes.pagos_culqi import router as pagos_culqi_router  # Culqi payments
from app.routes.administradores import router as administradores_router  # Administradores
from app.routes.banners import router as banners_router  # Banners
from app.routes.anuncios_trabajo import router as anuncios_trabajo_router  # Anuncios de trabajo

import os
from dotenv import load_dotenv
from app.middleware.rate_limiter import limiter, rate_limit_handler
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.middleware.security_logger import SecurityLoggingMiddleware
from app.middleware.origin_validator import OriginValidatorMiddleware
from slowapi.errors import RateLimitExceeded

# Cargar variables de entorno
load_dotenv()

app = FastAPI(title="Aula Virtual")

# Configurar rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)

# Añadir middleware de seguridad (orden importante)
app.add_middleware(SecurityLoggingMiddleware)  # Primero para capturar todo
app.add_middleware(OriginValidatorMiddleware)   # Validar origen de peticiones
app.add_middleware(SecurityHeadersMiddleware)

# Obtener orígenes permitidos desde variables de entorno
# En producción, solo permitir desde trilceperu.com
# En desarrollo, permitir localhost
is_production = os.getenv("DEBUG", "True").lower() == "false"

if is_production:
    # PRODUCCIÓN: Solo permitir desde el dominio oficial
    allowed_origins = [
        "https://trilceperu.com",
        "https://www.trilceperu.com"
    ]
else:
    # DESARROLLO: Permitir localhost
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

# Configurar CORS ANTES de montar archivos estáticos
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With"],  # Headers específicos, no "*"
)

# Asegurarse de que la carpeta uploads existe
os.makedirs("uploads", exist_ok=True)

# Montar la carpeta uploads para servir archivos estáticos
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.get("/")
async def root():
    return {"message": "Bienvenido al Aula Virtual"}

app.include_router(auth_router, prefix="/api")
app.include_router(setup_router, prefix="/api")
app.include_router(inscripciones_router, prefix="/api")
app.include_router(pagos_router, prefix="/api")
app.include_router(cursos_router, prefix="/api")
app.include_router(asignaciones_router, prefix="/api")
app.include_router(asistencias_router, prefix="/api")
app.include_router(examenes_router, prefix="/api")
app.include_router(foros_router, prefix="/api")
app.include_router(cursos_profesor.router, prefix="/api")
app.include_router(clases_profesor.router, prefix="/api")
app.include_router(alumnos_router, prefix="/api")
app.include_router(calificaciones_router, prefix="/api")
app.include_router(profesores.router, prefix="/api", tags=["profesores"])
app.include_router(pagos.router, prefix="/api", tags=["pagos"])
app.include_router(reportes.router, prefix="/api", tags=["reportes"])
app.include_router(mensajes_router, prefix="/api", tags=["mensajes"])
app.include_router(noticias_router, prefix="/api", tags=["noticias"])
app.include_router(upload_router, prefix="/api", tags=["upload"])
app.include_router(pagos_culqi_router, prefix="/api/pagos-culqi", tags=["pagos-culqi"])  # Culqi payments
app.include_router(administradores_router, prefix="/api", tags=["administradores"])  # Administradores
app.include_router(banners_router, prefix="/api", tags=["banners"])  # Banners
app.include_router(anuncios_trabajo_router, prefix="/api", tags=["anuncios-trabajo"])  # Anuncios de trabajo




