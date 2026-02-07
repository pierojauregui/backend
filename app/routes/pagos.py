from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List
from datetime import datetime, timedelta
from app.config.database import execute_query
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Obtener todos los pagos con filtros
@router.get("/pagos")
async def get_pagos(
    estado: Optional[str] = Query(None),
    metodo: Optional[str] = Query(None),
    fecha_inicio: Optional[str] = Query(None),
    fecha_fin: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Obtiene la lista de pagos con filtros opcionales
    """
    try:
        # ✅ Query corregida para incluir TODOS los campos necesarios
        base_query = """
        SELECT 
            pi.id,
            pi.numero_pago,
            pi.metodo_pago,
            pi.monto_pagado,
            pi.estado_pago,
            pi.fecha_pago,
            pi.comprobante_numero,
            pi.comprobante_url,
            pi.observaciones,
            CONCAT(u.nombres, ' ', u.apellidos) as alumno_nombre,
            u.correo_electronico as alumno_email,
            u.dni as alumno_dni,
            c.id as curso_id,
            c.nombre as curso_nombre,
            c.precio_oferta as curso_precio,
            ic.fecha_inscripcion,
            ic.id as inscripcion_id,
            pi.comprobante_numero as codigo_transaccion
        FROM pagos_inscripcion pi
        INNER JOIN inscripciones_curso ic ON pi.id_inscripcion = ic.id
        INNER JOIN usuarios u ON ic.id_alumno = u.id
        INNER JOIN cursos c ON ic.id_curso = c.id
        WHERE 1=1
        """
        
        params = []
        
        # Aplicar filtros
        if estado and estado != 'todos':
            base_query += " AND pi.estado_pago = %s"
            params.append(estado)
            
        if metodo and metodo != 'todos':
            base_query += " AND pi.metodo_pago = %s"
            params.append(metodo)
            
        if fecha_inicio:
            base_query += " AND DATE(pi.fecha_pago) >= %s"
            params.append(fecha_inicio)
            
        if fecha_fin:
            base_query += " AND DATE(pi.fecha_pago) <= %s"
            params.append(fecha_fin)
        
        base_query += " ORDER BY pi.fecha_pago DESC"
        
        result = execute_query(base_query, tuple(params) if params else None)
        
        # ✅ Formatear datos para que coincidan con lo que espera el frontend
        pagos_formateados = []
        for pago in (result or []):
            pagos_formateados.append({
                'id': pago['id'],
                'numero_pago': pago['numero_pago'],
                'metodo_pago': pago['metodo_pago'],
                'monto_pagado': float(pago['monto_pagado']) if pago['monto_pagado'] else 0.0,
                'estado_pago': pago['estado_pago'],
                'fecha_pago': pago['fecha_pago'].isoformat() if pago['fecha_pago'] else None,
                'comprobante_numero': pago['comprobante_numero'],
                'comprobante_url': pago['comprobante_url'],
                'codigo_transaccion': pago['codigo_transaccion'] or f"TXN-{pago['id']:06d}",
                'observaciones': pago['observaciones'],
                'alumno_nombre': pago['alumno_nombre'],
                'alumno_email': pago['alumno_email'],
                'alumno_dni': pago['alumno_dni'],
                'curso_id': pago['curso_id'],
                'curso_nombre': pago['curso_nombre'],
                'curso_precio': float(pago['curso_precio']) if pago['curso_precio'] else 0.0,
                'inscripcion_id': pago['inscripcion_id'],
                'fecha_inscripcion': pago['fecha_inscripcion'].isoformat() if pago['fecha_inscripcion'] else None
            })
        
        return {"success": True, "data": pagos_formateados}
        
    except Exception as e:
        logger.error(f"Error al obtener pagos: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener pagos: {str(e)}")

# Obtener estadísticas de pagos
@router.get("/pagos/estadisticas")
async def get_estadisticas_pagos(current_user: dict = Depends(get_current_user)):
    """
    Obtiene estadísticas de pagos
    """
    try:
        # Total de pagos
        total_query = "SELECT COUNT(*) as total FROM pagos_inscripcion"
        total_result = execute_query(total_query)
        total_pagos = int(total_result[0]['total']) if total_result else 0
        
        # Pagos por estado
        estado_query = """
        SELECT estado_pago, COUNT(*) as cantidad 
        FROM pagos_inscripcion 
        GROUP BY estado_pago
        """
        estados = execute_query(estado_query)
        
        # Ingresos totales (solo pagados)
        ingresos_query = """
        SELECT 
            SUM(monto_pagado) as total_ingresos,
            COUNT(*) as total_pagados
        FROM pagos_inscripcion 
        WHERE estado_pago = 'pagado'
        """
        ingresos_result = execute_query(ingresos_query)
        total_ingresos = float(ingresos_result[0]['total_ingresos'] or 0) if ingresos_result and ingresos_result[0]['total_ingresos'] else 0.0
        total_pagados = int(ingresos_result[0]['total_pagados']) if ingresos_result else 0
        
        # Pagos pendientes
        pendientes_query = """
        SELECT COUNT(*) as total_pendientes
        FROM pagos_inscripcion 
        WHERE estado_pago = 'pendiente'
        """
        pendientes_result = execute_query(pendientes_query)
        total_pendientes = int(pendientes_result[0]['total_pendientes']) if pendientes_result else 0
        
        # Pagos fallidos/rechazados
        fallidos_query = """
        SELECT COUNT(*) as total_fallidos
        FROM pagos_inscripcion 
        WHERE estado_pago IN ('fallido', 'rechazado')
        """
        fallidos_result = execute_query(fallidos_query)
        total_fallidos = int(fallidos_result[0]['total_fallidos']) if fallidos_result else 0
        
        # Pagos por método
        metodo_query = """
        SELECT metodo_pago, COUNT(*) as cantidad 
        FROM pagos_inscripcion 
        GROUP BY metodo_pago
        """
        metodos = execute_query(metodo_query)
        
        return {
            "success": True,
            "data": {
                "total_pagos": total_pagos,
                "total_ingresos": total_ingresos,
                "total_comisiones": 0.0,  # Agregar lógica de comisiones si existe
                "total_neto": total_ingresos,
                "pagos_completados": total_pagados,
                "pagos_pendientes": total_pendientes,
                "pagos_fallidos": total_fallidos,
                "pagos_por_estado": estados or [],
                "pagos_por_metodo": metodos or []
            }
        }
        
    except Exception as e:
        logger.error(f"Error al obtener estadísticas: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener estadísticas: {str(e)}")

# Obtener métodos de pago disponibles
@router.get("/pagos/metodos")
async def get_metodos_pago(current_user: dict = Depends(get_current_user)):
    """
    Obtiene los métodos de pago disponibles
    """
    try:
        # Obtener métodos de pago únicos de la tabla
        query = """
        SELECT DISTINCT metodo_pago 
        FROM pagos_inscripcion 
        WHERE metodo_pago IS NOT NULL
        ORDER BY metodo_pago
        """
        result = execute_query(query)
        
        # Si no hay datos, devolver métodos por defecto
        if not result or len(result) == 0:
            metodos_default = [
                {"value": "efectivo", "label": "Efectivo"},
                {"value": "tarjeta", "label": "Tarjeta"},
                {"value": "transferencia", "label": "Transferencia"},
                {"value": "yape", "label": "Yape"},
                {"value": "plin", "label": "Plin"},
                {"value": "otro", "label": "Otro"}
            ]
            return {"success": True, "data": metodos_default}
        
        # Formatear resultados
        metodos = []
        for row in result:
            metodo = row['metodo_pago']
            if metodo:  # Solo agregar si no es NULL
                metodos.append({
                    "value": metodo,
                    "label": metodo.capitalize()
                })
        
        return {"success": True, "data": metodos}
        
    except Exception as e:
        logger.error(f"Error al obtener métodos de pago: {str(e)}")
        # En caso de error, devolver métodos por defecto
        metodos_default = [
            {"value": "efectivo", "label": "Efectivo"},
            {"value": "tarjeta", "label": "Tarjeta"},
            {"value": "transferencia", "label": "Transferencia"},
            {"value": "yape", "label": "Yape"},
            {"value": "plin", "label": "Plin"},
            {"value": "otro", "label": "Otro"}
        ]
        return {"success": True, "data": metodos_default}

# Obtener detalles de un pago específico
@router.get("/pagos/{pago_id}")
async def get_pago_detalle(pago_id: int, current_user: dict = Depends(get_current_user)):
    """
    Obtiene los detalles de un pago específico
    """
    try:
        query = """
        SELECT 
            pi.id,
            pi.numero_pago,
            pi.metodo_pago,
            pi.monto_pagado,
            pi.estado_pago,
            pi.fecha_pago,
            pi.comprobante_numero,
            pi.comprobante_url,
            pi.observaciones,
            CONCAT(u.nombres, ' ', u.apellidos) as alumno_nombre,
            u.correo_electronico as alumno_email,
            u.dni as alumno_dni,
            u.celular as alumno_celular,
            c.id as curso_id,
            c.nombre as curso_nombre,
            c.descripcion as curso_descripcion,
            c.precio_oferta as curso_precio,
            ic.fecha_inscripcion,
            ic.progreso_porcentaje,
            ic.id as inscripcion_id,
            CONCAT(admin.nombres, ' ', admin.apellidos) as procesado_por_nombre
        FROM pagos_inscripcion pi
        INNER JOIN inscripciones_curso ic ON pi.id_inscripcion = ic.id
        INNER JOIN usuarios u ON ic.id_alumno = u.id
        INNER JOIN cursos c ON ic.id_curso = c.id
        LEFT JOIN usuarios admin ON pi.procesado_por = admin.id
        WHERE pi.id = %s
        """
        
        result = execute_query(query, (pago_id,))
        
        if not result:
            raise HTTPException(status_code=404, detail="Pago no encontrado")
        
        pago = result[0]
        
        # Formatear datos
        pago_formateado = {
            'id': pago['id'],
            'numero_pago': pago['numero_pago'],
            'metodo_pago': pago['metodo_pago'],
            'monto_pagado': float(pago['monto_pagado']) if pago['monto_pagado'] else 0.0,
            'estado_pago': pago['estado_pago'],
            'fecha_pago': pago['fecha_pago'].isoformat() if pago['fecha_pago'] else None,
            'comprobante_numero': pago['comprobante_numero'],
            'comprobante_url': pago['comprobante_url'],
            'codigo_transaccion': pago['comprobante_numero'] or f"TXN-{pago['id']:06d}",
            'observaciones': pago['observaciones'],
            'alumno_nombre': pago['alumno_nombre'],
            'alumno_email': pago['alumno_email'],
            'alumno_dni': pago['alumno_dni'],
            'alumno_celular': pago['alumno_celular'],
            'curso_id': pago['curso_id'],
            'curso_nombre': pago['curso_nombre'],
            'curso_descripcion': pago['curso_descripcion'],
            'curso_precio': float(pago['curso_precio']) if pago['curso_precio'] else 0.0,
            'inscripcion_id': pago['inscripcion_id'],
            'fecha_inscripcion': pago['fecha_inscripcion'].isoformat() if pago['fecha_inscripcion'] else None,
            'progreso_porcentaje': float(pago['progreso_porcentaje']) if pago['progreso_porcentaje'] else 0.0,
            'procesado_por_nombre': pago['procesado_por_nombre'],
            'comision': 0.0,  # Agregar lógica de comisiones si existe
            'monto_neto': float(pago['monto_pagado']) if pago['monto_pagado'] else 0.0
        }
        
        return {
            "success": True,
            "data": pago_formateado
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error al obtener detalles del pago: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener detalles del pago: {str(e)}")

# Procesar un nuevo pago
@router.post("/pagos/procesar")
async def procesar_pago(pago_data: dict, current_user: dict = Depends(get_current_user)):
    """
    Procesa un nuevo pago
    """
    try:
        # Validar datos requeridos
        required_fields = ['inscripcion_id', 'monto_pagado', 'metodo_pago']
        for field in required_fields:
            if field not in pago_data:
                raise HTTPException(status_code=400, detail=f"Campo requerido: {field}")
        
        # Insertar el pago
        insert_query = """
            INSERT INTO pagos_inscripcion 
            (id_inscripcion, numero_pago, metodo_pago, monto_pagado, estado_pago, 
             fecha_pago, comprobante_numero, observaciones, procesado_por)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        params = (
            pago_data['inscripcion_id'],
            pago_data.get('numero_pago', 1),
            pago_data['metodo_pago'],
            pago_data['monto_pagado'],
            pago_data.get('estado_pago', 'pendiente'),
            datetime.now(),
            pago_data.get('comprobante_numero', ''),
            pago_data.get('observaciones', ''),
            current_user['id']
        )
        
        execute_query(insert_query, params)
        
        return {
            "success": True,
            "message": "Pago procesado exitosamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al procesar pago: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al procesar pago: {str(e)}")

# Verificar estado de un pago
@router.put("/pagos/{pago_id}/verificar")
async def verificar_pago(pago_id: int, current_user: dict = Depends(get_current_user)):
    """
    Verifica el estado de un pago pendiente
    """
    try:
        # Actualizar estado del pago
        update_query = """
            UPDATE pagos_inscripcion 
            SET estado_pago = 'pagado'
            WHERE id = %s AND estado_pago = 'pendiente'
        """
        
        execute_query(update_query, (pago_id,))
        
        return {
            "success": True,
            "message": "Pago verificado exitosamente"
        }
        
    except Exception as e:
        logger.error(f"Error al verificar pago: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al verificar pago: {str(e)}")

# Reintentar un pago fallido
@router.put("/pagos/{pago_id}/reintentar")
async def reintentar_pago(pago_id: int, current_user: dict = Depends(get_current_user)):
    """
    Reintenta un pago fallido
    """
    try:
        # Actualizar estado del pago
        update_query = """
            UPDATE pagos_inscripcion 
            SET estado_pago = 'pendiente'
            WHERE id = %s AND estado_pago IN ('fallido', 'rechazado')
        """
        
        execute_query(update_query, (pago_id,))
        
        return {
            "success": True,
            "message": "Pago reintentado exitosamente"
        }
        
    except Exception as e:
        logger.error(f"Error al reintentar pago: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al reintentar pago: {str(e)}")