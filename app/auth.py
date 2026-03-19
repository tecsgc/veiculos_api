from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt

# Constantes de Segurança 
# geração da chave via terminal (python -c "import secrets; print(secrets.token_hex(32))")
SECRET_KEY = "7ae0b85b96f3656c62c179bf4cd83725ff0d68d58b5ba461dd5fc4d415af52ec"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 45 #Tempo de expiração do token de acesso

# Define a URL que o Swagger vai chamar para gerar o token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token") #Bearer token, no cabeçalho da requisição

#cria o token de acesso
#1 Geração = O usuário faz login - cria_token gera a string
#2 Uso = O usuário envia a string em cada requisição GET/POST
#3 Validação = usuario_logado descriptografa a string - confere a validade - libera ou nao o acesso.
def cria_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})#adiciona data de expedição aos dados, 2 dias expira
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM) #pega os dados do usuário + data de expiração + SECRET_KEY e cria uma string criptografada
    return encoded_jwt

#validador que roda a requisição
def usuario_logado(token: str = Depends(oauth2_scheme)): #Token tem que ser == Depends: Extrai o token do cabeçalho
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais, seu inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decodifica e valida o JWT
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])#Se a chave estiver errada ou o tempo expirou retorna JWTError
        username: str = payload.get("sub")
        role: str = payload.get("role")
        
        if username is None or role is None:
            raise credentials_exception
        
        #Se estiver ok extrai o username e o role (perfil = ADMIN ou USER)    
        return {"username": username, "role": role}
    except JWTError: #ou erro
        raise credentials_exception

# Permissões para USER ou ADMIN
def permite_usuario(current_user: dict = Depends(usuario_logado)):
    if current_user.get("role") not in ["USER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Acesso negado, sem privilégios de usuário."
        )
    return current_user

# endpoints de escrita, permissão apenas para admin
def apenas_admin(current_user: dict = Depends(usuario_logado)):
    if current_user.get("role") != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Operação proibida, é necessário ter os privilégios de Administrador."
        )
    return current_user