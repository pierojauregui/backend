from fastapi import APIRouter, HTTPException, Form, File, UploadFile, Depends
from app.config.database import get_db_connection, execute_query
from app.security import get_current_user
from typing import Optional
import os
import shutil
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# ==========================================
# ENDPOINTS PÚBLICOS
# ==========================================

@router.get("/anuncios-trabajo/activos")
async def get_anuncios_activos():
    """Obtener todos los anuncios de trabajo activos (público)"""
    try:
        query = """
        SELECT 
            id,
            posicion,
            descripcion,
            requisitos,
            remuneracion,
            imagen_url,
            fecha_creacion
        FROM anuncios_trabajo
        WHERE activo = 1
        ORDER BY fecha_creacion DESC
        """
        anuncios = execute_query(query)
        
        return {
            "success": True,
            "anuncios": anuncios or [],
            "total": len(anuncios) if anuncios else 0
        }
        
    except Exception as e:
        logger.error(f"Error al obtener anuncios activos: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener anuncios: {str(e)}")

# ==========================================
# ENDPOINTS ADMIN (Requieren autenticación)
# ==========================================

@router.get("/anuncios-trabajo")
async def get_all_anuncios(current_user: dict = Depends(get_current_user)):
    """Obtener todos los anuncios de trabajo (admin)"""
    try:
        query = """
        SELECT 
            id,
            posicion,
            descripcion,
            requisitos,
            remuneracion,
            imagen_url,
            activo,
            fecha_creacion,
            fecha_actualizacion
        FROM anuncios_trabajo
        ORDER BY fecha_creacion DESC
        """
        anuncios = execute_query(query)
        
        return {
            "success": True,
            "anuncios": anuncios or [],
            "total": len(anuncios) if anuncios else 0
        }
        
    except Exception as e:
        logger.error(f"Error al obtener anuncios: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener anuncios: {str(e)}")

