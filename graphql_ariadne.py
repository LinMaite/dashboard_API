# graphql_ariadne.py - Resolvers corregidos para conexión

from ariadne import QueryType, MutationType, make_executable_schema
import logging

logger = logging.getLogger(__name__)

# Schema GraphQL en SDL (Schema Definition Language)
type_defs = """
    type Query {
        vlans: [Vlan!]!
        vlan(vlanId: Int!): Vlan
        users: [User!]!
        user(username: String!): User
    }
    
    type Mutation {
        createVlan(vlanId: Int!, name: String!): Response!
        deleteVlan(vlanId: Int!): Response!
        createUser(username: String!, password: String!, privilege: Int = 1): Response!
        deleteUser(username: String!): Response!
    }
    
    type Vlan {
        id: Int!
        name: String!
        status: String!
        ports: String
    }
    
    type User {
        username: String!
        privilege: String!
        status: String!
    }
    
    type Response {
        success: Boolean!
        message: String!
        data: String
    }
"""

# Crear objetos de consulta y mutación
query = QueryType()
mutation = MutationType()

def get_telnet_manager(info=None):
    """Función helper para obtener telnet_manager del contexto o importación"""
    try:
        # Método 1: Obtener del contexto (preferido)
        if info and hasattr(info, 'context') and info.context:
            telnet_manager = info.context.get('telnet_manager')
            if telnet_manager:
                logger.debug("telnet_manager obtenido del contexto")
                return telnet_manager
        
        # Método 2: Importar directamente como fallback
        logger.debug("Intentando importar telnet_manager directamente")
        import sys
        if 'app' in sys.modules:
            app_module = sys.modules['app']
            telnet_manager = getattr(app_module, 'telnet_manager', None)
            if telnet_manager:
                logger.debug("telnet_manager obtenido de sys.modules")
                return telnet_manager
        
        # Método 3: Importación directa
        from app import telnet_manager
        logger.debug("telnet_manager obtenido por importación directa")
        return telnet_manager
        
    except Exception as e:
        logger.error(f"Error obteniendo telnet_manager: {str(e)}")
        return None

# Resolvers corregidos para usar el contexto:

@query.field("vlans")
def resolve_vlans(_, info):
    """Resolver para obtener todas las VLANs - CORREGIDO"""
    try:
        logger.info("=== RESOLVER VLANS INICIADO ===")
        
        telnet_manager = get_telnet_manager(info)
        
        logger.info(f"telnet_manager obtenido: {telnet_manager is not None}")
        
        if not telnet_manager:
            logger.error("telnet_manager no encontrado")
            return []
            
        logger.info(f"Verificando conexión...")
        if not telnet_manager.is_connected():
            logger.error("telnet_manager no está conectado")
            return []
        
        logger.info(f"Obteniendo VLANs...")
        vlans_data = telnet_manager.get_vlans()
        logger.info(f"GraphQL: Obtenidas {len(vlans_data)} VLANs")
        
        # Convertir a formato GraphQL
        vlans = []
        for vlan_data in vlans_data:
            vlans.append({
                "id": vlan_data['id'],
                "name": vlan_data['name'],
                "status": vlan_data['status'],
                "ports": vlan_data.get('ports', '')
            })
        
        logger.info(f"=== RESOLVER VLANS COMPLETADO: {len(vlans)} VLANs ===")
        return vlans
        
    except Exception as e:
        logger.error(f"Error en resolve_vlans: {str(e)}")
        logger.error(f"Traceback:", exc_info=True)
        return []

@query.field("users")
def resolve_users(_, info):
    """Resolver para obtener todos los usuarios - CORREGIDO"""
    try:
        telnet_manager = get_telnet_manager(info)
        
        if not telnet_manager or not telnet_manager.is_connected():
            return []
        
        users_data = telnet_manager.get_users()
        logger.info(f"GraphQL: Obtenidos {len(users_data)} usuarios")
        
        # Convertir a formato GraphQL
        users = []
        for user_data in users_data:
            users.append({
                "username": user_data['username'],
                "privilege": user_data['privilege'],
                "status": user_data['status']
            })
        
        return users
        
    except Exception as e:
        logger.error(f"Error en resolve_users: {str(e)}")
        return []

