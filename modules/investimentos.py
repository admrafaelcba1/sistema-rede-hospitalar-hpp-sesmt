import streamlit as st
import plotly.express as px
from ui.layout import hero
from services.indicadores import fmt_money, projetos_com_indice


def render():
    hero("Carteira Preliminar de Investimentos", "Projetos estruturantes sugeridos com base nos vazios assistenciais simulados, com índice preliminar de eficiência.")
    df = projetos_com_indice()
    prioridade = st.multiselect("Prioridade", sorted(df["prioridade"].unique()))
    regiao = st.multiselect("Região", sorted(df["regiao"].unique()))
    vazio = st.multiselect("Vazio relacionado", sorted(df["vazio_relacionado"].unique()))
    f = df.copy()
    if prioridade:
        f = f[f["prioridade"].isin(prioridade)]
    if regiao:
        f = f[f["regiao"].isin(regiao)]
    if vazio:
        f = f[f["vazio_relacionado"].isin(vazio)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Projetos", len(f))
    c2.metric("Custo estimado", fmt_money(f["custo_estimado"].sum()))
    c3.metric("População beneficiada", f"{int(f['populacao_beneficiada'].sum()):,}".replace(",", "."))
    c4.metric("Custo médio/hab.", fmt_money(f["custo_estimado"].sum() / max(1, f["populacao_beneficiada"].sum())))

    col1, col2 = st.columns([1, 1])
    with col1:
        fig = px.scatter(
            f,
            x="populacao_beneficiada",
            y="custo_estimado",
            size="populacao_beneficiada",
            color="prioridade",
            hover_name="projeto",
            title="Custo x população beneficiada",
        )
        fig.update_layout(height=430, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig2 = px.bar(
            f.sort_values("indice_eficiencia", ascending=False),
            x="indice_eficiencia",
            y="projeto",
            orientation="h",
            color="prioridade",
            text="indice_eficiencia",
            title="Índice preliminar de eficiência",
        )
        fig2.update_layout(height=430, yaxis={"categoryorder": "total ascending"}, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Lista de projetos estruturantes")
    display = f.copy()
    display["custo_estimado"] = display["custo_estimado"].apply(fmt_money)
    display["custo_por_habitante"] = display["custo_por_habitante"].apply(fmt_money)
    st.dataframe(
        display[["projeto", "regiao", "vazio_relacionado", "prioridade", "populacao_beneficiada", "custo_estimado", "custo_por_habitante", "indice_eficiencia", "prazo_sugerido", "impacto_esperado", "justificativa"]],
        use_container_width=True,
        hide_index=True,
    )
