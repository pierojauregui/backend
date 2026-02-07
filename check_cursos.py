from app.config.database import execute_query

# Verificar todos los cursos en la base de datos
print("=== VERIFICANDO DATOS DE LA TABLA CURSOS ===")

# Obtener todos los cursos
all_cursos_query = "SELECT id, nombre, descripcion, publicado FROM cursos ORDER BY id"
all_cursos = execute_query(all_cursos_query)

print(f"\nTotal de cursos en la base de datos: {len(all_cursos)}")
print("\nTodos los cursos:")
for curso in all_cursos:
    status = "✓ PUBLICADO" if curso['publicado'] == 1 else "✗ NO PUBLICADO"
    print(f"ID: {curso['id']} | {curso['nombre']} | {status}")

# Obtener solo cursos publicados
published_cursos_query = "SELECT id, nombre, descripcion, publicado FROM cursos WHERE publicado = 1 ORDER BY id"
published_cursos = execute_query(published_cursos_query)

print(f"\nTotal de cursos PUBLICADOS: {len(published_cursos)}")
print("\nCursos publicados:")
for curso in published_cursos:
    print(f"ID: {curso['id']} | {curso['nombre']}")

# Verificar la consulta exacta del endpoint
endpoint_query = """
    SELECT 
        c.id,
        c.nombre,
        c.descripcion,
        c.precio_real,
        c.precio_oferta,
        c.duracion_horas,
        c.requisitos,
        c.imagen_url,
        c.publicado,
        cat.descripcion as categoria,
        COUNT(DISTINCT m.id) as total_modulos,
        COUNT(DISTINCT ic.id) as total_inscritos
    FROM cursos c
    LEFT JOIN categorias cat ON c.categoria_id = cat.id
    LEFT JOIN modulos_curso m ON c.id = m.id_curso
    LEFT JOIN inscripciones_curso ic ON c.id = ic.id_curso AND ic.estado = 'activo'
    WHERE c.publicado = 1
    GROUP BY c.id
"""

endpoint_result = execute_query(endpoint_query)
print(f"\nResultado de la consulta del endpoint: {len(endpoint_result)} cursos")
for curso in endpoint_result:
    print(f"ID: {curso['id']} | {curso['nombre']} | Módulos: {curso['total_modulos']} | Inscritos: {curso['total_inscritos']}")