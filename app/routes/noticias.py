from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.security import get_current_user
from app.config.database import execute_query

router = APIRouter()

# Modelos de datos
class NoticiaCreate(BaseModel):
    titulo: str
    contenido: str
    resumen: Optional[str] = None
    imagen_destacada: Optional[str] = None
    categoria: Optional[str] = None
    publicado: bool = False
    fecha_publicacion: Optional[str] = None
    destacado: bool = False
    dirigido_a: str = "todos"

class NoticiaUpdate(BaseModel):
    titulo: Optional[str] = None
    contenido: Optional[str] = None
    resumen: Optional[str] = None
    imagen_destacada: Optional[str] = None
    categoria: Optional[str] = None
    publicado: Optional[bool] = None
    fecha_publicacion: Optional[str] = None
    destacado: Optional[bool] = None
    dirigido_a: Optional[str] = None

class ComentarioCreate(BaseModel):
    contenido: str

@router.get("/noticias")
async def obtener_noticias(
    categoria: Optional[str] = None,
    publicada: Optional[bool] = None,
    destacada: Optional[bool] = None,
    current_user: dict = Depends(get_current_user)
):
    """Obtener noticias con filtros opcionales"""
    
    # Construir la query base
    query_base = """
        SELECT 
            n.id, n.titulo, n.contenido, n.resumen, n.imagen_destacada, 
            n.categoria, n.publicado, n.fecha_publicacion, n.destacado, 
            n.dirigido_a, n.created_at, n.updated_at,
            u.nombres as autor_nombres, u.apellidos as autor_apellidos,
            n.vistas as total_lecturas
        FROM noticias n
        LEFT JOIN usuarios u ON n.created_by = u.id
        WHERE 1=1
    """
    
    params = []
    
    # Aplicar filtros
    if categoria:
        query_base += " AND n.categoria = %s"
        params.append(categoria)
    
    if publicada is not None:
        query_base += " AND n.publicado = %s"
        params.append(publicada)
    
    if destacada is not None:
        query_base += " AND n.destacado = %s"
        params.append(destacada)
    
    # Filtrar por rol del usuario si no es administrador
    if current_user["rol_usuario_id"] != 1:  # No es administrador
        rol_id = current_user["rol_usuario_id"]
        if rol_id == 2:  # Profesor
            query_base += " AND n.dirigido_a IN ('todos', 'profesores')"
        elif rol_id == 3:  # Alumno
            query_base += " AND n.dirigido_a IN ('todos', 'alumnos')"
        else:
            query_base += " AND n.dirigido_a = 'todos'"
        
        # Solo mostrar noticias publicadas para no administradores
        query_base += " AND n.publicado = true"
    
    query_base += """
        ORDER BY n.destacado DESC, n.fecha_publicacion DESC, n.created_at DESC
    """
    
    try:
        noticias = execute_query(query_base, params)
        return noticias
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener noticias: {str(e)}"
        )

@router.get("/noticias/destacadas")
async def obtener_noticias_destacadas(current_user: dict = Depends(get_current_user)):
    """Obtener noticias destacadas y publicadas"""
    
    # Determinar filtro por rol
    rol_id = current_user["rol_usuario_id"]
    if rol_id == 1:  # Administrador
        dirigido_a_filter = "n.dirigido_a IN ('todos', 'profesores', 'alumnos')"
    elif rol_id == 2:  # Profesor
        dirigido_a_filter = "n.dirigido_a IN ('todos', 'profesores')"
    elif rol_id == 3:  # Alumno
        dirigido_a_filter = "n.dirigido_a IN ('todos', 'alumnos')"
    else:
        dirigido_a_filter = "n.dirigido_a = 'todos'"
    
    query = f"""
        SELECT 
            n.id, n.titulo, n.resumen, n.imagen_destacada, n.categoria, 
            n.fecha_publicacion, n.dirigido_a,
            u.nombres as autor_nombres, u.apellidos as autor_apellidos
        FROM noticias n
        LEFT JOIN usuarios u ON n.created_by = u.id
        WHERE n.publicado = true 
        AND n.destacado = true
        AND {dirigido_a_filter}
        ORDER BY n.fecha_publicacion DESC
        LIMIT 5
    """
    
    try:
        noticias = execute_query(query)
        return noticias
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener noticias destacadas: {str(e)}"
        )

