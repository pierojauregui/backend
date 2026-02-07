from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config.database import execute_query
import os
import logging
from dotenv import load_dotenv


logger = logging.getLogger(__name__)


load_dotenv()


SECRET_KEY = os.getenv("SECRET_KEY", "tu_clave_secreta_muy_segura_aqui_cambiala_en_produccion")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

security = HTTPBearer()

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """
    Crea un token JWT con los datos proporcionados
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    """
    Verifica y decodifica un token JWT
    """
    try:
        logger.info(f"Verificando token: {token[:20]}...")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        logger.info(f"Token decodificado exitosamente: {payload}")
        return payload
    except jwt.ExpiredSignatureError:
        logger.error("Token expirado")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.JWTError as e:
        logger.error(f"Error JWT: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Obtiene el usuario actual basado en el token JWT
    """
    try:
        token = credentials.credentials
        logger.info(f"Token recibido: {token[:20]}...")  
        
        payload = verify_token(token)
        logger.info(f"Token verificado exitosamente, payload: {payload}")
        
        user_id = payload.get("user_id")
        

        query = """
        SELECT u.*, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.id = %s
        """
        result = execute_query(query, (user_id,))
        
        if not result:
            logger.error(f"Usuario no encontrado en BD para user_id: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario no encontrado",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        user = result[0]

        user.pop('contraseña', None)
        logger.info(f"Usuario autenticado exitosamente: {user['nombres']} {user['apellidos']}")
        return user
        
    except HTTPException as he:
        logger.error(f"HTTPException en get_current_user: {he.detail}")
        raise he
    except Exception as e:
        logger.error(f"Error inesperado en get_current_user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Error al verificar usuario",
            headers={"WWW-Authenticate": "Bearer"},
        )