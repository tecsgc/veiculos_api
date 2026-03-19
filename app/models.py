from sqlalchemy import Column, Integer, String, Float, Boolean
from .database import Base

#responsável pela criação de veículos
class Veiculo(Base):
    __tablename__ = "veiculos" #tabela veiculos

    id = Column(Integer, primary_key=True, index=True)
    marca = Column(String, index=True)
    ano = Column(Integer, index=True)
    cor = Column(String)
    placa = Column(String, unique=True, index=True)
    preco_usd = Column(Float) # Esse preço é armazenado sempre na moeda dolar
    ativo = Column(Boolean, default=True) # Delete del