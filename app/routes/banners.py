from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import JSONResponse
from typing import Optional
import os
import uuid
from datetime import datetime
from ..config.database import get_db_context

router = APIRouter(prefix="/banners", tags=["banners"])

# Directorio para guardar las imágenes de banners
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "banners")

# Asegurar que el directorio exista
os.makedirs(UPLOAD_DIR, exist_ok=True)

def guardar_imagen(archivo: UploadFile, tipo: str) -> str:
    """Guarda una imagen y retorna el nombre del archivo"""
    if not archivo:
        return None
    
    # Verificar que el archivo tiene contenido
    if not archivo.filename or archivo.filename == '':
        return None
    
    # Leer contenido primero para verificar que hay datos
    contenido = archivo.file.read()
    if not contenido or len(contenido) == 0:
        return None
    
    # Generar nombre único
    extension = archivo.filename.split('.')[-1].lower() if '.' in archivo.filename else 'jpg'
    nombre_archivo = f"{tipo}_{uuid.uuid4().hex[:12]}.{extension}"
    ruta_archivo = os.path.join(UPLOAD_DIR, nombre_archivo)
    
    # Guardar archivo
    with open(ruta_archivo, "wb") as f:
        f.write(contenido)
    
    print(f"Imagen guardada: {nombre_archivo} ({len(contenido)} bytes)")
    return nombre_archivo

def eliminar_imagen(nombre_archivo: str):
    """Elimina una imagen del sistema de archivos"""
    if nombre_archivo:
        ruta = os.path.join(UPLOAD_DIR, nombre_archivo)
        if os.path.exists(ruta):
            os.remove(ruta)

@router.get("/")
async def obtener_banners():
    """Obtiene todos los banners ordenados por orden"""
    try:
        with get_db_context() as (conn, cursor):
            cursor.execute("""
                SELECT id, imagen_web, imagen_tablet, imagen_mobile,
                       gradiente, activo, orden, fecha_creacion
                FROM banners 
                ORDER BY orden ASC
            """)
            # El cursor ya devuelve diccionarios (dictionary=True)
            banners = cursor.fetchall()
            return {"banners": banners}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener banners: {str(e)}")

@router.get("/activos")
async def obtener_banners_activos():
    """Obtiene solo los banners activos para mostrar en el slider"""
    try:
        with get_db_context() as (conn, cursor):
            cursor.execute("""
                SELECT id, imagen_web, imagen_tablet, imagen_mobile,
                       gradiente, activo, orden
                FROM banners 
                WHERE activo = 1
                ORDER BY orden ASC
            """)
            # El cursor ya devuelve diccionarios (dictionary=True)
            banners = cursor.fetchall()
            return {"banners": banners}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener banners activos: {str(e)}")

