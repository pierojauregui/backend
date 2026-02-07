"""
Script para agregar el endpoint que devuelve los estudiantes asociados a un profesor
"""

# Contenido del endpoint que debe agregarse al archivo alumnos.py

endpoint_content = '''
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
'''

print("Endpoint content ready to be added to alumnos.py:")
print(endpoint_content)