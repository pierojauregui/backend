from fastapi import APIRouter, HTTPException, Depends, status, Form, File, UploadFile, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional
import mysql.connector
from mysql.connector import Error
import bcrypt
import logging
from datetime import datetime, timedelta
from passlib.context import CryptContext
from app.security import create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
from app.config.database import get_db_connection, execute_query
from app.middleware.rate_limiter import limiter, RATE_LIMIT_LOGIN

logger = logging.getLogger(__name__)
router = APIRouter()

# Configuración para hash de contraseñas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    # bcrypt tiene un límite de 72 caracteres, truncar si es necesario
    if len(password) > 72:
        password = password[:72]
    # Usar bcrypt directamente para evitar problemas de compatibilidad
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        # Usar bcrypt directamente para evitar problemas de compatibilidad con passlib
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception as e:
        logger.error(f"Error en verificación de contraseña: {str(e)}")
        return False

# Modelos de datos
class UserCreate(BaseModel):
    nombres: str
    apellidos: str
    dni: str
    celular: Optional[str] = None
    nivel: Optional[str] = None
    area: Optional[str] = None
    correo_electronico: str
    contraseña: str
    fecha_nacimiento: Optional[str] = None
    rol_usuario_id: int

class LoginData(BaseModel):
    correo_electronico: str
    contrasena: str

class UltimaConexion(BaseModel):
    id: int
    nombres: str
    apellidos: str
    rol_nombre: str
    ultimo_login: datetime
    avatar_initials: str

class UsuarioActividad(BaseModel):
    seccion_actual: Optional[str] = None
    color_avatar: Optional[str] = "#4CAF50"

class ChangePasswordData(BaseModel):
    nueva_contrasena: str

# Endpoint para obtener roles
@router.get("/roles")
async def get_roles():
    try:
        query = "SELECT id, nombre FROM rol_usuario"
        roles = execute_query(query)
        return roles
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para crear usuario
@router.post("/users/create")
async def create_user(user: UserCreate):
    try:
        # Verificar si el correo ya existe
        check_query = "SELECT id FROM usuarios WHERE correo_electronico = %s"
        existing_user = execute_query(check_query, (user.correo_electronico,))
        if existing_user:
            raise HTTPException(status_code=400, detail="El correo ya está registrado")

        # Verificar si el DNI ya existe
        check_dni_query = "SELECT id FROM usuarios WHERE dni = %s"
        existing_dni = execute_query(check_dni_query, (user.dni,))
        if existing_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")

        # Hash de la contraseña
        hashed_password = hash_password(user.contraseña)

        # Insertar nuevo usuario
        insert_query = """
        INSERT INTO usuarios (
            nombres, apellidos, dni, celular, nivel, area,
            correo_electronico, password, fecha_nacimiento, rol_usuario_id
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s
        )
        """
        
        params = (
            user.nombres, user.apellidos, user.dni, user.celular, user.nivel, user.area,
            user.correo_electronico, hashed_password, user.fecha_nacimiento, user.rol_usuario_id
        )

        execute_query(insert_query, params)
        
        return {"success": True, "message": "Usuario creado exitosamente"}
    
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al crear usuario: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al crear usuario: {str(e)}")

# Endpoint para login
HIGH_PRIVILEGE_ROLES = [1]  # Ajusta según los IDs de tus roles con privilegios

