import streamlit as st
import plotly.express as px
from ui.layout import hero
from services.storage import load_table


def render():
    hero("Atenção Especializada", "Oferta regional de especialidades, concentração em polos e dependência de referência externa.")
    df = load_table("especialidades")
    regiao = st.multiselect("Filtrar região", sorted(df["regiao"].unique()))
    esp = st.multiselect("Filtrar especialidade", sorted(df["especialidade"].unique()))
    f = df.copy()
    if regiao:
        f = f[f["regiao"].isin(regiao)]
    if esp:
        f = f[f["especialidade"].isin(esp)]

    c1, c2, c3 = st.columns(3)
    c1.metric("Regiões com oferta baixa/ausente", f[f["oferta"] < f["demanda_estimativa"]]["regiao"].nunique())
    c2.metric("Especialidades ausentes", len(f[f["oferta"] == 0]))
    c3.metric("Dependência externa alta", len(f[f["dependencia_externa"] == "alta"]))

    pivot = f.pivot_table(index="regiao", columns="especialidade", values="oferta", aggfunc="sum", fill_value=0)
    st.subheader("Mapa/tabela de oferta de especialidades por região")
    fig = px.imshow(pivot, text_auto=True, aspect="auto", title="Oferta simulada por região e especialidade")
    fig.update_layout(height=560, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Tabela analítica")
    st.dataframe(f.sort_values(["dependencia_externa", "regiao", "especialidade"]), use_container_width=True, hide_index=True)
