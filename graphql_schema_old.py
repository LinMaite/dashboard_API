"""
Schema GraphQL con Strawberry para operaciones CRUD
Integra comandos Telnet reales con el API GraphQL
"""

import strawberry
from typing import List, Optional
import logging
from datetime import datetime
from telnet_manager import TelnetManager
from database import get_db_connection

logger = logging.getLogger(__name__)

# Instancia global del gestor Telnet
telnet_manager = TelnetManager()

@strawberry.type
class Device:
    id: Optional[int]
    ip: str
    hostname: str
    model: Optional[str]
    version: Optional[str]
    status: str
    last_connected: Optional[str]

@strawberry.type
class VLAN:
    id: int
    name: str
    status: str
    ports: Optional[str]

@strawberry.type
class User:
    username: str
    privilege: str
    status: str

@strawberry.type
class Configuration:
    device_ip: str
    config_type: str
    content: str
    timestamp: str

@strawberry.type
class OperationResult:
    success: bool
    message: str
    data: Optional[str] = None

@strawberry.type
class Query:
    """Queries GraphQL para obtener datos de dispositivos"""
    
    @strawberry.field
    def devices(self) -> List[Device]:
        """Obtener todos los dispositivos registrados"""
        try:
            conn = get_db_connection()
            rows = conn.execute('SELECT * FROM devices ORDER BY last_connected DESC').fetchall()
            conn.close()
            
            devices = []
            for row in rows:
                devices.append(Device(
                    id=row['id'],
                    ip=row['ip'],
                    hostname=row['hostname'],
                    model=row.get('model'),
                    version=row.get('version'),
                    status=row['status'],
                    last_connected=row['last_connected']
                ))
            
            return devices
        except Exception as e:
            logger.error(f"Error obteniendo dispositivos: {str(e)}")
            return []
    
    @strawberry.field
    def device_info(self, ip: str) -> Optional[Device]:
        """Obtener información detallada de un dispositivo específico"""
        try:
            if telnet_manager.connected and telnet_manager.device_ip == ip:
                # Obtener información en tiempo real
                info = telnet_manager.get_device_info()
                return Device(
                    id=None,
                    ip=ip,
                    hostname=info.get('hostname', 'Unknown'),
                    model=info.get('model'),
                    version=info.get('version'),
                    status='Connected',
                    last_connected=datetime.now().isoformat()
                )
            else:
                # Obtener de la base de datos
                conn = get_db_connection()
                row = conn.execute('SELECT * FROM devices WHERE ip = ?', (ip,)).fetchone()
                conn.close()
                
                if row:
                    return Device(
                        id=row['id'],
                        ip=row['ip'],
                        hostname=row['hostname'],
                        model=row.get('model'),
                        version=row.get('version'),
                        status=row['status'],
                        last_connected=row['last_connected']
                    )
            return None
        except Exception as e:
            logger.error(f"Error obteniendo información del dispositivo {ip}: {str(e)}")
            return None
    
    @strawberry.field
    def vlans(self) -> List[VLAN]:
        """Obtener VLANs del dispositivo conectado"""
        try:
            if not telnet_manager.connected:
                return []
                
            vlans_data = telnet_manager.get_vlans()
            vlans = []
            
            for vlan in vlans_data:
                vlans.append(VLAN(
                    id=vlan['id'],
                    name=vlan['name'],
                    status=vlan['status'],
                    ports=vlan.get('ports')
                ))
            
            return vlans
        except Exception as e:
            logger.error(f"Error obteniendo VLANs: {str(e)}")
            return []
    
    @strawberry.field
    def users(self) -> List[User]:
        """Obtener usuarios del dispositivo conectado"""
        try:
            if not telnet_manager.connected:
                return []
                
            users_data = telnet_manager.get_users()
            users = []
            
            for user in users_data:
                users.append(User(
                    username=user['username'],
                    privilege=user['privilege'],
                    status=user['status']
                ))
            
            return users
        except Exception as e:
            logger.error(f"Error obteniendo usuarios: {str(e)}")
            return []
    
    @strawberry.field
    def configuration(self, config_type: str = "running") -> Optional[Configuration]:
        """Obtener configuración del dispositivo"""
        try:
            if not telnet_manager.connected:
                return None
            
            if config_type == "running":
                config_content = telnet_manager.get_running_config()
            else:
                config_content = "Tipo de configuración no soportado"
            
            return Configuration(
                device_ip=telnet_manager.device_ip,
                config_type=config_type,
                content=config_content,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            logger.error(f"Error obteniendo configuración: {str(e)}")
            return None

@strawberry.type
class Mutation:
    """Mutations GraphQL para operaciones CRUD en dispositivos"""
    
    @strawberry.mutation
    def create_vlan(self, vlan_id: int, name: str) -> OperationResult:
        """Crear nueva VLAN en el dispositivo"""
        try:
            if not telnet_manager.connected:
                return OperationResult(
                    success=False,
                    message="No hay conexión activa al dispositivo"
                )
            
            success = telnet_manager.create_vlan(vlan_id, name)
            
            if success:
                # Registrar en auditoría
                self._log_operation("CREATE_VLAN", f"VLAN {vlan_id} ({name})")
                return OperationResult(
                    success=True,
                    message=f"VLAN {vlan_id} creada exitosamente",
                    data=f"VLAN ID: {vlan_id}, Name: {name}"
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"Error creando VLAN {vlan_id}"
                )
                
        except Exception as e:
            logger.error(f"Error en mutation create_vlan: {str(e)}")
            return OperationResult(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    @strawberry.mutation
    def delete_vlan(self, vlan_id: int) -> OperationResult:
        """Eliminar VLAN del dispositivo"""
        try:
            if not telnet_manager.connected:
                return OperationResult(
                    success=False,
                    message="No hay conexión activa al dispositivo"
                )
            
            success = telnet_manager.delete_vlan(vlan_id)
            
            if success:
                # Registrar en auditoría
                self._log_operation("DELETE_VLAN", f"VLAN {vlan_id}")
                return OperationResult(
                    success=True,
                    message=f"VLAN {vlan_id} eliminada exitosamente",
                    data=f"VLAN ID: {vlan_id}"
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"Error eliminando VLAN {vlan_id}"
                )
                
        except Exception as e:
            logger.error(f"Error en mutation delete_vlan: {str(e)}")
            return OperationResult(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    @strawberry.mutation
    def create_user(self, username: str, password: str, privilege: int = 1) -> OperationResult:
        """Crear nuevo usuario en el dispositivo"""
        try:
            if not telnet_manager.connected:
                return OperationResult(
                    success=False,
                    message="No hay conexión activa al dispositivo"
                )
            
            success = telnet_manager.create_user(username, password, privilege)
            
            if success:
                # Registrar en auditoría
                self._log_operation("CREATE_USER", f"Usuario {username} (privilegio {privilege})")
                return OperationResult(
                    success=True,
                    message=f"Usuario {username} creado exitosamente",
                    data=f"Username: {username}, Privilege: {privilege}"
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"Error creando usuario {username}"
                )
                
        except Exception as e:
            logger.error(f"Error en mutation create_user: {str(e)}")
            return OperationResult(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    @strawberry.mutation
    def delete_user(self, username: str) -> OperationResult:
        """Eliminar usuario del dispositivo"""
        try:
            if not telnet_manager.connected:
                return OperationResult(
                    success=False,
                    message="No hay conexión activa al dispositivo"
                )
            
            success = telnet_manager.delete_user(username)
            
            if success:
                # Registrar en auditoría
                self._log_operation("DELETE_USER", f"Usuario {username}")
                return OperationResult(
                    success=True,
                    message=f"Usuario {username} eliminado exitosamente",
                    data=f"Username: {username}"
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"Error eliminando usuario {username}"
                )
                
        except Exception as e:
            logger.error(f"Error en mutation delete_user: {str(e)}")
            return OperationResult(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    @strawberry.mutation
    def execute_command(self, command: str) -> OperationResult:
        """Ejecutar comando personalizado en el dispositivo"""
        try:
            if not telnet_manager.connected:
                return OperationResult(
                    success=False,
                    message="No hay conexión activa al dispositivo"
                )
            
            result = telnet_manager.send_command(command)
            
            # Registrar en auditoría
            self._log_operation("EXECUTE_COMMAND", command)
            
            return OperationResult(
                success=True,
                message="Comando ejecutado exitosamente",
                data=result
            )
                
        except Exception as e:
            logger.error(f"Error ejecutando comando: {str(e)}")
            return OperationResult(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    def _log_operation(self, operation: str, details: str):
        """Registrar operación en logs de auditoría"""
        try:
            conn = get_db_connection()
            conn.execute('''
                INSERT INTO audit_log (device_ip, operation, details, timestamp)
                VALUES (?, ?, ?, ?)
            ''', (
                telnet_manager.device_ip,
                operation,
                details,
                datetime.now().isoformat()
            ))
            conn.commit()
            conn.close()
            
            logger.info(f"Auditoría: {operation} - {details}")
        except Exception as e:
            logger.error(f"Error registrando auditoría: {str(e)}")

# Crear el schema
schema = strawberry.Schema(query=Query, mutation=Mutation)