@mutation.field("createVlan")
def resolve_create_vlan(_, info, vlanId, name):
    """Resolver para crear una nueva VLAN - CORREGIDO"""
    try:
        telnet_manager = get_telnet_manager(info)
        
        # Logging detallado para debug
        logger.info(f"=== DEBUG CREATE VLAN ===")
        logger.info(f"telnet_manager obtenido: {telnet_manager is not None}")
        
        if telnet_manager:
            logger.info(f"telnet_manager.connected: {getattr(telnet_manager, 'connected', 'N/A')}")
            logger.info(f"telnet_manager.is_connected(): {telnet_manager.is_connected()}")
            logger.info(f"telnet_manager.device_ip: {getattr(telnet_manager, 'device_ip', 'N/A')}")
        
        # Validar conexión
        if not telnet_manager:
            return {
                "success": False,
                "message": "telnet_manager no encontrado en el contexto",
                "data": None
            }
            
        if not telnet_manager.is_connected():
            return {
                "success": False,
                "message": f"No hay conexión activa al dispositivo. Estado: connected={getattr(telnet_manager, 'connected', 'N/A')}, device_ip={getattr(telnet_manager, 'device_ip', 'N/A')}",
                "data": None
            }
        
        # Validar parámetros
        if not (1 <= vlanId <= 4094):
            return {
                "success": False,
                "message": f"ID de VLAN inválido: {vlanId}. Debe estar entre 1-4094",
                "data": None
            }
        
        if not name or not name.strip():
            return {
                "success": False,
                "message": "El nombre de VLAN no puede estar vacío",
                "data": None
            }
        
        # Verificar si la VLAN ya existe
        existing_vlans = telnet_manager.get_vlans()
        if any(vlan['id'] == vlanId for vlan in existing_vlans):
            return {
                "success": False,
                "message": f"La VLAN {vlanId} ya existe",
                "data": None
            }
        
        # Limpiar nombre
        clean_name = name.strip().replace(' ', '_')
        
        logger.info(f"GraphQL: Creando VLAN {vlanId} con nombre '{clean_name}'")
        
        # Crear VLAN
        success = telnet_manager.create_vlan(vlanId, clean_name)
        
        if success:
            return {
                "success": True,
                "message": f"VLAN {vlanId} ({clean_name}) creada exitosamente",
                "data": f'{{"vlan_id": {vlanId}, "name": "{clean_name}"}}'
            }
        else:
            return {
                "success": False,
                "message": f"Error creando VLAN {vlanId}. Verifique logs del servidor",
                "data": None
            }
            
    except Exception as e:
        logger.error(f"Error en createVlan mutation: {str(e)}")
        return {
            "success": False,
            "message": f"Error interno: {str(e)}",
            "data": None
        }
@mutation.field("deleteVlan")
def resolve_delete_vlan(_, info, vlanId):
    """Resolver para eliminar una VLAN"""
    try:
        telnet_manager = get_telnet_manager(info)
        
        logger.info(f"=== DEBUG DELETE VLAN ===")
        logger.info(f"Solicitado eliminar VLAN: {vlanId}")
        logger.info(f"telnet_manager obtenido: {telnet_manager is not None}")
        
        # Validar conexión
        if not telnet_manager:
            return {
                "success": False,
                "message": "telnet_manager no encontrado en el contexto"
            }
            
        if not telnet_manager.is_connected():
            return {
                "success": False,
                "message": f"No hay conexión activa al dispositivo"
            }
        
        # Validar que no sea VLAN por defecto
        if vlanId == 1:
            return {
                "success": False,
                "message": "No se puede eliminar la VLAN por defecto (1)"
            }
        
        # Validar que no sean VLANs reservadas
        if 1002 <= vlanId <= 1005:
            return {
                "success": False,
                "message": f"No se puede eliminar la VLAN reservada {vlanId}"
            }
        
        # Verificar que la VLAN existe
        existing_vlans = telnet_manager.get_vlans()
        vlan_exists = any(vlan['id'] == vlanId for vlan in existing_vlans)
        
        if not vlan_exists:
            return {
                "success": False,
                "message": f"La VLAN {vlanId} no existe"
            }
        
        logger.info(f"GraphQL: Eliminando VLAN {vlanId}")
        
        # Eliminar VLAN
        success = telnet_manager.delete_vlan(vlanId)
        
        if success:
            return {
                "success": True,
                "message": f"VLAN {vlanId} eliminada exitosamente"
            }
        else:
            return {
                "success": False,
                "message": f"Error eliminando VLAN {vlanId}. Verifique logs del servidor"
            }
            
    except Exception as e:
        logger.error(f"Error en deleteVlan mutation: {str(e)}")
        return {
            "success": False,
            "message": f"Error interno: {str(e)}"
        }