@router.post("/login")
@limiter.limit(RATE_LIMIT_LOGIN)
async def login(request: Request, data: LoginData):
    """
    Autentica a un usuario. Si es válido, devuelve un token JWT con su información.
    """
    try:
        logger.info(f"Intento de login para: {data.correo_electronico}")
        
        # 1. Validar credenciales
        login_query = """
        SELECT u.*, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.correo_electronico = %s
        """
        
        try:
            result = execute_query(login_query, (data.correo_electronico,))
        except Exception as db_error:
            logger.error(f"Error en consulta de credenciales: {str(db_error)}")
            raise HTTPException(status_code=500, detail="Error de base de datos")
        
        if not result:
            logger.error(f"Credenciales incorrectas para: {data.correo_electronico}")
            raise HTTPException(status_code=401, detail="Credenciales incorrectas")
        
        user = result[0]
        
        # Verificar contraseña
        if not verify_password(data.contrasena, user['password']):
            logger.error(f"Contraseña incorrecta para: {data.correo_electronico}")
            raise HTTPException(status_code=401, detail="Credenciales incorrectas")

        # Remover password del objeto user por seguridad
        user.pop('password', None)
        
        # 2. Actualizar último login
        try:
            update_query = "UPDATE usuarios SET fecha_ultimo_acceso = NOW() WHERE id = %s"
            execute_query(update_query, (user['id'],))
        except Exception as update_error:
            logger.warning(f"Error al actualizar último login: {str(update_error)}")
            # Continuar aunque no se pueda actualizar
        
        # 3. Crear el token JWT
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        token_data = {
            "user_id": user['id'], 
            "rol_id": user['rol_usuario_id'],
        }
        
        try:
            access_token = create_access_token(
                data=token_data, expires_delta=access_token_expires
            )
        except Exception as token_error:
            logger.error(f"Error al crear token: {str(token_error)}")
            raise HTTPException(status_code=500, detail="Error al generar token de acceso")
        
        logger.info(f"Login exitoso para: {data.correo_electronico}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user,
            "message": f"Bienvenido {user['nombres']}"
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error inesperado en login: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# Endpoint para obtener usuarios
@router.get("/usuarios")
async def get_usuarios(rol_id: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    """
    Endpoint para obtener usuarios.
    """
    try:
        base_query = """
            SELECT u.id, u.nombres, u.apellidos, u.correo_electronico, 
                   u.celular, u.dni, r.nombre as rol_nombre, u.fecha_ultimo_acceso
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        """
        params = ()
        if rol_id is not None:
            query = f"{base_query} WHERE u.rol_usuario_id = %s ORDER BY u.id DESC"
            params = (rol_id,)
        else:
            query = f"{base_query} ORDER BY u.id DESC"

        usuarios = execute_query(query, params)
        return usuarios
        
    except Exception as e:
        logger.error(f"Error grave al obtener usuarios: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint específico para obtener profesores
@router.get("/profesores")
async def get_profesores(current_user: dict = Depends(get_current_user)):
    """
    Endpoint para obtener usuarios con rol de profesor.
    El rol de profesor tiene ID = 3 según la base de datos
    """
    try:
        query = """
            SELECT u.id, u.nombres, u.apellidos, u.correo_electronico as correo, 
                   u.celular, u.dni, u.nivel, u.area, r.nombre as rol_nombre, 
                   u.fecha_ultimo_acceso, u.fecha_nacimiento, u.imagen_perfil, u.descripcion
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE r.nombre = 'Profesor' OR u.rol_usuario_id = 3
            ORDER BY u.id DESC
        """
        
        profesores = execute_query(query)
        return profesores
        
    except Exception as e:
        logger.error(f"Error al obtener profesores: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener profesores: {str(e)}")

# Endpoint para obtener un profesor específico por ID
@router.get("/profesores/{profesor_id}")
async def get_profesor_by_id(profesor_id: int, current_user: dict = Depends(get_current_user)):
    """
    Endpoint para obtener un profesor específico por ID
    """
    try:
        query = """
            SELECT u.id, u.nombres, u.apellidos, u.correo_electronico, 
                   u.celular, u.dni, u.nivel, u.area, r.nombre as rol_nombre, 
                   u.fecha_ultimo_acceso, u.fecha_nacimiento, u.imagen_perfil, u.descripcion
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s AND (r.nombre = 'Profesor' OR u.rol_usuario_id = 3)
        """
        
        profesor = execute_query(query, (profesor_id,))
        
        if not profesor:
            raise HTTPException(status_code=404, detail="Profesor no encontrado")
        
        return {
            "success": True,
            "data": {
                "profesor": profesor[0]
            }
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al obtener profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener profesor: {str(e)}")

# Endpoint para crear un profesor
@router.post("/profesores")
async def create_profesor(
    nombres: str = Form(...),
    apellidos: str = Form(...),
    dni: str = Form(...),
    celular: str = Form(...),
    correo: str = Form(...),
    contraseña: str = Form(...),
    descripcion: str = Form(None),
    fecha_nacimiento: str = Form(None),
    rol_usuario_id: int = Form(3),  # Por defecto rol de profesor
    foto_perfil: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Endpoint para crear un nuevo profesor
    """
    try:
        # Verificar si el correo ya existe
        check_query = "SELECT id FROM usuarios WHERE correo_electronico = %s"
        existing_user = execute_query(check_query, (correo,))
        if existing_user:
            raise HTTPException(status_code=400, detail="El correo ya está registrado")

        # Verificar si el DNI ya existe
        check_dni_query = "SELECT id FROM usuarios WHERE dni = %s"
        existing_dni = execute_query(check_dni_query, (dni,))
        if existing_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")

        # Hash de la contraseña
        hashed_password = hash_password(contraseña)

        # Manejar la imagen de perfil
        imagen_perfil_path = None
        if foto_perfil and foto_perfil.filename:
            # Crear directorio si no existe
            import os
            upload_dir = "uploads/profile_images"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generar nombre único para el archivo
            import uuid
            file_extension = foto_perfil.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            file_path = os.path.join(upload_dir, unique_filename)
            
            # Guardar el archivo
            with open(file_path, "wb") as buffer:
                content = await foto_perfil.read()
                buffer.write(content)
            
            imagen_perfil_path = f"uploads/profile_images/{unique_filename}"

        # Insertar nuevo profesor
        insert_query = """
        INSERT INTO usuarios (
            nombres, apellidos, dni, celular, correo_electronico, password, fecha_nacimiento, imagen_perfil, descripcion, rol_usuario_id
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        """
        
        params = (nombres, apellidos, dni, celular, correo, hashed_password, fecha_nacimiento, imagen_perfil_path, descripcion, rol_usuario_id)
        
        execute_query(insert_query, params)
        
        return {
            "success": True,
            "message": "Profesor creado exitosamente"
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al crear profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al crear profesor: {str(e)}")

# Endpoint para actualizar un profesor
@router.put("/profesores/{profesor_id}")
async def update_profesor(
    profesor_id: int,
    nombres: str = Form(...),
    apellidos: str = Form(...),
    dni: str = Form(...),
    celular: str = Form(...),
    correo: str = Form(...),
    descripcion: str = Form(None),
    contraseña: str = Form(None),
    foto_perfil: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Endpoint para actualizar un profesor específico
    """
    try:
        # Verificar que el profesor existe
        check_query = """
            SELECT u.id FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s AND (r.nombre = 'Profesor' OR u.rol_usuario_id = 3)
        """
        existing_profesor = execute_query(check_query, (profesor_id,))
        if not existing_profesor:
            raise HTTPException(status_code=404, detail="Profesor no encontrado")

        # Verificar si el correo ya existe para otro usuario
        check_email_query = "SELECT id FROM usuarios WHERE correo_electronico = %s AND id != %s"
        existing_email = execute_query(check_email_query, (correo, profesor_id))
        if existing_email:
            raise HTTPException(status_code=400, detail="El correo ya está registrado")

        # Verificar si el DNI ya existe para otro usuario
        check_dni_query = "SELECT id FROM usuarios WHERE dni = %s AND id != %s"
        existing_dni = execute_query(check_dni_query, (dni, profesor_id))
        if existing_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")

        # Manejar la imagen de perfil
        imagen_perfil_path = None
        if foto_perfil and foto_perfil.filename:
            # Crear directorio si no existe
            import os
            upload_dir = "uploads/perfiles"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generar nombre único para el archivo
            import uuid
            file_extension = foto_perfil.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            file_path = os.path.join(upload_dir, unique_filename)
            
            # Guardar el archivo
            with open(file_path, "wb") as buffer:
                content = await foto_perfil.read()
                buffer.write(content)
            
            imagen_perfil_path = file_path

        # Actualizar profesor
        if contraseña and contraseña != "CURRENT_PASSWORD_PLACEHOLDER":
            # Actualizar incluyendo la contraseña y posiblemente la imagen
            hashed_password = hash_password(contraseña)
            if imagen_perfil_path:
                update_query = """
                UPDATE usuarios 
                SET nombres = %s, apellidos = %s, dni = %s, celular = %s, 
                    correo_electronico = %s, password = %s, imagen_perfil = %s, descripcion = %s
                WHERE id = %s
                """
                params = (nombres, apellidos, dni, celular, correo, hashed_password, imagen_perfil_path, descripcion, profesor_id)
            else:
                update_query = """
                UPDATE usuarios 
                SET nombres = %s, apellidos = %s, dni = %s, celular = %s, 
                    correo_electronico = %s, password = %s, descripcion = %s
                WHERE id = %s
                """
                params = (nombres, apellidos, dni, celular, correo, hashed_password, descripcion, profesor_id)
        else:
            # Actualizar sin cambiar la contraseña
            if imagen_perfil_path:
                update_query = """
                UPDATE usuarios 
                SET nombres = %s, apellidos = %s, dni = %s, celular = %s, 
                    correo_electronico = %s, imagen_perfil = %s, descripcion = %s
                WHERE id = %s
                """
                params = (nombres, apellidos, dni, celular, correo, imagen_perfil_path, descripcion, profesor_id)
            else:
                update_query = """
                UPDATE usuarios 
                SET nombres = %s, apellidos = %s, dni = %s, celular = %s, correo_electronico = %s, descripcion = %s
                WHERE id = %s
                """
                params = (nombres, apellidos, dni, celular, correo, descripcion, profesor_id)

        execute_query(update_query, params)
        
        return {
            "success": True,
            "message": "Profesor actualizado exitosamente"
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al actualizar profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al actualizar profesor: {str(e)}")

# Endpoint para eliminar un profesor
@router.delete("/profesores/{profesor_id}")
async def delete_profesor(profesor_id: int, current_user: dict = Depends(get_current_user)):
    """
    Endpoint para eliminar un profesor específico
    """
    try:
        # Verificar que el profesor existe
        check_query = """
            SELECT u.id FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s AND (r.nombre = 'Profesor' OR u.rol_usuario_id = 3)
        """
        existing_profesor = execute_query(check_query, (profesor_id,))
        if not existing_profesor:
            raise HTTPException(status_code=404, detail="Profesor no encontrado")

        # Eliminar profesor
        delete_query = "DELETE FROM usuarios WHERE id = %s"
        execute_query(delete_query, (profesor_id,))
        
        return {
            "success": True,
            "message": "Profesor eliminado exitosamente"
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al eliminar profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al eliminar profesor: {str(e)}")

# Endpoint para obtener usuario por ID
@router.get("/usuarios/{user_id}")
async def get_user_by_id(user_id: int):
    try:
        query = """
        SELECT u.*, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.id = %s
        """
        user = execute_query(query, (user_id,))
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        return {
            "success": True,
            "message": "Usuario obtenido exitosamente",
            "data": user[0]
        }
    except Exception as e:
        logger.error(f"Error al obtener usuario: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para actualizar usuario
@router.put("/usuarios/{user_id}")
async def update_user(user_id: int, user: UserCreate):
    try:
        # Verificar si el correo ya existe para otro usuario
        check_query = "SELECT id FROM usuarios WHERE correo_electronico = %s AND id != %s"
        existing_user = execute_query(check_query, (user.correo_electronico, user_id))
        if existing_user:
            raise HTTPException(status_code=400, detail="El correo ya está registrado")

        # Verificar si el DNI ya existe para otro usuario
        check_dni_query = "SELECT id FROM usuarios WHERE dni = %s AND id != %s"
        existing_dni = execute_query(check_dni_query, (user.dni, user_id))
        if existing_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")

        # Verificar si la contraseña es el placeholder
        if user.contraseña == "CURRENT_PASSWORD_PLACEHOLDER":
            # Actualizar sin cambiar la contraseña
            update_query = """
            UPDATE usuarios 
            SET nombres = %s, 
                apellidos = %s,
                dni = %s,
                celular = %s,
                nivel = %s,
                area = %s,
                correo_electronico = %s,
                fecha_nacimiento = %s,
                rol_usuario_id = %s
            WHERE id = %s
            """
            
            params = (
                user.nombres, user.apellidos, user.dni, user.celular, user.nivel, user.area,
                user.correo_electronico, user.fecha_nacimiento, user.rol_usuario_id, user_id
            )
        else:
            # Actualizar incluyendo la contraseña
            hashed_password = hash_password(user.contraseña)
            update_query = """
            UPDATE usuarios 
            SET nombres = %s, 
                apellidos = %s,
                dni = %s,
                celular = %s,
                nivel = %s,
                area = %s,
                correo_electronico = %s,
                contraseña = %s,
                fecha_nacimiento = %s,
                rol_usuario_id = %s
            WHERE id = %s
            """
            
            params = (
                user.nombres, user.apellidos, user.dni, user.celular, user.nivel, user.area,
                user.correo_electronico, hashed_password, user.fecha_nacimiento, 
                user.rol_usuario_id, user_id
            )

        execute_query(update_query, params)
        return {"message": "Usuario actualizado exitosamente"}
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al actualizar usuario: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al actualizar usuario: {str(e)}")

# Endpoint para actualizar perfil de usuario con imagen
@router.put("/usuarios/{user_id}/perfil")
async def update_user_profile(
    user_id: int,
    nombres: str = Form(...),
    apellidos: str = Form(...),
    dni: str = Form(...),
    celular: str = Form(...),
    fecha_nacimiento: str = Form(None),
    contraseña: str = Form(None),
    confirmar_contraseña: str = Form(None),
    imagen_perfil: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Endpoint específico para actualizar el perfil del usuario con soporte para imagen
    """
    try:
        import os
        import uuid
        from pathlib import Path
        
        # Verificar que el usuario existe
        check_query = "SELECT id, correo_electronico FROM usuarios WHERE id = %s"
        existing_user = execute_query(check_query, (user_id,))
        if not existing_user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        # Verificar que el usuario solo puede editar su propio perfil
        if current_user['id'] != user_id:
            raise HTTPException(status_code=403, detail="No tienes permisos para editar este perfil")

        # Verificar si el DNI ya existe para otro usuario
        check_dni_query = "SELECT id FROM usuarios WHERE dni = %s AND id != %s"
        existing_dni = execute_query(check_dni_query, (dni, user_id))
        if existing_dni:
            raise HTTPException(status_code=400, detail="El DNI ya está registrado")

        # Procesar imagen de perfil si se proporciona
        imagen_path = None
        if imagen_perfil and imagen_perfil.filename:
            # Validar tipo de archivo
            allowed_types = ['image/jpeg', 'image/png', 'image/jpg']
            if imagen_perfil.content_type not in allowed_types:
                raise HTTPException(status_code=400, detail="Tipo de archivo no permitido. Solo se permiten JPG, JPEG y PNG")
            
            # Validar tamaño (máximo 5MB)
            if imagen_perfil.size > 5 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="El archivo es demasiado grande. Máximo 5MB")
            
            # Crear directorio si no existe
            upload_dir = Path("uploads/profile_images")
            upload_dir.mkdir(parents=True, exist_ok=True)
            
            # Generar nombre único para el archivo
            file_extension = imagen_perfil.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            imagen_path = f"uploads/profile_images/{unique_filename}"
            
            # Guardar archivo
            with open(imagen_path, "wb") as buffer:
                content = await imagen_perfil.read()
                buffer.write(content)

        # Preparar campos para actualizar
        update_fields = []
        update_values = []
        
        update_fields.extend([
            "nombres = %s",
            "apellidos = %s", 
            "dni = %s",
            "celular = %s"
        ])
        update_values.extend([nombres, apellidos, dni, celular])
        
        # Agregar fecha_nacimiento solo si se proporcionó
        if fecha_nacimiento and fecha_nacimiento.strip():
            update_fields.append("fecha_nacimiento = %s")
            update_values.append(fecha_nacimiento)
        
        # Agregar imagen si se proporcionó
        if imagen_path:
            update_fields.append("imagen_perfil = %s")
            update_values.append(imagen_path)
        
        # Manejar contraseña si se proporcionó
        if contraseña and contraseña.strip():
            if not confirmar_contraseña or contraseña != confirmar_contraseña:
                raise HTTPException(status_code=400, detail="Las contraseñas no coinciden")
            
            hashed_password = hash_password(contraseña)
            update_fields.append("contraseña = %s")
            update_values.append(hashed_password)
        
        # Agregar ID del usuario al final
        update_values.append(user_id)
        
        # Ejecutar actualización
        update_query = f"""
            UPDATE usuarios 
            SET {', '.join(update_fields)}
            WHERE id = %s
        """
        
        execute_query(update_query, update_values)
        
        # Obtener datos actualizados del usuario
        user_query = """
            SELECT u.id, u.nombres, u.apellidos, u.dni, u.celular, 
                   u.correo_electronico, u.fecha_nacimiento, u.imagen_perfil,
                   r.nombre as rol_nombre
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s
        """
        updated_user = execute_query(user_query, (user_id,))
        
        return {
            "success": True,
            "message": "Perfil actualizado exitosamente",
            "data": updated_user[0] if updated_user else None
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al actualizar perfil: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al actualizar perfil: {str(e)}")

# Endpoint para eliminar usuario
@router.delete("/usuarios/{user_id}")
async def delete_user(user_id: int):
    try:
        delete_query = "DELETE FROM usuarios WHERE id = %s"
        execute_query(delete_query, (user_id,))
        return {"message": "Usuario eliminado exitosamente"}
    except Exception as e:
        logger.error(f"Error al eliminar usuario: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para obtener últimos accesos
@router.get("/ultimas_conexiones")
async def get_ultimas_conexiones(limit: int = 10):
    try:
        query = """
        SELECT u.id, u.nombres, u.apellidos, r.nombre as rol_nombre, u.fecha_ultimo_acceso
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.fecha_ultimo_acceso IS NOT NULL
        ORDER BY u.fecha_ultimo_acceso DESC
        LIMIT %s
        """
        resultados = execute_query(query, (limit,))
        return resultados
    except Exception as e:
        logger.error(f"Error al obtener últimas conexiones: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para obtener usuarios conectados actualmente
@router.get("/usuarios_conectados")
async def get_usuarios_conectados():
    """
    Obtiene usuarios que han tenido actividad en los últimos 15 minutos
    """
    try:
        query = """
        SELECT 
            u.id, 
            u.nombres, 
            u.apellidos, 
            r.nombre as rol_nombre, 
            CONVERT_TZ(u.fecha_ultimo_acceso, @@session.time_zone, 'America/Lima') as fecha_ultimo_acceso,
            CONCAT(UPPER(LEFT(u.nombres, 1)), UPPER(LEFT(u.apellidos, 1))) as avatar_initials
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.fecha_ultimo_acceso IS NOT NULL 
        AND u.fecha_ultimo_acceso >= DATE_SUB(NOW(), INTERVAL 15 MINUTE)
        ORDER BY u.fecha_ultimo_acceso DESC
        """
        resultados = execute_query(query)
        
        # Formatear los resultados para incluir información adicional
        usuarios_conectados = []
        for usuario in resultados or []:
            # Formatear la fecha para que sea serializable
            ultimo_login = usuario["fecha_ultimo_acceso"]
            if ultimo_login:
                ultimo_login = ultimo_login.isoformat() if hasattr(ultimo_login, 'isoformat') else str(ultimo_login)
            
            usuarios_conectados.append({
                "id": usuario["id"],
                "nombres": usuario["nombres"],
                "apellidos": usuario["apellidos"],
                "rol_nombre": usuario["rol_nombre"],
                "ultimo_login": ultimo_login,
                "avatar_initials": usuario["avatar_initials"]
            })
        
        return {
            "success": True,
            "data": usuarios_conectados,
            "total": len(usuarios_conectados),
            "message": "Usuarios conectados obtenidos exitosamente"
        }
    except Exception as e:
        logger.error(f"Error al obtener usuarios conectados: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para cambiar contraseña del superadmin
@router.put("/superadmin/change-password")
async def change_superadmin_password(password_data: ChangePasswordData):
    """
    Cambia la contraseña del usuario superadmin (ID = 1)
    """
    try:
        # Verificar que el usuario con ID 1 existe y es superadmin
        check_query = """
        SELECT u.id, u.nombres, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.id = 1 AND r.nombre = 'SuperAdmin'
        """
        
        user = execute_query(check_query)
        if not user:
            raise HTTPException(status_code=404, detail="Usuario superadmin no encontrado")
        
        # Hash de la nueva contraseña
        hashed_password = hash_password(password_data.nueva_contrasena)
        
        # Actualizar la contraseña
        update_query = "UPDATE usuarios SET contraseña = %s WHERE id = 1"
        execute_query(update_query, (hashed_password,))
        
        logger.info("Contraseña del superadmin actualizada exitosamente")
        
        return {
            "message": "Contraseña del superadmin actualizada exitosamente",
            "usuario": user[0]['nombres']
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al cambiar contraseña del superadmin: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al cambiar contraseña: {str(e)}")
