from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional, List
from datetime import datetime
from app.config.database import get_db_connection
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# ============================================
# MODELOS PYDANTIC
# ============================================

class InscripcionCreate(BaseModel):
    id_alumno: int
    id_curso: int
    id_asignacion: int
    metodo_pago: str = 'efectivo'
    monto_pagado: Decimal
    observaciones: Optional[str] = None
    comprobante_numero: Optional[str] = None

class PagoCreate(BaseModel):
    id_inscripcion: int
    metodo_pago: str
    monto_pagado: Decimal
    comprobante_numero: Optional[str] = None
    observaciones: Optional[str] = None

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

# ============================================
# ENDPOINTS
# ============================================

@router.get("/inscripciones/cursos-asignados")
async def get_cursos_con_asignaciones():
    """
    Obtiene todos los cursos publicados con sus asignaciones activas
    Incluye información de profesores y horarios
    """
    try:
        query = """
            SELECT 
                c.id as curso_id,
                c.nombre as curso_nombre,
                c.descripcion as curso_descripcion,
                c.precio_real,
                c.precio_oferta,
                c.duracion_horas,
                c.numero_modulos,
                c.requisitos,
                c.imagen_url,
                cat.descripcion as categoria,
                COUNT(DISTINCT ic.id) as total_inscritos,
                apc.id as asignacion_id,
                apc.estado as asignacion_estado,
                CONCAT(u.nombres, ' ', u.apellidos) as profesor_nombre,
                u.imagen_perfil as profesor_imagen,
                GROUP_CONCAT(
                    DISTINCT CONCAT(hc.dia_semana, ' ', 
                    TIME_FORMAT(hc.hora_inicio, '%H:%i'), '-',
                    TIME_FORMAT(hc.hora_fin, '%H:%i'))
                    ORDER BY FIELD(hc.dia_semana, 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo')
                    SEPARATOR ', '
                ) as horarios
            FROM cursos c
            INNER JOIN categorias cat ON c.categoria_id = cat.id
            INNER JOIN asignaciones_profesor_curso apc ON c.id = apc.id_curso
            INNER JOIN usuarios u ON apc.id_profesor = u.id
            LEFT JOIN horarios_clase hc ON apc.id = hc.id_asignacion
            LEFT JOIN inscripciones_curso ic ON c.id = ic.id_curso AND ic.estado = 'activo'
            WHERE c.publicado = 1 AND apc.estado = 'activo'
            GROUP BY c.id, apc.id, u.id
            ORDER BY c.nombre, u.nombres
        """
        
        cursos = execute_query(query)
        
        if not cursos:
            return {
                'success': True,
                'data': [],
                'message': 'No hay cursos disponibles actualmente'
            }
        
        return {
            'success': True,
            'data': cursos,
            'message': f'{len(cursos)} cursos disponibles obtenidos exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener cursos disponibles: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Error al obtener cursos disponibles: {str(e)}"
        )