@mutation.field("deleteUser")
def resolve_delete_user(_, info, username):
    """Resolver para eliminar un usuario"""
    try:
        telnet_manager = get_telnet_manager(info)
        
        logger.info(f"=== DEBUG DELETE USER ===")
        logger.info(f"Solicitado eliminar usuario: {username}")
        
        # Validar conexión
        if not telnet_manager:
            return {
                "success": False,
                "message": "telnet_manager no encontrado en el contexto"
            }
            
        if not telnet_manager.is_connected():
            return {
                "success": False,
                "message": "No hay conexión activa al dispositivo"
            }
        
        if not username or not username.strip():
            return {
                "success": False,
                "message": "El nombre de usuario no puede estar vacío"
            }
        
        # Verificar que el usuario existe
        existing_users = telnet_manager.get_users()
        user_exists = any(user['username'] == username for user in existing_users)
        
        if not user_exists:
            return {
                "success": False,
                "message": f"El usuario '{username}' no existe"
            }
        
        logger.info(f"GraphQL: Eliminando usuario '{username}'")
        
        # Eliminar usuario
        success = telnet_manager.delete_user(username)
        
        if success:
            return {
                "success": True,
                "message": f"Usuario '{username}' eliminado exitosamente"
            }
        else:
            return {
                "success": False,
                "message": f"Error eliminando usuario '{username}'. Verifique logs del servidor"
            }
            
    except Exception as e:
        logger.error(f"Error en deleteUser mutation: {str(e)}")
        return {
            "success": False,
            "message": f"Error interno: {str(e)}"
        }

@mutation.field("createUser")
def resolve_create_user(_, info, username, password, privilege=1):
    """Resolver para crear un nuevo usuario - CORREGIDO"""
    try:
        telnet_manager = get_telnet_manager(info)
        
        # Logging detallado para debug
        logger.info(f"=== DEBUG CREATE USER ===")
        logger.info(f"Solicitado crear usuario: {username}")
        logger.info(f"telnet_manager obtenido: {telnet_manager is not None}")
        
        if telnet_manager:
            logger.info(f"telnet_manager.connected: {getattr(telnet_manager, 'connected', 'N/A')}")
            logger.info(f"telnet_manager.is_connected(): {telnet_manager.is_connected()}")
            logger.info(f"telnet_manager.device_ip: {getattr(telnet_manager, 'device_ip', 'N/A')}")
        
        # Validar conexión
        if not telnet_manager:
            return {
                "success": False,
                "message": "telnet_manager no encontrado en el contexto",
                "data": None
            }
            
        if not telnet_manager.is_connected():
            return {
                "success": False,
                "message": f"No hay conexión activa al dispositivo. Estado: connected={getattr(telnet_manager, 'connected', 'N/A')}, device_ip={getattr(telnet_manager, 'device_ip', 'N/A')}",
                "data": None
            }
        
        # Validar parámetros
        if not username or not username.strip():
            return {
                "success": False,
                "message": "El nombre de usuario no puede estar vacío",
                "data": None
            }
        
        if not password or len(password) < 4:
            return {
                "success": False,
                "message": "La contraseña debe tener al menos 4 caracteres",
                "data": None
            }
        
        if not (0 <= privilege <= 15):
            return {
                "success": False,
                "message": f"Nivel de privilegio inválido: {privilege}. Debe estar entre 0-15",
                "data": None
            }
        
        # Verificar si el usuario ya existe
        existing_users = telnet_manager.get_users()
        if any(user['username'] == username for user in existing_users):
            return {
                "success": False,
                "message": f"El usuario '{username}' ya existe",
                "data": None
            }
        
        logger.info(f"GraphQL: Creando usuario '{username}' con privilegio {privilege}")
        
        # Crear usuario
        success = telnet_manager.create_user(username, password, privilege)
        
        if success:
            return {
                "success": True,
                "message": f"Usuario '{username}' creado exitosamente",
                "data": f'{{"username": "{username}", "privilege": {privilege}}}'
            }
        else:
            return {
                "success": False,
                "message": f"Error creando usuario '{username}'. Verifique logs del servidor",
                "data": None
            }
            
    except Exception as e:
        logger.error(f"Error en createUser mutation: {str(e)}")
        return {
            "success": False,
            "message": f"Error interno: {str(e)}",
            "data": None
        }
    
def check_and_report_connection():
    """Verificar conexión y dar reporte detallado"""
    try:
        telnet_manager = get_telnet_manager()
        
        report = {
            'telnet_manager_found': telnet_manager is not None,
            'connection_object': None,
            'is_connected_result': None,
            'device_ip': None,
            'connected_flag': None,
        }
        
        if telnet_manager:
            report['connection_object'] = telnet_manager.connection is not None
            report['device_ip'] = getattr(telnet_manager, 'device_ip', None)
            report['connected_flag'] = getattr(telnet_manager, 'connected', None)
            
            try:
                report['is_connected_result'] = telnet_manager.is_connected()
            except Exception as e:
                report['is_connected_error'] = str(e)
        
        logger.info(f"Connection report: {report}")
        return report
        
    except Exception as e:
        logger.error(f"Error in connection check: {str(e)}")
        return {'error': str(e)}

