# Classificação de avaliações de clientes com IA generativa (Gemini)

[![CI](https://github.com/anneetwo/ia-avaliacoes-clientes-gemini/actions/workflows/ci.yml/badge.svg)](https://github.com/anneetwo/ia-avaliacoes-clientes-gemini/actions/workflows/ci.yml)
![Gemini](https://img.shields.io/badge/Gemini-API-8E75B2?logo=googlegemini&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-saída%20estruturada-E92063?logo=pydantic&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)

Uso a API do **Gemini** para ler comentários livres de clientes de um marketplace brasileiro e transformar cada um em dados estruturados: **motivo da reclamação, sentimento, urgência e um resumo curto**. Depois, comparo a classificação da IA com **dados reais** dos pedidos para medir se ela acerta.

**Pergunta de negócio:** por que os clientes reclamam, e dá para confiar numa IA para fazer essa triagem em escala?

## 🧠 Como funciona

```mermaid
flowchart LR
    A[Avaliações Olist<br/>comentário + nota] --> B[Amostra estratificada<br/>pela nota]
    B -->|lotes de 25| C[Gemini<br/>saída JSON com esquema]
    C -->|validação Pydantic| D[classificacoes.csv]
    E[Pedidos Olist<br/>datas reais de entrega] --> F
    D --> F[Avaliação da IA<br/>contra dados reais]
    F --> G[Métricas e gráficos]
```

1. **Dados:** comentários reais da base pública da Olist (cerca de 40 mil avaliações com texto), unidos às datas reais de entrega de cada pedido.
2. **Amostra estratificada pela nota** (1 a 5 estrelas), para manter a proporção de reclamações e elogios da base.
3. **Classificação em lotes** com o Gemini, usando **saída estruturada**: o modelo é obrigado a responder num esquema JSON definido em Pydantic (`src/esquema.py`), só com categorias permitidas.
4. **Validação:** toda resposta é validada. Se vier fora do formato, ou com um `review_id` inventado, o lote é refeito.
5. **Avaliação contra a realidade**, sem rótulo manual:
   - **Sentimento × nota** que o próprio cliente deu (1–2 = negativo, 4–5 = positivo).
   - **Motivo "atraso" × atraso real:** quando a IA diz que o problema foi atraso, o pedido realmente chegou depois do prazo? E quantas reclamações de pedidos atrasados a IA identificou como atraso?

### Categorias

`atraso_ou_nao_entrega` · `produto_com_defeito` · `produto_diferente_do_anunciado` · `pedido_incompleto` · `atendimento_do_vendedor` · `qualidade_abaixo_do_esperado` · `elogio` · `outro`

## 📊 Resultados

Os resultados aparecem em `resultados/` e `docs/` depois da primeira execução do workflow *Classificar avaliações com Gemini*:

| Arquivo | Conteúdo |
|---|---|
| `resultados/classificacoes.csv` | Cada avaliação com motivo, sentimento, urgência e resumo |
| `resultados/metricas.json` | Acerto de sentimento, precisão e recall do motivo "atraso" |
| `resultados/motivos_reclamacoes.csv` | Distribuição dos motivos entre as avaliações negativas |
| `resultados/urgencia_por_motivo.csv` | Urgência por motivo |
| `docs/motivos_reclamacoes.png` | Gráfico dos motivos de reclamação |

## 🔧 Decisões técnicas

- **Saída estruturada em vez de "pedir JSON no prompt":** o esquema é aplicado pela própria API, o que elimina respostas fora do formato na maior parte dos casos. A validação com Pydantic cobre o restante.
- **Lotes de 25 comentários por chamada:** reduzem custo e tempo em relação a uma chamada por comentário, sem perder a rastreabilidade (cada item volta com o seu `review_id`).
- **Temperatura 0:** a mesma entrada gera a mesma classificação, o que deixa os resultados reproduzíveis.
- **Avaliação com dados que já existem:** em vez de rotular centenas de comentários à mão, uso a nota do cliente e a data real de entrega como referência.
- **Testes sem chamar a API:** um cliente falso simula respostas válidas e inválidas do Gemini (`tests/`).
- **Chave fora do código:** a chave vem da variável `GEMINI_API_KEY` (segredo do GitHub Actions). O modelo pode ser trocado pela variável `GEMINI_MODEL`.

## ▶️ Como executar

### No GitHub

1. Crie uma chave em [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
2. Em *Settings → Secrets and variables → Actions*, crie o segredo `GEMINI_API_KEY`.
3. Em *Actions → Classificar avaliações com Gemini → Run workflow*.

### Localmente

```bash
pip install -r requirements.txt
# coloque olist_order_reviews_dataset.csv e olist_orders_dataset.csv em data/
export GEMINI_API_KEY=...
python -m src.classificador --n 600
python -m src.analise
pytest -q
```

## 📚 Fonte

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle), licença CC BY-NC-SA 4.0.

---

Feito por **Nubia Anne** · [Portfólio](https://anneetwo.github.io/anneetwo/) · [LinkedIn](https://www.linkedin.com/in/nubiaanne2022/)
