from fastapi import APIRouter, HTTPException, Depends, Form, File, UploadFile
from pydantic import BaseModel
from typing import List, Optional
from app.config.database import execute_query
from app.security import get_current_user
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)
router = APIRouter()

# Modelos Pydantic
class AsistenciaCreate(BaseModel):
    id_clase: int
    id_alumno: int
    fecha_clase: date
    estado_asistencia: str  # 'presente', 'ausente', 'tardanza', 'justificado'
    observaciones: Optional[str] = None
    hora_entrada: Optional[str] = None
    hora_salida: Optional[str] = None

class AsistenciaUpdate(BaseModel):
    estado_asistencia: Optional[str] = None
    observaciones: Optional[str] = None
    hora_entrada: Optional[str] = None
    hora_salida: Optional[str] = None

# Obtener asistencias por clase y fecha
@router.get("/asistencias/clase/{id_clase}/fecha/{fecha}")
async def get_asistencias_clase_fecha(id_clase: int, fecha: date):
    """Obtiene las asistencias de una clase en una fecha específica"""
    try:
        query = """
            SELECT 
                a.id,
                a.id_clase,
                a.id_alumno,
                a.fecha_clase,
                a.estado_asistencia,
                a.observaciones,
                a.hora_entrada,
                a.hora_salida,
                u.nombres as alumno_nombre,
                u.apellidos as alumno_apellidos,
                u.dni as alumno_dni
            FROM asistencias a
            INNER JOIN usuarios u ON a.id_alumno = u.id
            WHERE a.id_clase = %s AND a.fecha_clase = %s
            ORDER BY u.apellidos, u.nombres
        """
        
        result = execute_query(query, (id_clase, fecha))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Asistencias obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener asistencias: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear o actualizar asistencia
