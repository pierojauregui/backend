from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.security import get_current_user
from app.config.database import execute_query

router = APIRouter()

# Modelos de datos
class MensajePersonalizadoCreate(BaseModel):
    titulo: str
    contenido: str
    tipo_contenido: str = "texto"  # texto, imagen
    imagen_url: Optional[str] = None
    dirigido_a: str = "todos"  # todos, profesores, alumnos
    activo: bool = True
    mostrar_una_vez: bool = False
    fecha_inicio: Optional[str] = None
    fecha_fin: Optional[str] = None

class MensajePersonalizadoUpdate(BaseModel):
    titulo: Optional[str] = None
    contenido: Optional[str] = None
    tipo_contenido: Optional[str] = None
    imagen_url: Optional[str] = None
    dirigido_a: Optional[str] = None
    activo: Optional[bool] = None
    mostrar_una_vez: Optional[bool] = None
    fecha_inicio: Optional[str] = None
    fecha_fin: Optional[str] = None

@router.get("/mensajes-personalizados")
async def obtener_mensajes(current_user: dict = Depends(get_current_user)):
    """Obtener todos los mensajes personalizados (solo administradores)"""
    # Roles: 1=SuperAdmin, 2=Admin
    if current_user["rol_usuario_id"] not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para acceder a esta información"
        )
    
    query = """
        SELECT 
            id, titulo, contenido, tipo_contenido, imagen_url, 
            dirigido_a, activo, mostrar_una_vez, fecha_inicio, fecha_fin, 
            created_by, created_at, updated_at
        FROM mensajes_personalizados 
        ORDER BY created_at DESC
    """
    
    try:
        mensajes = execute_query(query)
        return mensajes
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener mensajes: {str(e)}"
        )

@router.get("/mensajes-personalizados/activos")
async def obtener_mensajes_activos(current_user: dict = Depends(get_current_user)):
    """Obtener mensajes activos para el usuario actual"""
    
    # Determinar el tipo de usuario
    # Roles: 1=SuperAdmin, 2=Admin, 3=Profesor, 4=Estudiante
    rol_id = current_user["rol_usuario_id"]
    user_id = current_user["id"]
    
    print(f"=== MENSAJES ACTIVOS DEBUG ===")
    print(f"Usuario ID: {user_id}")
    print(f"Rol ID: {rol_id}")
    print(f"Nombre: {current_user.get('nombres', 'N/A')} {current_user.get('apellidos', 'N/A')}")
    
    if rol_id in [1, 2]:  # SuperAdmin o Admin - ven todos los mensajes
        dirigido_a_filter = "dirigido_a IN ('todos', 'profesores', 'alumnos')"
    elif rol_id == 3:  # Profesor
        dirigido_a_filter = "dirigido_a IN ('todos', 'profesores')"
    elif rol_id == 4:  # Estudiante/Alumno
        dirigido_a_filter = "dirigido_a IN ('todos', 'alumnos')"
    else:
        dirigido_a_filter = "dirigido_a = 'todos'"
    
    print(f"Filtro aplicado: {dirigido_a_filter}")
    
    query = f"""
        SELECT 
            mp.id, mp.titulo, mp.contenido, mp.tipo_contenido, 
            mp.imagen_url, mp.dirigido_a, mp.mostrar_una_vez
        FROM mensajes_personalizados mp
        LEFT JOIN mensajes_vistos mv ON mp.id = mv.mensaje_id AND mv.usuario_id = %s
        WHERE mp.activo = true 
        AND {dirigido_a_filter}
        AND (mp.fecha_inicio IS NULL OR mp.fecha_inicio <= NOW())
        AND (mp.fecha_fin IS NULL OR mp.fecha_fin >= NOW())
        AND (mp.mostrar_una_vez = false OR mv.id IS NULL)
        ORDER BY mp.created_at DESC
    """
    
    try:
        mensajes = execute_query(query, (user_id,))
        print(f"Mensajes encontrados: {len(mensajes) if mensajes else 0}")
        if mensajes:
            for m in mensajes:
                print(f"  - ID: {m['id']}, Título: {m['titulo']}, Dirigido a: {m['dirigido_a']}")
        print(f"=== FIN DEBUG ===")
        return mensajes if mensajes else []
    except Exception as e:
        print(f"Error detallado en obtener_mensajes_activos: {str(e)}")
        print(f"Tipo de error: {type(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener mensajes activos: {str(e)}"
        )