@router.post("/noticias")
async def crear_noticia(
    noticia: NoticiaCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crear una nueva noticia (solo administradores)"""
    if current_user["rol_usuario_id"] != 1:  # Solo administradores
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para crear noticias"
        )
    
    query = """
        INSERT INTO noticias 
        (titulo, contenido, resumen, imagen_destacada, categoria, publicado, 
         fecha_publicacion, destacado, dirigido_a, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    params = (
        noticia.titulo,
        noticia.contenido,
        noticia.resumen,
        noticia.imagen_url,
        noticia.categoria,
        noticia.publicada,
        noticia.fecha_publicacion if noticia.fecha_publicacion else None,
        noticia.destacada,
        noticia.dirigida_a,
        current_user["id"]
    )
    
    try:
        noticia_id = execute_query(query, params)
        return {"id": noticia_id, "message": "Noticia creada exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear noticia: {str(e)}"
        )

@router.put("/noticias/{noticia_id}")
async def actualizar_noticia(
    noticia_id: int,
    noticia: NoticiaUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Actualizar una noticia (solo administradores)"""
    if current_user["rol_usuario_id"] != 1:  # Solo administradores
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para actualizar noticias"
        )
    
    # Construir la query dinámicamente
    campos_actualizacion = []
    params = []
    
    if noticia.titulo is not None:
        campos_actualizacion.append("titulo = %s")
        params.append(noticia.titulo)
    
    if noticia.contenido is not None:
        campos_actualizacion.append("contenido = %s")
        params.append(noticia.contenido)
    
    if noticia.resumen is not None:
        campos_actualizacion.append("resumen = %s")
        params.append(noticia.resumen)
    
    if noticia.imagen_url is not None:
        campos_actualizacion.append("imagen_destacada = %s")
        params.append(noticia.imagen_url)
    
    if noticia.categoria is not None:
        campos_actualizacion.append("categoria = %s")
        params.append(noticia.categoria)
    
    if noticia.publicada is not None:
        campos_actualizacion.append("publicado = %s")
        params.append(noticia.publicada)
    
    if noticia.fecha_publicacion is not None:
        campos_actualizacion.append("fecha_publicacion = %s")
        params.append(noticia.fecha_publicacion)
    
    if noticia.destacada is not None:
        campos_actualizacion.append("destacado = %s")
        params.append(noticia.destacada)
    
    if noticia.dirigida_a is not None:
        campos_actualizacion.append("dirigido_a = %s")
        params.append(noticia.dirigida_a)
    
    if not campos_actualizacion:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se proporcionaron campos para actualizar"
        )
    
    campos_actualizacion.append("updated_at = NOW()")
    params.append(noticia_id)
    
    query = f"""
        UPDATE noticias 
        SET {', '.join(campos_actualizacion)}
        WHERE id = %s
    """
    
    try:
        execute_query(query, params)
        return {"message": "Noticia actualizada exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al actualizar noticia: {str(e)}"
        )

@router.delete("/noticias/{noticia_id}")
async def eliminar_noticia(
    noticia_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Eliminar una noticia (solo administradores)"""
    if current_user["rol_usuario_id"] != 1:  # Solo administradores
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para eliminar noticias"
        )
    
    try:
        # Eliminar la noticia directamente (no hay tablas relacionadas)
        execute_query("DELETE FROM noticias WHERE id = %s", (noticia_id,))
        
        return {"message": "Noticia eliminada exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al eliminar noticia: {str(e)}"
        )

@router.get("/noticias/{noticia_id}")
async def obtener_noticia(
    noticia_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Obtener una noticia específica con sus comentarios"""
    
    query = """
        SELECT 
            n.id, n.titulo, n.contenido, n.resumen, n.imagen_destacada, 
            n.categoria, n.publicado, n.fecha_publicacion, n.destacado, 
            n.dirigido_a, n.created_at, n.updated_at,
            u.nombres as autor_nombres, u.apellidos as autor_apellidos
        FROM noticias n
        LEFT JOIN usuarios u ON n.created_by = u.id
        WHERE n.id = %s
    """
    
    # Verificar permisos
    if current_user["rol_usuario_id"] != 1:  # No es administrador
        query += " AND n.publicado = true"
        
        rol_id = current_user["rol_usuario_id"]
        if rol_id == 2:  # Profesor
            query += " AND n.dirigido_a IN ('todos', 'profesores')"
        elif rol_id == 3:  # Alumno
            query += " AND n.dirigido_a IN ('todos', 'alumnos')"
        else:
            query += " AND n.dirigido_a = 'todos'"
    
    try:
        resultado = execute_query(query, (noticia_id,))
        if not resultado:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Noticia no encontrada"
            )
        
        noticia = resultado[0]
        
        # No hay tabla de comentarios, así que devolvemos lista vacía
        noticia["comentarios"] = []
        
        return noticia
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener noticia: {str(e)}"
        )

@router.post("/noticias/{noticia_id}/marcar-leida")
async def marcar_noticia_leida(
    noticia_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Marcar una noticia como leída por el usuario actual - Funcionalidad deshabilitada"""
    
    # No hay tabla noticias_leidas, así que simplemente devolvemos éxito
    return {"message": "Noticia marcada como leída (funcionalidad deshabilitada)"}

@router.post("/noticias/{noticia_id}/comentarios")
async def crear_comentario(
    noticia_id: int,
    comentario: ComentarioCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crear un comentario en una noticia - Funcionalidad deshabilitada"""
    
    # No hay tabla comentarios_noticias, así que devolvemos error
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Funcionalidad de comentarios no implementada"
    )

@router.delete("/noticias/{noticia_id}/comentarios/{comentario_id}")
async def eliminar_comentario(
    noticia_id: int,
    comentario_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Eliminar un comentario - Funcionalidad deshabilitada"""
    
    # No hay tabla comentarios_noticias, así que devolvemos error
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Funcionalidad de comentarios no implementada"
    )