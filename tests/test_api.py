import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine, SessionLocal
from app.services import placa_duplicada
from fastapi import HTTPException

client = TestClient(app)

@pytest.fixture(scope="module")
#cria um banco de dados temporario
def db_session():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
#automatiza o processo de login ADMIN, token pronto nas requisições
def token_admin():
    response = client.post("/token", data={"username": "admin", "password": "123"})
    return response.json()["access_token"]

@pytest.fixture
#automatiza o processo de login USER, token pronto nas requisições
def token_user():
    response = client.post("/token", data={"username": "user", "password": "123"})
    return response.json()["access_token"]

# ------------------ testes de serviços
# validação de duplicidades de placa
def validar_duplicidade_placa(db_session):
    from app.models import Veiculo
    v = Veiculo(marca="Fiat", ano=2020, cor="Preto", placa="AAB-1011", preco_usd=40000)
    db_session.add(v)
    db_session.commit()
    
    with pytest.raises(HTTPException) as exc_info:
        check_placa_duplicada(db_session, "AAB-1011")
    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Essa placa ja é cadastrada, verifique os dados cadastrados"

#------------------ testes de Controllers
#acesso sem token
def acesso_negado_sem_token():
    response = client.get("/veiculos")
    assert response.status_code == 401

#acesso proibido para usuarios que não são admin
def acesso_proibido_user(token_user):
    headers = {"Authorization": f"Bearer {token_user}"}
    payload = {"marca": "VW", "ano": 2022, "cor": "Branco", "placa": "XYZ-9999", "preco_brl": 50000}
    response = client.post("/veiculos", json=payload, headers=headers)
    assert response.status_code == 403

#teste de PUT invalido
def put_invalido_falha(token_admin):
    headers = {"Authorization": f"Bearer {token_admin}"}
    response = client.put("/veiculos/999", json={"marca": "Ford"}, headers=headers)
    assert response.status_code == 422 # Pydantic Validation Error

# --------------- teste ponta a ponta (integração)
def fluxo_completo(token_admin):
    headers = {"Authorization": f"Bearer {token_admin}"}
    
    # 1. criar novo veículo
    payload = {"marca": "Honda", "ano": 2023, "cor": "Prata", "placa": "HND-0001", "preco_brl": 100000}
    res_create = client.post("/veiculos", json=payload, headers=headers)
    assert res_create.status_code == 201
    veiculo_id = res_create.json()["id"]
    
    # 2. listar veiculos com filtros
    res_list = client.get("/veiculos?marca=Honda", headers=headers)
    assert res_list.status_code == 200
    assert len(res_list.json()) > 0
    
    # 3. detalhes dos veiculos
    res_detail = client.get(f"/veiculos/{veiculo_id}", headers=headers)
    assert res_detail.status_code == 200
    assert res_detail.json()["placa"] == "HHH-0001"