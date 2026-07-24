"""
Autenticación JWT para NetAdmin API (Fase 13).
Gestiona login, tokens de acceso y verificación de credenciales con bcrypt.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config import ALGORITHM, JWT_EXPIRATION, SECRET_KEY
from app.database import obtener_conexion

security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Genera hash bcrypt de una contraseña."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verifica una contraseña contra su hash bcrypt."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def crear_usuario_admin(username: str = "admin", password: str = "admin123"):
    """Crea el usuario administrador por defecto si no existe."""
    with obtener_conexion() as conn:
        existente = conn.execute(
            "SELECT id FROM usuarios WHERE username = ?", (username,)
        ).fetchone()
        if existente:
            return
        conn.execute(
            "INSERT INTO usuarios (username, password_hash, rol) VALUES (?, ?, ?)",
            (username, hash_password(password), "admin"),
        )


def autenticar_usuario(username: str, password: str) -> Optional[dict]:
    """Valida credenciales y retorna el usuario si son correctas."""
    with obtener_conexion() as conn:
        fila = conn.execute(
            "SELECT id, username, password_hash, rol FROM usuarios WHERE username = ?",
            (username,),
        ).fetchone()
        if fila is None:
            return None
        if not verify_password(password, fila["password_hash"]):
            return None
        return {"id": fila["id"], "username": fila["username"], "rol": fila["rol"]}


def crear_token_acceso(username: str) -> dict:
    """Genera un JWT con tiempo de expiración configurable."""
    expira = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRATION)
    payload = {"sub": username, "exp": expira}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in_minutos": JWT_EXPIRATION,
    }


def obtener_usuario_actual(
    credenciales: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """Dependencia FastAPI: exige un token JWT válido."""
    if credenciales is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación requerido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            credenciales.credentials, SECRET_KEY, algorithms=[ALGORITHM]
        )
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Token inválido")
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"username": username}
