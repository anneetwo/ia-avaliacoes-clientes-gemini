"""Avalia a qualidade da classificação e gera as tabelas e gráficos do README.

Duas checagens contra dados reais, sem rótulo manual:
1. Sentimento x nota de 1 a 5 dada pelo próprio cliente.
2. Motivo "atraso_ou_nao_entrega" x atraso real do pedido (data de entrega > prazo).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "resultados"
DOCS = ROOT / "docs"


def sentimento_esperado(nota: int) -> str:
    return "negativo" if nota <= 2 else ("neutro" if nota == 3 else "positivo")


def metricas(df: pd.DataFrame) -> dict:
    nota_extrema = df[df["review_score"] != 3]
    acerto_sentimento = (nota_extrema["sentimento"] == nota_extrema["review_score"].map(sentimento_esperado)).mean()

    disse_atraso = df["motivo"] == "atraso_ou_nao_entrega"
    precisao_atraso = df.loc[disse_atraso, "atrasou"].mean()
    reclamacoes_com_atraso = df[(df["review_score"] <= 2) & df["atrasou"]]
    recall_atraso = (reclamacoes_com_atraso["motivo"] == "atraso_ou_nao_entrega").mean()

    return {
        "avaliacoes_classificadas": int(len(df)),
        "acerto_sentimento_notas_1_2_4_5": round(float(acerto_sentimento), 3),
        "precisao_motivo_atraso": round(float(precisao_atraso), 3),
        "recall_atraso_em_reclamacoes": round(float(recall_atraso), 3),
    }


def main() -> None:
    df = pd.read_csv(RES / "classificacoes.csv")
    m = metricas(df)
    (RES / "metricas.json").write_text(json.dumps(m, indent=2, ensure_ascii=False))
    print(json.dumps(m, indent=2, ensure_ascii=False))

    negativas = df[df["sentimento"] == "negativo"]
    motivos = (negativas["motivo"].value_counts(normalize=True) * 100).round(1).rename("pct_reclamacoes")
    motivos.to_frame().to_csv(RES / "motivos_reclamacoes.csv")
    urgencia = pd.crosstab(df["motivo"], df["urgencia"])
    urgencia.to_csv(RES / "urgencia_por_motivo.csv")

    DOCS.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    dados = motivos.sort_values()
    ax.barh([m.replace("_", " ") for m in dados.index], dados.values, color="#BE185D")
    ax.set_xlabel("% das avaliações negativas")
    ax.set_title("Por que os clientes reclamam (classificado pelo Gemini)", loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    for i, v in enumerate(dados.values):
        ax.text(v + 0.5, i, f"{v:.0f}%", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(DOCS / "motivos_reclamacoes.png", dpi=130)


if __name__ == "__main__":
    main()
