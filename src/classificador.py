"""Classifica as avaliações com o Gemini, em lotes, com saída estruturada.

Uso:
    export GEMINI_API_KEY=...          # chave do Google AI Studio
    python -m src.classificador --n 600

A chave nunca fica no código: vem da variável de ambiente (ou do segredo
GEMINI_API_KEY no GitHub Actions).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import time
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from src.dados import amostra_avaliacoes
from src.esquema import Lote

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
SAIDA = ROOT / "resultados" / "classificacoes.csv"
MODELO = os.getenv("GEMINI_MODEL") or "gemini-3.6-flash"

INSTRUCOES = """Você é analista de experiência do cliente de um marketplace brasileiro.
Classifique cada comentário de avaliação abaixo.

Regras:
- "motivo" é o problema principal relatado. Se o cliente só elogia, use "elogio".
- Atraso, produto que não chegou ou entrega fora do prazo: "atraso_ou_nao_entrega".
- Recebeu só parte dos itens: "pedido_incompleto".
- Não invente informação que não está no comentário.
- Devolva exatamente um item por review_id recebido.

Comentários (JSON):
"""


def classificar_lote(cliente, lote: pd.DataFrame, tentativas: int = 4) -> list[dict]:
    from google.genai import types

    entrada = lote[["review_id", "review_comment_message"]].rename(columns={"review_comment_message": "comentario"})
    prompt = INSTRUCOES + entrada.to_json(orient="records", force_ascii=False)
    config = types.GenerateContentConfig(
        temperature=0,
        response_mime_type="application/json",
        response_schema=Lote,
    )
    for tentativa in range(1, tentativas + 1):
        try:
            resp = cliente.models.generate_content(model=MODELO, contents=prompt, config=config)
            resultado = Lote.model_validate_json(resp.text)
            esperados = set(lote["review_id"])
            return [c.model_dump() for c in resultado.classificacoes if c.review_id in esperados]
        except (ValidationError, json.JSONDecodeError) as erro:
            log.warning("Resposta fora do formato (tentativa %s): %s", tentativa, erro)
        except Exception as erro:  # limites de uso e erros temporários da API
            espera = 10 * tentativa
            log.warning("Erro da API (tentativa %s), aguardando %ss: %s", tentativa, espera, erro)
            time.sleep(espera)
    log.error("Lote descartado após %s tentativas", tentativas)
    return []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=600, help="quantidade de avaliações")
    parser.add_argument("--lote", type=int, default=25, help="avaliações por chamada à API")
    args = parser.parse_args()

    from google import genai

    cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    avaliacoes = amostra_avaliacoes(args.n)
    log.info("Classificando %s avaliações com %s", len(avaliacoes), MODELO)

    resultados = []
    for inicio in range(0, len(avaliacoes), args.lote):
        lote = avaliacoes.iloc[inicio : inicio + args.lote]
        resultados.extend(classificar_lote(cliente, lote))
        log.info("%s/%s classificadas", len(resultados), len(avaliacoes))
        time.sleep(1)  # respeita o limite de requisições por minuto

    SAIDA.parent.mkdir(exist_ok=True)
    classificadas = avaliacoes.merge(pd.DataFrame(resultados), on="review_id", how="inner")
    classificadas.to_csv(SAIDA, index=False)
    log.info("Salvo em %s (%s linhas)", SAIDA, len(classificadas))


if __name__ == "__main__":
    main()
