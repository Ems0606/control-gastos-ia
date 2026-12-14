"""Hash de contraseñas y tokens de sesión (RN-10, RN-12). Solo biblioteca estándar."""
import hashlib
import hmac
import secrets

ITERACIONES = 100_000


def hashear(contrasena: str) -> str:
    sal = secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, ITERACIONES)
    return f"pbkdf2${ITERACIONES}${sal.hex()}${h.hex()}"


def verificar(contrasena: str, guardado: str) -> bool:
    try:
        _, iteraciones, sal, h = guardado.split("$")
        calculado = hashlib.pbkdf2_hmac(
            "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal), int(iteraciones)
        )
        return hmac.compare_digest(calculado.hex(), h)
    except (ValueError, TypeError):
        return False


def nuevo_token() -> str:
    return secrets.token_urlsafe(32)
