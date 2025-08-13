"""
Gestor de conexiones Telnet para dispositivos Cisco
Maneja conexiones, comandos y obtención de datos en tiempo real
"""

import telnetlib
import time
import re
import logging
from typing import Dict, List, Optional, Any

# Configurar logging con más detalle
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TelnetManager:
    def __init__(self):
        self.connection = None
        self.connected = False
        self.device_ip = None
        self.timeout = 15  # Aumentado timeout


    def connect(self, ip: str, username: str, password: str, secret: str) -> bool:
        try:
            logger.info(f"Intentando conectar a {ip}")
            self.connection = telnetlib.Telnet(ip, timeout=self.timeout)
        
            time.sleep(1)
            output = self.connection.read_very_eager()
            logger.debug(f"Salida inicial: {output.decode('ascii', errors='ignore')}")
        
            # Esperar username o login
            self.connection.read_until(b"sername:", timeout=self.timeout)
            self.connection.write(username.encode('ascii') + b"\n")
            time.sleep(0.5)
        
             # Esperar password
            self.connection.read_until(b"assword:", timeout=self.timeout)
            self.connection.write(password.encode('ascii') + b"\n")
            time.sleep(0.5)
        
            # Leer prompt (puede ser > o #)
            result = self.connection.read_until(b">", timeout=self.timeout)
        
            if b">" in result or b"#" in result:
                self.connection.write(b"enable\n")
                self.connection.read_until(b"assword:", timeout=self.timeout)
                self.connection.write(secret.encode('ascii') + b"\n")
                time.sleep(0.5)
                enable_result = self.connection.read_until(b"#", timeout=self.timeout)
            
                if b"#" in enable_result:
                    # Configurar terminal para evitar paginación
                    self.connection.write(b"terminal length 0\n")
                    self.connection.read_until(b"#", timeout=self.timeout)
                    
                    self.connected = True
                    self.device_ip = ip
                    logger.info(f"Conexión exitosa a {ip}")
                    return True
                else:
                    logger.error("No se pudo acceder al modo privilegiado")
                    return False
            else:
                logger.error("Fallo en la autenticación")
                return False
            
        except Exception as e:
            logger.error(f"Error conectando a {ip}: {str(e)}")
        return False
    
    def is_connected(self) -> bool:
        """Verificar si hay conexión activa"""
        return self.connected and self.connection is not None
    
    def disconnect(self):
        """Cerrar conexión Telnet"""
        try:
            if self.connection:
                self.connection.write(b"exit\n")
                self.connection.close()
            self.connected = False
            self.device_ip = None
            logger.info("Desconectado exitosamente")
        except Exception as e:
            logger.error(f"Error al desconectar: {str(e)}")
    
    def send_command(self, command: str) -> str:
        """
        Enviar comando al dispositivo y obtener respuesta
        
        Args:
            command: Comando a ejecutar
            
        Returns:
            str: Respuesta del dispositivo
        """
        if not self.connected or not self.connection:
            raise Exception("No hay conexión activa al dispositivo")
        
        try:
            logger.debug(f"Ejecutando comando: {command}")
            
            # Limpiar buffer antes del comando
            self.connection.read_very_eager()
            
            # Enviar comando
            self.connection.write(command.encode('ascii') + b"\n")
            
            # Esperar y leer respuesta hasta el prompt
            time.sleep(0.5)  # Pequeña pausa para procesar
            response = self.connection.read_until(b"#", timeout=self.timeout)
            
            # Limpiar y decodificar respuesta
            response_str = response.decode('ascii', errors='ignore')
            
            # Log de la respuesta completa para debugging
            logger.debug(f"Respuesta cruda ({len(response_str)} caracteres): {repr(response_str[:200])}")
            
            # Remover el comando enviado y el prompt final
            lines = response_str.split('\n')
            if len(lines) > 2:
                # Remover primera línea (comando) y última línea (prompt)
                response_str = '\n'.join(lines[1:-1]).strip()
            
            logger.debug(f"Respuesta procesada: {len(response_str)} caracteres")
            return response_str
            
        except Exception as e:
            logger.error(f"Error ejecutando comando '{command}': {str(e)}")
            # Reconectar si hay error de timeout
            if "timeout" in str(e).lower():
                logger.warning("Timeout detectado, marcando como desconectado")
                self.connected = False
            raise Exception(f"Error ejecutando comando: {str(e)}")
    
    def get_device_info(self) -> Dict[str, str]:
        """Obtener información básica del dispositivo"""
        try:
            version_output = self.send_command("show version")
            hostname_output = self.send_command("show running-config | include hostname")
            
            # Extraer información relevante
            info = {}
            
            # Extraer hostname
            hostname_match = re.search(r'hostname\s+(\S+)', hostname_output)
            info['hostname'] = hostname_match.group(1) if hostname_match else 'Unknown'
            
            # Extraer versión de IOS
            version_match = re.search(r'Cisco IOS Software.*Version\s+([^\s,]+)', version_output)
            info['version'] = version_match.group(1) if version_match else 'Unknown'
            
            # Extraer modelo
            model_match = re.search(r'cisco\s+(\w+)', version_output, re.IGNORECASE)
            info['model'] = model_match.group(1) if model_match else 'Unknown'
            
            # Extraer uptime
            uptime_match = re.search(r'uptime is\s+(.+)', version_output)
            info['uptime'] = uptime_match.group(1) if uptime_match else 'Unknown'
            
            return info
            
        except Exception as e:
            logger.error(f"Error obteniendo información del dispositivo: {str(e)}")
            return {'hostname': 'Error', 'version': 'Error', 'model': 'Error', 'uptime': 'Error'}
    
    def get_users(self) -> List[Dict[str, str]]:
        """Obtener usuarios configurados"""
        try:
            user_output = self.send_command("show running-config | include username")
            logger.debug(f"Salida de usuarios: {user_output}")
            
            users = []
            lines = user_output.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line or not line.startswith('username'):
                    continue
                    
                logger.debug(f"Procesando línea de usuario: {line}")
                
                # Patrones más flexibles para usuarios
                patterns = [
                    r'username\s+(\S+)\s+privilege\s+(\d+)\s+secret',
                    r'username\s+(\S+)\s+privilege\s+(\d+)\s+password',
                    r'username\s+(\S+)\s+secret',
                    r'username\s+(\S+)\s+password',
                    r'username\s+(\S+)\s+'
                ]
                
                user_match = None
                for pattern in patterns:
                    user_match = re.search(pattern, line)
                    if user_match:
                        break
                
                if user_match:
                    username = user_match.group(1)
                    privilege = user_match.group(2) if len(user_match.groups()) >= 2 and user_match.group(2) else '1'
                    
                    users.append({
                        'username': username,
                        'privilege': privilege,
                        'status': 'Active'
                    })
                    logger.debug(f"Usuario encontrado: {username}, privilegio: {privilege}")
            
            logger.info(f"Total usuarios encontrados: {len(users)}")
            return users
            
        except Exception as e:
            logger.error(f"Error obteniendo usuarios: {str(e)}")
            return []

    def get_vlans(self) -> List[Dict[str, Any]]:
        """Obtener lista de VLANs configuradas con múltiples métodos"""
        try:
            # Intentar diferentes comandos
            commands_to_try = [
                "show vlan brief",
                "show vlan",
                "show vlan summary"
            ]
            
            for cmd in commands_to_try:
                try:
                    logger.info(f"Intentando comando: {cmd}")
                    vlan_output = self.send_command(cmd)
                    
                    if not vlan_output.strip():
                        logger.warning(f"Comando '{cmd}' devolvió respuesta vacía")
                        continue
                    
                    logger.debug(f"Salida de '{cmd}': {repr(vlan_output[:500])}")
                    
                    # Intentar parsear con este comando
                    vlans = self._parse_vlan_output(vlan_output, cmd)
                    
                    if vlans:
                        logger.info(f"Se encontraron {len(vlans)} VLANs con '{cmd}'")
                        return vlans
                    else:
                        logger.warning(f"No se pudieron parsear VLANs con '{cmd}'")
                        
                except Exception as e:
                    logger.warning(f"Error con comando '{cmd}': {str(e)}")
                    continue
            
            # Si ningún comando funcionó, devolver VLANs por defecto para testing
            logger.error("No se pudieron obtener VLANs con ningún comando")
            return []
            
        except Exception as e:
            logger.error(f"Error general obteniendo VLANs: {str(e)}")
            return []
    
    def _parse_vlan_output(self, output: str, command: str) -> List[Dict[str, Any]]:
        """Parsear salida de comandos VLAN con múltiples estrategias"""
        vlans = []
        lines = output.split('\n')
        
        # Estrategia 1: Buscar tabla estructurada (show vlan brief)
        if "brief" in command:
            table_started = False
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                logger.debug(f"Analizando línea: '{line}'")
                
                # Detectar inicio de tabla
                if re.search(r'VLAN.*Name.*Status', line, re.IGNORECASE):
                    table_started = True
                    logger.debug("Inicio de tabla VLAN detectado")
                    continue
                
                # Saltar líneas de separación
                if line.startswith('-') or not table_started:
                    continue
                
                # Intentar parsear línea de VLAN
                vlan_match = self._try_vlan_patterns(line)
                if vlan_match:
                    vlans.append(vlan_match)
        
        # Estrategia 2: Parseo general para otros comandos
        else:
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Buscar líneas que empiecen con números (VLAN ID)
                if re.match(r'^\d+', line):
                    vlan_match = self._try_vlan_patterns(line)
                    if vlan_match:
                        vlans.append(vlan_match)
        
        # Filtrar VLANs del sistema si es necesario
        vlans = [v for v in vlans if not (1002 <= v['id'] <= 1005)]
        
        logger.info(f"VLANs parseadas exitosamente: {len(vlans)}")
        return vlans
    
    def _try_vlan_patterns(self, line: str) -> Optional[Dict[str, Any]]:
        """Probar diferentes patrones regex para parsear líneas VLAN - CORREGIDO"""
        patterns = [
            # Patrón completo: ID NAME STATUS PORTS
            r'^(\d+)\s+([^\s]+)\s+(\w+)\s+(.*)$',
            
            # Patrón con nombre que puede tener espacios
            r'^(\d+)\s+([^,\t]+?)\s+(\w+)\s+(.*)$',
            
            # Patrón flexible para nombres largos
            r'^(\d+)\s+(.+?)\s+(\w+)\s+(.*)$',
            
            # Patrón mínimo: solo ID y nombre
            r'^(\d+)\s+([^\s]+)',
            
            # Patrón muy básico: solo números al inicio
            r'^(\d+)'
        ]
        
        for i, pattern in enumerate(patterns):
            try:
                match = re.match(pattern, line)
                if match:
                    logger.debug(f"Patrón {i+1} coincidió para línea: '{line}'")
                    
                    vlan_id = int(match.group(1))
                    
                    # Datos por defecto
                    vlan_name = f'VLAN{vlan_id:04d}'
                    vlan_status = 'active'
                    vlan_ports = ''
                    
                    # Extraer datos si están disponibles
                    if len(match.groups()) >= 2:
                        extracted_field2 = match.group(2).strip()
                        
                        # CORRECCIÓN: Detectar si el segundo campo es un status en lugar de nombre
                        if extracted_field2.lower() in ['active', 'inactive', 'suspended', 'act/unsup']:
                            # Si el segundo campo es un status, buscar el nombre en el tercer campo
                            vlan_status = extracted_field2
                            if len(match.groups()) >= 3:
                                potential_name = match.group(3).strip()
                                if potential_name and not potential_name.lower() in ['active', 'inactive', 'suspended']:
                                    vlan_name = potential_name
                                    # Los puertos estarían en el 4to campo
                                    if len(match.groups()) >= 4:
                                        vlan_ports = match.group(4).strip()
                        else:
                            # Formato normal: segundo campo es el nombre
                            vlan_name = extracted_field2
                            if len(match.groups()) >= 3:
                                third_field = match.group(3).strip()
                                # Verificar si el tercer campo es un status válido
                                if third_field.lower() in ['active', 'inactive', 'suspended', 'act/unsup']:
                                    vlan_status = third_field
                                    if len(match.groups()) >= 4:
                                        vlan_ports = match.group(4).strip()
                                else:
                                    # Si el tercer campo no es status, podría ser parte del nombre o puertos
                                    vlan_ports = third_field
                                    if len(match.groups()) >= 4:
                                        vlan_ports += ' ' + match.group(4).strip()
                    
                    # Limpiar datos
                    vlan_name = vlan_name.replace(',', '').strip()
                    if not vlan_name or vlan_name == '' or vlan_name.lower() in ['active', 'inactive', 'suspended']:
                        vlan_name = f'VLAN{vlan_id:04d}'
                    
                    # Validar VLAN ID
                    if 1 <= vlan_id <= 4094:
                        result = {
                            'id': vlan_id,
                            'name': vlan_name,
                            'status': vlan_status,
                            'ports': vlan_ports
                        }
                        logger.debug(f"VLAN parseada: {result}")
                        return result
                    
            except (ValueError, IndexError) as e:
                logger.debug(f"Error con patrón {i+1}: {e}")
                continue
        
        logger.debug(f"Ningún patrón coincidió para: '{line}'")
        return None
    
    def get_running_config(self) -> str:
        """Obtener configuración completa del dispositivo"""
        try:
            config = self.send_command("show running-config")
            return config
        except Exception as e:
            logger.error(f"Error obteniendo configuración: {str(e)}")
            return f"Error: {str(e)}"
    
    def create_vlan(self, vlan_id: int, vlan_name: str) -> bool:
        """Crear nueva VLAN"""
        try:
            # Validar entrada
            if not (1 <= vlan_id <= 4094):
                raise ValueError(f"VLAN ID {vlan_id} fuera de rango válido (1-4094)")
            
            if not vlan_name or not vlan_name.strip():
                raise ValueError("El nombre de VLAN no puede estar vacío")
            
            commands = [
                "configure terminal",
                f"vlan {vlan_id}",
                f"name {vlan_name}",
                "exit",
                "exit"
            ]
            
            for cmd in commands:
                response = self.send_command(cmd)
                logger.debug(f"Respuesta a '{cmd}': {response}")
                time.sleep(0.5)  # Pausa entre comandos
            
            # Verificar que se creó correctamente
            time.sleep(1)
            vlans = self.get_vlans()
            created = any(vlan['id'] == vlan_id for vlan in vlans)
            
            if created:
                logger.info(f"VLAN {vlan_id} ({vlan_name}) creada exitosamente")
                return True
            else:
                logger.error(f"VLAN {vlan_id} no se creó correctamente")
                return False
            
        except Exception as e:
            logger.error(f"Error creando VLAN {vlan_id}: {str(e)}")
            return False
    
    def delete_vlan(self, vlan_id: int) -> bool:
        """Eliminar VLAN"""
        try:
            # Validar que no sea VLAN por defecto
            if vlan_id == 1:
                raise ValueError("No se puede eliminar la VLAN por defecto")
            
            commands = [
                "configure terminal",
                f"no vlan {vlan_id}",
                "exit"
            ]
            
            for cmd in commands:
                response = self.send_command(cmd)
                logger.debug(f"Respuesta a '{cmd}': {response}")
                time.sleep(0.5)
            
            # Verificar que se eliminó
            time.sleep(1)
            vlans = self.get_vlans()
            deleted = not any(vlan['id'] == vlan_id for vlan in vlans)
            
            if deleted:
                logger.info(f"VLAN {vlan_id} eliminada exitosamente")
                return True
            else:
                logger.error(f"VLAN {vlan_id} no se eliminó correctamente")
                return False
            
        except Exception as e:
            logger.error(f"Error eliminando VLAN {vlan_id}: {str(e)}")
            return False
    
    def create_user(self, username: str, password: str, privilege: int = 1) -> bool:
        """Crear nuevo usuario"""
        try:
            # Validar entrada
            if not username or not username.strip():
                raise ValueError("El nombre de usuario no puede estar vacío")
            
            if not password or len(password) < 4:
                raise ValueError("La contraseña debe tener al menos 4 caracteres")
            
            if not (0 <= privilege <= 15):
                raise ValueError(f"Nivel de privilegio {privilege} fuera de rango (0-15)")
            
            commands = [
                "configure terminal",
                f"username {username} privilege {privilege} secret {password}",
                "exit"
            ]
            
            for cmd in commands:
                response = self.send_command(cmd)
                logger.debug(f"Respuesta a '{cmd}': {response}")
                time.sleep(0.5)
            
            # Verificar que se creó
            time.sleep(1)
            users = self.get_users()
            created = any(user['username'] == username for user in users)
            
            if created:
                logger.info(f"Usuario {username} creado exitosamente")
                return True
            else:
                logger.error(f"Usuario {username} no se creó correctamente")
                return False
            
        except Exception as e:
            logger.error(f"Error creando usuario {username}: {str(e)}")
            return False
    
    def delete_user(self, username: str) -> bool:
        """Eliminar usuario"""
        try:
            if not username or not username.strip():
                raise ValueError("El nombre de usuario no puede estar vacío")
            
            commands = [
                "configure terminal",
                f"no username {username}",
                "exit"
            ]
            
            for cmd in commands:
                response = self.send_command(cmd)
                logger.debug(f"Respuesta a '{cmd}': {response}")
                time.sleep(0.5)
            
            # Verificar que se eliminó
            time.sleep(1)
            users = self.get_users()
            deleted = not any(user['username'] == username for user in users)
            
            if deleted:
                logger.info(f"Usuario {username} eliminado exitosamente")
                return True
            else:
                logger.error(f"Usuario {username} no se eliminó correctamente")
                return False
            
        except Exception as e:
            logger.error(f"Error eliminando usuario {username}: {str(e)}")
            return False
    
    def debug_connection(self) -> Dict[str, Any]:
        """Función de debug para diagnosticar problemas de conexión"""
        debug_info = {
            'connected': self.connected,
            'device_ip': self.device_ip,
            'connection_object': self.connection is not None,
            'commands_tested': []
        }
        
        if not self.connected:
            debug_info['error'] = 'No hay conexión activa'
            return debug_info
        
        # Probar comandos básicos
        test_commands = [
            'show version | include uptime',
            'show vlan brief',
            'show running-config | include username'
        ]
        
        for cmd in test_commands:
            try:
                result = self.send_command(cmd)
                debug_info['commands_tested'].append({
                    'command': cmd,
                    'success': True,
                    'output_length': len(result),
                    'first_100_chars': result[:100] if result else 'Empty'
                })
            except Exception as e:
                debug_info['commands_tested'].append({
                    'command': cmd,
                    'success': False,
                    'error': str(e)
                })
        
        return debug_info