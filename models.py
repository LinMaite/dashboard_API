"""
Modelos de datos para la aplicación Cisco Telnet Management
Define las estructuras de datos principales
"""

from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime

@dataclass
class Device:
    """Modelo de dispositivo de red"""
    id: Optional[int]
    ip: str
    hostname: str
    model: Optional[str] = None
    version: Optional[str] = None
    status: str = 'Disconnected'
    last_connected: Optional[str] = None
    
    def __post_init__(self):
        if self.last_connected is None:
            self.last_connected = datetime.now().isoformat()

@dataclass
class VLAN:
    """Modelo de VLAN"""
    id: int
    name: str
    status: str
    ports: Optional[str] = None

@dataclass
class User:
    """Modelo de usuario del dispositivo"""
    username: str
    privilege: str = '1'
    status: str = 'Active'

@dataclass
class Configuration:
    """Modelo de configuración"""
    device_ip: str
    config_type: str
    content: str
    timestamp: str
    config_name: Optional[str] = None

@dataclass
class AuditLog:
    """Modelo de log de auditoría"""
    id: Optional[int]
    device_ip: str
    operation: str
    details: str
    timestamp: str

@dataclass
class ConnectionStatus:
    """Modelo de estado de conexión"""
    connected: bool
    device_ip: Optional[str] = None
    last_activity: Optional[str] = None
    
    def __post_init__(self):
        if self.connected and self.last_activity is None:
            self.last_activity = datetime.now().isoformat()