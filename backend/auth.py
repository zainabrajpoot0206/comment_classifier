from passlib.context import CryptContext

# pure python bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    # truncate to 72 chars just in case
    safe_pass = password[:72]
    return pwd_context.hash(safe_pass)

def verify_password(plain: str, hashed: str) -> bool:
    safe_pass = plain[:72]
    return pwd_context.verify(safe_pass, hashed)
