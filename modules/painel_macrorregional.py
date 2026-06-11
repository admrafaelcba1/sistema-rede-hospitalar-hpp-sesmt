import streamlit as st
import plotly.express as px

from ui.layout import hero
from ui.cards import alert
from services.indicadores import painel_macrorregional, fmt_int, fmt_money


def render():
    hero(
        "Painel Macrorregional",
        "Leitura executiva por macrorregião para apoiar regionalização, investimentos e pactuação da rede especializada e hospitalar.",
    )

    df = painel_macrorregional()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Macrorregiões", df["macrorregiao"].nunique())
    c2.metric("População analisada", fmt_int(df["populacao"].sum()))
    c3.metric("Leitos totais", fmt_int(df["leitos_totais"].sum()))
    c4.metric("Projetos simulados", int(df["projetos"].sum()))

    alert(
        "Este painel ajuda a evitar que a decisão fique apenas município a município. A lógica é enxergar vocações, vazios e investimentos por macrorregião de atenção à saúde.",
        "ok",
    )

    st.subheader("Comparativo executivo por macrorregião")
    col1, col2 = st.columns([1.1, 1])
    with col1:
        fig = px.bar(
            df.sort_values("score_prioridade_medio", ascending=True),
            x="score_prioridade_medio",
            y="macrorregiao",
            orientation="h",
            color="classe_macrorregional",
            text="score_prioridade_medio",
            title="Score médio de prioridade por macrorregião",
        )
        fig.update_layout(height=470, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig2 = px.scatter(
            df,
            x="populacao",
            y="leitos_por_100k",
            size="investimento_total",
            color="classe_macrorregional",
            hover_name="macrorregiao",
            title="População x leitos por 100 mil x investimento proposto",
        )
        fig2.update_layout(height=470, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Tabela estratégica")
    display = df.copy()
    display["populacao"] = display["populacao"].map(fmt_int)
    display["leitos_totais"] = display["leitos_totais"].map(fmt_int)
    display["uti_total"] = display["uti_total"].map(fmt_int)
    display["investimento_total"] = display["investimento_total"].map(fmt_money)
    st.dataframe(
        display[[
            "macrorregiao", "regioes", "populacao", "hospitais", "leitos_totais", "uti_total",
            "leitos_por_100k", "uti_por_100k", "vazios_criticos", "servicos_ausentes",
            "projetos", "investimento_total", "score_prioridade_medio", "classe_macrorregional",
        ]],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Leitura rápida para decisão")
    for _, row in df.sort_values("score_prioridade_medio", ascending=False).iterrows():
        if row["classe_macrorregional"] == "crítica":
            orientacao = "abrir agenda prioritária de pactuação e preparar carteira estruturante de curto prazo"
        elif row["classe_macrorregional"] == "alta":
            orientacao = "priorizar estudos de viabilidade e reforço de serviços estratégicos"
        elif row["classe_macrorregional"] == "média":
            orientacao = "monitorar gargalos e qualificar fluxos assistenciais"
        else:
            orientacao = "manter acompanhamento e fortalecer serviços existentes"

        st.markdown(
            f"""
            <div class="decision-card">
                <div class="decision-title">{row['macrorregiao']}</div>
                <div class="decision-line"><strong>Regiões:</strong> {row['regioes']}</div>
                <div class="decision-line"><strong>Prioridade:</strong> {row['classe_macrorregional']} | <strong>Score médio:</strong> {row['score_prioridade_medio']}</div>
                <div class="decision-line"><strong>Orientação:</strong> {orientacao}.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