@router.get("/inscripciones/alumno/{alumno_id}")
async def get_inscripciones_alumno(alumno_id: int):
    """
    Obtiene todas las inscripciones de un alumno específico
    Incluye información de pagos y progreso
    """
    try:
        query = """
            SELECT 
                ic.id as inscripcion_id,
                ic.fecha_inscripcion,
                ic.estado as estado_inscripcion,
                ic.progreso_porcentaje,
                ic.estado_pago_general,
                ic.monto_total_pagado,
                ic.observaciones,
                c.id as curso_id,
                c.nombre as nombre_curso,
                c.descripcion as curso_descripcion,
                c.precio_real,
                c.precio_oferta,
                c.imagen_url,
                cat.descripcion as categoria,
                COALESCE(c.precio_oferta, c.precio_real) as precio_final,
                CONCAT(u.nombres, ' ', u.apellidos) as profesor_nombre,
                u.imagen_perfil as profesor_imagen,
                COUNT(DISTINCT p.id) as total_pagos,
                COALESCE(SUM(CASE WHEN p.estado_pago = 'pagado' THEN p.monto_pagado ELSE 0 END), 0) as total_pagado_confirmado,
                (COALESCE(c.precio_oferta, c.precio_real) - ic.monto_total_pagado) as saldo_pendiente
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            INNER JOIN asignaciones_profesor_curso apc ON ic.id_asignacion = apc.id
            INNER JOIN usuarios u ON apc.id_profesor = u.id
            LEFT JOIN pagos_inscripcion p ON ic.id = p.id_inscripcion
            WHERE ic.id_alumno = %s
            GROUP BY ic.id, c.id, u.id, cat.id
            ORDER BY ic.created_at DESC
        """
        
        inscripciones = execute_query(query, (alumno_id,))
        
        # Para cada inscripción, obtener el detalle de pagos
        for inscripcion in inscripciones:
            pagos_query = """
                SELECT 
                    id,
                    numero_pago,
                    metodo_pago,
                    monto_pagado,
                    estado_pago,
                    fecha_pago,
                    comprobante_numero,
                    observaciones
                FROM pagos_inscripcion
                WHERE id_inscripcion = %s
                ORDER BY fecha_pago DESC
            """
            inscripcion['pagos'] = execute_query(pagos_query, (inscripcion['inscripcion_id'],)) or []
        
        return {
            'success': True,
            'data': inscripciones or [],
            'message': f'{len(inscripciones) if inscripciones else 0} inscripciones encontradas'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener inscripciones del alumno: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Error al obtener inscripciones: {str(e)}"
        )


