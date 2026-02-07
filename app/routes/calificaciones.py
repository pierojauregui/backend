from fastapi import APIRouter, HTTPException, Depends
from app.config.database import get_db_connection
from app.security import get_current_user
import logging

router = APIRouter(prefix="/calificaciones")
logger = logging.getLogger(__name__)

# ============================================
# FUNCIÓN AUXILIAR PARA EJECUTAR QUERIES
# ============================================

def execute_query(query, params=None):
    """Ejecuta una consulta y retorna los resultados"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        if query.strip().upper().startswith('SELECT'):
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.lastrowid
        
        return result
    except Exception as e:
        logger.error(f"Error en execute_query: {str(e)}")
        raise
    finally:
        cursor.close()
        conn.close()

@router.get("/alumno/{alumno_id}/curso/{curso_id}")
async def get_calificaciones_alumno_curso(
    alumno_id: int, 
    curso_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Obtiene las calificaciones de un alumno en un curso específico
    """
    try:
        # Verificar permisos: solo el propio alumno o un profesor/admin puede ver las calificaciones
        if current_user["rol_usuario_id"] not in [1, 2, 3] and current_user["id"] != alumno_id:
            raise HTTPException(status_code=403, detail="No tienes permisos para ver estas calificaciones")
        
        # Query para obtener las calificaciones del alumno en el curso
        query = """
        SELECT 
            ce.id,
            e.id as id_examen,
            e.titulo,
            e.descripcion,
            ce.nota_obtenida,
            ce.fecha_inicio as fecha_realizacion,
            ce.fecha_fin,
            ce.tiempo_total_minutos,
            ce.intento_numero,
            ce.aprobado,
            ce.puntos_obtenidos,
            ce.puntos_totales,
            ce.porcentaje
        FROM calificaciones_examen ce
        INNER JOIN examenes e ON ce.id_examen = e.id
        INNER JOIN inscripciones_curso ic ON e.id_curso = ic.id_curso
        WHERE ce.id_alumno = %s 
        AND e.id_curso = %s 
        AND ic.id_alumno = %s
        AND e.estado = 'publicado'
        ORDER BY ce.fecha_inicio DESC
        """
        
        calificaciones = execute_query(query, (alumno_id, curso_id, alumno_id))
        
        # Query para obtener estadísticas
        stats_query = """
        SELECT 
            COUNT(*) as total_examenes,
            SUM(CASE WHEN ce.aprobado = 1 THEN 1 ELSE 0 END) as examenes_aprobados,
            SUM(CASE WHEN ce.aprobado = 0 THEN 1 ELSE 0 END) as examenes_reprobados,
            AVG(CASE WHEN ce.nota_obtenida IS NOT NULL THEN ce.nota_obtenida ELSE 0 END) as promedio_notas,
            (SUM(CASE WHEN ce.aprobado = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)) as porcentaje_aprobacion
        FROM calificaciones_examen ce
        INNER JOIN examenes e ON ce.id_examen = e.id
        INNER JOIN inscripciones_curso ic ON e.id_curso = ic.id_curso
        WHERE ce.id_alumno = %s 
        AND e.id_curso = %s 
        AND ic.id_alumno = %s
        AND e.estado = 'publicado'
        """
        
        estadisticas = execute_query(stats_query, (alumno_id, curso_id, alumno_id))
        stats = estadisticas[0] if estadisticas else {
            "total_examenes": 0,
            "examenes_aprobados": 0,
            "examenes_reprobados": 0,
            "promedio_notas": 0,
            "porcentaje_aprobacion": 0
        }
        
        return {
            "success": True,
            "calificaciones": calificaciones,
            "estadisticas": stats
        }
        
    except Exception as e:
        logger.error(f"Error al obtener calificaciones: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener calificaciones: {str(e)}")

@router.get("/alumno/{alumno_id}")
async def get_calificaciones_alumno(
    alumno_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Obtener todas las calificaciones de un alumno en todos sus cursos
    """
    try:
        # Verificar permisos
        if current_user["id"] != alumno_id and current_user["rol"] not in ['profesor', 'admin']:
            raise HTTPException(
                status_code=403,
                detail="No tienes permisos para ver estas calificaciones"
            )

        # Consulta para obtener todas las calificaciones del alumno
        query = """
        SELECT 
            c.id as id_curso,
            c.nombre as nombre_curso,
            COUNT(e.id) as total_examenes,
            COUNT(ce.id) as examenes_realizados,
            AVG(ce.nota_obtenida) as promedio_curso,
            SUM(CASE WHEN ce.aprobado = 1 THEN 1 ELSE 0 END) as aprobados
        FROM inscripciones_curso ic
        INNER JOIN cursos c ON ic.id_curso = c.id
        LEFT JOIN examenes e ON c.id = e.id_curso AND e.estado = 'publicado'
        LEFT JOIN calificaciones_examen ce ON e.id = ce.id_examen AND ce.id_alumno = %s
        WHERE ic.id_alumno = %s
        GROUP BY c.id, c.nombre
        ORDER BY c.nombre
        """
        
        cursos_calificaciones = execute_query(query, (alumno_id, alumno_id))
        
        resumen_cursos = []
        for row in cursos_calificaciones:
            curso_info = {
                "id_curso": row["id_curso"],
                "nombre_curso": row["nombre_curso"],
                "total_examenes": row["total_examenes"] or 0,
                "examenes_realizados": row["examenes_realizados"] or 0,
                "promedio_curso": float(row["promedio_curso"]) if row["promedio_curso"] else 0,
                "aprobados": row["aprobados"] or 0,
                "porcentaje_aprobacion": (row["aprobados"] / row["examenes_realizados"] * 100) if row["examenes_realizados"] else 0
            }
            resumen_cursos.append(curso_info)
        
        return {
            "success": True,
            "cursos": resumen_cursos
        }
        
    except Exception as e:
        logger.error(f"Error al obtener resumen de calificaciones: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )