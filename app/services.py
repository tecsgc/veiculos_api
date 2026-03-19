import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from .models import Veiculo
from .database import redis_client

#chamada de API para obter a cotação dolr em tempo real
async def atual_dolar() -> float:
    cotacao_cache = redis_client.get("cotacao_usd_brl")
    if cotacao_cache:
        return float(cotacao_cache)
   
   #tente a fonte primaria(awesomeapi), se falhar vai na fonte secundaria(frankfurter)
    async with httpx.AsyncClient() as client:
        try: 
            # recebe a resposta em json e pega o valor momentaneo do dolar para awesome api
            resp = await client.get("https://economia.awesomeapi.com.br/json/last/USD-BRL", timeout=5.0)
            resp.raise_for_status()#verifica o status 404 ou 500
            valor = float(resp.json()["USDBRL"]["bid"])
        except Exception: #se falhar, segunda opção
            # Requisição http que pega a cotação do dolar em relação ao real brasileiro
            resp = await client.get("https://api.frankfurter.app/latest?from=USD&to=BRL", timeout=5.0)
            resp.raise_for_status() #verifica o status 404 ou 500
            valor = float(resp.json()["rates"]["BRL"])

    redis_client.setex("cotacao_usd_brl", 3600, valor) # Cache por 1 hora
    return valor

#função para checar se a placa do carro é duplicado e ja está cadastrada no sistema
def placa_duplicada(db: Session, placa: str, veiculo_id: int = None):
    query = db.query(Veiculo).filter(Veiculo.placa == placa)
    if veiculo_id: #filtra o carro por id
        query = query.filter(Veiculo.id != veiculo_id)
    if query.first():
        raise HTTPException(status_code=409, detail="Essa placa ja está cadastrada no sistema, verifique as informações inseridas")
    
#função que gera um relatório por marca de veiculo
#faz a consulta no banco de dados e retorna a marca e a quantidade de veículos cadastrados de cada marca.
def relatorio_por_marca(db: Session):
    resultados = db.query(Veiculo.marca, func.count(Veiculo.id).label('total')).filter(Veiculo.ativo == True).group_by(Veiculo.marca).all()
    return [{"marca": r[0], "quantidade": r[1]} for r in resultados]