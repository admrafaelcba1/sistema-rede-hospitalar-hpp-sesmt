import streamlit as st
import plotly.express as px
from ui.layout import hero
from services.storage import load_table
from services.indicadores import fmt_int


def render():
    hero("Alta Complexidade", "Serviços estratégicos, regiões descobertas, população estimada descoberta e prioridade de implantação.")
    df = load_table("alta_complexidade")
    servico = st.selectbox("Serviço estratégico", ["Todos"] + sorted(df["servico"].unique()))
    f = df if servico == "Todos" else df[df["servico"] == servico]

    c1, c2, c3 = st.columns(3)
    c1.metric("Regiões com serviço", f[f["possui"] == 1]["regiao"].nunique())
    c2.metric("Regiões descobertas", f[f["possui"] == 0]["regiao"].nunique())
    c3.metric("População descoberta", fmt_int(f["populacao_descoberta"].sum()))

    resumo = df.groupby("servico", as_index=False).agg(regioes_com_servico=("possui", "sum"), populacao_descoberta=("populacao_descoberta", "sum"))
    fig = px.bar(resumo.sort_values("populacao_descoberta", ascending=False), x="servico", y="populacao_descoberta", text="populacao_descoberta", title="População descoberta estimada por serviço")
    fig.update_layout(height=430, xaxis_tickangle=-35, margin=dict(l=10, r=10, t=55, b=80))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Matriz de alta complexidade")
    matriz = df.pivot_table(index="regiao", columns="servico", values="possui", aggfunc="max", fill_value=0)
    fig2 = px.imshow(matriz, text_auto=True, aspect="auto", title="Presença do serviço: 1 = possui | 0 = descoberto")
    fig2.update_layout(height=560, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig2, use_container_width=True)

    st.dataframe(f.sort_values(["possui", "prioridade", "regiao"]), use_container_width=True, hide_index=True)
