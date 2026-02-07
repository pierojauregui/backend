from fastapi import APIRouter, HTTPException
from app.config.database import execute_query
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Obtener alumnos inscritos en un curso
@router.get("/cursos/{id_curso}/alumnos")
async def get_alumnos_curso(id_curso: int):
    """Obtiene todos los alumnos inscritos en un curso"""
    try:
        query = """
            SELECT 
                u.id,
                u.nombres,
                u.apellidos,
                u.dni,
                u.correo_electronico,
                ic.fecha_inscripcion,
                ic.progreso_porcentaje
            FROM inscripciones_curso ic
            INNER JOIN usuarios u ON ic.id_alumno = u.id
            WHERE ic.id_curso = %s AND ic.estado = 'activo'
            ORDER BY u.apellidos, u.nombres
        """
        
        result = execute_query(query, (id_curso,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Alumnos obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener alumnos del curso: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener clases de un curso
@router.get("/cursos/{id_curso}/clases")
async def get_clases_curso(id_curso: int):
    """Obtiene todas las clases de un curso"""
    try:
        query = """
            SELECT 
                c.id,
                c.titulo,
                c.numero_clase,
                m.numero_modulo,
                m.titulo as modulo_titulo,
                c.tipo_clase,
                c.fecha_clase,
                c.estado
            FROM clases c
            INNER JOIN modulos_curso m ON c.id_modulo = m.id
            WHERE m.id_curso = %s
            ORDER BY m.orden, c.orden
        """
        
        result = execute_query(query, (id_curso,))
        
        # Si no hay clases, crear algunas por defecto
        if not result:
            # Crear módulo por defecto
            modulo_query = """
                INSERT INTO modulos_curso (id_curso, numero_modulo, titulo, orden)
                VALUES (%s, 1, 'Módulo 1', 1)
            """
            execute_query(modulo_query, (id_curso,))
            
            # Obtener el ID del módulo creado
            get_modulo_query = "SELECT LAST_INSERT_ID() as id"
            modulo_result = execute_query(get_modulo_query)
            modulo_id = modulo_result[0]['id'] if modulo_result else None
            
            if modulo_id:
                # Crear algunas clases por defecto
                clases_default = [
                    ('Clase 1', 1, 'teorica'),
                    ('Clase 2', 2, 'practica'),
                    ('Clase 3', 3, 'teorica')
                ]
                
                for titulo, numero, tipo in clases_default:
                    clase_query = """
                        INSERT INTO clases (id_modulo, numero_clase, titulo, tipo_clase, orden)
                        VALUES (%s, %s, %s, %s, %s)
                    """
                    execute_query(clase_query, (modulo_id, numero, titulo, tipo, numero))
                
                # Volver a obtener las clases
                result = execute_query(query, (id_curso,))
        
        # Formatear respuesta
        clases = []
        for row in result:
            clases.append({
                'id': row['id'],
                'titulo': f"{row['titulo']} - Módulo {row['numero_modulo']}",
                'numero_clase': row['numero_clase'],
                'numero_modulo': row['numero_modulo'],
                'modulo_titulo': row['modulo_titulo'],
                'tipo_clase': row['tipo_clase'],
                'fecha_clase': row['fecha_clase'],
                'estado': row['estado']
            })
        
        return {
            'success': True,
            'data': clases,
            'message': 'Clases obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener clases del curso: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))