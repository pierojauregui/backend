from fastapi import APIRouter, HTTPException, Depends, Form, File, UploadFile
from pydantic import BaseModel
from typing import Optional
from app.config.database import execute_query
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Modelos Pydantic
class ModuloCreate(BaseModel):
    id_curso: int
    numero_modulo: int
    titulo: str
    descripcion: Optional[str] = None
    orden: int

class ClaseCreate(BaseModel):
    id_modulo: int
    id_asignacion: int
    numero_clase: int
    titulo: str
    descripcion: Optional[str] = None
    tipo_clase: str
    fecha_clase: Optional[str] = None
    hora_inicio: Optional[str] = None
    hora_fin: Optional[str] = None
    duracion_minutos: int = 90
    orden: int

# Obtener la asignación específica de un profesor para un curso
@router.get("/asignaciones/profesor/{profesor_id}/curso/{curso_id}")
async def get_asignacion_profesor_curso(profesor_id: int, curso_id: int):
    """Obtiene la asignación específica de un profesor para un curso"""
    try:
        query = """
            SELECT 
                apc.id,
                apc.id_profesor,
                apc.id_curso,
                apc.estado,
                GROUP_CONCAT(
                    CONCAT(hc.dia_semana, ' ', 
                    TIME_FORMAT(hc.hora_inicio, '%H:%i'), '-',
                    TIME_FORMAT(hc.hora_fin, '%H:%i'))
                    SEPARATOR ', '
                ) as horarios
            FROM asignaciones_profesor_curso apc
            LEFT JOIN horarios_clase hc ON apc.id = hc.id_asignacion
            WHERE apc.id_profesor = %s AND apc.id_curso = %s AND apc.estado = 'activo'
            GROUP BY apc.id
        """
        
        result = execute_query(query, (profesor_id, curso_id))
        
        if not result:
            return {
                'success': False,
                'data': None,
                'message': 'No se encontró asignación para este curso'
            }
        
        # Formatear horarios
        data = result[0]
        if data['horarios']:
            horarios_list = data['horarios'].split(', ')
            data['horarios'] = [
                {
                    'dia_semana': h.split(' ')[0],
                    'hora_inicio': h.split(' ')[1].split('-')[0],
                    'hora_fin': h.split(' ')[1].split('-')[1]
                }
                for h in horarios_list
            ]
        else:
            data['horarios'] = []
        
        return {
            'success': True,
            'data': data,
            'message': 'Asignación obtenida exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener asignación: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener módulos de un curso
@router.get("/cursos/{curso_id}/modulos")
async def get_modulos_curso(curso_id: int):
    """Obtiene los módulos de un curso"""
    try:
        query = """
            SELECT * FROM modulos_curso 
            WHERE id_curso = %s 
            ORDER BY orden, numero_modulo
        """
        result = execute_query(query, (curso_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Módulos obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener módulos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener clases de una asignación específica
@router.get("/asignaciones/{asignacion_id}/clases")
async def get_clases_asignacion(asignacion_id: int):
    """Obtiene las clases creadas por un profesor para su asignación específica"""
    try:
        query = """
            SELECT 
                c.*,
                m.numero_modulo,
                m.titulo as modulo_titulo
            FROM clases c
            INNER JOIN modulos_curso m ON c.id_modulo = m.id
            WHERE c.id_asignacion = %s
            ORDER BY m.orden, c.orden
        """
        
        result = execute_query(query, (asignacion_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Clases obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener clases: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear módulo
@router.post("/modulos")
async def create_modulo(
    modulo: ModuloCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea un nuevo módulo para un curso"""
    try:
        query = """
            INSERT INTO modulos_curso 
            (id_curso, numero_modulo, titulo, descripcion, orden)
            VALUES (%s, %s, %s, %s, %s)
        """
        
        execute_query(query, (
            modulo.id_curso,
            modulo.numero_modulo,
            modulo.titulo,
            modulo.descripcion,
            modulo.orden
        ))
        
        return {
            'success': True,
            'message': 'Módulo creado exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al crear módulo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear clase
@router.post("/clases")
async def create_clase(
    clase: ClaseCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea una nueva clase vinculada a una asignación específica"""
    try:
        query = """
            INSERT INTO clases 
            (id_modulo, id_asignacion, numero_clase, titulo, descripcion, 
             tipo_clase, fecha_clase, hora_inicio, hora_fin, duracion_minutos, orden)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        execute_query(query, (
            clase.id_modulo,
            clase.id_asignacion,
            clase.numero_clase,
            clase.titulo,
            clase.descripcion,
            clase.tipo_clase,
            clase.fecha_clase,
            clase.hora_inicio,
            clase.hora_fin,
            clase.duracion_minutos,
            clase.orden
        ))
        
        return {
            'success': True,
            'message': 'Clase creada exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al crear clase: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Eliminar clase
@router.delete("/clases/{clase_id}")
async def delete_clase(
    clase_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Elimina una clase"""
    try:
        query = "DELETE FROM clases WHERE id = %s"
        execute_query(query, (clase_id,))
        
        return {
            'success': True,
            'message': 'Clase eliminada exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al eliminar clase: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Agregar estos endpoints a clases_profesor.py

# Obtener información de un módulo
@router.get("/modulos/{modulo_id}")
async def get_modulo_info(modulo_id: int):
    """Obtiene información de un módulo específico"""
    try:
        query = """
            SELECT * FROM modulos_curso 
            WHERE id = %s
        """
        result = execute_query(query, (modulo_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Módulo no encontrado")
        
        return {
            'success': True,
            'data': result[0],
            'message': 'Módulo obtenido exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener módulo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Actualizar módulo
@router.put("/modulos/{modulo_id}")
async def update_modulo(
    modulo_id: int,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Actualiza un módulo"""
    try:
        titulo = data.get('titulo')
        descripcion = data.get('descripcion')
        
        update_fields = []
        update_values = []
        
        if titulo is not None:
            update_fields.append("titulo = %s")
            update_values.append(titulo)
        
        if descripcion is not None:
            update_fields.append("descripcion = %s")
            update_values.append(descripcion)
        
        if update_fields:
            query = f"""
                UPDATE modulos_curso 
                SET {', '.join(update_fields)}
                WHERE id = %s
            """
            update_values.append(modulo_id)
            execute_query(query, tuple(update_values))
        
        return {
            'success': True,
            'message': 'Módulo actualizado exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al actualizar módulo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Eliminar módulo
@router.delete("/modulos/{modulo_id}")
async def delete_modulo(
    modulo_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Elimina un módulo y todas sus clases"""
    try:
        query = "DELETE FROM modulos_curso WHERE id = %s"
        execute_query(query, (modulo_id,))
        
        return {
            'success': True,
            'message': 'Módulo eliminado exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al eliminar módulo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener clases de un módulo específico de una asignación
@router.get("/asignaciones/{asignacion_id}/modulo/{modulo_id}/clases")
async def get_clases_modulo_asignacion(asignacion_id: int, modulo_id: int):
    """Obtiene las clases de un módulo para una asignación específica"""
    try:
        query = """
            SELECT * FROM clases 
            WHERE id_asignacion = %s AND id_modulo = %s
            ORDER BY orden, numero_clase
        """
        
        result = execute_query(query, (asignacion_id, modulo_id))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Clases obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener clases: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener clases de un módulo para alumnos (sin asignación específica)
@router.get("/cursos/{curso_id}/modulo/{modulo_id}/clases")
async def get_clases_modulo_alumno(curso_id: int, modulo_id: int):
    """Obtiene las clases de un módulo para alumnos"""
    try:
        query = """
            SELECT 
                c.id,
                c.numero_clase,
                c.titulo,
                c.descripcion,
                c.tipo_clase,
                c.fecha_clase,
                c.hora_inicio,
                c.hora_fin,
                c.duracion_minutos,
                c.orden,
                m.titulo as modulo_titulo,
                m.numero_modulo
            FROM clases c
            INNER JOIN modulos_curso m ON c.id_modulo = m.id
            WHERE m.id_curso = %s AND m.id = %s
            ORDER BY c.orden, c.numero_clase
        """
        
        result = execute_query(query, (curso_id, modulo_id))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Clases obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener clases: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener información de una clase
@router.get("/clases/{clase_id}")
async def get_clase_info(clase_id: int):
    """Obtiene información de una clase específica"""
    try:
        query = """
            SELECT 
                c.*,
                m.titulo as modulo_titulo,
                m.numero_modulo
            FROM clases c
            INNER JOIN modulos_curso m ON c.id_modulo = m.id
            WHERE c.id = %s
        """
        result = execute_query(query, (clase_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Clase no encontrada")
        
        return {
            'success': True,
            'data': result[0],
            'message': 'Clase obtenida exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener clase: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener materiales de una clase
@router.get("/clases/{clase_id}/materiales")
async def get_materiales_clase(clase_id: int):
    """Obtiene los materiales de una clase"""
    try:
        query = """
            SELECT * FROM material_clase 
            WHERE id_clase = %s
            ORDER BY orden, created_at
        """
        result = execute_query(query, (clase_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Materiales obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener materiales: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Subir material
@router.post("/materiales")
async def upload_material(
    id_clase: int = Form(...),
    tipo_material: str = Form(...),
    titulo: str = Form(...),
    descripcion: str = Form(None),
    url_externa: str = Form(None),
    archivo: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """Sube un material a una clase"""
    try:
        import os
        import uuid
        
        url_archivo = None
        tamano_archivo = None
        formato_archivo = None
        
        if archivo:
            # Guardar archivo
            file_extension = os.path.splitext(archivo.filename)[1]
            file_name = f"{uuid.uuid4()}{file_extension}"
            file_path = f"uploads/materiales/{file_name}"
            
            os.makedirs("uploads/materiales", exist_ok=True)
            
            with open(file_path, "wb") as buffer:
                content = await archivo.read()
                buffer.write(content)
                tamano_archivo = len(content)
            
            url_archivo = f"/{file_path}"
            formato_archivo = file_extension[1:] if file_extension else None
        
        query = """
            INSERT INTO material_clase 
            (id_clase, tipo_material, titulo, descripcion, url_archivo, 
             url_externa, tamano_archivo, formato_archivo)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        execute_query(query, (
            id_clase,
            tipo_material,
            titulo,
            descripcion,
            url_archivo,
            url_externa,
            tamano_archivo,
            formato_archivo
        ))
        
        return {
            'success': True,
            'message': 'Material subido exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al subir material: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Eliminar material
@router.delete("/materiales/{material_id}")
async def delete_material(
    material_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Elimina un material"""
    try:
        # Obtener info del archivo para eliminarlo
        query = "SELECT url_archivo FROM material_clase WHERE id = %s"
        result = execute_query(query, (material_id,))
        
        if result and result[0]['url_archivo']:
            import os
            file_path = result[0]['url_archivo'][1:]  # Quitar el /
            if os.path.exists(file_path):
                os.remove(file_path)
        
        # Eliminar de BD
        delete_query = "DELETE FROM material_clase WHERE id = %s"
        execute_query(delete_query, (material_id,))
        
        return {
            'success': True,
            'message': 'Material eliminado exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al eliminar material: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))