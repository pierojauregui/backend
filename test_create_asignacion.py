import requests
import json

# Datos de prueba para crear una asignación
test_data = {
    "id_profesor": 1,
    "id_curso": 1,
    "horarios": [
        {
            "dia_semana": 1,  # Lunes
            "hora_inicio": "08:00",
            "hora_fin": "10:00"
        }
    ],
    "fecha_inicio": "2024-01-15",
    "fecha_fin": "2024-06-15",
    "observaciones": "Asignación de prueba"
}

# Token de prueba (necesitarás obtener uno válido)
token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZXhwIjoxNzU4NDQ5NzgxfQ.Zt8Oj8Ej8Ej8Ej8Ej8Ej8Ej8Ej8Ej8Ej8Ej8Ej8Ej8"

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {token}"
}

try:
    response = requests.post(
        "http://localhost:8000/api/asignaciones",
        json=test_data,
        headers=headers
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 422:
        print("Error de validación - revisando detalles:")
        error_detail = response.json()
        print(json.dumps(error_detail, indent=2))
        
except Exception as e:
    print(f"Error: {e}")