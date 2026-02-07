from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, status, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
import os
import uuid
from pathlib import Path
from PIL import Image
import io
from app.security import get_current_user
import mimetypes

router = APIRouter()

# Configuración de directorios
UPLOAD_DIR = Path("uploads")
IMAGES_DIR = UPLOAD_DIR / "images"
MESSAGES_DIR = IMAGES_DIR / "messages"

# Crear directorios si no existen
MESSAGES_DIR.mkdir(parents=True, exist_ok=True)

# Tipos de archivo permitidos
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

def validate_image(file: UploadFile) -> None:
    """Validar que el archivo sea una imagen válida"""
    # Verificar extensión
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tipo de archivo no permitido. Extensiones permitidas: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Verificar tamaño
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El archivo es demasiado grande. Tamaño máximo: {MAX_FILE_SIZE // (1024*1024)}MB"
        )

def optimize_image(image_data: bytes, max_width: int = 800, quality: int = 85) -> bytes:
    """Optimizar imagen para web"""
    try:
        # Abrir imagen
        image = Image.open(io.BytesIO(image_data))
        
        # Convertir a RGB si es necesario
        if image.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
            image = background
        
        # Redimensionar si es necesario
        if image.width > max_width:
            ratio = max_width / image.width
            new_height = int(image.height * ratio)
            image = image.resize((max_width, new_height), Image.Resampling.LANCZOS)
        
        # Guardar optimizada
        output = io.BytesIO()
        image.save(output, format='JPEG', quality=quality, optimize=True)
        return output.getvalue()
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al procesar la imagen: {str(e)}"
        )

@router.post("/upload/message-image")
async def upload_message_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Subir imagen para mensajes personalizados"""
    
    # Validar permisos (solo administradores)
    if current_user["rol_usuario_id"] != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para subir imágenes"
        )
    
    # Validar archivo
    validate_image(file)
    
    try:
        # Leer contenido del archivo
        content = await file.read()
        
        # Optimizar imagen
        optimized_content = optimize_image(content)
        
        # Generar nombre único
        file_extension = Path(file.filename).suffix.lower()
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = MESSAGES_DIR / unique_filename
        
        # Guardar archivo
        with open(file_path, "wb") as f:
            f.write(optimized_content)
        
        # Construir URL de acceso
        image_url = f"/api/uploads/images/messages/{unique_filename}"
        
        return {
            "message": "Imagen subida exitosamente",
            "filename": unique_filename,
            "url": image_url,
            "size": len(optimized_content)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al subir imagen: {str(e)}"
        )

@router.get("/uploads/images/messages/{filename}")
async def get_message_image(filename: str):
    """Servir imagen de mensaje"""
    file_path = MESSAGES_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Imagen no encontrada"
        )
    
    return FileResponse(
        path=file_path,
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=3600"}
    )

@router.delete("/uploads/images/messages/{filename}")
async def delete_message_image(
    filename: str,
    current_user: dict = Depends(get_current_user)
):
    """Eliminar imagen de mensaje"""
    
    # Validar permisos (solo administradores)
    if current_user["rol_usuario_id"] != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para eliminar imágenes"
        )
    
    file_path = MESSAGES_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Imagen no encontrada"
        )
    
    try:
        os.remove(file_path)
        return {"message": "Imagen eliminada exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al eliminar imagen: {str(e)}"
        )


# ============ STREAMING DE VIDEOS ============

VIDEOS_DIR = UPLOAD_DIR / "videos"
MATERIALES_DIR = UPLOAD_DIR / "materiales"

def get_video_range(file_path: Path, start: int, end: int):
    """Generador para streaming de video por chunks"""
    with open(file_path, "rb") as f:
        f.seek(start)
        remaining = end - start + 1
        chunk_size = 1024 * 1024  # 1MB chunks
        while remaining > 0:
            read_size = min(chunk_size, remaining)
            data = f.read(read_size)
            if not data:
                break
            remaining -= len(data)
            yield data


@router.get("/stream/video/{folder:path}/{filename}")
async def stream_video(folder: str, filename: str, request: Request):
    """
    Endpoint para streaming de videos con soporte de Range Requests.
    Permite adelantar/retroceder en el video.
    """
    # Construir ruta del archivo
    file_path = UPLOAD_DIR / folder / filename
    
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video no encontrado"
        )
    
    # Obtener tamaño del archivo
    file_size = file_path.stat().st_size
    
    # Obtener tipo MIME
    content_type, _ = mimetypes.guess_type(str(file_path))
    if not content_type:
        content_type = "video/mp4"
    
    # Procesar Range header
    range_header = request.headers.get("range")
    
    if range_header:
        # Parse range header: "bytes=start-end"
        range_match = range_header.replace("bytes=", "").split("-")
        start = int(range_match[0]) if range_match[0] else 0
        end = int(range_match[1]) if range_match[1] else file_size - 1
        
        # Asegurar que el rango es válido
        if start >= file_size:
            raise HTTPException(
                status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                detail="Range not satisfiable"
            )
        
        end = min(end, file_size - 1)
        content_length = end - start + 1
        
        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
            "Content-Type": content_type,
            "Cache-Control": "no-cache",
        }
        
        return StreamingResponse(
            get_video_range(file_path, start, end),
            status_code=206,
            headers=headers,
            media_type=content_type
        )
    else:
        # Sin range header, enviar archivo completo
        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Content-Type": content_type,
        }
        
        return StreamingResponse(
            get_video_range(file_path, 0, file_size - 1),
            headers=headers,
            media_type=content_type
        )