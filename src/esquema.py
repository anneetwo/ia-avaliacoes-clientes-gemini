"""Formato da resposta que o Gemini precisa devolver para cada avaliação.

O modelo é obrigado a seguir este esquema (saída estruturada em JSON), então
a resposta sempre traz as mesmas colunas e só valores permitidos.
"""
from typing import Literal

from pydantic import BaseModel, Field

Motivo = Literal[
    "atraso_ou_nao_entrega",
    "produto_com_defeito",
    "produto_diferente_do_anunciado",
    "pedido_incompleto",
    "atendimento_do_vendedor",
    "qualidade_abaixo_do_esperado",
    "elogio",
    "outro",
]


class Classificacao(BaseModel):
    review_id: str = Field(description="O mesmo review_id recebido na entrada.")
    motivo: Motivo = Field(description="Motivo principal do comentário. Use 'elogio' quando não houver reclamação.")
    sentimento: Literal["negativo", "neutro", "positivo"]
    urgencia: Literal["alta", "media", "baixa"] = Field(
        description="Alta: cliente sem o produto ou pedindo solução. Média: problema já resolvido ou contornável. Baixa: elogio ou comentário geral."
    )
    resumo: str = Field(description="Resumo do comentário em até 12 palavras, em português.")


class Lote(BaseModel):
    classificacoes: list[Classificacao]
