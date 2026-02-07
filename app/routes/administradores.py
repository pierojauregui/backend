from fastapi import APIRouter, HTTPException, Depends
from app.config.database import execute_query
from app.security import get_current_user
from pydantic import BaseModel, EmailStr
from typing import Optional
import bcrypt
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


class AdminCreate(BaseModel):
    nombres: str
    apellidos: str
    dni: str
    celular: Optional[str] = None
    correo_electronico: EmailStr
    password: str
    fecha_nacimiento: Optional[str] = None


class AdminUpdate(BaseModel):
    nombres: str
    apellidos: str
    dni: str
    celular: Optional[str] = None
    correo_electronico: EmailStr
    password: Optional[str] = None
    fecha_nacimiento: Optional[str] = None


def hash_password(password: str) -> str:
    """Hash de contraseña con bcrypt"""
    if len(password) > 72:
        password = password[:72]
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


@router.get("/administradores")
async def get_administradores(current_user: dict = Depends(get_current_user)):
    """
    Obtiene todos los usuarios con rol de Administrador (rol_usuario_id = 2)
    Solo SuperAdmin puede ver esta lista
    """
    try:
        # Verificar que sea SuperAdmin
        if current_user.get('rol_usuario_id') != 1:
            raise HTTPException(
                status_code=403, 
                detail="Solo el SuperAdmin puede ver la lista de administradores"
            )
        
        query = """
            SELECT 
                id,
                nombres,
                apellidos,
                dni,
                celular,
                correo_electronico,
                imagen_perfil,
                fecha_nacimiento,
                fecha_ultimo_acceso,
                created_at
            FROM usuarios 
            WHERE rol_usuario_id = 2
            ORDER BY nombres, apellidos
        """
        
        result = execute_query(query)
        
        return {
            'success': True,
            'data': result or [],
            'total': len(result) if result else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener administradores: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/administradores/{admin_id}")
async def get_administrador(admin_id: int, current_user: dict = Depends(get_current_user)):
    """
    Obtiene un administrador específico por ID
    """
    try:
        # Verificar que sea SuperAdmin
        if current_user.get('rol_usuario_id') != 1:
            raise HTTPException(
                status_code=403, 
                detail="Solo el SuperAdmin puede ver administradores"
            )
        
        query = """
            SELECT 
                id,
                nombres,
                apellidos,
                dni,
                celular,
                correo_electronico,
                imagen_perfil,
                fecha_nacimiento,
                fecha_ultimo_acceso,
                created_at
            FROM usuarios 
            WHERE id = %s AND rol_usuario_id = 2
        """
        
        result = execute_query(query, (admin_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Administrador no encontrado")
        
        return {
            'success': True,
            'data': result[0]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener administrador: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/administradores")
async def create_administrador(admin: AdminCreate, current_user: dict = Depends(get_current_user)):
    """
    Crea un nuevo administrador (rol_usuario_id = 2)
    Solo SuperAdmin puede crear administradores
    """
    try:
        # Verificar que sea SuperAdmin
        if current_user.get('rol_usuario_id') != 1:
            raise HTTPException(
                status_code=403, 
                detail="Solo el SuperAdmin puede crear administradores"
            )
        
        # Verificar si el correo ya existe
        check_email = execute_query(
            "SELECT id FROM usuarios WHERE correo_electronico = %s",
            (admin.correo_electronico,)
        )
        if check_email:
            raise HTTPException(status_code=400, detail="El correo electrónico ya está registrado")
        
        # Verificar si el DNI ya existe
        check_dni = execute_query(
            "SELECT id FROM usuarios WHERE dni = %s",
            (admin.dni,)
        )
        if check_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")
        
        # Hash de la contraseña
        hashed_password = hash_password(admin.password)
        
        # Insertar nuevo administrador
        insert_query = """
            INSERT INTO usuarios (
                nombres, apellidos, dni, celular, 
                correo_electronico, password, fecha_nacimiento, 
                rol_usuario_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, 2)
        """
        
        params = (
            admin.nombres,
            admin.apellidos,
            admin.dni,
            admin.celular,
            admin.correo_electronico,
            hashed_password,
            admin.fecha_nacimiento if admin.fecha_nacimiento else None
        )
        
        execute_query(insert_query, params)
        
        logger.info(f"Administrador creado: {admin.correo_electronico}")
        
        return {
            'success': True,
            'message': 'Administrador creado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al crear administrador: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/administradores/{admin_id}")
async def update_administrador(
    admin_id: int, 
    admin: AdminUpdate, 
    current_user: dict = Depends(get_current_user)
):
    """
    Actualiza un administrador existente
    Solo SuperAdmin puede actualizar administradores
    """
    try:
        # Verificar que sea SuperAdmin
        if current_user.get('rol_usuario_id') != 1:
            raise HTTPException(
                status_code=403, 
                detail="Solo el SuperAdmin puede actualizar administradores"
            )
        
        # Verificar que el administrador existe
        check_admin = execute_query(
            "SELECT id FROM usuarios WHERE id = %s AND rol_usuario_id = 2",
            (admin_id,)
        )
        if not check_admin:
            raise HTTPException(status_code=404, detail="Administrador no encontrado")
        
        # Verificar si el correo ya existe para otro usuario
        check_email = execute_query(
            "SELECT id FROM usuarios WHERE correo_electronico = %s AND id != %s",
            (admin.correo_electronico, admin_id)
        )
        if check_email:
            raise HTTPException(status_code=400, detail="El correo electrónico ya está registrado")
        
        # Verificar si el DNI ya existe para otro usuario
        check_dni = execute_query(
            "SELECT id FROM usuarios WHERE dni = %s AND id != %s",
            (admin.dni, admin_id)
        )
        if check_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")
        
        # Construir query de actualización
        if admin.password:
            hashed_password = hash_password(admin.password)
            update_query = """
                UPDATE usuarios SET
                    nombres = %s,
                    apellidos = %s,
                    dni = %s,
                    celular = %s,
                    correo_electronico = %s,
                    password = %s,
                    fecha_nacimiento = %s
                WHERE id = %s AND rol_usuario_id = 2
            """
            params = (
                admin.nombres,
                admin.apellidos,
                admin.dni,
                admin.celular,
                admin.correo_electronico,
                hashed_password,
                admin.fecha_nacimiento if admin.fecha_nacimiento else None,
                admin_id
            )
        else:
            update_query = """
                UPDATE usuarios SET
                    nombres = %s,
                    apellidos = %s,
                    dni = %s,
                    celular = %s,
                    correo_electronico = %s,
                    fecha_nacimiento = %s
                WHERE id = %s AND rol_usuario_id = 2
            """
            params = (
                admin.nombres,
                admin.apellidos,
                admin.dni,
                admin.celular,
                admin.correo_electronico,
                admin.fecha_nacimiento if admin.fecha_nacimiento else None,
                admin_id
            )
        
        execute_query(update_query, params)
        
        logger.info(f"Administrador actualizado: ID {admin_id}")
        
        return {
            'success': True,
            'message': 'Administrador actualizado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar administrador: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/administradores/{admin_id}")
async def delete_administrador(admin_id: int, current_user: dict = Depends(get_current_user)):
    """
    Elimina un administrador
    Solo SuperAdmin puede eliminar administradores
    """
    try:
        # Verificar que sea SuperAdmin
        if current_user.get('rol_usuario_id') != 1:
            raise HTTPException(
                status_code=403, 
                detail="Solo el SuperAdmin puede eliminar administradores"
            )
        
        # Verificar que el administrador existe
        check_admin = execute_query(
            "SELECT id FROM usuarios WHERE id = %s AND rol_usuario_id = 2",
            (admin_id,)
        )
        if not check_admin:
            raise HTTPException(status_code=404, detail="Administrador no encontrado")
        
        # Eliminar el administrador
        execute_query("DELETE FROM usuarios WHERE id = %s AND rol_usuario_id = 2", (admin_id,))
        
        logger.info(f"Administrador eliminado: ID {admin_id}")
        
        return {
            'success': True,
            'message': 'Administrador eliminado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar administrador: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