@router.get("/anuncios-trabajo/{anuncio_id}")
async def get_anuncio_by_id(anuncio_id: int, current_user: dict = Depends(get_current_user)):
    """Obtener un anuncio específico por ID"""
    try:
        query = "SELECT * FROM anuncios_trabajo WHERE id = %s"
        resultado = execute_query(query, (anuncio_id,))
        
        if not resultado:
            raise HTTPException(status_code=404, detail="Anuncio no encontrado")
        
        return {
            "success": True,
            "anuncio": resultado[0]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener anuncio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener anuncio: {str(e)}")

@router.post("/anuncios-trabajo/create")
async def create_anuncio(
    posicion: str = Form(...),
    descripcion: str = Form(...),
    requisitos: str = Form(...),
    remuneracion: Optional[str] = Form(None),
    activo: bool = Form(True),
    imagen: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """Crear un nuevo anuncio de trabajo"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Manejar la subida de imagen si existe
        imagen_url = None
        if imagen and imagen.filename:
            upload_dir = "uploads/anuncios"
            os.makedirs(upload_dir, exist_ok=True)
            
            file_extension = imagen.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            imagen_path = os.path.join(upload_dir, unique_filename)
            
            with open(imagen_path, "wb") as buffer:
                shutil.copyfileobj(imagen.file, buffer)
            
            imagen_url = f"/uploads/anuncios/{unique_filename}"
        
        # Insertar anuncio
        cursor.execute(
            """INSERT INTO anuncios_trabajo (posicion, descripcion, requisitos, remuneracion, imagen_url, activo) 
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (posicion, descripcion, requisitos, remuneracion, imagen_url, activo)
        )
        conn.commit()
        
        anuncio_id = cursor.lastrowid
        
        # Obtener el anuncio creado
        cursor.execute("SELECT * FROM anuncios_trabajo WHERE id = %s", (anuncio_id,))
        anuncio_creado = cursor.fetchone()
        
        return {
            "success": True,
            "anuncio": anuncio_creado,
            "message": "Anuncio creado correctamente"
        }
        
    except Exception as e:
        logger.error(f"Error al crear anuncio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al crear anuncio: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.put("/anuncios-trabajo/{anuncio_id}")
async def update_anuncio(
    anuncio_id: int,
    posicion: str = Form(None),
    descripcion: str = Form(None),
    requisitos: str = Form(None),
    remuneracion: str = Form(None),
    activo: bool = Form(None),
    imagen: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """Actualizar un anuncio de trabajo"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que el anuncio existe
        cursor.execute("SELECT * FROM anuncios_trabajo WHERE id = %s", (anuncio_id,))
        anuncio_existente = cursor.fetchone()
        
        if not anuncio_existente:
            raise HTTPException(status_code=404, detail="Anuncio no encontrado")
        
        # Construir la consulta de actualización dinámicamente
        update_fields = []
        params = []
        
        # Manejar la subida de imagen si existe
        imagen_url = None
        if imagen and imagen.filename:
            upload_dir = "uploads/anuncios"
            os.makedirs(upload_dir, exist_ok=True)
            
            file_extension = imagen.filename.split('.')[-1]
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            imagen_path = os.path.join(upload_dir, unique_filename)
            
            with open(imagen_path, "wb") as buffer:
                shutil.copyfileobj(imagen.file, buffer)
            
            imagen_url = f"/uploads/anuncios/{unique_filename}"
            update_fields.append("imagen_url = %s")
            params.append(imagen_url)
        
        if posicion is not None:
            update_fields.append("posicion = %s")
            params.append(posicion)
        
        if descripcion is not None:
            update_fields.append("descripcion = %s")
            params.append(descripcion)
        
        if requisitos is not None:
            update_fields.append("requisitos = %s")
            params.append(requisitos)
        
        if remuneracion is not None:
            update_fields.append("remuneracion = %s")
            params.append(remuneracion if remuneracion != '' else None)
        
        if activo is not None:
            update_fields.append("activo = %s")
            params.append(activo)
        
        if not update_fields:
            raise HTTPException(status_code=400, detail="No hay campos para actualizar")
        
        params.append(anuncio_id)
        
        update_query = f"""
            UPDATE anuncios_trabajo 
            SET {', '.join(update_fields)}
            WHERE id = %s
        """
        
        cursor.execute(update_query, params)
        conn.commit()
        
        # Obtener el anuncio actualizado
        cursor.execute("SELECT * FROM anuncios_trabajo WHERE id = %s", (anuncio_id,))
        anuncio_actualizado = cursor.fetchone()
        
        return {
            "success": True,
            "anuncio": anuncio_actualizado,
            "message": "Anuncio actualizado correctamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar anuncio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al actualizar anuncio: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.delete("/anuncios-trabajo/{anuncio_id}")
async def delete_anuncio(anuncio_id: int, current_user: dict = Depends(get_current_user)):
    """Eliminar un anuncio de trabajo"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que el anuncio existe
        cursor.execute("SELECT * FROM anuncios_trabajo WHERE id = %s", (anuncio_id,))
        anuncio_existente = cursor.fetchone()
        
        if not anuncio_existente:
            raise HTTPException(status_code=404, detail="Anuncio no encontrado")
        
        # Eliminar imagen si existe
        if anuncio_existente.get('imagen_url'):
            imagen_path = anuncio_existente['imagen_url'].lstrip('/')
            if os.path.exists(imagen_path):
                try:
                    os.remove(imagen_path)
                except:
                    pass
        
        # Eliminar anuncio
        cursor.execute("DELETE FROM anuncios_trabajo WHERE id = %s", (anuncio_id,))
        conn.commit()
        
        return {
            "success": True,
            "message": "Anuncio eliminado correctamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar anuncio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al eliminar anuncio: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.patch("/anuncios-trabajo/{anuncio_id}/toggle")
async def toggle_anuncio_status(anuncio_id: int, current_user: dict = Depends(get_current_user)):
    """Activar/desactivar un anuncio de trabajo"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar que el anuncio existe
        cursor.execute("SELECT * FROM anuncios_trabajo WHERE id = %s", (anuncio_id,))
        anuncio = cursor.fetchone()
        
        if not anuncio:
            raise HTTPException(status_code=404, detail="Anuncio no encontrado")
        
        # Toggle estado
        nuevo_estado = not anuncio['activo']
        cursor.execute(
            "UPDATE anuncios_trabajo SET activo = %s WHERE id = %s",
            (nuevo_estado, anuncio_id)
        )
        conn.commit()
        
        return {
            "success": True,
            "activo": nuevo_estado,
            "message": f"Anuncio {'activado' if nuevo_estado else 'desactivado'} correctamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al cambiar estado del anuncio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al cambiar estado: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
