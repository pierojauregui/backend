from fastapi import APIRouter, HTTPException, Depends
from app.config.database import execute_query
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/profesores/{profesor_id}/alumnos")
async def get_alumnos_profesor(
    profesor_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Obtiene todos los alumnos inscritos en los cursos asignados a un profesor específico
    """
    try:
        # Query para obtener los alumnos con sus cursos
        query = """
            SELECT DISTINCT
                u.id,
                u.nombres,
                u.apellidos,
                u.correo_electronico as correo,
                u.dni,
                u.celular,
                u.fecha_ultimo_acceso,
                u.fecha_nacimiento,
                u.imagen_perfil,
                ic.id as inscripcion_id,
                ic.id_curso as curso_id,
                c.nombre as curso_nombre,
                ic.fecha_inscripcion,
                ic.estado as estado_inscripcion,
                ic.progreso_porcentaje,
                apc.id as asignacion_id
            FROM usuarios u
            INNER JOIN inscripciones_curso ic ON u.id = ic.id_alumno
            INNER JOIN cursos c ON ic.id_curso = c.id
            INNER JOIN asignaciones_profesor_curso apc ON ic.id_asignacion = apc.id
            WHERE apc.id_profesor = %s 
              AND u.rol_usuario_id = 4
              AND ic.estado IN ('activo', 'completado')
            ORDER BY u.apellidos, u.nombres, c.nombre
        """
        
        result = execute_query(query, (profesor_id,))
        
        if not result:
            return {
                'success': True,
                'data': {
                    'alumnos': [],
                    'total_alumnos': 0,
                    'total_inscripciones': 0
                },
                'message': 'No hay alumnos inscritos en tus cursos'
            }
        
        # Agrupar por alumno
        alumnos_dict = {}
        for row in result:
            alumno_id = row['id']
            
            if alumno_id not in alumnos_dict:
                alumnos_dict[alumno_id] = {
                    'id': alumno_id,
                    'nombres': row['nombres'],
                    'apellidos': row['apellidos'],
                    'correo': row['correo'],
                    'dni': row['dni'],
                    'celular': row['celular'],
                    'fecha_ultimo_acceso': row['fecha_ultimo_acceso'],
                    'fecha_nacimiento': row['fecha_nacimiento'],
                    'imagen_perfil': row['imagen_perfil'],
                    'cursos': []
                }
            
            # Agregar curso
            alumnos_dict[alumno_id]['cursos'].append({
                'inscripcion_id': row['inscripcion_id'],
                'curso_id': row['curso_id'],
                'curso_nombre': row['curso_nombre'],
                'fecha_inscripcion': row['fecha_inscripcion'],
                'estado_inscripcion': row['estado_inscripcion'],
                'progreso_porcentaje': float(row['progreso_porcentaje']) if row['progreso_porcentaje'] else 0.0,
                'asignacion_id': row['asignacion_id']
            })
        
        alumnos_list = list(alumnos_dict.values())
        
        return {
            'success': True,
            'data': {
                'alumnos': alumnos_list,
                'total_alumnos': len(alumnos_list),
                'total_inscripciones': len(result)
            },
            'message': f'Se encontraron {len(alumnos_list)} alumnos con {len(result)} inscripciones'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener alumnos del profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener alumnos: {str(e)}")


@router.get("/profesores/{profesor_id}/estadisticas")
async def get_estadisticas_profesor(
    profesor_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Obtiene estadísticas generales del profesor
    """
    try:
        query = """
            SELECT 
                COUNT(DISTINCT ic.id_alumno) as total_alumnos,
                COUNT(DISTINCT ic.id_curso) as total_cursos,
                COUNT(DISTINCT CASE WHEN ic.estado = 'activo' THEN ic.id END) as inscripciones_activas,
                COUNT(DISTINCT CASE WHEN ic.estado = 'completado' THEN ic.id END) as cursos_completados,
                AVG(ic.progreso_porcentaje) as progreso_promedio
            FROM inscripciones_curso ic
            INNER JOIN asignaciones_profesor_curso apc ON ic.id_asignacion = apc.id
            WHERE apc.id_profesor = %s
        """
        
        result = execute_query(query, (profesor_id,))
        
        if result:
            data = result[0]
            return {
                'success': True,
                'data': {
                    'total_alumnos': data['total_alumnos'] or 0,
                    'total_cursos': data['total_cursos'] or 0,
                    'inscripciones_activas': data['inscripciones_activas'] or 0,
                    'cursos_completados': data['cursos_completados'] or 0,
                    'progreso_promedio': round(float(data['progreso_promedio'] or 0), 2)
                },
                'message': 'Estadísticas obtenidas exitosamente'
            }
        
        return {
            'success': True,
            'data': {
                'total_alumnos': 0,
                'total_cursos': 0,
                'inscripciones_activas': 0,
                'cursos_completados': 0,
                'progreso_promedio': 0
            },
            'message': 'Sin estadísticas disponibles'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener estadísticas: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener estadísticas: {str(e)}")