@router.post("/inscripciones")
async def inscribir_alumno(
    inscripcion: InscripcionCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    Inscribe un alumno en un curso y registra el pago inicial
    Valida que no esté duplicado y que la asignación sea válida
    """
    conn = None
    try:
        # 1. Verificar que el alumno existe y es estudiante
        alumno_query = """
            SELECT id, nombres, apellidos, rol_usuario_id 
            FROM usuarios 
            WHERE id = %s AND rol_usuario_id = 4
        """
        alumno = execute_query(alumno_query, (inscripcion.id_alumno,))
        
        if not alumno:
            raise HTTPException(
                status_code=404,
                detail="El alumno no existe o no tiene rol de estudiante"
            )
        
        # 2. Verificar que no esté inscrito en la misma asignación
        check_query = """
            SELECT id FROM inscripciones_curso 
            WHERE id_alumno = %s AND id_asignacion = %s AND estado = 'activo'
        """
        existing = execute_query(check_query, (inscripcion.id_alumno, inscripcion.id_asignacion))
        
        if existing:
            raise HTTPException(
                status_code=400, 
                detail="El alumno ya está inscrito en esta asignación del curso"
            )
        
        # 3. Verificar que la asignación existe, está activa y corresponde al curso
        asig_query = """
            SELECT 
                apc.id, 
                apc.id_curso,
                c.nombre as curso_nombre,
                c.precio_real, 
                c.precio_oferta,
                CONCAT(u.nombres, ' ', u.apellidos) as profesor_nombre
            FROM asignaciones_profesor_curso apc
            INNER JOIN cursos c ON apc.id_curso = c.id
            INNER JOIN usuarios u ON apc.id_profesor = u.id
            WHERE apc.id = %s AND apc.id_curso = %s AND apc.estado = 'activo'
        """
        asig_data = execute_query(asig_query, (inscripcion.id_asignacion, inscripcion.id_curso))
        
        if not asig_data:
            raise HTTPException(
                status_code=400, 
                detail="La asignación no existe, no está activa, o no corresponde al curso seleccionado"
            )
        
        asig_info = asig_data[0]
        precio_esperado = asig_info['precio_oferta'] or asig_info['precio_real']
        
        # 4. Validar monto pagado
        if inscripcion.monto_pagado <= 0:
            raise HTTPException(
                status_code=400,
                detail="El monto pagado debe ser mayor a 0"
            )
        
        if inscripcion.monto_pagado > float(precio_esperado):
            raise HTTPException(
                status_code=400,
                detail=f"El monto pagado (S/{inscripcion.monto_pagado}) excede el precio del curso (S/{precio_esperado})"
            )
        
        # 5. Iniciar transacción para crear inscripción y pago
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 5.1 Crear inscripción
        inscripcion_query = """
            INSERT INTO inscripciones_curso 
            (id_alumno, id_curso, id_asignacion, estado, observaciones, fecha_inscripcion)
            VALUES (%s, %s, %s, 'activo', %s, NOW())
        """
        cursor.execute(inscripcion_query, (
            inscripcion.id_alumno,
            inscripcion.id_curso,
            inscripcion.id_asignacion,
            inscripcion.observaciones
        ))
        inscripcion_id = cursor.lastrowid
        
        # 5.2 Registrar pago inicial
        pago_query = """
            INSERT INTO pagos_inscripcion 
            (id_inscripcion, numero_pago, metodo_pago, monto_pagado, estado_pago, 
             comprobante_numero, observaciones, procesado_por, fecha_pago)
            VALUES (%s, 1, %s, %s, 'pagado', %s, %s, %s, NOW())
        """
        cursor.execute(pago_query, (
            inscripcion_id,
            inscripcion.metodo_pago,
            inscripcion.monto_pagado,
            inscripcion.comprobante_numero,
            f"Pago inicial - Inscripción manual por administrador",
            current_user.get('id')
        ))
        pago_id = cursor.lastrowid
        
        # 5.3 Confirmar transacción
        conn.commit()
        
        # 6. Calcular estado del pago
        estado_pago = 'pagado' if float(inscripcion.monto_pagado) >= float(precio_esperado) else 'pago_parcial'
        
        logger.info(f"Inscripción exitosa - ID: {inscripcion_id}, Alumno: {alumno[0]['nombres']}, Curso: {asig_info['curso_nombre']}")
        
        return {
            'success': True,
            'message': 'Inscripción y pago registrados exitosamente',
            'data': {
                'inscripcion_id': inscripcion_id,
                'pago_id': pago_id,
                'alumno': f"{alumno[0]['nombres']} {alumno[0]['apellidos']}",
                'curso': asig_info['curso_nombre'],
                'profesor': asig_info['profesor_nombre'],
                'monto_pagado': float(inscripcion.monto_pagado),
                'precio_curso': float(precio_esperado),
                'saldo_pendiente': float(precio_esperado) - float(inscripcion.monto_pagado),
                'estado_pago': estado_pago,
                'metodo_pago': inscripcion.metodo_pago
            }
        }
        
    except HTTPException:
        if conn:
            conn.rollback()
        raise
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error al inscribir alumno: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Error al procesar la inscripción: {str(e)}"
        )
    finally:
        if conn:
            cursor.close()
            conn.close()


@router.post("/inscripciones/{inscripcion_id}/pagos")
async def agregar_pago(
    inscripcion_id: int,
    pago: PagoCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    Agrega un pago adicional a una inscripción existente
    Útil para pagos en cuotas
    """
    conn = None
    try:
        # Verificar que la inscripción existe
        insc_query = """
            SELECT ic.*, c.precio_real, c.precio_oferta
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            WHERE ic.id = %s
        """
        inscripcion_data = execute_query(insc_query, (inscripcion_id,))
        
        if not inscripcion_data:
            raise HTTPException(status_code=404, detail="Inscripción no encontrada")
        
        insc = inscripcion_data[0]
        precio_total = insc['precio_oferta'] or insc['precio_real']
        
        # Validar monto
        if pago.monto_pagado <= 0:
            raise HTTPException(status_code=400, detail="El monto debe ser mayor a 0")
        
        # Obtener número de pago siguiente
        ultimo_pago_query = """
            SELECT MAX(numero_pago) as ultimo FROM pagos_inscripcion 
            WHERE id_inscripcion = %s
        """
        ultimo = execute_query(ultimo_pago_query, (inscripcion_id,))
        numero_pago = (ultimo[0]['ultimo'] or 0) + 1
        
        # Insertar pago
        conn = get_db_connection()
        cursor = conn.cursor()
        
        pago_query = """
            INSERT INTO pagos_inscripcion 
            (id_inscripcion, numero_pago, metodo_pago, monto_pagado, estado_pago,
             comprobante_numero, observaciones, procesado_por, fecha_pago)
            VALUES (%s, %s, %s, %s, 'pagado', %s, %s, %s, NOW())
        """
        cursor.execute(pago_query, (
            inscripcion_id,
            numero_pago,
            pago.metodo_pago,
            pago.monto_pagado,
            pago.comprobante_numero,
            pago.observaciones,
            current_user.get('id')
        ))
        
        conn.commit()
        
        return {
            'success': True,
            'message': f'Pago #{numero_pago} registrado exitosamente',
            'data': {
                'pago_id': cursor.lastrowid,
                'numero_pago': numero_pago,
                'monto_pagado': float(pago.monto_pagado)
            }
        }
        
    except HTTPException:
        if conn:
            conn.rollback()
        raise
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error al agregar pago: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            cursor.close()
            conn.close()


@router.get("/inscripciones/{inscripcion_id}/pagos")
async def get_pagos_inscripcion(inscripcion_id: int):
    """
    Obtiene el historial completo de pagos de una inscripción
    """
    try:
        query = """
            SELECT 
                p.id,
                p.numero_pago,
                p.metodo_pago,
                p.monto_pagado,
                p.estado_pago,
                p.fecha_pago,
                p.comprobante_numero,
                p.comprobante_url,
                p.observaciones,
                CONCAT(u.nombres, ' ', u.apellidos) as procesado_por_nombre
            FROM pagos_inscripcion p
            LEFT JOIN usuarios u ON p.procesado_por = u.id
            WHERE p.id_inscripcion = %s
            ORDER BY p.numero_pago ASC
        """
        
        pagos = execute_query(query, (inscripcion_id,))
        
        # Calcular totales
        total_pagado = sum(float(p['monto_pagado']) for p in pagos if p['estado_pago'] == 'pagado')
        
        return {
            'success': True,
            'data': {
                'pagos': pagos or [],
                'total_pagos': len(pagos) if pagos else 0,
                'total_pagado': total_pagado
            },
            'message': 'Historial de pagos obtenido exitosamente'
        }
        
    except Exception as e:
        logger.error(f"Error al obtener pagos: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/inscripciones/{inscripcion_id}")
async def get_inscripcion_detalle(inscripcion_id: int):
    """
    Obtiene el detalle completo de una inscripción específica
    """
    try:
        query = """
            SELECT 
                ic.*,
                c.nombre as curso_nombre,
                c.precio_real,
                c.precio_oferta,
                CONCAT(u_alumno.nombres, ' ', u_alumno.apellidos) as alumno_nombre,
                u_alumno.correo_electronico as alumno_email,
                CONCAT(u_prof.nombres, ' ', u_prof.apellidos) as profesor_nombre
            FROM inscripciones_curso ic
            INNER JOIN cursos c ON ic.id_curso = c.id
            INNER JOIN usuarios u_alumno ON ic.id_alumno = u_alumno.id
            INNER JOIN asignaciones_profesor_curso apc ON ic.id_asignacion = apc.id
            INNER JOIN usuarios u_prof ON apc.id_profesor = u_prof.id
            WHERE ic.id = %s
        """
        
        result = execute_query(query, (inscripcion_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Inscripción no encontrada")
        
        return {
            'success': True,
            'data': result[0],
            'message': 'Detalle de inscripción obtenido'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener detalle de inscripción: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/inscripciones/{inscripcion_id}")
async def cancelar_inscripcion(
    inscripcion_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Cancela una inscripción (cambia estado a 'inactivo')
    No elimina físicamente el registro para mantener historial
    """
    try:
        # Verificar que existe
        check = execute_query("SELECT id FROM inscripciones_curso WHERE id = %s", (inscripcion_id,))
        
        if not check:
            raise HTTPException(status_code=404, detail="Inscripción no encontrada")
        
        # Actualizar estado
        update_query = """
            UPDATE inscripciones_curso 
            SET estado = 'inactivo',
                updated_at = NOW()
            WHERE id = %s
        """
        execute_query(update_query, (inscripcion_id,))
        
        return {
            'success': True,
            'message': 'Inscripción cancelada exitosamente'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al cancelar inscripción: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))