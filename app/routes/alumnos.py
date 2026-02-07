from fastapi import APIRouter, HTTPException, Depends
from app.config.database import execute_query
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Endpoint para obtener un alumno específico por ID
@router.get("/alumnos/{alumno_id}")
async def get_alumno_by_id(alumno_id: int, current_user: dict = Depends(get_current_user)):
    """
    Endpoint para obtener un alumno específico por ID
    """
    try:
        query = """
            SELECT u.id, u.nombres, u.apellidos, u.correo_electronico as correo, 
                   u.celular, u.dni, u.nivel, u.area, r.nombre as rol_nombre, 
                   u.fecha_ultimo_acceso, u.fecha_nacimiento, u.imagen_perfil,
                   u.created_at as fecha_registro
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s AND (r.nombre = 'Alumno' OR u.rol_usuario_id = 4)
        """
        
        alumno = execute_query(query, (alumno_id,))
        
        if not alumno:
            raise HTTPException(status_code=404, detail="Alumno no encontrado")
        
        # Obtener cursos inscritos del alumno
        cursos_query = """
            SELECT 
                c.id,
                c.nombre,
                c.descripcion,
                ic.fecha_inscripcion,
                ic.progreso_porcentaje,
                ic.estado as estado_inscripcion,
                CONCAT(u.nombres, ' ', u.apellidos) as profesor_nombre
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            LEFT JOIN asignaciones_profesor_curso apc ON c.id = apc.id_curso AND apc.estado = 'activo'
            LEFT JOIN usuarios u ON apc.id_profesor = u.id
            WHERE ic.id_alumno = %s
            ORDER BY ic.fecha_inscripcion DESC
        """
        
        cursos_inscritos = execute_query(cursos_query, (alumno_id,))
        
        return {
            "success": True,
            "data": {
                "alumno": alumno[0],
                "cursos_inscritos": cursos_inscritos or []
            }
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al obtener alumno: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener alumno: {str(e)}")

# Endpoint para obtener todos los alumnos
@router.get("/alumnos")
async def get_alumnos(current_user: dict = Depends(get_current_user)):
    """
    Endpoint para obtener usuarios con rol de alumno.
    El rol de alumno tiene ID = 4 según la base de datos
    Incluye información de si está inscrito en algún curso
    """
    try:
        query = """
            SELECT u.id, u.nombres, u.apellidos, u.correo_electronico as correo, 
                   u.celular, u.dni, u.nivel, u.area, r.nombre as rol_nombre, 
                   u.fecha_ultimo_acceso, u.fecha_nacimiento, u.imagen_perfil,
                   (SELECT COUNT(*) FROM inscripciones_curso ic WHERE ic.id_alumno = u.id) as total_inscripciones
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE r.nombre = 'Alumno' OR u.rol_usuario_id = 4
            ORDER BY u.id DESC
        """
        
        alumnos = execute_query(query)
        
        # Contar alumnos con y sin inscripciones
        total_inscritos = sum(1 for a in alumnos if a.get('total_inscripciones', 0) > 0) if alumnos else 0
        total_sin_inscripcion = len(alumnos) - total_inscritos if alumnos else 0
        
        return {
            "success": True,
            "data": {
                "alumnos": alumnos or [],
                "estadisticas": {
                    "total": len(alumnos) if alumnos else 0,
                    "inscritos_en_cursos": total_inscritos,
                    "sin_inscripcion": total_sin_inscripcion
                }
            },
            "message": "Alumnos obtenidos exitosamente"
        }
        
    except Exception as e:
        logger.error(f"Error al obtener alumnos: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener alumnos: {str(e)}")

# Obtener cursos inscritos del alumno
@router.get("/inscripciones/alumno/{alumno_id}/cursos")
async def get_cursos_alumno(alumno_id: int):
    """Obtiene los cursos en los que está inscrito un alumno"""
    try:
        query = """
            SELECT 
                ic.id,
                ic.id_curso,
                ic.id_asignacion,
                ic.fecha_inscripcion,
                ic.monto_total_pagado,
                c.nombre as nombre_curso,
                c.descripcion as descripcion_curso,
                c.imagen_url as imagen_curso,
                u.nombres as nombre_profesor,
                u.apellidos as apellido_profesor,
                u.imagen_perfil as profesor_imagen,
                GROUP_CONCAT(
                    CONCAT(hc.dia_semana, ' ', 
                    TIME_FORMAT(hc.hora_inicio, '%H:%i'), '-',
                    TIME_FORMAT(hc.hora_fin, '%H:%i'))
                    SEPARATOR ', '
                ) as horario,
                (SELECT COUNT(*) FROM clases cl WHERE cl.id_asignacion = ic.id_asignacion) as total_clases,
                (SELECT COUNT(*) FROM clases_vistas cv 
                 INNER JOIN clases cl2 ON cv.id_clase = cl2.id 
                 WHERE cl2.id_asignacion = ic.id_asignacion AND cv.id_alumno = ic.id_alumno) as clases_completadas,
                (SELECT AVG(ce.nota_obtenida) FROM calificaciones_examen ce
                 INNER JOIN examenes e ON ce.id_examen = e.id
                 WHERE e.id_curso = ic.id_curso AND ce.id_alumno = ic.id_alumno) as promedio_notas
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            INNER JOIN asignaciones_profesor_curso apc ON ic.id_asignacion = apc.id
            INNER JOIN usuarios u ON apc.id_profesor = u.id
            LEFT JOIN horarios_clase hc ON apc.id = hc.id_asignacion
            WHERE ic.id_alumno = %s AND ic.estado = 'activo'
            GROUP BY ic.id
        """
        
        result = execute_query(query, (alumno_id,))
        
        # Calcular porcentaje completado
        for inscripcion in result:
            total = inscripcion['total_clases'] or 0
            completadas = inscripcion['clases_completadas'] or 0
            inscripcion['porcentaje_completado'] = round((completadas / total * 100) if total > 0 else 0)
            
        return {
            'success': True,
            'data': result,
            'message': 'Cursos obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener cursos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener historial de pagos de un alumno
@router.get("/alumnos/{alumno_id}/pagos")
async def get_historial_pagos_alumno(alumno_id: int):
    """Obtiene el historial completo de pagos de un alumno"""
    try:
        query = """
            SELECT 
                ic.id as inscripcion_id,
                ic.fecha_inscripcion,
                ic.monto_total_pagado,
                ic.estado_pago_general,
                ic.ultimo_metodo_pago,
                c.nombre as nombre_curso,
                c.precio_real as precio_curso,
                c.precio_oferta
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            WHERE ic.id_alumno = %s AND ic.estado = 'activo'
            ORDER BY ic.fecha_inscripcion DESC
        """
        
        inscripciones = execute_query(query, (alumno_id,))
        
        # Calcular totales
        total_pagado = sum(float(i['monto_total_pagado']) for i in inscripciones if i['monto_total_pagado'])
        total_inscripciones = len(inscripciones) if inscripciones else 0
        
        return {
            'success': True,
            'data': {
                'pagos': inscripciones or [],
                'total_pagos': total_inscripciones,
                'total_pagado': total_pagado
            },
            'message': 'Historial de pagos obtenido exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener historial de pagos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener módulos y clases para el alumno
@router.get("/alumnos/{alumno_id}/curso/{curso_id}/modulos-clases")
async def get_modulos_clases_alumno(alumno_id: int, curso_id: int):
    """Obtiene módulos y clases del curso para el alumno"""
    try:
        # Obtener inscripción del alumno
        inscripcion_query = """
            SELECT id_asignacion 
            FROM inscripciones_curso 
            WHERE id_alumno = %s AND id_curso = %s AND estado = 'activo'
        """
        inscripcion = execute_query(inscripcion_query, (alumno_id, curso_id))
        
        if not inscripcion:
            raise HTTPException(status_code=404, detail="No estás inscrito en este curso")
        
        asignacion_id = inscripcion[0]['id_asignacion']
        
        # Obtener módulos
        modulos_query = """
            SELECT 
                m.id,
                m.numero_modulo,
                m.titulo,
                m.descripcion,
                COUNT(DISTINCT c.id) as total_clases,
                COUNT(DISTINCT cv.id_clase) as clases_completadas
            FROM modulos_curso m
            LEFT JOIN clases c ON m.id = c.id_modulo AND c.id_asignacion = %s
            LEFT JOIN clases_vistas cv ON c.id = cv.id_clase AND cv.id_alumno = %s
            WHERE m.id_curso = %s
            GROUP BY m.id
            ORDER BY m.numero_modulo
        """
        modulos = execute_query(modulos_query, (asignacion_id, alumno_id, curso_id))
        
        # Para cada módulo, obtener sus clases
        for modulo in modulos:
            clases_query = """
                SELECT 
                    c.*,
                    CASE WHEN cv.id IS NOT NULL THEN TRUE ELSE FALSE END as completada
                FROM clases c
                LEFT JOIN clases_vistas cv ON c.id = cv.id_clase AND cv.id_alumno = %s
                WHERE c.id_modulo = %s AND c.id_asignacion = %s
                ORDER BY c.numero_clase
            """
            clases = execute_query(clases_query, (alumno_id, modulo['id'], asignacion_id))
            modulo['clases'] = clases
        
        return {
            'success': True,
            'data': {
                'id_asignacion': asignacion_id,
                'modulos': modulos,
                'clases': []  # Se puede llenar con todas las clases si es necesario
            },
            'message': 'Módulos y clases obtenidos exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener módulos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener asistencias del alumno
@router.get("/asistencias/alumno/{alumno_id}/curso/{curso_id}")
async def get_asistencias_alumno(alumno_id: int, curso_id: int):
    """Obtiene las asistencias del alumno en un curso"""
    try:
        query = """
            SELECT 
                a.*,
                c.titulo as clase_titulo,
                c.numero_clase,
                m.titulo as modulo_titulo,
                m.numero_modulo
            FROM asistencias a
            INNER JOIN clases c ON a.id_clase = c.id
            INNER JOIN modulos_curso m ON c.id_modulo = m.id
            WHERE a.id_alumno = %s AND m.id_curso = %s
            ORDER BY a.fecha_clase DESC
        """
        
        result = execute_query(query, (alumno_id, curso_id))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Asistencias obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener asistencias: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para obtener alumnos asociados a un profesor específico
@router.get("/profesores/{profesor_id}/alumnos")
async def get_alumnos_by_profesor(profesor_id: int, current_user: dict = Depends(get_current_user)):
    """
    Endpoint para obtener todos los alumnos inscritos en cursos asignados a un profesor específico
    """
    try:
        # Verificar que el profesor existe
        profesor_query = """
            SELECT u.id, u.nombres, u.apellidos 
            FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s AND (r.nombre = 'Profesor' OR u.rol_usuario_id = 3)
        """
        
        profesor = execute_query(profesor_query, (profesor_id,))
        
        if not profesor:
            raise HTTPException(status_code=404, detail="Profesor no encontrado")
        
        # Obtener alumnos inscritos en cursos asignados al profesor
        query = """
            SELECT DISTINCT
                u.id,
                u.nombres,
                u.apellidos,
                u.correo_electronico as correo,
                u.celular,
                u.dni,
                u.fecha_ultimo_acceso,
                u.fecha_nacimiento,
                u.imagen_perfil,
                r.nombre as rol_nombre,
                c.nombre as curso_nombre,
                c.id as curso_id,
                ic.fecha_inscripcion,
                ic.progreso_porcentaje,
                ic.estado as estado_inscripcion
            FROM usuarios u
            INNER JOIN rol_usuario r ON u.rol_usuario_id = r.id
            INNER JOIN inscripciones_curso ic ON u.id = ic.id_alumno
            INNER JOIN cursos c ON ic.id_curso = c.id
            INNER JOIN asignaciones_profesor_curso apc ON c.id = apc.id_curso
            WHERE apc.id_profesor = %s 
                AND apc.estado = 'activo'
                AND ic.estado = 'activo'
                AND (r.nombre = 'Alumno' OR u.rol_usuario_id = 4)
            ORDER BY u.apellidos, u.nombres, c.nombre
        """
        
        alumnos = execute_query(query, (profesor_id,))
        
        # Agrupar alumnos por ID para evitar duplicados y agregar cursos
        alumnos_dict = {}
        for alumno in alumnos or []:
            alumno_id = alumno['id']
            if alumno_id not in alumnos_dict:
                alumnos_dict[alumno_id] = {
                    'id': alumno['id'],
                    'nombres': alumno['nombres'],
                    'apellidos': alumno['apellidos'],
                    'correo': alumno['correo'],
                    'celular': alumno['celular'],
                    'dni': alumno['dni'],
                    'fecha_ultimo_acceso': alumno['fecha_ultimo_acceso'],
                    'fecha_nacimiento': alumno['fecha_nacimiento'],
                    'imagen_perfil': alumno['imagen_perfil'],
                    'rol_nombre': alumno['rol_nombre'],
                    'cursos': []
                }
            
            # Agregar curso a la lista de cursos del alumno
            alumnos_dict[alumno_id]['cursos'].append({
                'curso_id': alumno['curso_id'],
                'curso_nombre': alumno['curso_nombre'],
                'fecha_inscripcion': alumno['fecha_inscripcion'],
                'progreso_porcentaje': alumno['progreso_porcentaje'],
                'estado_inscripcion': alumno['estado_inscripcion']
            })
        
        # Convertir diccionario a lista
        alumnos_list = list(alumnos_dict.values())
        
        return {
            "success": True,
            "data": {
                "profesor": profesor[0],
                "alumnos": alumnos_list,
                "total_alumnos": len(alumnos_list)
            },
            "message": f"Se encontraron {len(alumnos_list)} alumnos asociados al profesor"
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al obtener alumnos del profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener alumnos del profesor: {str(e)}")

# Endpoint para eliminar un alumno
@router.delete("/alumnos/{alumno_id}")
async def delete_alumno(alumno_id: int, current_user: dict = Depends(get_current_user)):
    """
    Endpoint para eliminar un alumno específico
    """
    try:
        # Verificar que el alumno existe
        check_query = """
            SELECT u.id FROM usuarios u
            LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
            WHERE u.id = %s AND (r.nombre = 'Alumno' OR u.rol_usuario_id = 4)
        """
        existing_alumno = execute_query(check_query, (alumno_id,))
        if not existing_alumno:
            raise HTTPException(status_code=404, detail="Alumno no encontrado")

        # Eliminar alumno
        delete_query = "DELETE FROM usuarios WHERE id = %s"
        execute_query(delete_query, (alumno_id,))
        
        return {
            "success": True,
            "message": "Alumno eliminado exitosamente"
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al eliminar alumno: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al eliminar alumno: {str(e)}")