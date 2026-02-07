from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import StreamingResponse
from typing import Optional
from datetime import datetime, timedelta
from app.config.database import execute_query
from app.security import get_current_user
import logging
import io
import csv
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)
router = APIRouter()

# ==========================================
# ENDPOINTS DE DATOS
# ==========================================

@router.get("/reportes/estadisticas-generales")
async def get_estadisticas_generales(current_user: dict = Depends(get_current_user)):
    """
    Obtiene estadísticas generales de la plataforma
    """
    try:
        # Total de cursos
        cursos_query = """
            SELECT 
                COUNT(*) as total_cursos,
                SUM(CASE WHEN publicado = 1 THEN 1 ELSE 0 END) as cursos_activos
            FROM cursos
        """
        cursos_result = execute_query(cursos_query)
        
        # Total de estudiantes
        estudiantes_query = """
            SELECT 
                COUNT(*) as total_estudiantes,
                COUNT(CASE WHEN fecha_ultimo_acceso >= DATE_SUB(NOW(), INTERVAL 30 DAY) THEN 1 END) as estudiantes_activos
            FROM usuarios
            WHERE rol_usuario_id = 4
        """
        estudiantes_result = execute_query(estudiantes_query)
        
        # Total de profesores
        profesores_query = """
            SELECT COUNT(*) as total_profesores
            FROM usuarios
            WHERE rol_usuario_id = 3
        """
        profesores_result = execute_query(profesores_query)
        
        # Total de categorías
        categorias_query = "SELECT COUNT(*) as total_categorias FROM categorias"
        categorias_result = execute_query(categorias_query)
        
        # Ingresos totales
        ingresos_query = """
            SELECT 
                COALESCE(SUM(monto_pagado), 0) as ingresos_totales
            FROM pagos_inscripcion
            WHERE estado_pago = 'pagado'
        """
        ingresos_result = execute_query(ingresos_query)
        
        # Tasa de completación
        completacion_query = """
            SELECT 
                COUNT(CASE WHEN progreso_porcentaje >= 100 THEN 1 END) * 100.0 / COUNT(*) as tasa_completacion
            FROM inscripciones_curso
            WHERE estado = 'activo'
        """
        completacion_result = execute_query(completacion_query)
        
        return {
            "success": True,
            "data": {
                "totalCursos": cursos_result[0]['total_cursos'] if cursos_result else 0,
                "cursosActivos": cursos_result[0]['cursos_activos'] if cursos_result else 0,
                "totalEstudiantes": estudiantes_result[0]['total_estudiantes'] if estudiantes_result else 0,
                "estudiantesActivos": estudiantes_result[0]['estudiantes_activos'] if estudiantes_result else 0,
                "totalProfesores": profesores_result[0]['total_profesores'] if profesores_result else 0,
                "totalCategorias": categorias_result[0]['total_categorias'] if categorias_result else 0,
                "ingresosTotales": float(ingresos_result[0]['ingresos_totales']) if ingresos_result else 0.0,
                "tasaCompletacion": round(float(completacion_result[0]['tasa_completacion']) if completacion_result and completacion_result[0]['tasa_completacion'] else 0.0, 2)
            }
        }
        
    except Exception as e:
        logger.error(f"Error al obtener estadísticas generales: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reportes/ventas")