@router.post("/mensajes-personalizados")
async def crear_mensaje(
    mensaje: MensajePersonalizadoCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crear un nuevo mensaje personalizado (solo administradores)"""
    # Roles: 1=SuperAdmin, 2=Admin
    if current_user["rol_usuario_id"] not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para crear mensajes"
        )
    
    query = """
        INSERT INTO mensajes_personalizados 
        (titulo, contenido, tipo_contenido, imagen_url, dirigido_a, 
         activo, mostrar_una_vez, fecha_inicio, fecha_fin, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    params = (
        mensaje.titulo,
        mensaje.contenido,
        mensaje.tipo_contenido,
        mensaje.imagen_url,
        mensaje.dirigido_a,
        mensaje.activo,
        mensaje.mostrar_una_vez,
        mensaje.fecha_inicio if mensaje.fecha_inicio else None,
        mensaje.fecha_fin if mensaje.fecha_fin else None,
        current_user["id"]
    )
    
    try:
        mensaje_id = execute_query(query, params)
        return {"id": mensaje_id, "message": "Mensaje creado exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear mensaje: {str(e)}"
        )

@router.put("/mensajes-personalizados/{mensaje_id}")
async def actualizar_mensaje(
    mensaje_id: int,
    mensaje: MensajePersonalizadoUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Actualizar un mensaje personalizado (solo administradores)"""
    # Roles: 1=SuperAdmin, 2=Admin
    if current_user["rol_usuario_id"] not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para actualizar mensajes"
        )
    
    # Construir la query dinámicamente basada en los campos proporcionados
    campos_actualizacion = []
    params = []
    
    if mensaje.titulo is not None:
        campos_actualizacion.append("titulo = %s")
        params.append(mensaje.titulo)
    
    if mensaje.contenido is not None:
        campos_actualizacion.append("contenido = %s")
        params.append(mensaje.contenido)
    
    if mensaje.tipo_contenido is not None:
        campos_actualizacion.append("tipo_contenido = %s")
        params.append(mensaje.tipo_contenido)
    
    if mensaje.imagen_url is not None:
        campos_actualizacion.append("imagen_url = %s")
        params.append(mensaje.imagen_url)
    
    if mensaje.dirigido_a is not None:
        campos_actualizacion.append("dirigido_a = %s")
        params.append(mensaje.dirigido_a)
    
    if mensaje.activo is not None:
        campos_actualizacion.append("activo = %s")
        params.append(mensaje.activo)
    
    if mensaje.mostrar_una_vez is not None:
        campos_actualizacion.append("mostrar_una_vez = %s")
        params.append(mensaje.mostrar_una_vez)
    
    if mensaje.fecha_inicio is not None:
        campos_actualizacion.append("fecha_inicio = %s")
        params.append(mensaje.fecha_inicio)
    
    if mensaje.fecha_fin is not None:
        campos_actualizacion.append("fecha_fin = %s")
        params.append(mensaje.fecha_fin)
    
    if not campos_actualizacion:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se proporcionaron campos para actualizar"
        )
    
    campos_actualizacion.append("updated_at = NOW()")
    params.append(mensaje_id)
    
    query = f"""
        UPDATE mensajes_personalizados 
        SET {', '.join(campos_actualizacion)}
        WHERE id = %s
    """
    
    try:
        execute_query(query, params)
        return {"message": "Mensaje actualizado exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al actualizar mensaje: {str(e)}"
        )

@router.delete("/mensajes-personalizados/{mensaje_id}")
async def eliminar_mensaje(
    mensaje_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Eliminar un mensaje personalizado (solo administradores)"""
    # Roles: 1=SuperAdmin, 2=Admin
    if current_user["rol_usuario_id"] not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para eliminar mensajes"
        )
    
    try:
        # Eliminar el mensaje directamente (no hay tabla mensajes_vistos)
        execute_query("DELETE FROM mensajes_personalizados WHERE id = %s", (mensaje_id,))
        
        return {"message": "Mensaje eliminado exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al eliminar mensaje: {str(e)}"
        )

@router.post("/mensajes-personalizados/{mensaje_id}/marcar-visto")
async def marcar_mensaje_visto(
    mensaje_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Marcar un mensaje como visto por el usuario actual"""
    
    query = """
        INSERT IGNORE INTO mensajes_vistos (mensaje_id, usuario_id)
        VALUES (%s, %s)
    """
    
    try:
        execute_query(query, (mensaje_id, current_user["id"]))
        return {"message": "Mensaje marcado como visto"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al marcar mensaje como visto: {str(e)}"
        )

@router.get("/mensajes-personalizados/{mensaje_id}")
async def obtener_mensaje(
    mensaje_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Obtener un mensaje específico"""
    # Roles: 1=SuperAdmin, 2=Admin
    if current_user["rol_usuario_id"] not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para acceder a esta información"
        )
    
    query = """
        SELECT 
            id, titulo, contenido, tipo_contenido, imagen_url, 
            dirigido_a, activo, mostrar_una_vez, fecha_inicio, fecha_fin, 
            created_by, created_at, updated_at
        FROM mensajes_personalizados 
        WHERE id = %s
    """
    
    try:
        resultado = execute_query(query, (mensaje_id,))
        if not resultado:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mensaje no encontrado"
            )
        return resultado[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener mensaje: {str(e)}"
        )