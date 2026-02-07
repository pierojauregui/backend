# Ruta: backend/app/routes/pagos_culqi.py
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, EmailStr
from typing import Optional
import os
import json
import time
from datetime import datetime
from app.config.database import execute_query

router = APIRouter()

# Configurar Culqi con las llaves del entorno
CULQI_PRIVATE_KEY = os.getenv('CULQI_PRIVATE_KEY', '')
CULQI_PUBLIC_KEY = os.getenv('CULQI_PUBLIC_KEY', '')

# Variable para almacenar el cliente de Culqi (lazy loading)
_culqi_client = None

def get_culqi_client():
    """Obtiene el cliente de Culqi de forma lazy"""
    global _culqi_client
    if _culqi_client is None and CULQI_PRIVATE_KEY and CULQI_PUBLIC_KEY:
        try:
            from culqi.client import Culqi
            _culqi_client = Culqi(CULQI_PUBLIC_KEY, CULQI_PRIVATE_KEY)
            print("✅ Cliente Culqi inicializado correctamente")
        except Exception as e:
            print(f"⚠️ Error al inicializar Culqi: {e}")
    return _culqi_client

if not CULQI_PRIVATE_KEY:
    print("⚠️ WARNING: CULQI_PRIVATE_KEY no configurada - Configura en .env")
if not CULQI_PUBLIC_KEY:
    print("⚠️ WARNING: CULQI_PUBLIC_KEY no configurada - Configura en .env")


# ========================================
# MODELOS PYDANTIC
# ========================================

class CrearPagoRequest(BaseModel):
    """Datos para crear un pago con tarjeta"""
    token_id: str
    id_alumno: int
    id_curso: int
    monto: float
    email: EmailStr
    descripcion: Optional[str] = None


class CrearOrdenYapeRequest(BaseModel):
    """Datos para crear una orden de pago con Yape"""
    id_alumno: int
    id_curso: int
    monto: float
    email: EmailStr
    numero_telefono: str


class VerificarPagoRequest(BaseModel):
    """Verificar estado de un pago"""
    id_pago: int


# ========================================
# FUNCIONES AUXILIARES
# ========================================

def obtener_o_crear_inscripcion(id_alumno: int, id_curso: int) -> int:
    """Obtiene una inscripción existente o crea una nueva pendiente"""
    # Buscar inscripción existente
    inscripcion = execute_query(
        """
        SELECT id FROM inscripciones_curso 
        WHERE id_alumno = %s AND id_curso = %s
        """,
        (id_alumno, id_curso),
        fetch_one=True
    )
    
    if inscripcion:
        return inscripcion['id']
    
    # Buscar asignación activa para el curso
    asignacion = execute_query(
        """
        SELECT id FROM asignaciones_profesor_curso 
        WHERE id_curso = %s AND estado = 'activo'
        LIMIT 1
        """,
        (id_curso,),
        fetch_one=True
    )
    
    id_asignacion = asignacion['id'] if asignacion else None
    
    # Crear nueva inscripción
    id_inscripcion = execute_query(
        """
        INSERT INTO inscripciones_curso (
            id_alumno, id_curso, id_asignacion, fecha_inscripcion, 
            estado, estado_pago_general
        ) VALUES (%s, %s, %s, CURDATE(), 'pendiente', 'sin_pagar')
        """,
        (id_alumno, id_curso, id_asignacion)
    )
    
    return id_inscripcion


# ========================================
# ENDPOINT 1: CREAR PAGO CON TARJETA
# ========================================

