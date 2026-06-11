import plotly.express as px
import streamlit as st

from services.rede_hospitalar_dados import indicadores_executivos, alertas_executivos_rede, capacidade_demanda_df, acessibilidade_municipios
from ui.cards import metric_card, alert
from ui.layout import hero, data_notice


def render():
    hero(
        "Sistema de Inteligência da Rede Hospitalar, HPP e Acessibilidade Assistencial",
        "Leitura territorial da rede hospitalar de Mato Grosso, com foco em acesso, HPP, vazios, sobreposição, ociosidade e cenários de reorganização.",
    )
    data_notice()

    ind = indicadores_executivos()
    r1 = st.columns(5)
    with r1[0]: metric_card("Hospitais mapeados", ind["hospitais"], "rede simulada")
    with r1[1]: metric_card("HPP", ind["hpp"], "pequeno porte")
    with r1[2]: metric_card("Hospitais estratégicos", ind["estrategicos"], "críticos/sobrecarga/expansão")
    with r1[3]: metric_card("Possível ociosidade", ind["ociosos"], "hospitais/HPP")
    with r1[4]: metric_card("Municípios acesso crítico", ind["municipios_criticos"], "> 2h na simulação")

    r2 = st.columns(4)
    with r2[0]: metric_card("Regiões com vazio", ind["regioes_vazio"], "baixa acessibilidade")
    with r2[1]: metric_card("Pop. baixa acessibilidade", f"{ind['pop_baixa_acessibilidade']:,}".replace(",", "."), "estimativa")
    with r2[2]: metric_card("Expansão até 2028", ind["expansao_2028"], "unidades candidatas")
    with r2[3]: metric_card("Críticos 15 anos", ind["criticos_15anos"], "risco estrutural")

    st.subheader("Alertas executivos")
    for a in alertas_executivos_rede():
        alert(a)

    st.subheader("Leitura rápida da rede")
    cap = capacidade_demanda_df()
    acesso = acessibilidade_municipios()
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(
            cap.head(10),
            x="score_pressao",
            y="nome",
            color="classificacao",
            orientation="h",
            title="Hospitais com maior pressão assistencial simulada",
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=430)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.bar(
            acesso.head(10),
            x="tempo_min",
            y="municipio",
            color="acessibilidade",
            orientation="h",
            title="Municípios com pior tempo estimado até hospital resolutivo",
        )
        fig2.update_layout(yaxis={"categoryorder": "total ascending"}, height=430)
        st.plotly_chart(fig2, use_container_width=True)

    st.caption("A prioridade desta versão é ajudar o Secretário a enxergar onde fortalecer, reorganizar, integrar ou reavaliar estruturas hospitalares.")
