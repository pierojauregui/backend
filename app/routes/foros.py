from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from app.config.database import execute_query
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Modelos Pydantic
class ForoCreate(BaseModel):
    id_curso: int
    id_modulo: Optional[int] = None
    id_clase: Optional[int] = None
    id_asignacion: int  # NUEVO CAMPO
    titulo: str
    descripcion: Optional[str] = None
    tipo_foro: str = 'general'
    esta_fijado: bool = False
    permite_respuestas: bool = True

class MensajeCreate(BaseModel):
    id_foro: int
    id_mensaje_padre: Optional[int] = None
    mensaje: str

# Obtener foros de una asignación específica
@router.get("/foros/asignacion/{asignacion_id}")
async def get_foros_asignacion(asignacion_id: int):
    """Obtiene los foros de una asignación específica"""
    try:
        query = """
            SELECT 
                f.*,
                m.titulo as modulo_titulo,
                m.numero_modulo,
                c.titulo as clase_titulo,
                c.numero_clase,
                u.nombres as creador_nombre,
                u.apellidos as creador_apellidos,
                COUNT(DISTINCT mf.id) as total_mensajes
            FROM foros f
            LEFT JOIN modulos_curso m ON f.id_modulo = m.id
            LEFT JOIN clases c ON f.id_clase = c.id
            INNER JOIN usuarios u ON f.id_creador = u.id
            LEFT JOIN mensajes_foro mf ON f.id = mf.id_foro
            WHERE f.id_asignacion = %s
            GROUP BY f.id
            ORDER BY f.esta_fijado DESC, f.created_at DESC
        """
        
        result = execute_query(query, (asignacion_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Foros obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener foros: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear foro vinculado a asignación
@router.post("/foros")
async def create_foro(
    foro: ForoCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea un nuevo foro vinculado a una asignación específica"""
    try:
        # Verificar que el profesor tiene esta asignación
        check_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id = %s AND id_profesor = %s AND estado = 'activo'
        """
        asignacion = execute_query(check_query, (foro.id_asignacion, current_user['id']))
        
        if not asignacion:
            raise HTTPException(status_code=403, detail="No tienes permisos para crear foros en esta asignación")
        
        query = """
            INSERT INTO foros 
            (id_curso, id_modulo, id_clase, id_creador, id_asignacion, 
             titulo, descripcion, tipo_foro, esta_fijado, permite_respuestas, estado)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'abierto')
        """
        
        execute_query(query, (
            foro.id_curso,
            foro.id_modulo,
            foro.id_clase,
            current_user['id'],
            foro.id_asignacion,
            foro.titulo,
            foro.descripcion,
            foro.tipo_foro,
            foro.esta_fijado,
            foro.permite_respuestas
        ))
        
        return {
            'success': True,
            'message': 'Foro creado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al crear foro: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener foros filtrados por módulo y/o clase
@router.get("/foros/asignacion/{asignacion_id}/filtrado")
async def get_foros_filtrados(
    asignacion_id: int,
    modulo_id: Optional[int] = None,
    clase_id: Optional[int] = None
):
    """Obtiene foros filtrados por módulo y/o clase"""
    try:
        conditions = ["f.id_asignacion = %s"]
        params = [asignacion_id]
        
        if modulo_id:
            conditions.append("f.id_modulo = %s")
            params.append(modulo_id)
        
        if clase_id:
            conditions.append("f.id_clase = %s")
            params.append(clase_id)
        
        query = f"""
            SELECT 
                f.*,
                m.titulo as modulo_titulo,
                c.titulo as clase_titulo,
                u.nombres as creador_nombre,
                COUNT(DISTINCT mf.id) as total_mensajes
            FROM foros f
            LEFT JOIN modulos_curso m ON f.id_modulo = m.id
            LEFT JOIN clases c ON f.id_clase = c.id
            INNER JOIN usuarios u ON f.id_creador = u.id
            LEFT JOIN mensajes_foro mf ON f.id = mf.id_foro
            WHERE {' AND '.join(conditions)}
            GROUP BY f.id
            ORDER BY f.esta_fijado DESC, f.created_at DESC
        """
        
        result = execute_query(query, tuple(params))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Foros filtrados obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener foros filtrados: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener mensajes de un foro
@router.get("/foros/{foro_id}/mensajes")
async def get_mensajes_foro(foro_id: int):
    """Obtiene los mensajes de un foro"""
    try:
        query = """
            SELECT 
                mf.*,
                u.nombres,
                u.apellidos,
                u.imagen_perfil,
                u.rol_usuario_id,
                r.nombre as rol_nombre
            FROM mensajes_foro mf
            INNER JOIN usuarios u ON mf.id_usuario = u.id
            INNER JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE mf.id_foro = %s
            ORDER BY mf.created_at ASC
        """
        
        result = execute_query(query, (foro_id,))
        
        # Organizar mensajes en estructura jerárquica
        mensajes = result or []
        mensajes_dict = {m['id']: m for m in mensajes}
        
        for m in mensajes:
            m['respuestas'] = []
        
        mensajes_raiz = []
        for m in mensajes:
            if m['id_mensaje_padre']:
                padre = mensajes_dict.get(m['id_mensaje_padre'])
                if padre:
                    padre['respuestas'].append(m)
            else:
                mensajes_raiz.append(m)
        
        return {
            'success': True,
            'data': mensajes_raiz,
            'message': 'Mensajes obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener mensajes: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear mensaje en foro
@router.post("/foros/mensajes")
async def create_mensaje(
    mensaje: MensajeCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea un nuevo mensaje en un foro"""
    try:
        # Verificar que el foro permite respuestas
        check_query = "SELECT permite_respuestas, estado FROM foros WHERE id = %s"
        foro = execute_query(check_query, (mensaje.id_foro,))
        
        if not foro or foro[0]['estado'] != 'abierto':
            raise HTTPException(status_code=400, detail="El foro está cerrado")
        
        if not foro[0]['permite_respuestas'] and not mensaje.id_mensaje_padre is None:
            raise HTTPException(status_code=400, detail="Este foro no permite respuestas")
        
        query = """
            INSERT INTO mensajes_foro 
            (id_foro, id_usuario, id_mensaje_padre, mensaje)
            VALUES (%s, %s, %s, %s)
        """
        
        execute_query(query, (
            mensaje.id_foro,
            current_user['id'],
            mensaje.id_mensaje_padre,
            mensaje.mensaje
        ))
        
        return {
            'success': True,
            'message': 'Mensaje publicado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al crear mensaje: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))