@router.post("/")
async def crear_banner(
    activo: bool = Form(True),
    orden: int = Form(1),
    imagen_web: UploadFile = File(None),
    imagen_tablet: UploadFile = File(None),
    imagen_mobile: UploadFile = File(None)
):
    """Crea un nuevo banner"""
    try:
        # Guardar imágenes
        nombre_web = guardar_imagen(imagen_web, "web") if imagen_web else None
        nombre_tablet = guardar_imagen(imagen_tablet, "tablet") if imagen_tablet else None
        nombre_mobile = guardar_imagen(imagen_mobile, "mobile") if imagen_mobile else None
        
        # DEBUG: Imprimir valores que se van a insertar
        print(f"DEBUG - Valores a insertar:")
        print(f"  nombre_web: {nombre_web}")
        print(f"  nombre_tablet: {nombre_tablet}")
        print(f"  nombre_mobile: {nombre_mobile}")
        print(f"  activo: {activo}")
        print(f"  orden: {orden}")
        
        with get_db_context() as (conn, cursor):
            cursor.execute("""
                INSERT INTO banners (imagen_web, imagen_tablet, imagen_mobile,
                                    activo, orden, fecha_creacion)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (nombre_web, nombre_tablet, nombre_mobile,
                  activo, orden, datetime.now()))
            conn.commit()
            
            nuevo_id = cursor.lastrowid
            print(f"DEBUG - Banner creado con ID: {nuevo_id}")
            
            return {
                "message": "Banner creado exitosamente",
                "id": nuevo_id,
                "imagen_web": nombre_web,
                "imagen_tablet": nombre_tablet,
                "imagen_mobile": nombre_mobile
            }
    except Exception as e:
        # Si hay error, eliminar las imágenes guardadas
        eliminar_imagen(nombre_web)
        eliminar_imagen(nombre_tablet)
        eliminar_imagen(nombre_mobile)
        raise HTTPException(status_code=500, detail=f"Error al crear banner: {str(e)}")

@router.put("/{banner_id}")
async def actualizar_banner(
    banner_id: int,
    activo: bool = Form(True),
    orden: int = Form(1),
    imagen_web: UploadFile = File(None),
    imagen_tablet: UploadFile = File(None),
    imagen_mobile: UploadFile = File(None)
):
    """Actualiza un banner existente"""
    try:
        with get_db_context() as (conn, cursor):
            # Obtener banner actual
            cursor.execute("SELECT imagen_web, imagen_tablet, imagen_mobile FROM banners WHERE id = %s", (banner_id,))
            banner_actual = cursor.fetchone()
            
            if not banner_actual:
                raise HTTPException(status_code=404, detail="Banner no encontrado")
            
            # Procesar nuevas imágenes
            nombre_web = banner_actual[0]
            nombre_tablet = banner_actual[1]
            nombre_mobile = banner_actual[2]
            
            if imagen_web and imagen_web.filename:
                eliminar_imagen(banner_actual[0])
                nombre_web = guardar_imagen(imagen_web, "web")
            
            if imagen_tablet and imagen_tablet.filename:
                eliminar_imagen(banner_actual[1])
                nombre_tablet = guardar_imagen(imagen_tablet, "tablet")
            
            if imagen_mobile and imagen_mobile.filename:
                eliminar_imagen(banner_actual[2])
                nombre_mobile = guardar_imagen(imagen_mobile, "mobile")
            
            # Actualizar en BD
            cursor.execute("""
                UPDATE banners 
                SET imagen_web = %s, imagen_tablet = %s, imagen_mobile = %s,
                    activo = %s, orden = %s
                WHERE id = %s
            """, (nombre_web, nombre_tablet, nombre_mobile,
                  activo, orden, banner_id))
            conn.commit()
            
            return {
                "message": "Banner actualizado exitosamente",
                "imagen_web": nombre_web,
                "imagen_tablet": nombre_tablet,
                "imagen_mobile": nombre_mobile
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al actualizar banner: {str(e)}")

@router.patch("/{banner_id}/toggle")
async def toggle_banner(banner_id: int):
    """Activa o desactiva un banner"""
    try:
        with get_db_context() as (conn, cursor):
            cursor.execute("SELECT activo FROM banners WHERE id = %s", (banner_id,))
            resultado = cursor.fetchone()
            
            if not resultado:
                raise HTTPException(status_code=404, detail="Banner no encontrado")
            
            nuevo_estado = not resultado[0]
            cursor.execute("UPDATE banners SET activo = %s WHERE id = %s", (nuevo_estado, banner_id))
            conn.commit()
            
            return {"message": "Estado actualizado", "activo": nuevo_estado}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al cambiar estado: {str(e)}")

@router.delete("/{banner_id}")
async def eliminar_banner(banner_id: int):
    """Elimina un banner y sus imágenes asociadas"""
    try:
        with get_db_context() as (conn, cursor):
            # Obtener imágenes antes de eliminar
            cursor.execute("SELECT imagen_web, imagen_tablet, imagen_mobile FROM banners WHERE id = %s", (banner_id,))
            banner = cursor.fetchone()
            
            if not banner:
                raise HTTPException(status_code=404, detail="Banner no encontrado")
            
            # Eliminar de BD
            cursor.execute("DELETE FROM banners WHERE id = %s", (banner_id,))
            conn.commit()
            
            # Eliminar imágenes
            eliminar_imagen(banner[0])
            eliminar_imagen(banner[1])
            eliminar_imagen(banner[2])
            
            return {"message": "Banner eliminado exitosamente"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al eliminar banner: {str(e)}")
