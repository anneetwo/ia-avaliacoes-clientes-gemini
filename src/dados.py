"""Prepara as avaliações da Olist e junta com os dados de entrega de cada pedido.

A base pública da Olist traz o comentário do cliente e também as datas reais
de entrega. Isso permite checar a IA: quando ela diz "atraso", o pedido
realmente chegou depois do prazo?
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DADOS = Path(os.getenv("OLIST_DIR", ROOT / "data"))


def carregar() -> pd.DataFrame:
    reviews = pd.read_csv(DADOS / "olist_order_reviews_dataset.csv")
    pedidos = pd.read_csv(
        DADOS / "olist_orders_dataset.csv",
        parse_dates=["order_delivered_customer_date", "order_estimated_delivery_date"],
    )
    pedidos["entregue"] = pedidos["order_delivered_customer_date"].notna()
    pedidos["atrasou"] = (
        ~pedidos["entregue"] & (pedidos["order_status"] != "canceled")
    ) | (pedidos["order_delivered_customer_date"] > pedidos["order_estimated_delivery_date"])

    df = reviews.merge(pedidos[["order_id", "order_status", "entregue", "atrasou"]], on="order_id", how="left")
    df = df.dropna(subset=["review_comment_message"])
    df["review_comment_message"] = df["review_comment_message"].str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["review_comment_message"].str.len() >= 15]
    return df.drop_duplicates("review_id")


def amostra_avaliacoes(n: int, semente: int = 42) -> pd.DataFrame:
    """Amostra estratificada pela nota, para ter reclamações e elogios na mesma proporção da base."""
    df = carregar()
    frac = min(1.0, n / len(df))
    amostra = df.groupby("review_score").sample(frac=frac, random_state=semente).sample(frac=1, random_state=semente)
    return amostra.head(n)[
        ["review_id", "order_id", "review_score", "review_comment_message", "order_status", "entregue", "atrasou"]
    ].reset_index(drop=True)
