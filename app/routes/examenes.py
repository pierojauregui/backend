from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from app.config.database import execute_query
from app.security import get_current_user
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)
router = APIRouter()

# Modelos Pydantic
class ExamenCreate(BaseModel):
    id_curso: int
    id_modulo: Optional[int] = None
    id_profesor: int
    id_asignacion: int
    titulo: str
    descripcion: Optional[str] = None
    tipo_examen: str
    fecha_inicio: str
    fecha_fin: str
    duracion_minutos: int
    intentos_permitidos: int = 1
    nota_minima_aprobacion: float = 11.00
    mostrar_respuestas: bool = False
    aleatorizar_preguntas: bool = True

class PreguntaCreate(BaseModel):
    id_examen: int
    tipo_pregunta: str
    pregunta: str
    opciones: Optional[str] = None
    respuesta_correcta: str
    retroalimentacion: Optional[str] = None  # ✅ NUEVO CAMPO
    puntos: float
    orden: int

class PreguntaUpdate(BaseModel):
    id_examen: int
    tipo_pregunta: str
    pregunta: str
    opciones: Optional[str] = None
    respuesta_correcta: str
    retroalimentacion: Optional[str] = None  # ✅ NUEVO CAMPO
    puntos: float

# ============================================
# ENDPOINTS PARA ALUMNOS (SOLO PUBLICADOS)
# ============================================

