import streamlit as st
import plotly.express as px
from ui.layout import hero
from ui.cards import alert
from services.indicadores import matriz_priorizacao, fmt_int


def render():
    hero(
        "Priorização Regional",
        "Matriz multicritério para transformar vazios assistenciais em decisão executiva de investimento.",
    )

    st.markdown("### Pesos da matriz de decisão")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        peso_risco = st.slider("Risco assistencial", 0, 60, 40, 5)
    with c2:
        peso_pop = st.slider("População exposta", 0, 60, 20, 5)
    with c3:
        peso_cap = st.slider("Baixa capacidade instalada", 0, 60, 20, 5)
    with c4:
        peso_dep = st.slider("Dependência externa", 0, 60, 20, 5)

    df = matriz_priorizacao(peso_risco, peso_pop, peso_cap, peso_dep)

    top = df.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Região mais prioritária", top["regiao"])
    c2.metric("Score", top["score_prioridade"])
    c3.metric("População", fmt_int(top["populacao"]))
    c4.metric("Classe", top["classe_prioridade"].upper())

    alert(
        "🧠 Esta matriz não substitui pactuação política, CIR/CIB ou estudo técnico completo. Ela organiza evidências simuladas para ajudar a enxergar onde a decisão deve começar.",
        "ok",
    )

    fig = px.bar(
        df.head(12),
        x="score_prioridade",
        y="regiao",
        color="classe_prioridade",
        orientation="h",
        text="score_prioridade",
        title="Ranking multicritério de prioridade regional",
    )
    fig.update_layout(height=520, yaxis={"categoryorder": "total ascending"}, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Leitura técnica da matriz")
    col1, col2 = st.columns([1.05, 1])
    with col1:
        st.dataframe(
            df[[
                "regiao", "macrorregiao", "populacao", "score_risco", "leitos_por_100k", "uti_por_100k",
                "servicos_ausentes", "especialidades_ausentes", "score_prioridade", "classe_prioridade"
            ]],
            use_container_width=True,
            hide_index=True,
        )
    with col2:
        st.markdown("#### Recomendações automáticas")
        for _, row in df.head(5).iterrows():
            if row["classe_prioridade"] in ["crítica", "alta"]:
                acao = "priorizar projeto estruturante e pactuar plano regional de curto prazo"
            elif row["classe_prioridade"] == "média":
                acao = "monitorar vazios e preparar estudo de viabilidade"
            else:
                acao = "manter monitoramento e qualificar fluxos"
            st.markdown(
                f"""
                <div class="section-card">
                    <strong>{row['regiao']}</strong><br>
                    Score {row['score_prioridade']} — classe <strong>{row['classe_prioridade']}</strong><br>
                    Ação sugerida: {acao}.
                </div>
                """,
                unsafe_allow_html=True,
            )