async def get_datos_ventas(
    periodo: str = "mensual",
    fecha_inicio: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Obtiene datos de ventas e inscripciones por período
    """
    try:
        # Determinar formato de fecha según período
        if periodo == "diario":
            formato_fecha = "%Y-%m-%d"
            group_by = "DATE(pi.fecha_pago)"
        elif periodo == "semanal":
            formato_fecha = "%Y-W%u"
            group_by = "YEARWEEK(pi.fecha_pago)"
        elif periodo == "anual":
            formato_fecha = "%Y"
            group_by = "YEAR(pi.fecha_pago)"
        else:  # mensual por defecto
            formato_fecha = "%Y-%m"
            group_by = "DATE_FORMAT(pi.fecha_pago, '%Y-%m')"
        
        query = f"""
            SELECT 
                DATE_FORMAT(pi.fecha_pago, '{formato_fecha}') as periodo,
                COALESCE(SUM(pi.monto_pagado), 0) as ingresos,
                COUNT(DISTINCT pi.id_inscripcion) as inscripciones
            FROM pagos_inscripcion pi
            WHERE pi.estado_pago = 'pagado'
        """
        
        params = []
        if fecha_inicio:
            query += " AND DATE(pi.fecha_pago) >= %s"
            params.append(fecha_inicio)
        if fecha_fin:
            query += " AND DATE(pi.fecha_pago) <= %s"
            params.append(fecha_fin)
        
        query += f" GROUP BY {group_by} ORDER BY periodo"
        
        result = execute_query(query, tuple(params) if params else None)
        
        # Formatear resultados
        datos = []
        for row in (result or []):
            datos.append({
                "periodo": row['periodo'],
                "ingresos": float(row['ingresos']),
                "inscripciones": int(row['inscripciones'])
            })
        
        return {
            "success": True,
            "data": datos
        }
        
    except Exception as e:
        logger.error(f"Error al obtener datos de ventas: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reportes/cursos-por-categoria")
async def get_cursos_por_categoria(current_user: dict = Depends(get_current_user)):
    """
    Obtiene estadísticas de cursos por categoría
    """
    try:
        query = """
            SELECT 
                cat.descripcion as categoria,
                COUNT(DISTINCT c.id) as total_cursos,
                COUNT(DISTINCT CASE WHEN c.publicado = 1 THEN c.id END) as activos,
                COUNT(DISTINCT CASE WHEN ic.estado = 'completado' THEN ic.id END) as completados,
                COUNT(DISTINCT CASE WHEN ic.estado = 'abandonado' THEN ic.id END) as abandonados
            FROM categorias cat
            LEFT JOIN cursos c ON cat.id = c.categoria_id
            LEFT JOIN inscripciones_curso ic ON c.id = ic.id_curso
            GROUP BY cat.id, cat.descripcion
            ORDER BY total_cursos DESC
        """
        
        result = execute_query(query)
        
        datos = []
        for row in (result or []):
            datos.append({
                "categoria": row['categoria'],
                "activos": int(row['activos']),
                "completados": int(row['completados']),
                "abandonados": int(row['abandonados'])
            })
        
        return {
            "success": True,
            "data": datos
        }
        
    except Exception as e:
        logger.error(f"Error al obtener cursos por categoría: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reportes/distribucion-estudiantes")
async def get_distribucion_estudiantes(current_user: dict = Depends(get_current_user)):
    """
    Obtiene distribución de estudiantes por rango de edad
    """
    try:
        query = """
            SELECT 
                CASE 
                    WHEN TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE()) BETWEEN 18 AND 25 THEN '18-25'
                    WHEN TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE()) BETWEEN 26 AND 35 THEN '26-35'
                    WHEN TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE()) BETWEEN 36 AND 45 THEN '36-45'
                    WHEN TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE()) BETWEEN 46 AND 55 THEN '46-55'
                    WHEN TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE()) > 55 THEN '56+'
                    ELSE 'Sin información'
                END as rango,
                COUNT(*) as cantidad
            FROM usuarios
            WHERE rol_usuario_id = 4
            GROUP BY rango
            ORDER BY 
                CASE rango
                    WHEN '18-25' THEN 1
                    WHEN '26-35' THEN 2
                    WHEN '36-45' THEN 3
                    WHEN '46-55' THEN 4
                    WHEN '56+' THEN 5
                    ELSE 6
                END
        """
        
        result = execute_query(query)
        
        total = sum(row['cantidad'] for row in (result or []))
        
        datos = []
        for row in (result or []):
            cantidad = int(row['cantidad'])
            porcentaje = round((cantidad / total * 100), 2) if total > 0 else 0
            datos.append({
                "rango": row['rango'],
                "cantidad": cantidad,
                "porcentaje": porcentaje
            })
        
        return {
            "success": True,
            "data": datos
        }
        
    except Exception as e:
        logger.error(f"Error al obtener distribución de estudiantes: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reportes/rendimiento-categorias")
async def get_rendimiento_categorias(current_user: dict = Depends(get_current_user)):
    """
    Obtiene rendimiento detallado por categoría
    """
    try:
        query = """
            SELECT 
                cat.descripcion as nombre,
                COUNT(DISTINCT c.id) as cursos,
                COUNT(DISTINCT ic.id_alumno) as estudiantes,
                COALESCE(SUM(pi.monto_pagado), 0) as ingresos
            FROM categorias cat
            LEFT JOIN cursos c ON cat.id = c.categoria_id
            LEFT JOIN inscripciones_curso ic ON c.id = ic.id_curso
            LEFT JOIN pagos_inscripcion pi ON ic.id = pi.id_inscripcion AND pi.estado_pago = 'pagado'
            GROUP BY cat.id, cat.descripcion
            HAVING cursos > 0
            ORDER BY ingresos DESC
        """
        
        result = execute_query(query)
        
        datos = []
        for row in (result or []):
            datos.append({
                "nombre": row['nombre'],
                "cursos": int(row['cursos']),
                "estudiantes": int(row['estudiantes']),
                "ingresos": float(row['ingresos'])
            })
        
        return {
            "success": True,
            "data": datos
        }
        
    except Exception as e:
        logger.error(f"Error al obtener rendimiento por categorías: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# ENDPOINTS DE EXPORTACIÓN
# ==========================================

@router.get("/reportes/exportar/excel")
async def exportar_excel(
    tipo_reporte: str = "general",
    current_user: dict = Depends(get_current_user)
):
    """
    Exporta reportes a Excel
    """
    try:
        # Crear workbook
        wb = Workbook()
        ws = wb.active
        
        # Estilos
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        
        if tipo_reporte == "general":
            ws.title = "Estadísticas Generales"
            
            # Obtener datos
            stats_response = await get_estadisticas_generales(current_user)
            stats = stats_response['data']
            
            # Headers
            ws['A1'] = 'Métrica'
            ws['B1'] = 'Valor'
            ws['A1'].fill = header_fill
            ws['B1'].fill = header_fill
            ws['A1'].font = header_font
            ws['B1'].font = header_font
            
            # Datos
            metricas = [
                ('Total Cursos', stats['totalCursos']),
                ('Cursos Activos', stats['cursosActivos']),
                ('Total Estudiantes', stats['totalEstudiantes']),
                ('Estudiantes Activos', stats['estudiantesActivos']),
                ('Total Profesores', stats['totalProfesores']),
                ('Total Categorías', stats['totalCategorias']),
                ('Ingresos Totales', f"S/ {stats['ingresosTotales']:.2f}"),
                ('Tasa de Completación', f"{stats['tasaCompletacion']}%")
            ]
            
            for idx, (metrica, valor) in enumerate(metricas, start=2):
                ws[f'A{idx}'] = metrica
                ws[f'B{idx}'] = valor
        
        elif tipo_reporte == "ventas":
            ws.title = "Reporte de Ventas"
            
            # Obtener datos
            ventas_response = await get_datos_ventas("mensual", None, None, current_user)
            ventas = ventas_response['data']
            
            # Headers
            headers = ['Período', 'Ingresos (S/)', 'Inscripciones']
            for col, header in enumerate(headers, start=1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.fill = header_fill
                cell.font = header_font
            
            # Datos
            for row_idx, venta in enumerate(ventas, start=2):
                ws.cell(row=row_idx, column=1, value=venta['periodo'])
                ws.cell(row=row_idx, column=2, value=venta['ingresos'])
                ws.cell(row=row_idx, column=3, value=venta['inscripciones'])
        
        elif tipo_reporte == "categorias":
            ws.title = "Rendimiento por Categoría"
            
            # Obtener datos
            categorias_response = await get_rendimiento_categorias(current_user)
            categorias = categorias_response['data']
            
            # Headers
            headers = ['Categoría', 'Cursos', 'Estudiantes', 'Ingresos (S/)']
            for col, header in enumerate(headers, start=1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.fill = header_fill
                cell.font = header_font
            
            # Datos
            for row_idx, cat in enumerate(categorias, start=2):
                ws.cell(row=row_idx, column=1, value=cat['nombre'])
                ws.cell(row=row_idx, column=2, value=cat['cursos'])
                ws.cell(row=row_idx, column=3, value=cat['estudiantes'])
                ws.cell(row=row_idx, column=4, value=cat['ingresos'])
        
        # Ajustar ancho de columnas
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Guardar en memoria
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Retornar archivo
        filename = f"reporte_{tipo_reporte}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error al exportar a Excel: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reportes/exportar/csv")
async def exportar_csv(
    tipo_reporte: str = "general",
    current_user: dict = Depends(get_current_user)
):
    """
    Exporta reportes a CSV
    """
    try:
        output = io.StringIO()
        writer = csv.writer(output)
        
        if tipo_reporte == "ventas":
            # Obtener datos
            ventas_response = await get_datos_ventas("mensual", None, None, current_user)
            ventas = ventas_response['data']
            
            # Headers
            writer.writerow(['Período', 'Ingresos (S/)', 'Inscripciones'])
            
            # Datos
            for venta in ventas:
                writer.writerow([
                    venta['periodo'],
                    venta['ingresos'],
                    venta['inscripciones']
                ])
        
        elif tipo_reporte == "categorias":
            # Obtener datos
            categorias_response = await get_rendimiento_categorias(current_user)
            categorias = categorias_response['data']
            
            # Headers
            writer.writerow(['Categoría', 'Cursos', 'Estudiantes', 'Ingresos (S/)'])
            
            # Datos
            for cat in categorias:
                writer.writerow([
                    cat['nombre'],
                    cat['cursos'],
                    cat['estudiantes'],
                    cat['ingresos']
                ])
        
        # Retornar archivo
        output.seek(0)
        filename = f"reporte_{tipo_reporte}_{datetime.now().strftime('%Y%m%d')}.csv"
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error al exportar a CSV: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))