import mysql.connector
from mysql.connector import pooling
from fastapi import HTTPException
import os
from functools import lru_cache
import logging
from contextlib import contextmanager


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


IS_DEVELOPMENT = os.getenv('NODE_ENV') != 'production'


DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'plataforma_cursos'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'pool_name': 'plataforma_pool',
    
  
    'pool_size': 10 if IS_DEVELOPMENT else 32,
    'pool_reset_session': True,
    
  
    'connection_timeout': 10,
    'connect_timeout': 10,
    
 
    'autocommit': True,
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci',
    'use_unicode': True,
    
 
    'compress': not IS_DEVELOPMENT,
    
    'sql_mode': 'STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO'
}


_connection_pool = None

def get_connection_pool():
    """Obtiene o crea el pool de conexiones (singleton)"""
    global _connection_pool
    if _connection_pool is None:
        try:
            _connection_pool = mysql.connector.pooling.MySQLConnectionPool(**DB_CONFIG)
            logger.info(f"✅ Conexión a MySQL exitosa | Pool: {DB_CONFIG['pool_size']} conexiones | Env: {'Desarrollo' if IS_DEVELOPMENT else 'Producción'}")
        except mysql.connector.Error as e:
            logger.error(f"Error creando pool de conexiones: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error configurando pool de conexiones: {str(e)}"
            )
    return _connection_pool

@contextmanager
def get_db_context():
    """
    Context manager que GARANTIZA que la conexión se cierre siempre.
    Uso: with get_db_context() as (conn, cursor):
    """
    conn = None
    cursor = None
    try:
        pool = get_connection_pool()
        conn = pool.get_connection()
        cursor = conn.cursor(dictionary=True, buffered=True)
        yield conn, cursor
    except mysql.connector.Error as e:
        logger.error(f"Error de conexión: {e}")
        if conn:
            try:
                conn.rollback()
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
       
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if conn:
            try:
                conn.close()
            except:
                pass

def verificar_conexion_db():
    """Función para verificar la conexión a la base de datos"""
    try:
        with get_db_context() as (conn, cursor):
            cursor.execute("SELECT 1")
            cursor.fetchone()
        logger.info(f"✅ Verificación de conexión exitosa | Pool: {DB_CONFIG['pool_size']} conexiones")
        return True
    except Exception as e:
        logger.error(f"Error al conectar con la base de datos: {e}")
        return False

def get_db_connection():
    """Obtiene una conexión del pool (mantener compatibilidad)"""
    try:
        pool = get_connection_pool()
        conn = pool.get_connection()
        return conn
    except mysql.connector.Error as e:
        logger.error(f"Error obteniendo conexión del pool: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error de conexión a la base de datos: {str(e)}"
        )

def execute_query(query, params=None, fetch_one=False):
    """
    Ejecuta una consulta con GARANTÍA de cierre de conexión
    """
    with get_db_context() as (conn, cursor):
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            if query.strip().upper().startswith('SELECT'):
                if fetch_one:
                    result = cursor.fetchone()
                else:
                    result = cursor.fetchall()
            else:
                conn.commit()
                result = cursor.lastrowid if cursor.lastrowid else cursor.rowcount
            
            return result
            
        except mysql.connector.Error as e:
            logger.error(f"Error en execute_query: {str(e)}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            conn.rollback()
            raise HTTPException(
                status_code=500,
                detail=f"Error en la consulta: {str(e)}"
            )

def execute_batch_query(queries_with_params):
    """
    Ejecuta múltiples consultas en una sola transacción con GARANTÍA de cierre
    """
    with get_db_context() as (conn, cursor):
        try:
            conn.start_transaction()
            
            results = []
            for query, params in queries_with_params:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                    
                if query.strip().upper().startswith('SELECT'):
                    results.append(cursor.fetchall())
                else:
                    results.append(cursor.lastrowid if cursor.lastrowid else cursor.rowcount)
            
            conn.commit()
            return results
            
        except mysql.connector.Error as e:
            logger.error(f"Error en execute_batch_query: {str(e)}")
            conn.rollback()
            raise HTTPException(
                status_code=500,
                detail=f"Error en consulta batch: {str(e)}"
            )


from functools import wraps
import time

def cache_query(ttl_seconds=300):
    """Decorador para cachear consultas por tiempo determinado"""
    def decorator(func):
        cache = {}
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            
            cache_key = str(args) + str(sorted(kwargs.items()))
            current_time = time.time()
            
           
            if cache_key in cache:
                cached_data, timestamp = cache[cache_key]
                if current_time - timestamp < ttl_seconds:
                    return cached_data
            
            
            result = func(*args, **kwargs)
            cache[cache_key] = (result, current_time)
            
            
            expired_keys = [
                key for key, (_, timestamp) in cache.items()
                if current_time - timestamp >= ttl_seconds
            ]
            for key in expired_keys:
                del cache[key]
                
            return result
        return wrapper
    return decorator
