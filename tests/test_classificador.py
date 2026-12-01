"""Testes sem chamar a API: um cliente falso simula as respostas do Gemini."""
import json
from types import SimpleNamespace

import pandas as pd

from src.analise import metricas, sentimento_esperado
from src.classificador import classificar_lote


class ClienteFalso:
    def __init__(self, respostas):
        self._respostas = list(respostas)
        self.chamadas = 0
        self.models = self

    def generate_content(self, model, contents, config):
        self.chamadas += 1
        return SimpleNamespace(text=self._respostas.pop(0))


LOTE = pd.DataFrame({"review_id": ["a", "b"], "review_comment_message": ["Não chegou", "Adorei"]})
VALIDA = json.dumps({"classificacoes": [
    {"review_id": "a", "motivo": "atraso_ou_nao_entrega", "sentimento": "negativo", "urgencia": "alta", "resumo": "Produto não chegou"},
    {"review_id": "b", "motivo": "elogio", "sentimento": "positivo", "urgencia": "baixa", "resumo": "Cliente satisfeito"},
    {"review_id": "x", "motivo": "outro", "sentimento": "neutro", "urgencia": "baixa", "resumo": "id inventado"},
]})


def test_resposta_valida_ignora_ids_inventados():
    out = classificar_lote(ClienteFalso([VALIDA]), LOTE)
    assert [c["review_id"] for c in out] == ["a", "b"]


def test_resposta_fora_do_esquema_tenta_de_novo():
    invalida = json.dumps({"classificacoes": [{"review_id": "a", "motivo": "inventado"}]})
    cliente = ClienteFalso([invalida, VALIDA])
    out = classificar_lote(cliente, LOTE)
    assert cliente.chamadas == 2 and len(out) == 2


def test_sentimento_esperado_pela_nota():
    assert [sentimento_esperado(n) for n in (1, 3, 5)] == ["negativo", "neutro", "positivo"]


def test_metricas():
    df = pd.DataFrame({
        "review_score": [1, 1, 5, 2],
        "sentimento": ["negativo", "negativo", "positivo", "positivo"],
        "motivo": ["atraso_ou_nao_entrega", "produto_com_defeito", "elogio", "atraso_ou_nao_entrega"],
        "atrasou": [True, True, False, False],
    })
    m = metricas(df)
    assert m["acerto_sentimento_notas_1_2_4_5"] == 0.75
    assert m["precisao_motivo_atraso"] == 0.5
    assert m["recall_atraso_em_reclamacoes"] == 0.5
