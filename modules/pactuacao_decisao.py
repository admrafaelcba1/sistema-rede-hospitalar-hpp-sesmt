import streamlit as st
import plotly.express as px

from ui.layout import hero
from ui.cards import alert
from services.storage import load_table
from services.indicadores import agenda_pactuacao_regional, gerar_minuta_agenda_regional, fmt_int, fmt_money


def render():
    hero(
        "Pactuação e Decisão Regional",
        "Transforma vazios, fluxos e investimentos simulados em uma pauta objetiva para CIR, CIB e decisão executiva.",
    )

    regioes = load_table("regioes")
    macros = ["Todas"] + sorted(regioes["macrorregiao"].unique().tolist())

    c1, c2 = st.columns([1, 1])
    with c1:
        macro = st.selectbox("Filtrar por macrorregião", macros)
    with c2:
        lista_regioes = regioes if macro == "Todas" else regioes[regioes["macrorregiao"] == macro]
        regiao = st.selectbox("Selecionar região para pauta detalhada", sorted(lista_regioes["regiao"].tolist()))

    agenda = agenda_pactuacao_regional()
    agenda_filtrada = agenda if macro == "Todas" else agenda[agenda["macrorregiao"] == macro]

    top = agenda_filtrada.sort_values("score_pauta", ascending=False).head(1).iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Região mais sensível", top["regiao"])
    c2.metric("Score da pauta", top["score_pauta"])
    c3.metric("Projetos", int(agenda_filtrada["qtd_projetos"].sum()))
    c4.metric("Investimento", fmt_money(agenda_filtrada["investimento_total"].sum()))

    alert(
        "A pauta é gerada por regra de negócio preliminar, usando dados simulados. Em versão futura, deve considerar CNES, SIH, SIA, regulação, filas e produção real.",
        "warn",
    )

    st.subheader("Ranking de pauta regional")
    fig = px.bar(
        agenda_filtrada.sort_values("score_pauta", ascending=True),
        x="score_pauta",
        y="regiao",
        orientation="h",
        color="classe_pauta",
        text="score_pauta",
        title="Prioridade de pauta para pactuação",
    )
    fig.update_layout(height=500, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Matriz de decisão")
    tabela = agenda_filtrada.copy()
    tabela["populacao"] = tabela["populacao"].map(fmt_int)
    tabela["investimento_total"] = tabela["investimento_total"].map(fmt_money)
    st.dataframe(
        tabela[[
            "regiao", "macrorregiao", "populacao", "score_pauta", "classe_pauta",
            "vazios_criticos", "vazios_altos", "servicos_ausentes", "dependencias_altas",
            "qtd_projetos", "investimento_total", "encaminhamento_sugerido",
        ]],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader(f"Pauta detalhada — {regiao}")
    detalhe = agenda[agenda["regiao"] == regiao].iloc[0]

    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown(
            f"""
            <div class="section-card">
                <h3 style="margin-top:0">Síntese executiva</h3>
                <p><strong>Classe da pauta:</strong> {detalhe['classe_pauta']}</p>
                <p><strong>Score:</strong> {detalhe['score_pauta']}</p>
                <p><strong>Vazios críticos:</strong> {detalhe['vazios_criticos']}</p>
                <p><strong>Serviços ausentes:</strong> {detalhe['servicos_ausentes']}</p>
                <p><strong>Dependências altas:</strong> {detalhe['dependencias_altas']}</p>
                <p><strong>Encaminhamento sugerido:</strong> {detalhe['encaminhamento_sugerido']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown("#### Itens para pactuação")
        for item in detalhe["itens_pactuacao"]:
            st.markdown(f"- {item}")

    st.markdown("#### Minuta de pauta regional")
    minuta = gerar_minuta_agenda_regional(regiao)
    st.text_area("Texto para copiar e revisar", minuta, height=360)
    st.download_button(
        "Baixar minuta em .md",
        data=minuta,
        file_name=f"pauta_regional_{regiao.lower().replace(' ', '_')}.md",
        mime="text/markdown",
    )
