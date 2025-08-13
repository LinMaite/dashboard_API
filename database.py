"""
Gestión de base de datos SQLite para la aplicación
Maneja dispositivos, logs de auditoría y configuraciones
"""

import sqlite3
import os
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DATABASE_PATH = 'cisco_management.db'

def init_db():
    """Inicializar base de datos con tablas necesarias"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.execute('PRAGMA foreign_keys = ON')
        
        # Tabla de dispositivos
        conn.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip TEXT UNIQUE NOT NULL,
                hostname TEXT,
                model TEXT,
                version TEXT,
                status TEXT DEFAULT 'Disconnected',
                last_connected TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla de logs de auditoría
        conn.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_ip TEXT NOT NULL,
                operation TEXT NOT NULL,
                details TEXT,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (device_ip) REFERENCES devices (ip)
            )
        ''')
        
        # Tabla de configuraciones guardadas
        conn.execute('''
            CREATE TABLE IF NOT EXISTS configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_ip TEXT NOT NULL,
                config_name TEXT NOT NULL,
                config_type TEXT DEFAULT 'running',
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (device_ip) REFERENCES devices (ip)
            )
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info("Base de datos inicializada correctamente")
        
    except Exception as e:
        logger.error(f"Error inicializando base de datos: {str(e)}")
        raise

def get_db_connection():
    """Obtener conexión a la base de datos"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row  # Para acceso por nombre de columna
        conn.execute('PRAGMA foreign_keys = ON')
        return conn
    except Exception as e:
        logger.error(f"Error conectando a la base de datos: {str(e)}")
        raise

@contextmanager
def get_db_cursor():
    """Context manager para manejo de cursor de base de datos"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Error en operación de base de datos: {str(e)}")
        raise
    finally:
        conn.close()

def cleanup_old_records(days: int = 30):
    """Limpiar registros antiguos de auditoría"""
    try:
        conn = get_db_connection()
        conn.execute('''
            DELETE FROM audit_log 
            WHERE datetime(timestamp) < datetime('now', '-{} days')
        '''.format(days))
        
        deleted = conn.total_changes
        conn.commit()
        conn.close()
        
        logger.info(f"Limpieza completada: {deleted} registros eliminados")
        return deleted
        
    except Exception as e:
        logger.error(f"Error en limpieza de registros: {str(e)}")
        return 0