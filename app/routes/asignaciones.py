from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from app.config.database import execute_query
from app.security import get_current_user
import logging
from datetime import datetime, date, time

logger = logging.getLogger(__name__)
router = APIRouter()

# Modelos Pydantic
class HorarioCreate(BaseModel):
    dia_semana: str  # CAMBIAR A STRING para coincidir con la BD
    hora_inicio: str
    hora_fin: str


class AsignacionCreate(BaseModel):
    id_profesor: int
    id_curso: int
    horarios: List[HorarioCreate]
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    observaciones: Optional[str] = None

# Para el update, necesitas manejar la conversión
class HorarioUpdateInput(BaseModel):
    dia_semana_id: int  # Recibe el ID del frontend
    hora_inicio: str
    hora_fin: str

class AsignacionUpdate(BaseModel):
    id_profesor: Optional[int] = None
    id_curso: Optional[int] = None
    horarios: Optional[List[HorarioUpdateInput]] = None 
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    observaciones: Optional[str] = None

# Endpoint para obtener todas las asignaciones
@router.get("/asignaciones")
async def get_asignaciones():
    """
    Obtiene todas las asignaciones con información del profesor, curso y horarios
    """
    try:
        query = """
            SELECT DISTINCT
                apc.id,
                apc.id_profesor,
                apc.id_curso,
                apc.fecha_inicio,
                apc.fecha_fin,
                apc.estado,
                apc.observaciones,
                u.nombres as profesor_nombre,
                u.apellidos as profesor_apellidos,
                u.correo_electronico as profesor_email,
                u.imagen_perfil as profesor_imagen_perfil,
                c.nombre as curso_nombre,
                cat.descripcion as curso_categoria,
                c.duracion_horas,
                c.precio_real,
                c.precio_oferta,
                GROUP_CONCAT(
                    CASE 
                        WHEN hc.dia_semana IS NOT NULL AND hc.hora_inicio IS NOT NULL AND hc.hora_fin IS NOT NULL 
                        THEN CONCAT(hc.dia_semana, ' ', hc.hora_inicio, '-', hc.hora_fin)
                        ELSE NULL
                    END
                    SEPARATOR ', '
                ) as horarios
            FROM asignaciones_profesor_curso apc
            INNER JOIN usuarios u ON apc.id_profesor = u.id
            INNER JOIN cursos c ON apc.id_curso = c.id
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            LEFT JOIN horarios_clase hc ON apc.id = hc.id_asignacion
            WHERE u.rol_usuario_id = 3 AND apc.estado != 'inactivo'
            GROUP BY apc.id, apc.id_profesor, apc.id_curso, apc.fecha_inicio, apc.fecha_fin, 
                     apc.estado, apc.observaciones, u.nombres, u.apellidos, 
                     u.correo_electronico, u.imagen_perfil, c.nombre, cat.descripcion, c.duracion_horas,
                     c.precio_real, c.precio_oferta
            ORDER BY u.nombres, c.nombre
        """
        
        result = execute_query(query)
        
        # Verificar que result no sea None y sea una lista
        if result is None:
            result = []
        
        # Transformar los datos para incluir un ID único de asignación
        asignaciones = []
        for i, row in enumerate(result):
            asignacion = {
                'id': row['id'],  # Ahora usamos el ID real de la tabla
                'codigo_asignacion': f"ASG-{row['id']:03d}",
                'profesor_id': row['id_profesor'],
                'profesor_nombre': f"{row['profesor_nombre']} {row['profesor_apellidos']}",
                'profesor_email': row['profesor_email'],
                'profesor_imagen_perfil': row['profesor_imagen_perfil'],
                'curso_id': row['id_curso'],
                'curso_nombre': row['curso_nombre'],
                'curso_categoria': row['curso_categoria'],
                'duracion_horas': row['duracion_horas'],
                'precio_real': row['precio_real'],
                'precio_oferta': row['precio_oferta'],
                'horarios': row['horarios'] if row['horarios'] and row['horarios'].strip() else 'Sin horarios asignados',
                'fecha_inicio': row['fecha_inicio'],
                'fecha_fin': row['fecha_fin'],
                'estado': row['estado'],
                'observaciones': row['observaciones']
            }
            asignaciones.append(asignacion)
        
        return {
            'success': True,
            'data': asignaciones,
            'message': 'Asignaciones obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener asignaciones: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener asignaciones: {str(e)}")

# Endpoint para obtener profesores disponibles (sin asignaciones o con pocas asignaciones)
@router.get("/asignaciones/profesores-disponibles")
async def get_profesores_disponibles():
    """
    Obtiene profesores disponibles para asignaciones
    """
    try:
        query = """
            SELECT 
                u.id,
                CONCAT(u.nombres, ' ', u.apellidos) as nombre_completo,
                u.correo_electronico,
                u.celular,
                u.area as especialidad,
                u.imagen_perfil,
                COUNT(apc.id) as total_asignaciones
            FROM usuarios u
            LEFT JOIN asignaciones_profesor_curso apc ON u.id = apc.id_profesor AND apc.estado = 'activo'
            WHERE u.rol_usuario_id = 3
            GROUP BY u.id, u.nombres, u.apellidos, u.correo_electronico, u.celular, u.area, u.imagen_perfil
            ORDER BY total_asignaciones ASC, u.nombres ASC
        """
        
        result = execute_query(query)
        
        return {
            "success": True,
            "message": "Profesores disponibles obtenidos exitosamente",
            "data": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener profesores disponibles: {str(e)}")

# Endpoint para obtener cursos disponibles
@router.get("/asignaciones/cursos-disponibles")
async def get_cursos_disponibles():
    """
    Obtiene cursos disponibles para asignaciones
    """
    try:
        query = """
            SELECT 
                c.id,
                c.nombre,
                c.descripcion,
                cat.descripcion as categoria,
                c.duracion_horas,
                c.precio_real,
                c.precio_oferta,
                COUNT(apc.id) as total_asignaciones
            FROM cursos c
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            LEFT JOIN asignaciones_profesor_curso apc ON c.id = apc.id_curso AND apc.estado = 'activo'
            GROUP BY c.id, c.nombre, c.descripcion, cat.descripcion, c.duracion_horas, c.precio_real, c.precio_oferta
            ORDER BY total_asignaciones ASC, c.nombre ASC
        """
        
        result = execute_query(query)
        
        return {
            "success": True,
            "message": "Cursos disponibles obtenidos exitosamente",
            "data": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos disponibles: {str(e)}")

# Endpoints específicos para datos de asignaciones (DEBEN IR ANTES de las rutas dinámicas)
@router.get("/asignaciones/dias-semana")
async def get_dias_semana():
    """
    Obtiene días de la semana disponibles para las asignaciones
    """
    try:
        query = "SELECT id, nombre, activo FROM dias_semana WHERE activo = 1 ORDER BY id"
        result = execute_query(query)
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Días de la semana obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener días de la semana: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener días de la semana: {str(e)}")

# Endpoint para obtener bloques de horario sugeridos
@router.get("/asignaciones/bloques-horario")
async def get_bloques_horario():
    """
    Obtiene bloques de horario sugeridos para las asignaciones
    """
    try:
        query = """
            SELECT id, nombre, 
                   TIME_FORMAT(hora_inicio, '%H:%i') as hora_inicio,
                   TIME_FORMAT(hora_fin, '%H:%i') as hora_fin,
                   activo
            FROM bloques_horario 
            WHERE activo = 1
            ORDER BY hora_inicio
        """
        result = execute_query(query)
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Bloques de horario obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener bloques de horario: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener bloques de horario: {str(e)}")



# AQUÍ VA EL NUEVO ENDPOINT - ANTES de "/asignaciones/{asignacion_id}"
@router.get("/asignaciones/profesor/{profesor_id}/cursos")
async def get_cursos_profesor(profesor_id: int):
    """
    Obtiene todos los cursos asignados a un profesor con sus horarios
    """
    try:
        query = """
            SELECT 
                apc.id as asignacion_id,
                c.id as curso_id,
                c.nombre as curso_nombre,
                c.descripcion as curso_descripcion,
                c.contenido as curso_contenido,
                c.duracion_horas,
                c.numero_modulos,
                c.imagen_url,
                cat.descripcion as categoria_nombre,
                hc.dia_semana,
                TIME_FORMAT(hc.hora_inicio, '%H:%i') as hora_inicio,
                TIME_FORMAT(hc.hora_fin, '%H:%i') as hora_fin,
                hc.aula,
                hc.modalidad
            FROM asignaciones_profesor_curso apc
            INNER JOIN cursos c ON apc.id_curso = c.id
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            LEFT JOIN horarios_clase hc ON apc.id = hc.id_asignacion
            WHERE apc.id_profesor = %s 
                AND apc.estado = 'activo'
            ORDER BY hc.dia_semana, hc.hora_inicio
        """
        
        result = execute_query(query, (profesor_id,))
        
        if not result:
            return {
                'success': True,
                'data': [],
                'message': 'No hay cursos asignados'
            }
        
        # Agrupar por curso
        cursos_dict = {}
        for row in result:
            curso_id = row['curso_id']
            if curso_id not in cursos_dict:
                cursos_dict[curso_id] = {
                    'asignacion_id': row['asignacion_id'],
                    'curso_id': curso_id,
                    'curso_nombre': row['curso_nombre'],
                    'curso_descripcion': row['curso_descripcion'],
                    'curso_contenido': row['curso_contenido'],
                    'duracion_horas': row['duracion_horas'],
                    'numero_modulos': row['numero_modulos'],
                    'imagen_url': row['imagen_url'],
                    'categoria_nombre': row['categoria_nombre'],
                    'horarios': []
                }
            
            if row['dia_semana']:
                cursos_dict[curso_id]['horarios'].append({
                    'dia_semana': row['dia_semana'],
                    'hora_inicio': row['hora_inicio'],
                    'hora_fin': row['hora_fin'],
                    'aula': row['aula'],
                    'modalidad': row['modalidad']
                })
        
        return {
            'success': True,
            'data': list(cursos_dict.values()),
            'message': 'Cursos del profesor obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener cursos del profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos del profesor: {str(e)}")

# Endpoint para obtener una asignación específica por ID único
@router.get("/asignaciones/{asignacion_id}")
async def get_asignacion_by_id(asignacion_id: int):
    """
    Obtiene una asignación específica por su ID único
    """
    try:
        # Obtener datos principales de la asignación
        query = """
            SELECT 
                apc.id,
                apc.id_profesor,
                apc.id_curso,
                CONCAT('ASG-', LPAD(apc.id, 6, '0')) as codigo_asignacion,
                apc.estado,
                apc.fecha_inicio,
                apc.fecha_fin,
                apc.observaciones,
                apc.created_at,
                apc.updated_at,
                CONCAT(u.nombres, ' ', u.apellidos) as profesor_nombre,
                u.correo_electronico as profesor_email,
                u.celular as profesor_telefono,
                u.area as profesor_especialidad,
                u.imagen_perfil as profesor_imagen_perfil,
                c.nombre as curso_nombre,
                c.descripcion as curso_descripcion,
                cat.descripcion as curso_categoria,
                c.duracion_horas,
                c.categoria_id
            FROM asignaciones_profesor_curso apc
            INNER JOIN usuarios u ON apc.id_profesor = u.id
            INNER JOIN cursos c ON apc.id_curso = c.id
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            WHERE apc.id = %s AND u.rol_usuario_id = 3
        """
        
        result = execute_query(query, (asignacion_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Asignación no encontrada")
        
        data = result[0]
        
        # Obtener horarios de la asignación
        horarios_query = """
            SELECT 
                hc.id,
                hc.dia_semana,
                hc.hora_inicio,
                hc.hora_fin,
                hc.aula,
                hc.modalidad,
                ds.id as dia_semana_id,
                bi.id as bloque_inicio_id,
                bf.id as bloque_fin_id
            FROM horarios_clase hc
            LEFT JOIN dias_semana ds ON hc.dia_semana = ds.nombre
            LEFT JOIN bloques_horario bi ON TIME(hc.hora_inicio) = bi.hora_inicio
            LEFT JOIN bloques_horario bf ON TIME(hc.hora_fin) = bf.hora_fin
            WHERE hc.id_asignacion = %s
            ORDER BY ds.id, bi.hora_inicio
        """
        
        horarios_result = execute_query(horarios_query, (asignacion_id,))
        
        # Formatear horarios
        horarios = []
        for horario in horarios_result:
            horarios.append({
                'id': horario['id'],
                'dia_semana': horario['dia_semana'],
                'dia_semana_id': horario['dia_semana_id'],
                'hora_inicio': str(horario['hora_inicio']) if horario['hora_inicio'] else None,
                'hora_fin': str(horario['hora_fin']) if horario['hora_fin'] else None,
                'bloque_inicio_id': horario['bloque_inicio_id'],
                'bloque_fin_id': horario['bloque_fin_id'],
                'aula': horario['aula'],
                'modalidad': horario['modalidad']
            })
        
        # Agregar horarios a los datos
        data['horarios'] = horarios
        
        return {
            "success": True,
            "message": "Asignación obtenida exitosamente",
            "data": data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener asignación: {str(e)}")

# Endpoint para crear una nueva asignación
@router.post("/asignaciones")
async def create_asignacion(asignacion: AsignacionCreate, current_user: dict = Depends(get_current_user)):
    """
    Crea una nueva asignación de profesor a curso con horarios
    """
    from app.config.database import get_db_connection
    import mysql.connector
    
    conn = None
    try:
        # Verificar que el profesor existe y tiene rol de profesor
        profesor_query = """
            SELECT id FROM usuarios 
            WHERE id = %s AND rol_usuario_id = 3
        """
        profesor_result = execute_query(profesor_query, (asignacion.id_profesor,))
        
        if not profesor_result:
            raise HTTPException(status_code=400, detail="El profesor especificado no existe o no tiene rol de profesor")
        
        # Verificar que el curso existe
        curso_query = """
            SELECT id FROM cursos WHERE id = %s
        """
        curso_result = execute_query(curso_query, (asignacion.id_curso,))
        
        if not curso_result:
            raise HTTPException(status_code=400, detail="El curso especificado no existe")
        
        # Verificar si ya existe una asignación activa para este profesor y curso
        existing_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id_profesor = %s AND id_curso = %s AND estado = 'activo'
            LIMIT 1
        """
        existing_result = execute_query(existing_query, (asignacion.id_profesor, asignacion.id_curso))
        
        if existing_result:
            raise HTTPException(status_code=400, detail="Ya existe una asignación activa para este profesor y curso")
        
        # Usar una sola conexión para toda la transacción
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Crear la asignación principal
        insert_asignacion_query = """
            INSERT INTO asignaciones_profesor_curso (id_profesor, id_curso, fecha_inicio, fecha_fin, observaciones)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(insert_asignacion_query, (
            asignacion.id_profesor,
            asignacion.id_curso,
            asignacion.fecha_inicio,
            asignacion.fecha_fin,
            asignacion.observaciones
        ))
        
        # Obtener el ID de la asignación creada
        asignacion_id = cursor.lastrowid
        
        # Insertar los horarios
        for horario in asignacion.horarios:
            insert_horario_query = """
                INSERT INTO horarios_clase (id_asignacion, dia_semana, hora_inicio, hora_fin)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(insert_horario_query, (
                asignacion_id,
                horario.dia_semana,
                horario.hora_inicio,
                horario.hora_fin
            ))
        
        # Confirmar la transacción
        conn.commit()
        
        return {
            'success': True,
            'message': 'Asignación creada exitosamente',
            'data': {
                'id': asignacion_id,
                'codigo_asignacion': f"ASG-{asignacion_id:03d}"
            }
        }
        
    except HTTPException:
        if conn:
            conn.rollback()
        raise
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error al crear asignación: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al crear asignación: {str(e)}")
    finally:
        if conn:
            conn.close()

# Endpoint para actualizar una asignación
@router.put("/asignaciones/{asignacion_id}")
async def update_asignacion(
    asignacion_id: int, 
    asignacion: AsignacionUpdate, 
    current_user: dict = Depends(get_current_user)
):
    """
    Actualiza una asignación existente
    """
    try:
        # Verificar que la asignación existe
        existing_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id = %s
            LIMIT 1
        """
        existing_result = execute_query(existing_query, (asignacion_id,))
        
        if not existing_result:
            raise HTTPException(status_code=404, detail="Asignación no encontrada")
        
        # Actualizar campos de la asignación principal si se proporcionan
        update_fields = []
        update_values = []
        
        if asignacion.fecha_inicio is not None:
            update_fields.append("fecha_inicio = %s")
            update_values.append(asignacion.fecha_inicio)
            
        if asignacion.fecha_fin is not None:
            update_fields.append("fecha_fin = %s")
            update_values.append(asignacion.fecha_fin)
            
        if asignacion.observaciones is not None:
            update_fields.append("observaciones = %s")
            update_values.append(asignacion.observaciones)
        
        if update_fields:
            update_query = f"""
                UPDATE asignaciones_profesor_curso 
                SET {', '.join(update_fields)}
                WHERE id = %s
            """
            update_values.append(asignacion_id)
            execute_query(update_query, tuple(update_values))
        
        # Si se proporcionan nuevos horarios, eliminar los existentes y crear los nuevos
        if asignacion.horarios is not None:
            # Eliminar horarios existentes
            delete_query = """
                DELETE FROM horarios_clase 
                WHERE id_asignacion = %s
            """
            execute_query(delete_query, (asignacion_id,))
            
            # Convertir IDs a nombres de días e insertar
            for horario in asignacion.horarios:
                # Convertir ID del día a nombre
                dia_query = "SELECT nombre FROM dias_semana WHERE id = %s"
                dia_result = execute_query(dia_query, (horario.dia_semana_id,))
                
                if dia_result:
                    dia_nombre = dia_result[0]['nombre']
                    
                    insert_query = """
                        INSERT INTO horarios_clase (id_asignacion, dia_semana, hora_inicio, hora_fin)
                        VALUES (%s, %s, %s, %s)
                    """
                    execute_query(insert_query, (
                        asignacion_id,
                        dia_nombre,  # Usar el nombre, no el ID
                        horario.hora_inicio,
                        horario.hora_fin
                    ))
        
        return {
            'success': True,
            'message': 'Asignación actualizada exitosamente',
            'data': {
                'id': asignacion_id,
                'codigo_asignacion': f"ASG-{asignacion_id:03d}"
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar asignación: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al actualizar asignación: {str(e)}")
# Endpoint para eliminar una asignación
@router.delete("/asignaciones/{asignacion_id}")
async def delete_asignacion(asignacion_id: int, current_user: dict = Depends(get_current_user)):
    """
    Elimina una asignación físicamente de la base de datos
    """
    try:
        # Verificar que la asignación existe
        existing_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id = %s
            LIMIT 1
        """
        existing_result = execute_query(existing_query, (asignacion_id,))
        
        if not existing_result:
            raise HTTPException(status_code=404, detail="Asignación no encontrada")
        
        # Eliminar físicamente la asignación
        delete_query = """
            DELETE FROM asignaciones_profesor_curso 
            WHERE id = %s
        """
        execute_query(delete_query, (asignacion_id,))
        
        return {
            'success': True,
            'message': 'Asignación eliminada exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar asignación: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al eliminar asignación: {str(e)}")

# Endpoint adicional para obtener profesores disponibles sin prefijo de ruta
@router.get("/profesores-disponibles")
async def get_profesores_disponibles_alt():
    """Obtener lista de profesores disponibles para asignaciones"""
    try:
        query = """
        SELECT 
            u.id,
            CONCAT(u.nombres, ' ', u.apellidos) as nombre_completo,
            u.correo_electronico,
            u.celular,
            u.imagen_perfil,
            u.area as especialidad,
            COUNT(DISTINCT apc.id_curso) as asignaciones_activas
        FROM usuarios u
        LEFT JOIN asignaciones_profesor_curso apc ON u.id = apc.id_profesor AND apc.estado = 'activo'
        WHERE u.rol_usuario_id = 3
        GROUP BY u.id, u.nombres, u.apellidos, u.correo_electronico, u.celular, u.imagen_perfil, u.area
        ORDER BY u.nombres
        """
        
        result = execute_query(query)
        
        return {
            "success": True,
            "message": "Profesores disponibles obtenidos exitosamente",
            "data": result or []
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener profesores disponibles: {str(e)}")

# Endpoint adicional para obtener días de la semana sin prefijo de ruta
@router.get("/dias-semana")
async def get_dias_semana_alt():
    """Obtener lista de días de la semana"""
    try:
        query = """
            SELECT id, nombre FROM dias_semana ORDER BY id
        """
        result = execute_query(query)
        
        return {
            "success": True,
            "message": "Días de la semana obtenidos exitosamente",
            "data": result or []
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener días de la semana: {str(e)}")

# Endpoint adicional para obtener bloques de horario sin prefijo de ruta
@router.get("/bloques-horario")
async def get_bloques_horario_alt():
    """Obtener lista de bloques de horario disponibles"""
    try:
        query = """
            SELECT id, nombre, 
                   TIME_FORMAT(hora_inicio, '%H:%i') as hora_inicio,
                   TIME_FORMAT(hora_fin, '%H:%i') as hora_fin,
                   activo
            FROM bloques_horario 
            WHERE activo = 1
            ORDER BY hora_inicio
        """
        result = execute_query(query)
        
        return {
            "success": True,
            "message": "Bloques de horario obtenidos exitosamente",
            "data": result or []
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener bloques de horario: {str(e)}")