@router.get("/examenes/asignacion/{asignacion_id}")
async def get_examenes_asignacion_alumno(asignacion_id: int):
    """
    ✅ PARA ALUMNOS: Obtiene solo exámenes PUBLICADOS de una asignación
    Los alumnos NO deben ver exámenes en borrador
    """
    try:
        query = """
            SELECT 
                e.id,
                e.titulo,
                e.descripcion,
                e.tipo_examen,
                e.fecha_inicio,
                e.fecha_fin,
                e.duracion_minutos,
                e.intentos_permitidos,
                e.nota_minima_aprobacion,
                e.estado,
                e.mostrar_respuestas,
                e.aleatorizar_preguntas,
                m.titulo as modulo_titulo,
                m.numero_modulo,
                COUNT(DISTINCT pe.id) as total_preguntas
            FROM examenes e
            LEFT JOIN modulos_curso m ON e.id_modulo = m.id
            LEFT JOIN preguntas_examen pe ON e.id = pe.id_examen
            WHERE e.id_asignacion = %s 
              AND e.estado = 'publicado'
            GROUP BY e.id
            ORDER BY e.fecha_inicio DESC
        """
        
        result = execute_query(query, (asignacion_id,))
        
        logger.info(f"Exámenes publicados encontrados para asignación {asignacion_id}: {len(result) if result else 0}")
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Exámenes obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener exámenes para alumnos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/examenes/profesor/asignacion/{asignacion_id}")
async def get_examenes_profesor(
    asignacion_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    ✅ PARA PROFESORES: Obtiene TODOS los exámenes (incluyendo borradores)
    """
    try:
        verificar_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id = %s AND id_profesor = %s AND estado = 'activo'
        """
        
        asignacion = execute_query(verificar_query, (asignacion_id, current_user['id']))
        
        if not asignacion:
            raise HTTPException(
                status_code=403, 
                detail="No tienes permisos para ver los exámenes de esta asignación"
            )
        
        query = """
            SELECT 
                e.*,
                m.titulo as modulo_titulo,
                m.numero_modulo,
                COUNT(DISTINCT pe.id) as total_preguntas,
                COUNT(DISTINCT ce.id_alumno) as alumnos_completados
            FROM examenes e
            LEFT JOIN modulos_curso m ON e.id_modulo = m.id
            LEFT JOIN preguntas_examen pe ON e.id = pe.id_examen
            LEFT JOIN calificaciones_examen ce ON e.id = ce.id_examen
            WHERE e.id_asignacion = %s
            GROUP BY e.id
            ORDER BY e.fecha_inicio DESC
        """
        
        result = execute_query(query, (asignacion_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Exámenes del profesor obtenidos exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener exámenes del profesor: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para editar un examen
@router.put("/examenes/{examen_id}")
async def update_examen(examen_id: int, examen_data: dict):
    """Actualiza un examen existente"""
    try:
        check_query = "SELECT id FROM examenes WHERE id = %s"
        existing = execute_query(check_query, (examen_id,))
        
        if not existing:
            raise HTTPException(status_code=404, detail="Examen no encontrado")
        
        update_fields = []
        update_values = []
        
        allowed_fields = [
            'titulo', 'descripcion', 'id_modulo', 'tipo_examen', 
            'fecha_inicio', 'fecha_fin', 'duracion_minutos', 
            'intentos_permitidos', 'nota_minima_aprobacion', 
            'mostrar_respuestas', 'aleatorizar_preguntas'
        ]
        
        for field in allowed_fields:
            if field in examen_data:
                update_fields.append(f"{field} = %s")
                update_values.append(examen_data[field])
        
        if not update_fields:
            raise HTTPException(status_code=400, detail="No hay campos para actualizar")
        
        update_values.append(examen_id)
        
        update_query = f"""
            UPDATE examenes 
            SET {', '.join(update_fields)}
            WHERE id = %s
        """
        
        execute_query(update_query, tuple(update_values))
        
        return {
            'success': True,
            'message': 'Examen actualizado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar examen: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Endpoint para publicar un examen
@router.put("/examenes/{examen_id}/publicar")
async def publicar_examen(examen_id: int):
    """Publica un examen cambiando su estado de 'borrador' a 'publicado'"""
    try:
        check_query = """
            SELECT id, estado FROM examenes 
            WHERE id = %s
        """
        examen = execute_query(check_query, (examen_id,))
        
        if not examen:
            raise HTTPException(status_code=404, detail="Examen no encontrado")
        
        if examen[0]['estado'] != 'borrador':
            raise HTTPException(status_code=400, detail="Solo se pueden publicar exámenes en estado borrador")
        
        preguntas_query = "SELECT COUNT(*) as total FROM preguntas_examen WHERE id_examen = %s"
        preguntas_count = execute_query(preguntas_query, (examen_id,))
        
        if preguntas_count[0]['total'] == 0:
            raise HTTPException(status_code=400, detail="No se puede publicar un examen sin preguntas")
        
        update_query = """
            UPDATE examenes 
            SET estado = 'publicado'
            WHERE id = %s
        """
        
        execute_query(update_query, (examen_id,))
        
        return {
            'success': True,
            'message': 'Examen publicado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al publicar examen: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Iniciar examen - ⚠️ AQUÍ ESTÁ LA CORRECCIÓN
@router.post("/examenes/{examen_id}/iniciar")
async def iniciar_examen(
    examen_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Inicia un examen para un alumno"""
    try:
        # ✅ SOLUCIÓN FINAL: Eliminar DATE_FORMAT para evitar conflicto con placeholders
        examen_query = """
            SELECT e.*, 
                   ic.id_alumno
            FROM examenes e
            INNER JOIN inscripciones_curso ic ON e.id_asignacion = ic.id_asignacion
            WHERE e.id = %s AND ic.id_alumno = %s AND ic.estado = 'activo' AND e.estado = 'publicado'
        """
        
        logger.info(f"🔍 current_user completo: {current_user}")
        logger.info(f"🔍 examen_id: {examen_id}, tipo: {type(examen_id)}")
        logger.info(f"🔍 user_id: {current_user.get('id')}, tipo: {type(current_user.get('id'))}")
        
        try:
            logger.info(f"🔍 Ejecutando query de examen...")
            examen = execute_query(examen_query, (examen_id, current_user.get('id')))
            logger.info(f"✅ Query de examen exitosa. Resultados: {len(examen) if examen else 0}")
        except Exception as e:
            logger.error(f"❌ Error en query de examen: {str(e)}")
            logger.error(f"❌ Query: {examen_query}")
            logger.error(f"❌ Params: ({examen_id}, {current_user.get('id')})")
            raise
        
        if not examen:
            raise HTTPException(status_code=404, detail="Examen no encontrado o no tienes acceso")
        
        examen_data = examen[0]
        
        # Formatear fechas en Python en lugar de SQL
        fecha_inicio_formatted = examen_data['fecha_inicio'].strftime('%Y-%m-%d %H:%M:%S')
        fecha_fin_formatted = examen_data['fecha_fin'].strftime('%Y-%m-%d %H:%M:%S')
        
        # Verificar fechas límite
        now = datetime.now()
        fecha_inicio = examen_data['fecha_inicio']
        fecha_fin = examen_data['fecha_fin']
        
        if now < fecha_inicio:
            raise HTTPException(
                status_code=400, 
                detail=f"El examen aún no está disponible. Inicia el {fecha_inicio_formatted}"
            )
        
        if now > fecha_fin:
            raise HTTPException(
                status_code=400, 
                detail=f"El examen ya ha finalizado. Terminó el {fecha_fin_formatted}"
            )
        
        # Verificar intentos previos
        try:
            intentos_query = """
                SELECT COUNT(*) as intentos_realizados
                FROM calificaciones_examen
                WHERE id_examen = %s AND id_alumno = %s
            """
            
            logger.info(f"🔍 Verificando intentos previos...")
            logger.info(f"🔍 Params intentos: ({examen_id}, {current_user.get('id')})")
            intentos_result = execute_query(intentos_query, (examen_id, current_user.get('id')))
            intentos_realizados = intentos_result[0]['intentos_realizados'] if intentos_result else 0
            logger.info(f"✅ Intentos realizados: {intentos_realizados}")
        except Exception as e:
            logger.error(f"❌ Error en query de intentos: {str(e)}")
            raise
        
        if intentos_realizados >= examen_data['intentos_permitidos']:
            raise HTTPException(
                status_code=400, 
                detail=f"Ya has agotado todos los intentos permitidos ({examen_data['intentos_permitidos']})"
            )
        
        # Verificar si ya hay un intento en progreso
        try:
            intento_activo_query = """
                SELECT id FROM calificaciones_examen
                WHERE id_examen = %s AND id_alumno = %s AND fecha_fin IS NULL
                ORDER BY intento_numero DESC
                LIMIT 1
            """
            
            logger.info(f"🔍 Verificando intento activo...")
            intento_activo = execute_query(intento_activo_query, (examen_id, current_user.get('id')))
            logger.info(f"✅ Intento activo encontrado: {bool(intento_activo)}")
        except Exception as e:
            logger.error(f"❌ Error en query de intento activo: {str(e)}")
            raise
        
        if intento_activo:
            return {
                'success': True,
                'data': {
                    'intento_id': intento_activo[0]['id'],
                    'mensaje': 'Ya tienes un intento en progreso',
                    'examen': examen_data,
                    'tiempo_restante_minutos': examen_data['duracion_minutos']
                }
            }
        
        # Crear nuevo intento
        nuevo_intento = intentos_realizados + 1
        fecha_inicio_str = now.strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            insert_query = """
                INSERT INTO calificaciones_examen 
                (id_examen, id_alumno, intento_numero, nota_obtenida, puntos_totales, 
                 puntos_obtenidos, porcentaje, aprobado, fecha_inicio)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            params = (
                examen_id,
                current_user.get('id'),
                nuevo_intento,
                0.00,
                0.00,
                0.00,
                0.00,
                0,
                fecha_inicio_str
            )
            
            logger.info(f"✅ Creando nuevo intento: {nuevo_intento}")
            logger.info(f"🔍 INSERT params count: {len(params)}")
            logger.info(f"🔍 INSERT params: {params}")
            logger.info(f"🔍 INSERT query placeholders: {insert_query.count('%s')}")
            
            execute_query(insert_query, params)
            logger.info(f"✅ Intento creado exitosamente")
        except Exception as e:
            logger.error(f"❌ Error en INSERT de intento: {str(e)}")
            logger.error(f"❌ Params: {params}")
            raise
        
        # Obtener el ID del intento creado
        try:
            intento_id_query = """
                SELECT id FROM calificaciones_examen
                WHERE id_examen = %s AND id_alumno = %s AND intento_numero = %s
            """
            
            logger.info(f"🔍 Obteniendo ID del intento creado...")
            intento_result = execute_query(intento_id_query, (examen_id, current_user.get('id'), nuevo_intento))
            intento_id = intento_result[0]['id'] if intento_result else None
            logger.info(f"✅ Intento ID obtenido: {intento_id}")
        except Exception as e:
            logger.error(f"❌ Error obteniendo ID de intento: {str(e)}")
            raise
        
        return {
            'success': True,
            'data': {
                'intento_id': intento_id,
                'intento_numero': nuevo_intento,
                'mensaje': 'Examen iniciado exitosamente',
                'examen': examen_data,
                'tiempo_limite_minutos': examen_data['duracion_minutos'],
                'fecha_limite': fecha_fin_formatted
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error al iniciar examen: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear pregunta para un examen
@router.post("/preguntas")
async def create_pregunta(
    pregunta: PreguntaCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea una nueva pregunta para un examen"""
    try:
        check_query = """
            SELECT e.id FROM examenes e
            INNER JOIN asignaciones_profesor_curso apc ON e.id_asignacion = apc.id
            WHERE e.id = %s AND apc.id_profesor = %s AND apc.estado = 'activo'
        """
        examen = execute_query(check_query, (pregunta.id_examen, current_user['id']))
        
        if not examen:
            raise HTTPException(status_code=403, detail="No tienes permisos para agregar preguntas a este examen")
        
        query = """
            INSERT INTO preguntas_examen 
            (id_examen, tipo_pregunta, pregunta, opciones, respuesta_correcta, retroalimentacion, puntos, orden)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        execute_query(query, (
            pregunta.id_examen,
            pregunta.tipo_pregunta,
            pregunta.pregunta,
            pregunta.opciones,
            pregunta.respuesta_correcta,
            pregunta.retroalimentacion,
            pregunta.puntos,
            pregunta.orden
        ))
        
        return {
            'success': True,
            'message': 'Pregunta creada exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al crear pregunta: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener preguntas de un examen
@router.get("/examenes/{examen_id}/preguntas")
async def get_preguntas_examen(examen_id: int):
    """Obtiene las preguntas de un examen específico"""
    try:
        query = """
            SELECT 
                pe.*
            FROM preguntas_examen pe
            WHERE pe.id_examen = %s
            ORDER BY pe.orden ASC
        """
        
        result = execute_query(query, (examen_id,))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Preguntas obtenidas exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener preguntas: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Eliminar pregunta
@router.delete("/preguntas/{pregunta_id}")
async def delete_pregunta(
    pregunta_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Elimina una pregunta de un examen"""
    try:
        check_query = """
            SELECT pe.id FROM preguntas_examen pe
            INNER JOIN examenes e ON pe.id_examen = e.id
            INNER JOIN asignaciones_profesor_curso apc ON e.id_asignacion = apc.id
            WHERE pe.id = %s AND apc.id_profesor = %s AND apc.estado = 'activo'
        """
        pregunta = execute_query(check_query, (pregunta_id, current_user['id']))
        
        if not pregunta:
            raise HTTPException(status_code=403, detail="No tienes permisos para eliminar esta pregunta")
        
        query = "DELETE FROM preguntas_examen WHERE id = %s"
        execute_query(query, (pregunta_id,))
        
        return {
            'success': True,
            'message': 'Pregunta eliminada exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar pregunta: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Actualizar pregunta
@router.put("/preguntas/{pregunta_id}")
async def update_pregunta(
    pregunta_id: int,
    pregunta_data: PreguntaUpdate,  # ✅ Cambiar a PreguntaUpdate
    current_user: dict = Depends(get_current_user)
):
    """Actualiza una pregunta de un examen"""
    try:
        check_query = """
            SELECT pe.id FROM preguntas_examen pe
            INNER JOIN examenes e ON pe.id_examen = e.id
            INNER JOIN asignaciones_profesor_curso apc ON e.id_asignacion = apc.id
            WHERE pe.id = %s AND apc.id_profesor = %s AND apc.estado = 'activo'
        """
        pregunta = execute_query(check_query, (pregunta_id, current_user['id']))
        
        if not pregunta:
            raise HTTPException(status_code=403, detail="No tienes permisos para actualizar esta pregunta")
        
        query = """
            UPDATE preguntas_examen 
            SET tipo_pregunta = %s, pregunta = %s, opciones = %s, 
                respuesta_correcta = %s, retroalimentacion = %s, puntos = %s
            WHERE id = %s
        """
        
        execute_query(query, (
            pregunta_data.tipo_pregunta,
            pregunta_data.pregunta,
            pregunta_data.opciones,
            pregunta_data.respuesta_correcta,
            pregunta_data.retroalimentacion,
            pregunta_data.puntos,
            pregunta_id
        ))
        
        return {
            'success': True,
            'message': 'Pregunta actualizada exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar pregunta: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Crear examen vinculado a asignación
@router.post("/examenes")
async def create_examen(
    examen: ExamenCreate,
    current_user: dict = Depends(get_current_user)
):
    """Crea un nuevo examen vinculado a una asignación específica"""
    try:
        check_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id = %s AND id_profesor = %s AND estado = 'activo'
        """
        asignacion = execute_query(check_query, (examen.id_asignacion, examen.id_profesor))
        
        if not asignacion:
            raise HTTPException(status_code=403, detail="No tienes permisos para crear exámenes en esta asignación")
        
        query = """
            INSERT INTO examenes 
            (id_curso, id_modulo, id_profesor, id_asignacion, titulo, descripcion, 
             tipo_examen, fecha_inicio, fecha_fin, duracion_minutos, 
             intentos_permitidos, nota_minima_aprobacion, mostrar_respuestas, 
             aleatorizar_preguntas, estado)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'borrador')
        """
        
        execute_query(query, (
            examen.id_curso,
            examen.id_modulo,
            examen.id_profesor,
            examen.id_asignacion,
            examen.titulo,
            examen.descripcion,
            examen.tipo_examen,
            examen.fecha_inicio,
            examen.fecha_fin,
            examen.duracion_minutos,
            examen.intentos_permitidos,
            examen.nota_minima_aprobacion,
            examen.mostrar_respuestas,
            examen.aleatorizar_preguntas
        ))
        
        return {
            'success': True,
            'message': 'Examen creado exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al crear examen: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener intentos de un alumno en un examen específico
@router.get("/examenes/{examen_id}/intentos/{alumno_id}")
async def get_intentos_alumno(
    examen_id: int,
    alumno_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Obtiene todos los intentos de un alumno en un examen específico"""
    try:
        query = """
            SELECT 
                id,
                intento_numero,
                nota_obtenida,
                puntos_totales,
                puntos_obtenidos,
                porcentaje,
                aprobado,
                fecha_inicio,
                fecha_fin,
                tiempo_total_minutos
            FROM calificaciones_examen
            WHERE id_examen = %s AND id_alumno = %s
            ORDER BY intento_numero DESC
        """
        
        intentos = execute_query(query, (examen_id, alumno_id))
        
        return {
            'success': True,
            'data': intentos or [],
            'message': 'Intentos obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener intentos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Enviar examen con respuestas
@router.post("/examenes/{examen_id}/enviar")
async def enviar_examen(
    examen_id: int,
    respuestas_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Recibe las respuestas del examen, calcula la nota y finaliza el intento
    """
    try:
        logger.info(f"📝 Alumno {current_user.get('id')} enviando examen {examen_id}")
        logger.info(f"📝 Respuestas recibidas: {respuestas_data}")
        
        # 1. Verificar que existe un intento activo
        intento_query = """
            SELECT id, intento_numero, fecha_inicio 
            FROM calificaciones_examen
            WHERE id_examen = %s AND id_alumno = %s AND fecha_fin IS NULL
            ORDER BY intento_numero DESC
            LIMIT 1
        """
        
        intento = execute_query(intento_query, (examen_id, current_user.get('id')))
        
        if not intento:
            raise HTTPException(
                status_code=404, 
                detail="No tienes un intento activo para este examen"
            )
        
        intento_data = intento[0]
        intento_id = intento_data['id']
        intento_numero = intento_data['intento_numero']
        
        logger.info(f"✅ Intento activo encontrado: {intento_id}")
        
      # 2. Obtener todas las preguntas del examen con sus respuestas correctas
        preguntas_query = """
            SELECT id, tipo_pregunta, respuesta_correcta, puntos
            FROM preguntas_examen
            WHERE id_examen = %s
        """
        
        preguntas = execute_query(preguntas_query, (examen_id,))
        
        if not preguntas:
            raise HTTPException(status_code=404, detail="No se encontraron preguntas para este examen")
        
        logger.info(f"📋 Preguntas del examen: {len(preguntas)}")
        
        # 3. Procesar cada respuesta y calcular puntos
        # ✅ CAMBIO AQUÍ - Línea 1
        puntos_totales = float(sum(float(p['puntos']) for p in preguntas))
        # ✅ CAMBIO AQUÍ - Línea 2
        puntos_obtenidos = 0.0
        respuestas_procesadas = []
        
        # Extraer respuestas del formato recibido
        respuestas_alumno = respuestas_data.get('respuestas', [])
        respuestas_dict = {r['id_pregunta']: r['respuesta_alumno'] for r in respuestas_alumno}
        
        logger.info(f"🔍 Respuestas dict: {respuestas_dict}")
        
        for pregunta in preguntas:
            pregunta_id = pregunta['id']
            tipo_pregunta = pregunta['tipo_pregunta']
            respuesta_correcta = str(pregunta['respuesta_correcta']).strip()
            # ✅ CAMBIO AQUÍ - Línea 3 (esta ya estaba correcta, pero asegúrate)
            puntos_pregunta = float(pregunta['puntos'])
            
            # Obtener respuesta del alumno
            respuesta_alumno = str(respuestas_dict.get(pregunta_id, '')).strip()
            
            # Calcular si es correcta según el tipo
            es_correcta = False
            puntos_pregunta_obtenidos = 0
            
            if tipo_pregunta == 'multiple':
                # Para múltiple choice, comparar índices
                es_correcta = respuesta_alumno == respuesta_correcta
                puntos_pregunta_obtenidos = puntos_pregunta if es_correcta else 0
                
            elif tipo_pregunta == 'verdadero_falso':
                # Para verdadero/falso
                es_correcta = respuesta_alumno.lower() == respuesta_correcta.lower()
                puntos_pregunta_obtenidos = puntos_pregunta if es_correcta else 0
                
            elif tipo_pregunta in ['respuesta_corta', 'ensayo']:
                # Para preguntas abiertas, requiere revisión manual
                es_correcta = None  # Pendiente de revisión
                puntos_pregunta_obtenidos = None  # Se calificará manualmente
            
            # Solo sumar puntos si no requiere revisión manual
            if puntos_pregunta_obtenidos is not None:
                puntos_obtenidos += puntos_pregunta_obtenidos
            
            # Guardar respuesta en BD
            insert_respuesta_query = """
                INSERT INTO respuestas_examen 
                (id_examen, id_pregunta, id_alumno, respuesta, puntos_obtenidos, 
                 es_correcta, intento_numero, fecha_respuesta)
                VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                ON DUPLICATE KEY UPDATE
                    respuesta = VALUES(respuesta),
                    puntos_obtenidos = VALUES(puntos_obtenidos),
                    es_correcta = VALUES(es_correcta),
                    fecha_respuesta = NOW()
            """
            
            execute_query(insert_respuesta_query, (
                examen_id,
                pregunta_id,
                current_user.get('id'),
                respuesta_alumno,
                puntos_pregunta_obtenidos,
                es_correcta,
                intento_numero
            ))
            
            respuestas_procesadas.append({
                'pregunta_id': pregunta_id,
                'respuesta': respuesta_alumno,
                'es_correcta': es_correcta,
                'puntos': puntos_pregunta_obtenidos
            })
        
        logger.info(f"✅ Respuestas procesadas: {len(respuestas_procesadas)}")
        logger.info(f"📊 Puntos: {puntos_obtenidos}/{puntos_totales}")
        
        # 4. Calcular porcentaje y nota sobre 20
        porcentaje = (puntos_obtenidos / puntos_totales * 100) if puntos_totales > 0 else 0
        nota_sobre_20 = (puntos_obtenidos / puntos_totales * 20) if puntos_totales > 0 else 0
        aprobado = nota_sobre_20 >= 11
        
        # 5. Calcular tiempo total
        now = datetime.now()
        fecha_inicio = intento_data['fecha_inicio']
        tiempo_total_minutos = int((now - fecha_inicio).total_seconds() / 60)
        
        # 6. Actualizar calificación final
        update_calificacion_query = """
            UPDATE calificaciones_examen
            SET 
                nota_obtenida = %s,
                puntos_totales = %s,
                puntos_obtenidos = %s,
                porcentaje = %s,
                aprobado = %s,
                fecha_fin = %s,
                tiempo_total_minutos = %s
            WHERE id = %s
        """
        
        execute_query(update_calificacion_query, (
            nota_sobre_20,
            puntos_totales,
            puntos_obtenidos,
            porcentaje,
            aprobado,
            now.strftime('%Y-%m-%d %H:%M:%S'),
            tiempo_total_minutos,
            intento_id
        ))
        
        logger.info(f"✅ Examen finalizado - Nota: {nota_sobre_20:.2f}/20")
        
        return {
            'success': True,
            'data': {
                'nota': round(nota_sobre_20, 2),
                'puntos_obtenidos': puntos_obtenidos,
                'puntos_totales': puntos_totales,
                'porcentaje': round(porcentaje, 2),
                'aprobado': aprobado,
                'tiempo_total_minutos': tiempo_total_minutos,
                'respuestas': respuestas_procesadas
            },
            'message': f'Examen enviado exitosamente. Nota: {round(nota_sobre_20, 2)}/20'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error al enviar examen: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener respuestas de un intento específico
@router.get("/intentos/{intento_id}/respuestas")
async def get_respuestas_intento(
    intento_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Obtiene las respuestas de un intento específico para revisión"""
    try:
        # Obtener información del intento
        intento_query = """
            SELECT 
                ce.*,
                e.titulo as examen_titulo,
                e.mostrar_respuestas
            FROM calificaciones_examen ce
            INNER JOIN examenes e ON ce.id_examen = e.id
            WHERE ce.id = %s
        """
        
        intento = execute_query(intento_query, (intento_id,))
        
        if not intento:
            raise HTTPException(status_code=404, detail="Intento no encontrado")
        
        intento_data = intento[0]
        
        # Verificar que el usuario puede acceder a este intento
        if current_user['rol_usuario_id'] == 2 and current_user['id'] != intento_data['id_alumno']:
            raise HTTPException(status_code=403, detail="No tienes permiso para ver este intento")
        
        # Obtener las respuestas del intento usando la relación correcta
        respuestas_query = """
            SELECT 
                re.id,
                re.id_pregunta,
                re.respuesta,
                re.es_correcta,
                re.puntos_obtenidos,
                pe.pregunta,
                pe.opciones,
                pe.respuesta_correcta,
                pe.retroalimentacion,
                pe.puntos as puntos_totales,
                pe.tipo_pregunta
            FROM respuestas_examen re
            INNER JOIN preguntas_examen pe ON re.id_pregunta = pe.id
            WHERE re.id_examen = %s 
                AND re.id_alumno = %s 
                AND re.intento_numero = %s
            ORDER BY pe.orden ASC
        """
        
        respuestas = execute_query(respuestas_query, (
            intento_data['id_examen'], 
            intento_data['id_alumno'], 
            intento_data['intento_numero']
        ))
        
        return {
            'success': True,
            'data': {
                'intento': intento_data,
                'respuestas': respuestas or []
            },
            'message': 'Respuestas del intento obtenidas exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener respuestas del intento: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Obtener exámenes del profesor para un curso específico
@router.get("/examenes/profesor/{profesor_id}/curso/{curso_id}")
async def get_examenes_profesor_curso(profesor_id: int, curso_id: int):
    """Obtiene los exámenes creados por un profesor para su asignación en un curso específico"""
    try:
        asig_query = """
            SELECT id FROM asignaciones_profesor_curso 
            WHERE id_profesor = %s AND id_curso = %s AND estado = 'activo'
        """
        asignacion = execute_query(asig_query, (profesor_id, curso_id))
        
        if not asignacion:
            return {
                'success': True,
                'data': [],
                'message': 'No tienes asignación activa en este curso'
            }
        
        query = """
            SELECT 
                e.*,
                m.titulo as modulo_titulo,
                m.numero_modulo,
                COUNT(DISTINCT pe.id) as total_preguntas,
                COUNT(DISTINCT ce.id_alumno) as alumnos_completados
            FROM examenes e
            LEFT JOIN modulos_curso m ON e.id_modulo = m.id
            LEFT JOIN preguntas_examen pe ON e.id = pe.id_examen
            LEFT JOIN calificaciones_examen ce ON e.id = ce.id_examen
            WHERE e.id_asignacion = %s
            GROUP BY e.id
            ORDER BY e.fecha_inicio DESC
        """
        
        result = execute_query(query, (asignacion[0]['id'],))
        
        return {
            'success': True,
            'data': result or [],
            'message': 'Exámenes obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener exámenes: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))