# Modifica el resolver createUser para usar el reporte:

@mutation.field("createUser")
def resolve_create_user(_, info, username, password, privilege=1):
    """Resolver para crear un nuevo usuario con diagnóstico mejorado"""
    try:
        # Reporte detallado de conexión
        connection_report = check_and_report_connection()
        logger.info(f"=== DIAGNÓSTICO CONEXIÓN CREATE USER ===")
        logger.info(f"Usuario solicitado: {username}")
        logger.info(f"Reporte conexión: {connection_report}")
        
        telnet_manager = get_telnet_manager()
        
        # Validar conexión con más detalle
        if not telnet_manager:
            return {
                "success": False,
                "message": f"telnet_manager no encontrado. Reporte: {connection_report}",
                "data": None
            }
        
        # Intentar verificar conexión
        try:
            is_connected = telnet_manager.is_connected()
        except Exception as conn_error:
            return {
                "success": False,
                "message": f"Error verificando conexión: {str(conn_error)}. Reporte: {connection_report}",
                "data": None
            }
            
        if not is_connected:
            return {
                "success": False,
                "message": f"No hay conexión activa. Reporte: {connection_report}. Intente reconectarse.",
                "data": None
            }
        
        # Validar parámetros
        if not username or not username.strip():
            return {
                "success": False,
                "message": "El nombre de usuario no puede estar vacío",
                "data": None
            }
        
        if not password or len(password) < 4:
            return {
                "success": False,
                "message": "La contraseña debe tener al menos 4 caracteres",
                "data": None
            }
        
        if not (0 <= privilege <= 15):
            return {
                "success": False,
                "message": f"Nivel de privilegio inválido: {privilege}. Debe estar entre 0-15",
                "data": None
            }
        
        # Verificar si el usuario ya existe
        try:
            existing_users = telnet_manager.get_users()
        except Exception as users_error:
            return {
                "success": False,
                "message": f"Error obteniendo usuarios existentes: {str(users_error)}",
                "data": None
            }
            
        if any(user['username'] == username for user in existing_users):
            return {
                "success": False,
                "message": f"El usuario '{username}' ya existe",
                "data": None
            }
        
        logger.info(f"GraphQL: Creando usuario '{username}' con privilegio {privilege}")
        
        # Crear usuario
        try:
            success = telnet_manager.create_user(username, password, privilege)
        except Exception as create_error:
            return {
                "success": False,
                "message": f"Error en create_user: {str(create_error)}",
                "data": None
            }
        
        if success:
            return {
                "success": True,
                "message": f"Usuario '{username}' creado exitosamente",
                "data": f'{{"username": "{username}", "privilege": {privilege}}}'
            }
        else:
            return {
                "success": False,
                "message": f"Error creando usuario '{username}'. El comando falló en el switch.",
                "data": None
            }
            
    except Exception as e:
        logger.error(f"Error general en createUser mutation: {str(e)}")
        return {
            "success": False,
            "message": f"Error interno: {str(e)}",
            "data": None
        }

@mutation.field("deleteUser")
def resolve_delete_user(_, info, username):
    """Resolver para eliminar un usuario"""
    try:
        telnet_manager = get_telnet_manager()
        
        # Validar conexión
        if not telnet_manager or not telnet_manager.is_connected():
            return {
                "success": False,
                "message": "No hay conexión activa al dispositivo",
                "data": None
            }
        
        if not username or not username.strip():
            return {
                "success": False,
                "message": "El nombre de usuario no puede estar vacío",
                "data": None
            }
        
        # Verificar que el usuario existe
        existing_users = telnet_manager.get_users()
        user_exists = any(user['username'] == username for user in existing_users)
        
        if not user_exists:
            return {
                "success": False,
                "message": f"El usuario '{username}' no existe",
                "data": None
            }
        
        logger.info(f"GraphQL: Eliminando usuario '{username}'")
        
        # Eliminar usuario
        success = telnet_manager.delete_user(username)
        
        if success:
            return {
                "success": True,
                "message": f"Usuario '{username}' eliminado exitosamente",
                "data": f'{{"username": "{username}"}}'
            }
        else:
            return {
                "success": False,
                "message": f"Error eliminando usuario '{username}'. Verifique logs del servidor",
                "data": None
            }
            
    except Exception as e:
        logger.error(f"Error en deleteUser mutation: {str(e)}")
        return {
            "success": False,
            "message": f"Error interno: {str(e)}",
            "data": None
        }

# Crear el schema ejecutable
schema = make_executable_schema(type_defs, query, mutation)