@router.post("/crear-pago-tarjeta")
async def crear_pago_tarjeta(datos: CrearPagoRequest):
    """
    Procesa un pago con tarjeta de crédito/débito usando Culqi
    """
    try:
        # Validar que el curso existe y obtener precio
        curso = execute_query(
            "SELECT id, nombre, precio_real, precio_oferta FROM cursos WHERE id = %s",
            (datos.id_curso,),
            fetch_one=True
        )
        
        if not curso:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        
        # Usar precio de oferta si existe, sino el precio real
        precio_curso = float(curso['precio_oferta']) if curso['precio_oferta'] else float(curso['precio_real'])
        
        # Validar que el monto coincida (tolerancia de 1 centavo)
        if abs(precio_curso - datos.monto) > 0.01:
            raise HTTPException(
                status_code=400, 
                detail=f"El monto no coincide con el precio del curso. Esperado: {precio_curso}, Recibido: {datos.monto}"
            )
        
        # Convertir monto a centavos (Culqi trabaja en centavos)
        monto_centavos = int(datos.monto * 100)
        
        # Verificar que Culqi está configurado
        client = get_culqi_client()
        if not client:
            raise HTTPException(
                status_code=500,
                detail="Culqi no está configurado. Verifica las llaves API en el archivo .env"
            )
        
        # Crear el cargo en Culqi
        charge_data = {
            "amount": monto_centavos,
            "currency_code": "PEN",
            "email": datos.email,
            "source_id": datos.token_id,
            "description": datos.descripcion or f"Pago por curso: {curso['nombre']}",
            "metadata": {
                "id_alumno": str(datos.id_alumno),
                "id_curso": str(datos.id_curso),
                "plataforma": "trilceperu"
            }
        }
        
        cargo = client.charge.create(data=charge_data)
        
        # Verificar si hay error en la respuesta
        if cargo.get('object') == 'error':
            error_msg = cargo.get('user_message', cargo.get('merchant_message', 'Error desconocido'))
            raise HTTPException(status_code=400, detail=f"Error de Culqi: {error_msg}")
        
        if cargo.get('status_code') and cargo['status_code'] != 201:
            error_msg = cargo.get('data', {}).get('user_message', 'Error desconocido')
            raise HTTPException(status_code=400, detail=f"Error en Culqi: {error_msg}")
        
        cargo_data = cargo.get('data', cargo)
        
        # Obtener o crear inscripción
        id_inscripcion = obtener_o_crear_inscripcion(datos.id_alumno, datos.id_curso)
        
        # Registrar el pago en pagos_inscripcion
        id_pago = execute_query(
            """
            INSERT INTO pagos_inscripcion (
                id_inscripcion, numero_pago, metodo_pago, monto_pagado,
                estado_pago, fecha_pago, observaciones,
                culqi_charge_id, culqi_response
            ) VALUES (%s, 1, 'tarjeta_culqi', %s, 'pagado', NOW(), %s, %s, %s)
            """,
            (
                id_inscripcion,
                datos.monto,
                f"Pago con tarjeta - Curso: {curso['nombre']}",
                cargo_data.get('id'),
                json.dumps(cargo_data)
            )
        )
        
        # Actualizar estado de inscripción a activo
        execute_query(
            """
            UPDATE inscripciones_curso 
            SET estado = 'activo', estado_pago_general = 'pagado',
                monto_total_pagado = %s, ultimo_metodo_pago = 'tarjeta_culqi'
            WHERE id = %s
            """,
            (datos.monto, id_inscripcion)
        )
        
        return {
            "success": True,
            "message": "Pago procesado exitosamente",
            "data": {
                "id_pago": id_pago,
                "id_inscripcion": id_inscripcion,
                "charge_id": cargo_data.get('id'),
                "monto": datos.monto,
                "estado": "pagado",
                "tarjeta": {
                    "marca": cargo_data.get('source', {}).get('iin', {}).get('card_brand'),
                    "ultimos_4": cargo_data.get('source', {}).get('card_number')
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al procesar pago con tarjeta: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error al procesar el pago: {str(e)}")


# ========================================
# ENDPOINT 2: CREAR ORDEN DE PAGO CON YAPE
# ========================================

@router.post("/crear-orden-yape")
async def crear_orden_yape(datos: CrearOrdenYapeRequest):
    """
    Crea una orden de pago con Yape usando Culqi
    """
    try:
        # Validar curso y precio
        curso = execute_query(
            "SELECT id, nombre, precio_real, precio_oferta FROM cursos WHERE id = %s",
            (datos.id_curso,),
            fetch_one=True
        )
        
        if not curso:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        
        precio_curso = float(curso['precio_oferta']) if curso['precio_oferta'] else float(curso['precio_real'])
        
        if abs(precio_curso - datos.monto) > 0.01:
            raise HTTPException(status_code=400, detail="El monto no coincide con el precio del curso")
        
        monto_centavos = int(datos.monto * 100)
        
        # Verificar que Culqi está configurado
        client = get_culqi_client()
        if not client:
            raise HTTPException(
                status_code=500,
                detail="Culqi no está configurado. Verifica las llaves API en el archivo .env"
            )
        
        # Obtener datos del alumno
        alumno = execute_query(
            "SELECT nombres, apellidos FROM usuarios WHERE id = %s",
            (datos.id_alumno,),
            fetch_one=True
        )
        
        # Calcular fecha de expiración (24 horas desde ahora)
        expiration_timestamp = int(time.time()) + 86400
        
        # Crear orden en Culqi
        orden_payload = {
            "amount": monto_centavos,
            "currency_code": "PEN",
            "description": f"Pago por curso: {curso['nombre']}",
            "order_number": f"ORD-{datos.id_curso}-{datos.id_alumno}-{int(time.time())}",
            "client_details": {
                "first_name": alumno['nombres'] if alumno else "Alumno",
                "last_name": alumno['apellidos'] if alumno else str(datos.id_alumno),
                "email": datos.email,
                "phone_number": datos.numero_telefono
            },
            "expiration_date": expiration_timestamp,
            "confirm": False,
            "metadata": {
                "id_alumno": str(datos.id_alumno),
                "id_curso": str(datos.id_curso),
                "metodo": "yape"
            }
        }
        
        orden = client.order.create(data=orden_payload)
        
        # Verificar respuesta de error
        if orden.get('object') == 'error':
            error_msg = orden.get('user_message', orden.get('merchant_message', 'Error desconocido'))
            raise HTTPException(status_code=400, detail=f"Error de Culqi: {error_msg}")
        
        if orden.get('status_code') and orden['status_code'] != 201:
            error_msg = orden.get('data', {}).get('user_message', 'Error desconocido')
            raise HTTPException(status_code=400, detail=error_msg)
        
        orden_data = orden.get('data', orden)
        
        # Obtener o crear inscripción
        id_inscripcion = obtener_o_crear_inscripcion(datos.id_alumno, datos.id_curso)
        
        # Registrar pago como pendiente
        id_pago = execute_query(
            """
            INSERT INTO pagos_inscripcion (
                id_inscripcion, numero_pago, metodo_pago, monto_pagado,
                estado_pago, fecha_pago, observaciones,
                culqi_order_id, culqi_response
            ) VALUES (%s, 1, 'yape_culqi', %s, 'pendiente', NOW(), %s, %s, %s)
            """,
            (
                id_inscripcion,
                datos.monto,
                f"Pago con Yape - Curso: {curso['nombre']} - Pendiente de confirmación",
                orden_data.get('id'),
                json.dumps(orden_data)
            )
        )
        
        return {
            "success": True,
            "message": "Orden de pago creada. Completa el pago con Yape.",
            "data": {
                "id_pago": id_pago,
                "id_inscripcion": id_inscripcion,
                "order_id": orden_data.get('id'),
                "monto": datos.monto,
                "qr_code": orden_data.get('payment_code'),
                "expiration_date": orden_data.get('expiration_date'),
                "estado": "pendiente"
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al crear orden Yape: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# ENDPOINT 3: VERIFICAR ESTADO DE PAGO
# ========================================

@router.post("/verificar-pago")
async def verificar_pago(datos: VerificarPagoRequest):
    """Verifica el estado actual de un pago"""
    try:
        pago = execute_query(
            """
            SELECT p.*, c.nombre as nombre_curso, ic.id_curso
            FROM pagos_inscripcion p
            JOIN inscripciones_curso ic ON p.id_inscripcion = ic.id
            JOIN cursos c ON ic.id_curso = c.id
            WHERE p.id = %s
            """,
            (datos.id_pago,),
            fetch_one=True
        )
        
        if not pago:
            raise HTTPException(status_code=404, detail="Pago no encontrado")
        
        # Si tiene order_id de Yape y está pendiente, verificar en Culqi
        if pago.get('culqi_order_id') and pago['estado_pago'] == 'pendiente':
            try:
                client = get_culqi_client()
                if client:
                    orden = client.order.read(pago['culqi_order_id'])
                    orden_data = orden.get('data', orden)
                    
                    if orden_data.get('state') == 'paid':
                        # Actualizar pago como completado
                        execute_query(
                            "UPDATE pagos_inscripcion SET estado_pago = 'pagado' WHERE id = %s",
                            (datos.id_pago,)
                        )
                        # Actualizar inscripción
                        execute_query(
                            """
                            UPDATE inscripciones_curso 
                            SET estado = 'activo', estado_pago_general = 'pagado',
                                monto_total_pagado = %s, ultimo_metodo_pago = 'yape_culqi'
                            WHERE id = %s
                            """,
                            (float(pago['monto_pagado']), pago['id_inscripcion'])
                        )
                        pago['estado_pago'] = 'pagado'
                        
                    elif orden_data.get('state') == 'expired':
                        execute_query(
                            "UPDATE pagos_inscripcion SET estado_pago = 'rechazado' WHERE id = %s",
                            (datos.id_pago,)
                        )
                        pago['estado_pago'] = 'rechazado'
            except Exception as e:
                print(f"Error verificando orden en Culqi: {e}")
        
        return {
            "success": True,
            "data": {
                "id_pago": pago['id'],
                "curso": pago['nombre_curso'],
                "monto": float(pago['monto_pagado']),
                "metodo_pago": pago['metodo_pago'],
                "estado": pago['estado_pago'],
                "fecha_pago": pago['fecha_pago'].isoformat() if pago['fecha_pago'] else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error al verificar pago: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# ENDPOINT 4: WEBHOOK DE CULQI
# ========================================

@router.post("/webhook")
async def webhook_culqi(request: Request):
    """
    Recibe notificaciones de Culqi cuando cambia el estado de un pago
    Configurar en: Panel Culqi → Desarrollo → Webhooks
    URL: https://trilceperu.com/api/pagos-culqi/webhook
    """
    try:
        body = await request.body()
        data = json.loads(body)
        
        event_type = data.get('type')
        event_data = data.get('data')
        
        print(f"📩 Webhook Culqi recibido: {event_type}")
        
        # Orden pagada (Yape)
        if event_type == 'order.status.changed':
            order_id = event_data.get('id')
            state = event_data.get('state')
            
            if state == 'paid':
                # Buscar el pago
                pago = execute_query(
                    "SELECT * FROM pagos_inscripcion WHERE culqi_order_id = %s",
                    (order_id,),
                    fetch_one=True
                )
                
                if pago:
                    # Actualizar pago
                    execute_query(
                        "UPDATE pagos_inscripcion SET estado_pago = 'pagado' WHERE id = %s",
                        (pago['id'],)
                    )
                    # Actualizar inscripción
                    execute_query(
                        """
                        UPDATE inscripciones_curso 
                        SET estado = 'activo', estado_pago_general = 'pagado',
                            monto_total_pagado = %s, ultimo_metodo_pago = 'yape_culqi'
                        WHERE id = %s
                        """,
                        (float(pago['monto_pagado']), pago['id_inscripcion'])
                    )
                    print(f"✅ Pago Yape {order_id} completado")
        
        # Cargo exitoso (tarjeta)
        elif event_type == 'charge.succeeded':
            charge_id = event_data.get('id')
            execute_query(
                "UPDATE pagos_inscripcion SET estado_pago = 'pagado' WHERE culqi_charge_id = %s",
                (charge_id,)
            )
            print(f"✅ Cargo {charge_id} completado")
        
        # Cargo fallido
        elif event_type == 'charge.creation.failed':
            charge_id = event_data.get('id')
            execute_query(
                "UPDATE pagos_inscripcion SET estado_pago = 'rechazado' WHERE culqi_charge_id = %s",
                (charge_id,)
            )
            print(f"❌ Cargo {charge_id} fallido")
        
        return {"status": "received"}
        
    except Exception as e:
        print(f"Error en webhook: {e}")
        return {"status": "error", "message": str(e)}


# ========================================
# ENDPOINT 5: HISTORIAL DE PAGOS
# ========================================

@router.get("/historial/{id_alumno}")
async def obtener_historial_pagos(id_alumno: int):
    """Obtiene el historial de pagos de un alumno"""
    try:
        pagos = execute_query(
            """
            SELECT p.*, c.nombre as nombre_curso
            FROM pagos_inscripcion p
            JOIN inscripciones_curso ic ON p.id_inscripcion = ic.id
            JOIN cursos c ON ic.id_curso = c.id
            WHERE ic.id_alumno = %s
            ORDER BY p.created_at DESC
            """,
            (id_alumno,)
        )
        
        return {
            "success": True,
            "data": [
                {
                    "id": p['id'],
                    "curso": p['nombre_curso'],
                    "monto": float(p['monto_pagado']),
                    "metodo_pago": p['metodo_pago'],
                    "estado": p['estado_pago'],
                    "fecha": p['fecha_pago'].isoformat() if p['fecha_pago'] else None
                }
                for p in pagos
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# ENDPOINT 6: CONFIGURACIÓN PÚBLICA
# ========================================

@router.get("/config")
async def obtener_config_culqi():
    """Devuelve la llave pública de Culqi para el frontend"""
    return {
        "public_key": CULQI_PUBLIC_KEY,
        "configured": bool(CULQI_PUBLIC_KEY and CULQI_PRIVATE_KEY)
    }
