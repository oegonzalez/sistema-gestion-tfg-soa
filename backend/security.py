from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
import requests
import os

# --- CONFIGURACIÓN DE RED ---
# 1. URL EXTERNA: Para que tu navegador sepa dónde ir a loguearse (localhost)
KEYCLOAK_EXTERNAL_URL = os.getenv("KEYCLOAK_EXTERNAL_URL", "http://localhost:8080/realms/gestion-tfg")

# 2. URL INTERNA: Para que Python (dentro de Docker) pueda validar el token
# Por defecto intenta conectar al servicio 'keycloak' de Docker.
KEYCLOAK_INTERNAL_URL = os.getenv("KEYCLOAK_INTERNAL_URL", "http://keycloak:8080/realms/gestion-tfg")

# El navegador usará la externa
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{KEYCLOAK_EXTERNAL_URL}/protocol/openid-connect/token")

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales jajaja",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Python usa la INTERNA para pedir las claves
        certs_url = f"{KEYCLOAK_INTERNAL_URL}/protocol/openid-connect/certs"
        
        try:
            response = requests.get(certs_url, timeout=5)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"❌ Error conectando con Keycloak ({certs_url}): {e}")
            raise HTTPException(status_code=503, detail="Error de conexión interna con Keycloak")

        jwks = response.json()
        unverified_header = jwt.get_unverified_header(token)
        rsa_key = {}
        
        for key in jwks["keys"]:
            if key["kid"] == unverified_header["kid"]:
                rsa_key = {
                    "kty": key["kty"],
                    "kid": key["kid"],
                    "use": key["use"],
                    "n": key["n"],
                    "e": key["e"]
                }
        
        if not rsa_key:
            raise credentials_exception

        # --- VALIDACIÓN DEL TOKEN ---
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            audience="account", 
            options={
                "verify_signature": True,
                "verify_aud": False,       # No ser estrictos con la audiencia
                "verify_iss": False        # <--- ESTO ES VITAL: Ignorar si viene de localhost o keycloak
            }
        )
        
        return {
            "username": payload.get("preferred_username"), 
            "id": payload.get("sub"), 
            "roles": payload.get("realm_access", {}).get("roles", [])
        }

    except JWTError as e:
        print(f"⚠️ Error decodificando JWT: {e}")
        raise credentials_exception



class RoleChecker:
    def __init__(self, allowed_roles: list):
        self.allowed_roles = allowed_roles

    def __call__(self, user: dict = Depends(get_current_user)):
        # Obtenemos los roles del usuario (que vienen de Keycloak)
        user_roles = user.get("roles", [])
        
        # Comprobamos si tiene al menos uno de los roles permitidos
        # Usamos sets para ver si hay intersección
        if not set(self.allowed_roles).intersection(user_roles):
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No tienes permisos suficientes. Se requiere uno de estos roles: {self.allowed_roles}"
            )
        return user