@router.post("/asistencias")
async def create_or_update_asistencia(
    asistencia: AsistenciaCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea o actualiza una asistencia"""
    try:
        # Verificar si ya existe
        check_query = """
            SELECT id FROM asistencias 
            WHERE id_clase = %s AND id_alumno = %s AND fecha_clase = %s
        """
        existing = execute_query(check_query, 
            (asistencia.id_clase, asistencia.id_alumno, asistencia.fecha_clase))
        
        if existing:
            # Actualizar
            update_query = """
                UPDATE asistencias 
                SET estado_asistencia = %s, observaciones = %s, 
                    hora_entrada = %s, hora_salida = %s
                WHERE id = %s
            """
            execute_query(update_query, (
                asistencia.estado_asistencia,
                asistencia.observaciones,
                asistencia.hora_entrada,
                asistencia.hora_salida,
                existing[0]['id']
            ))
            message = "Asistencia actualizada"
        else:
            # Crear nueva
            insert_query = """
                INSERT INTO asistencias 
                (id_clase, id_alumno, fecha_clase, estado_asistencia, 
                 observaciones, hora_entrada, hora_salida)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            execute_query(insert_query, (
                asistencia.id_clase,
                asistencia.id_alumno,
                asistencia.fecha_clase,
                asistencia.estado_asistencia,
                asistencia.observaciones,
                asistencia.hora_entrada,
                asistencia.hora_salida
            ))
            message = "Asistencia registrada"
        
        return {
            'success': True,
            'message': message
        }
        
    except Exception as e:
        logger.error(f"Error al crear/actualizar asistencia: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener estadísticas de asistencia de un curso
@router.get("/asistencias/curso/{id_curso}/estadisticas")
async def get_estadisticas_asistencia(id_curso: int):
    """Obtiene estadísticas de asistencia de un curso"""
    try:
        query = """
            SELECT 
                COUNT(DISTINCT a.id_alumno) as total_alumnos,
                COUNT(CASE WHEN a.estado_asistencia = 'presente' THEN 1 END) as presentes,
                COUNT(CASE WHEN a.estado_asistencia = 'ausente' THEN 1 END) as ausentes,
                COUNT(CASE WHEN a.estado_asistencia = 'tardanza' THEN 1 END) as tardanzas,
                COUNT(CASE WHEN a.estado_asistencia = 'justificado' THEN 1 END) as justificados
            FROM asistencias a
            INNER JOIN clases cl ON a.id_clase = cl.id
            INNER JOIN modulos_curso m ON cl.id_modulo = m.id
            WHERE m.id_curso = %s
        """
        
        result = execute_query(query, (id_curso,))
        
        return {
            'success': True,
            'data': result[0] if result else {},
            'message': 'Estadísticas obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener estadísticas: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Agregar estos endpoints en asistencias.py

# Obtener cursos asignados a un profesor
@router.get("/asignaciones/profesor/{profesor_id}/cursos")
async def get_cursos_profesor(profesor_id: int):
    """Obtiene los cursos asignados a un profesor"""
    try:
        query = """
            SELECT DISTINCT
                c.id as curso_id,
                c.nombre as curso_nombre,
                apc.id as asignacion_id,
                apc.estado
            FROM asignaciones_profesor_curso apc
            INNER JOIN cursos c ON apc.id_curso = c.id
            WHERE apc.id_profesor = %s AND apc.estado = 'activo'
            ORDER BY c.nombre
        """
        
        result = execute_query(query, (profesor_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Cursos obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener cursos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener información del curso
@router.get("/cursos/{curso_id}")
async def get_curso_info(curso_id: int):
    """Obtiene información de un curso"""
    try:
        query = "SELECT * FROM cursos WHERE id = %s"
        result = execute_query(query, (curso_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        
        return {
            'success': True,
            'data': result[0],
            'message': 'Curso obtenido exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener curso: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener clases de una asignación específica con información del módulo
@router.get("/asignaciones/{asignacion_id}/clases")
async def get_clases_asignacion(asignacion_id: int):
    """Obtiene todas las clases de una asignación con información del módulo"""
    try:
        query = """
            SELECT 
                c.id,
                c.numero_clase,
                c.titulo,
                c.tipo_clase,
                c.fecha_clase,
                c.estado,
                m.id as modulo_id,
                m.numero_modulo,
                m.titulo as modulo_titulo
            FROM clases c
            INNER JOIN modulos_curso m ON c.id_modulo = m.id
            WHERE c.id_asignacion = %s
            ORDER BY m.numero_modulo, c.numero_clase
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

# Obtener alumnos de un curso
@router.get("/cursos/{curso_id}/alumnos")
async def get_alumnos_curso(curso_id: int):
    """Obtiene los alumnos inscritos en un curso"""
    try:
        query = """
            SELECT 
                u.id,
                u.nombres,
                u.apellidos,
                u.dni,
                u.correo_electronico,
                ic.fecha_inscripcion
            FROM usuarios u
            INNER JOIN inscripciones_curso ic ON u.id = ic.id_alumno
            WHERE ic.id_curso = %s AND ic.estado = 'activo'
            ORDER BY u.apellidos, u.nombres
        """
        
        result = execute_query(query, (curso_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Alumnos obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener alumnos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Modificar el endpoint de crear/actualizar asistencia para incluir id_asignacion
@router.post("/asistencias")
async def create_or_update_asistencia(
    asistencia: AsistenciaCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea o actualiza una asistencia"""
    try:
        # Obtener el id_horario_clase basado en la asignación
        horario_query = """
            SELECT hc.id 
            FROM horarios_clase hc
            INNER JOIN clases c ON c.id_asignacion = hc.id_asignacion
            WHERE c.id = %s
            LIMIT 1
        """
        horario_result = execute_query(horario_query, (asistencia.id_clase,))
        id_horario = horario_result[0]['id'] if horario_result else None
        
        # Verificar si ya existe
        check_query = """
            SELECT id FROM asistencias 
            WHERE id_clase = %s AND id_alumno = %s AND fecha_clase = %s
        """
        existing = execute_query(check_query, 
            (asistencia.id_clase, asistencia.id_alumno, asistencia.fecha_clase))
        
        if existing:
            # Actualizar
            update_query = """
                UPDATE asistencias 
                SET estado_asistencia = %s, 
                    observaciones = %s, 
                    hora_entrada = %s, 
                    hora_salida = %s,
                    id_horario_clase = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """
            execute_query(update_query, (
                asistencia.estado_asistencia,
                asistencia.observaciones,
                asistencia.hora_entrada,
                asistencia.hora_salida,
                id_horario,
                existing[0]['id']
            ))
            message = "Asistencia actualizada"
        else:
            # Crear nueva
            insert_query = """
                INSERT INTO asistencias 
                (id_clase, id_alumno, id_horario_clase, fecha_clase, 
                 estado_asistencia, observaciones, hora_entrada, hora_salida)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            execute_query(insert_query, (
                asistencia.id_clase,
                asistencia.id_alumno,
                id_horario,
                asistencia.fecha_clase,
                asistencia.estado_asistencia,
                asistencia.observaciones,
                asistencia.hora_entrada,
                asistencia.hora_salida
            ))
            message = "Asistencia registrada"
        
        return {
            'success': True,
            'message': message
        }
        
    except Exception as e:
        logger.error(f"Error al crear/actualizar asistencia: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))