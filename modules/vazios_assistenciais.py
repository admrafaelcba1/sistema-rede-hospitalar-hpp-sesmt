import streamlit as st
import plotly.express as px
from ui.layout import hero
from services.storage import load_table
from services.indicadores import ranking_regioes_criticas


def render():
    hero("Vazios Assistenciais de Média e Alta Complexidade", "Matriz regional de vazios, gravidade e ranking preliminar de regiões críticas.")
    df = load_table("vazios")
    regiao = st.multiselect("Região de saúde", sorted(df["regiao"].unique()))
    f = df.copy()
    if regiao:
        f = f[f["regiao"].isin(regiao)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Vazios críticos", int((f["gravidade"] == "crítico").sum()))
    c2.metric("Vazios altos", int((f["gravidade"] == "alto").sum()))
    c3.metric("Vazios moderados", int((f["gravidade"] == "moderado").sum()))
    c4.metric("Vazios baixos", int((f["gravidade"] == "baixo").sum()))

    pivot = f.pivot_table(index="regiao", columns="item", values="nota", aggfunc="max", fill_value=0)
    fig = px.imshow(pivot, text_auto=True, aspect="auto", title="Matriz de gravidade: 1 baixo | 2 moderado | 3 alto | 4 crítico")
    fig.update_layout(height=560, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Ranking de regiões críticas")
    rank = ranking_regioes_criticas()
    st.dataframe(rank, use_container_width=True, hide_index=True)

    st.subheader("Base analítica dos vazios")
    st.dataframe(f.sort_values(["nota", "regiao"], ascending=[False, True]), use_container_width=True, hide_index=True)
