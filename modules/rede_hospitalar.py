import streamlit as st
import plotly.express as px
from ui.layout import hero
from services.storage import load_table
from services.indicadores import ranking_hospitais


def render():
    hero("Diagnóstico da Rede Hospitalar", "Cadastro, classificação e análise preliminar da capacidade instalada hospitalar.")
    df = ranking_hospitais()
    colf1, colf2, colf3 = st.columns(3)
    with colf1:
        regiao = st.multiselect("Região de saúde", sorted(df["regiao"].unique()))
    with colf2:
        papel = st.multiselect("Papel na rede", sorted(df["papel_rede"].unique()))
    with colf3:
        situacao = st.multiselect("Situação", sorted(df["situacao"].unique()))
    f = df.copy()
    if regiao:
        f = f[f["regiao"].isin(regiao)]
    if papel:
        f = f[f["papel_rede"].isin(papel)]
    if situacao:
        f = f[f["situacao"].isin(situacao)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Hospitais", len(f))
    c2.metric("Leitos totais", int(f["leitos_totais"].sum()))
    c3.metric("UTI total", int(f["uti_total"].sum()))
    c4.metric("Com expansão alta", int((f["capacidade_expansao"] == "alta").sum()))

    st.subheader("Ranking por capacidade instalada")
    fig = px.bar(f.head(12), x="score_capacidade", y="nome", color="papel_rede", orientation="h", text="score_capacidade")
    fig.update_layout(height=520, yaxis={"categoryorder": "total ascending"}, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Cadastro/listagem de hospitais")
    cols = ["nome", "municipio", "regiao", "tipo_hospital", "natureza_gestao", "perfil_assistencial", "vocacao_atual", "vocacao_proposta", "populacao_referencia", "leitos_clinicos", "leitos_cirurgicos", "uti_adulto", "uti_pediatrica", "uti_neonatal", "porta_urgencia", "maternidade", "centro_cirurgico", "capacidade_expansao", "situacao", "papel_rede", "score_capacidade"]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)

    st.subheader("Classificação por papel na rede")
    papel_df = f.groupby("papel_rede", as_index=False).agg(hospitais=("nome", "count"), leitos=("leitos_totais", "sum"), uti=("uti_total", "sum"))
    st.dataframe(papel_df, use_container_width=True, hide_index=True)
