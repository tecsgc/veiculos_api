from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from . import models, schemas, auth, services
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Veículos API", version="1.0")

# Endpoint de Login para gerar JWT, serve para testes rápidos
#1 Entrada de dados
#2 Verfica o nivel de acesso
#3 Valida se o usuario existe e se a senha enviada coincide com a senha salva
#4 Emite o token
#5 Responde Authorization: Bearer <token>
@app.post("/token")
async def login(form_data: auth.OAuth2PasswordRequestForm = Depends()):
    users_db = {
        "admin": {"password": "123", "role": "ADMIN"},
        "user": {"password": "123", "role": "USER"}
    }
    user = users_db.get(form_data.username)
    if not user or user["password"] != form_data.password:
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    
    token = auth.cria_token({"sub": form_data.username, "role": user["role"]})
    return {"access_token": token, "token_type": "bearer"}


# ENDPOINTS DE VEÍCULOS

#gera relatorio de marcas
@app.get("/veiculos/relatorios/por-marca")
def relatorio_marcas(db: Session = Depends(get_db), current_user = Depends(auth.permite_usuario)):
    return services.relatorio_por_marca(db)

#lista os veiculos disponíveis
@app.get("/veiculos")
def listar_veiculos(
    marca: Optional[str] = None, ano: Optional[int] = None, cor: Optional[str] = None,
    minPreco: Optional[float] = None, maxPreco: Optional[float] = None,
    skip: int = Query(0, ge=0), limit: int = Query(10, le=100), sort_by: str = "id",
    db: Session = Depends(get_db), current_user = Depends(auth.permite_usuario)
):
    query = db.query(models.Veiculo).filter(models.Veiculo.ativo == True)
    
    if marca: query = query.filter(models.Veiculo.marca.ilike(f"%{marca}%"))
    if ano: query = query.filter(models.Veiculo.ano == ano)
    if cor: query = query.filter(models.Veiculo.cor.ilike(f"%{cor}%"))
    if minPreco is not None: query = query.filter(models.Veiculo.preco_usd >= minPreco)
    if maxPreco is not None: query = query.filter(models.Veiculo.preco_usd <= maxPreco)
    
    query = query.order_by(getattr(models.Veiculo, sort_by))
    return query.offset(skip).limit(limit).all()

#obtem um veiculo pelo id
@app.get("/veiculos/{veiculo_id}")
def obter_veiculo(veiculo_id: int, db: Session = Depends(get_db), current_user = Depends(auth.permite_usuario)):
    veiculo = db.query(models.Veiculo).filter(models.Veiculo.id == veiculo_id, models.Veiculo.ativo == True).first()
    if not veiculo:
        raise HTTPException(status_code=404, detail="Veículo não encontrado")
    return veiculo

#adiciona novo veiculo
@app.post("/veiculos", status_code=201)
async def criar_veiculo(veiculo: schemas.VeiculoCreate, db: Session = Depends(get_db), current_user = Depends(auth.apenas_admin)):
    services.placa_duplicada(db, veiculo.placa)
    dolar = await services.atual_dolar()
    
    preco_usd_calc = veiculo.preco_brl / dolar
    novo_veiculo = models.Veiculo(**veiculo.dict(exclude={'preco_brl'}), preco_usd=preco_usd_calc)
    
    db.add(novo_veiculo)
    db.commit()
    db.refresh(novo_veiculo)
    return novo_veiculo

#atualiza um veiculo cadastrado
@app.put("/veiculos/{veiculo_id}")
async def atualizar_veiculo(veiculo_id: int, dados: schemas.VeiculoUpdate, db: Session = Depends(get_db), current_user = Depends(auth.apenas_admin)):
    veiculo = db.query(models.Veiculo).filter(models.Veiculo.id == veiculo_id, models.Veiculo.ativo == True).first()
    if not veiculo: raise HTTPException(status_code=404, detail="Veículo não encontrado")
    
    services.placa_duplicada(db, dados.placa, veiculo_id)
    
    #atualiza preço convertendo novamente se fornecido
    if dados.preco_brl:
        dolar = await services.atual_dolar()
        veiculo.preco_usd = dados.preco_brl / dolar
        
    for key, value in dados.dict(exclude={'preco_brl'}, exclude_unset=True).items():
        setattr(veiculo, key, value)

    db.commit()
    return veiculo

#atualiza veiculo parcialmente
@app.patch("/veiculos/{veiculo_id}")
async def atualizar_veiculo_parcial(veiculo_id: int, dados: schemas.VeiculoPatch, db: Session = Depends(get_db), current_user = Depends(auth.apenas_admin)):
    #semelhante ao PUT, mas usando exclude_unset=True do Pydantic no Schema Patch
    return await atualizar_veiculo(veiculo_id, dados, db, current_user)

#exclui um veiculo
@app.delete("/veiculos/{veiculo_id}", status_code=204)
def remover_veiculo(veiculo_id: int, db: Session = Depends(get_db), current_user = Depends(auth.apenas_admin)):
    veiculo = db.query(models.Veiculo).filter(models.Veiculo.id == veiculo_id).first()
    if not veiculo: raise HTTPException(status_code=404, detail="Veículo não encontrado")
    
    veiculo.ativo = False #del
    db.commit()
    return None