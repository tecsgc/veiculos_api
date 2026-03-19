from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

# Essa base é para compartilhar atributos comuns
class VeiculoBase(BaseModel):
    marca: str = Field(..., min_length=2, description="Marca")
    ano: int = Field(..., ge=1886, le=2100, description="Ano da fabricação")
    cor: str = Field(..., min_length=2, description="Cor predominante do veiculo")
    placa: str = Field(..., min_length=7, max_length=8, description="Placa do veículo")

# Payload exigidos no POST e no PUT
class VeiculoCreate(VeiculoBase):
    preco_brl: float = Field(..., gt=0, description="Preço do veículo em Real")

# Classe do schema especifico para PUT 
class VeiculoUpdate(VeiculoCreate):
    pass

# Payload flexível para o PATCH (todos esses campos são opcionais)
class VeiculoPatch(BaseModel):
    marca: Optional[str] = Field(None, min_length=2)
    ano: Optional[int] = Field(None, ge=1886, le=2100)
    cor: Optional[str] = Field(None, min_length=2)
    placa: Optional[str] = Field(None, min_length=7, max_length=8)
    preco_brl: Optional[float] = Field(None, gt=0)

# Resposta da API, devolução ao usuario de acordo com o perfil dele
class VeiculoResponse(VeiculoBase):
    id: int
    preco_usd: float
    ativo: bool

    # Essa é a configuração do Pydantic v2, serve para ler dados de objetos do SQLAlchemy 
    model_config = ConfigDict(from_attributes=True)