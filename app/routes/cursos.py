from fastapi import APIRouter, HTTPException, Form, File, UploadFile, Depends
from app.config.database import get_db_connection, execute_query, get_db_context
from app.security import get_current_user
from typing import List, Optional
from pydantic import BaseModel
import os
import shutil
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

class CategoriaUpdate(BaseModel):
    descripcion: str

class CursoCreate(BaseModel):
    nombre: str
    descripcion: str
    precio_real: float
    precio_oferta: Optional[float] = None
    contenido: Optional[str] = None
    categoria_id: int
    modalidad: Optional[str] = 'asincrono'
    requisitos: Optional[str] = None
    duracion_horas: Optional[int] = None
    numero_modulos: Optional[int] = None
    publicado: Optional[bool] = False
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None

class CursoUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    precio_real: Optional[float] = None
    precio_oferta: Optional[float] = None
    contenido: Optional[str] = None
    categoria_id: Optional[int] = None
    modalidad: Optional[str] = None
    requisitos: Optional[str] = None
    duracion_horas: Optional[int] = None
    numero_modulos: Optional[int] = None
    publicado: Optional[bool] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None

@router.get("/cursos/categoria/{categoria_id}")
async def get_cursos_by_categoria(categoria_id: int):
    """Obtener cursos por categoría sin filtro de publicación"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            c.id,
            c.nombre,
            c.descripcion,
            c.precio_real,
            c.precio_oferta,
            c.contenido,
            c.requisitos,
            c.modalidad,
            c.duracion_horas,
            c.numero_modulos,
            c.imagen_url,
            c.video_url,
            c.categoria_id,
            c.publicado,
            cat.descripcion as categoria_nombre
        FROM cursos c
        LEFT JOIN categorias cat ON c.categoria_id = cat.id
        WHERE c.categoria_id = %s
        ORDER BY c.id DESC
        """
        
        cursor.execute(query, (categoria_id,))
        cursos = cursor.fetchall()
        
        return {
            "success": True,
            "data": cursos,
            "cursos": cursos,
            "total": len(cursos)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos por categoría: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/cursos")
async def get_cursos():
    """Obtener todos los cursos sin filtro de publicación"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            c.id,
            c.nombre,
            c.descripcion,
            c.precio_real,
            c.precio_oferta,
            c.contenido,
            c.requisitos,
            c.modalidad,
            c.duracion_horas,
            c.numero_modulos,
            c.imagen_url,
            c.video_url,
            c.categoria_id,
            c.publicado,
            cat.descripcion as categoria_nombre
        FROM cursos c
        LEFT JOIN categorias cat ON c.categoria_id = cat.id
        ORDER BY c.id DESC
        """
        
        cursor.execute(query)
        cursos = cursor.fetchall()
        
        return {
            "success": True,
            "cursos": cursos,
            "total": len(cursos)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/cursos-disponibles")
async def get_cursos_disponibles_publicos():
    """
    ✅ ENDPOINT PÚBLICO para página de inicio
    Devuelve TODOS los cursos publicados (sin filtrar por asignaciones)
    Usado por Public.jsx
    """
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            c.id,
            c.nombre,
            c.descripcion,
            c.precio_real,
            c.precio_oferta,
            c.contenido,
            c.requisitos,
            c.modalidad,
            c.duracion_horas,
            c.numero_modulos,
            c.imagen_url,
            c.video_url,
            c.categoria_id,
            c.publicado,
            cat.descripcion as categoria
        FROM cursos c
        LEFT JOIN categorias cat ON c.categoria_id = cat.id
        WHERE c.publicado = 1
        ORDER BY c.id DESC
        """
        
        cursor.execute(query)
        cursos = cursor.fetchall()
        
        return {
            "success": True,
            "data": cursos,
            "message": f"{len(cursos)} cursos disponibles obtenidos exitosamente"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos disponibles: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/cursos/{curso_id}")
async def get_curso_by_id(curso_id: int):
    """Obtener un curso específico por ID con información de profesores asignados"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Query para obtener información del curso
        query = """
        SELECT 
            c.id,
            c.nombre,
            c.descripcion,
            c.precio_real,
            c.precio_oferta,
            c.contenido,
            c.requisitos,
            c.modalidad,
            c.duracion_horas,
            c.numero_modulos,
            c.imagen_url,
            c.video_url,
            c.categoria_id,
            c.publicado,
            cat.descripcion as categoria
        FROM cursos c
        LEFT JOIN categorias cat ON c.categoria_id = cat.id
        WHERE c.id = %s
        """
        
        cursor.execute(query, (curso_id,))
        curso = cursor.fetchone()
        
        if not curso:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        
        # Query para obtener profesores asignados al curso
        profesores_query = """
        SELECT 
            u.id,
            CONCAT(u.nombres, ' ', u.apellidos) as nombre_completo,
            u.nombres,
            u.apellidos,
            u.descripcion,
            u.imagen_perfil,
            u.area,
            u.nivel,
            apc.estado as estado_asignacion
        FROM asignaciones_profesor_curso apc
        INNER JOIN usuarios u ON apc.id_profesor = u.id
        WHERE apc.id_curso = %s AND apc.estado = 'activo'
        ORDER BY u.apellidos, u.nombres
        """
        
        cursor.execute(profesores_query, (curso_id,))
        profesores = cursor.fetchall()
        
        # Agregar profesores al objeto curso
        curso['profesores'] = profesores or []
        
        return {
            "success": True,
            "curso": curso
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener curso: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/cursos/alumno/{alumno_id}")
async def get_cursos_alumno(alumno_id: int, current_user: dict = Depends(get_current_user)):
    """Obtener cursos inscritos de un alumno con sus horarios"""
    try:
        # Query principal para obtener cursos del alumno
        query = """
            SELECT 
                c.id,
                c.nombre,
                c.descripcion,
                c.imagen_url,
                c.video_url,
                ic.fecha_inscripcion,
                ic.progreso_porcentaje,
                ic.estado as estado_inscripcion,
                ic.id_asignacion,
                CONCAT(u.nombres, ' ', u.apellidos) as profesor_nombre,
                cat.descripcion as categoria
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            LEFT JOIN asignaciones_profesor_curso apc ON ic.id_asignacion = apc.id
            LEFT JOIN usuarios u ON apc.id_profesor = u.id
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            WHERE ic.id_alumno = %s AND ic.estado = 'activo'
            ORDER BY ic.fecha_inscripcion DESC
        """
        
        cursos = execute_query(query, (alumno_id,))
        
        if not cursos:
            return {
                "success": True,
                "data": [],
                "message": "No se encontraron cursos para el alumno"
            }
        
        # Para cada curso, obtener sus horarios
        for curso in cursos:
            if curso['id_asignacion']:
                horarios_query = """
                    SELECT 
                        dia_semana,
                        TIME_FORMAT(hora_inicio, '%H:%i') as hora_inicio,
                        TIME_FORMAT(hora_fin, '%H:%i') as hora_fin,
                        modalidad,
                        aula
                    FROM horarios_clase
                    WHERE id_asignacion = %s
                    ORDER BY 
                        FIELD(dia_semana, 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo')
                """
                
                horarios = execute_query(horarios_query, (curso['id_asignacion'],))
                
                if horarios:
                    # Formatear horarios en la estructura esperada por el frontend
                    curso['horario'] = {
                        'dias': [
                            {
                                'dia': h['dia_semana'],
                                'horaInicio': h['hora_inicio'],
                                'horaFin': h['hora_fin'],
                                'modalidad': h['modalidad'],
                                'aula': h['aula']
                            }
                            for h in horarios
                        ]
                    }
                else:
                    curso['horario'] = None
            else:
                curso['horario'] = None
        
        return {
            "success": True,
            "data": cursos,
            "message": f"Se encontraron {len(cursos)} cursos para el alumno"
        }
        
    except Exception as e:
        logger.error(f"Error al obtener cursos del alumno: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos del alumno: {str(e)}")
        
@router.get("/courses/admin")
async def get_courses_admin():
    """Obtener todos los cursos para administración (incluye no publicados)"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            c.id,
            c.nombre,
            c.descripcion,
            c.precio_real,
            c.precio_oferta,
            c.contenido,
            c.requisitos,
            c.modalidad,
            c.duracion_horas,
            c.numero_modulos,
            c.imagen_url,
            c.video_url,
            c.categoria_id,
            c.publicado,
            cat.descripcion as categoria
        FROM cursos c
        LEFT JOIN categorias cat ON c.categoria_id = cat.id
        ORDER BY c.id DESC
        """
        
        cursor.execute(query)
        cursos = cursor.fetchall()
        
        return {
            "success": True,
            "data": cursos,
            "total": len(cursos)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener cursos: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/categorias")
async def get_categorias():
    """Obtener todas las categorías"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM categorias ORDER BY descripcion")
        categorias = cursor.fetchall()
        
        return {
            "success": True,
            "data": categorias,
            "categorias": categorias
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener categorías: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.post("/categorias/create")
async def create_categoria(categoria_data: CategoriaUpdate):
    """Crear una nueva categoría"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Insertar nueva categoría
        cursor.execute(
            "INSERT INTO categorias (descripcion) VALUES (%s)",
            (categoria_data.descripcion,)
        )
        conn.commit()
        
        # Obtener el ID de la categoría creada
        categoria_id = cursor.lastrowid
        
        # Obtener la categoría creada
        cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
        categoria_creada = cursor.fetchone()
        
        return {
            "success": True,
            "categoria": categoria_creada,
            "message": "Categoría creada correctamente"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al crear categoría: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/categorias/{categoria_id}")
async def get_categoria_by_id(categoria_id: int):
    """Obtener una categoría específica por ID"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
        categoria = cursor.fetchone()
        
        if not categoria:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        
        return {
            "success": True,
            "categoria": categoria
        }
        
    except Exception as e:
         if "Categoría no encontrada" in str(e):
             raise e
         raise HTTPException(status_code=500, detail=f"Error al obtener categoría: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.put("/categorias/{categoria_id}")
async def update_categoria(categoria_id: int, categoria_data: CategoriaUpdate):
    """Actualizar una categoría específica"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que la categoría existe
        cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
        categoria_existente = cursor.fetchone()
        
        if not categoria_existente:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        
        # Actualizar la categoría
        cursor.execute(
            "UPDATE categorias SET descripcion = %s WHERE id = %s",
            (categoria_data.descripcion, categoria_id)
        )
        conn.commit()
        
        # Obtener la categoría actualizada
        cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
        categoria_actualizada = cursor.fetchone()
        
        return {
            "success": True,
            "categoria": categoria_actualizada,
            "message": "Categoría actualizada correctamente"
        }
        
    except Exception as e:
        if "Categoría no encontrada" in str(e):
            raise e
        raise HTTPException(status_code=500, detail=f"Error al actualizar categoría: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.delete("/categorias/{categoria_id}")
async def delete_categoria(categoria_id: int):
    """Eliminar una categoría específica"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que la categoría existe
        cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
        categoria_existente = cursor.fetchone()
        
        if not categoria_existente:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        
        # Verificar si hay cursos asociados a esta categoría
        cursor.execute("SELECT COUNT(*) as count FROM cursos WHERE categoria_id = %s", (categoria_id,))
        cursos_asociados = cursor.fetchone()
        
        if cursos_asociados['count'] > 0:
            raise HTTPException(
                status_code=400, 
                detail="No se puede eliminar la categoría porque tiene cursos asociados"
            )
        
        # Eliminar la categoría
        cursor.execute("DELETE FROM categorias WHERE id = %s", (categoria_id,))
        conn.commit()
        
        return {
            "success": True,
            "message": "Categoría eliminada correctamente"
        }
        
    except Exception as e:
        if "Categoría no encontrada" in str(e) or "cursos asociados" in str(e):
            raise e
        raise HTTPException(status_code=500, detail=f"Error al eliminar categoría: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# RUTAS PARA CURSOS

@router.post("/cursos/create")
async def create_curso(
    nombre_curso: str = Form(...),
    descripcion: str = Form(...),
    precio_real: float = Form(...),
    precio_oferta: Optional[float] = Form(None),
    contenido: Optional[str] = Form(None),
    categoria_id: int = Form(...),
    modalidad: Optional[str] = Form('asincrono'),
    requisitos: Optional[str] = Form(None),
    duracion_horas: Optional[int] = Form(None),
    numero_modulos: Optional[int] = Form(None),
    que_aprenderas: Optional[str] = Form(None),
    publicado: Optional[bool] = Form(False),
    imagen_url: Optional[str] = Form(None),
    video_url: Optional[str] = Form(None),
    banner: UploadFile = File(None),
    video_preview: UploadFile = File(None)
):
    """Crear un nuevo curso con soporte para archivos de video"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que la categoría existe
        cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
        categoria_existente = cursor.fetchone()
        
        if not categoria_existente:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        
        # Manejar la subida del banner si existe
        banner_path = None
        if banner and banner.filename:
            # Crear directorio si no existe
            upload_dir = "uploads/banners"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generar nombre único para el archivo
            import uuid
            file_extension = banner.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            banner_path = os.path.join(upload_dir, unique_filename)
            
            # Guardar el archivo
            with open(banner_path, "wb") as buffer:
                shutil.copyfileobj(banner.file, buffer)
            
            # Usar la ruta del archivo subido como imagen_url
            imagen_url = f"/uploads/banners/{unique_filename}"
        
        # Manejar la subida del video de preview si existe
        video_preview_path = None
        if video_preview and video_preview.filename:
            # Crear directorio si no existe
            upload_dir = "uploads/videos"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generar nombre único para el archivo
            import uuid
            file_extension = video_preview.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            video_preview_path = os.path.join(upload_dir, unique_filename)
            
            # Guardar el archivo
            with open(video_preview_path, "wb") as buffer:
                shutil.copyfileobj(video_preview.file, buffer)
            
            # Usar la ruta del archivo subido como video_url
            video_url = f"/uploads/videos/{unique_filename}"
        
        # Insertar nuevo curso
        cursor.execute(
            """INSERT INTO cursos (nombre, descripcion, precio_real, precio_oferta, contenido, 
               categoria_id, modalidad, requisitos, duracion_horas, numero_modulos, publicado, imagen_url, video_url) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (nombre_curso, descripcion, precio_real, 
             precio_oferta, contenido, categoria_id, modalidad,
             requisitos, duracion_horas, numero_modulos,
             publicado, imagen_url, video_url)
        )
        conn.commit()
        
        # Obtener el ID del curso creado
        curso_id = cursor.lastrowid
        
        # Obtener el curso creado
        cursor.execute("""
            SELECT c.*, cat.descripcion as categoria
            FROM cursos c
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            WHERE c.id = %s
        """, (curso_id,))
        curso_creado = cursor.fetchone()
        
        return {
            "success": True,
            "curso": curso_creado,
            "message": "Curso creado correctamente"
        }
        
    except Exception as e:
        if "Categoría no encontrada" in str(e):
            raise e
        raise HTTPException(status_code=500, detail=f"Error al crear curso: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.put("/cursos/{curso_id}")
async def update_curso(
    curso_id: int,
    nombre: str = Form(None),
    descripcion: str = Form(None),
    precio_real: float = Form(None),
    precio_oferta: float = Form(None),
    contenido: str = Form(None),
    categoria_id: int = Form(None),
    modalidad: str = Form(None),
    requisitos: str = Form(None),
    duracion_horas: int = Form(None),
    numero_modulos: int = Form(None),
    publicado: bool = Form(None),
    imagen_url: str = Form(None),
    video_url: str = Form(None),
    imagen: UploadFile = File(None),
    video_preview: UploadFile = File(None)
):
    """Actualizar un curso específico con soporte para archivos"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que el curso existe
        cursor.execute("SELECT * FROM cursos WHERE id = %s", (curso_id,))
        curso_existente = cursor.fetchone()
        
        if not curso_existente:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        
        # Construir la consulta de actualización dinámicamente
        update_fields = []
        params = []
        
        # Manejar la subida de imagen si existe
        if imagen and imagen.filename:
            # Crear directorio si no existe
            upload_dir = "uploads/banners"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generar nombre único para el archivo
            import uuid
            file_extension = imagen.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            imagen_path = os.path.join(upload_dir, unique_filename)
            
            # Guardar el archivo
            with open(imagen_path, "wb") as buffer:
                shutil.copyfileobj(imagen.file, buffer)
            
            # Actualizar imagen_url con la nueva ruta
            imagen_url = f"/uploads/banners/{unique_filename}"
        
        # Manejar la subida del video de preview si existe
        if video_preview and video_preview.filename:
            # Crear directorio si no existe
            upload_dir = "uploads/videos"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generar nombre único para el archivo
            import uuid
            file_extension = video_preview.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            video_preview_path = os.path.join(upload_dir, unique_filename)
            
            # Guardar el archivo
            with open(video_preview_path, "wb") as buffer:
                shutil.copyfileobj(video_preview.file, buffer)
            
            # Actualizar video_url con la nueva ruta
            video_url = f"/uploads/videos/{unique_filename}"
        
        if nombre is not None:
            update_fields.append("nombre = %s")
            params.append(nombre)
        
        if descripcion is not None:
            update_fields.append("descripcion = %s")
            params.append(descripcion)
        
        if precio_real is not None:
            update_fields.append("precio_real = %s")
            params.append(precio_real)
        
        if precio_oferta is not None:
            update_fields.append("precio_oferta = %s")
            params.append(precio_oferta)
        
        if contenido is not None:
            update_fields.append("contenido = %s")
            params.append(contenido)
        
        if categoria_id is not None:
            # Verificar que la categoría existe
            cursor.execute("SELECT * FROM categorias WHERE id = %s", (categoria_id,))
            categoria_existente = cursor.fetchone()
            if not categoria_existente:
                raise HTTPException(status_code=404, detail="Categoría no encontrada")
            update_fields.append("categoria_id = %s")
            params.append(categoria_id)
        
        if modalidad is not None:
            update_fields.append("modalidad = %s")
            params.append(modalidad)
        
        if requisitos is not None:
            update_fields.append("requisitos = %s")
            params.append(requisitos)
        
        if duracion_horas is not None:
            update_fields.append("duracion_horas = %s")
            params.append(duracion_horas)
        
        if numero_modulos is not None:
            update_fields.append("numero_modulos = %s")
            params.append(numero_modulos)
        
        if publicado is not None:
            update_fields.append("publicado = %s")
            params.append(publicado)
        
        if imagen_url is not None:
            update_fields.append("imagen_url = %s")
            params.append(imagen_url)
        
        if video_url is not None:
            update_fields.append("video_url = %s")
            params.append(video_url)
        
        if not update_fields:
            raise HTTPException(status_code=400, detail="No hay campos para actualizar")
        
        params.append(curso_id)
        
        update_query = f"""
            UPDATE cursos 
            SET {', '.join(update_fields)}
            WHERE id = %s
        """
        
        cursor.execute(update_query, params)
        conn.commit()
        
        # Obtener el curso actualizado
        cursor.execute("""
            SELECT c.*, cat.descripcion as categoria
            FROM cursos c
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            WHERE c.id = %s
        """, (curso_id,))
        curso_actualizado = cursor.fetchone()
        
        return {
            "success": True,
            "curso": curso_actualizado,
            "message": "Curso actualizado correctamente"
        }
        
    except Exception as e:
        if "no encontrado" in str(e):
            raise e
        raise HTTPException(status_code=500, detail=f"Error al actualizar curso: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.delete("/cursos/{curso_id}")
async def delete_curso(curso_id: int):
    """Eliminar un curso específico"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que el curso existe
        cursor.execute("SELECT * FROM cursos WHERE id = %s", (curso_id,))
        curso_existente = cursor.fetchone()
        
        if not curso_existente:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        
        # Eliminar el curso
        cursor.execute("DELETE FROM cursos WHERE id = %s", (curso_id,))
        conn.commit()
        
        return {
            "success": True,
            "message": "Curso eliminado correctamente"
        }
        
    except Exception as e:
        if "Curso no encontrado" in str(e):
            raise e
        raise HTTPException(status_code=500, detail=f"Error al eliminar curso: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

