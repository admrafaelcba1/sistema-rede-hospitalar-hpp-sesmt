from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.solicitacoes_hospital import (
    municipios_solicitantes_df,
    alternativas_municipio,
    hospitais_entorno_municipio,
    nota_tecnica_municipio,
)
from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def _fmt_int(valor) -> str:
    try:
        return f"{int(valor):,}".replace(",", ".")
    except Exception:
        return "0"


def render():
    hero(
        "Municípios Solicitantes de Hospital",
        "Análise técnica preliminar para responder se um município deve ter hospital próprio, fortalecer referência existente ou pactuar arranjo regional.",
    )
    data_notice()

    st.markdown(
        """
        Esta tela foi criada para apoiar discussões com municípios que solicitam hospital próprio.  
        A análise organiza evidências territoriais: população, aglomeração de municípios próximos,
        distância até referência resolutiva, existência de hospital/HPP, risco de duplicidade e alternativa regional.
        """
    )

    with st.sidebar.expander("Parâmetros — municípios solicitantes", expanded=False):
        raio_pop = st.slider("Raio territorial para população agregada", 80, 180, 120, 10)
        raio_hosp = st.slider("Raio para risco de sobreposição hospitalar", 60, 140, 90, 10)

    df = municipios_solicitantes_df(raio_pop_km=raio_pop, raio_sobreposicao_km=raio_hosp)
    if df.empty:
        st.warning("Não há dados simulados suficientes para esta análise.")
        return

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("Municípios avaliados", len(df))
    with col2:
        metric_card("Alta/crítica prioridade", int(df["prioridade_analise"].isin(["alta", "crítica"]).sum()))
    with col3:
        metric_card("Risco alto de duplicidade", int((df["risco_sobreposicao"] == "alto").sum()))
    with col4:
        metric_card("Sem hospital local", int((df["possui_hospital"] == "não").sum()))

    regioes = st.multiselect("Filtrar por região", sorted(df["regiao"].dropna().unique()))
    decisoes = st.multiselect("Filtrar por decisão preliminar", sorted(df["decisao_preliminar"].dropna().unique()))
    prioridades = st.multiselect("Filtrar por prioridade", sorted(df["prioridade_analise"].dropna().unique()))

    f = df.copy()
    if regioes:
        f = f[f["regiao"].isin(regioes)]
    if decisoes:
        f = f[f["decisao_preliminar"].isin(decisoes)]
    if prioridades:
        f = f[f["prioridade_analise"].isin(prioridades)]

    tab1, tab2, tab3, tab4 = st.tabs([
        "Ranking de solicitações",
        "Análise municipal",
        "Alternativas de decisão",
        "Nota técnica preliminar",
    ])

    with tab1:
        st.subheader("Ranking técnico dos pedidos/pressões por hospital")
        st.caption("Quanto maior o score, maior a necessidade de análise técnica. Score alto não significa automaticamente construir hospital próprio.")

        if not f.empty:
            fig = px.scatter(
                f,
                x="tempo_hospital_resolutivo_min",
                y="populacao_no_raio",
                size="score_pedido_hospital",
                color="decisao_preliminar",
                hover_name="municipio",
                hover_data=["regiao", "classe_acesso", "risco_sobreposicao", "possui_hospital", "possui_hpp"],
                title="População agregada x tempo até hospital resolutivo",
            )
            fig.update_layout(height=460, xaxis_title="Tempo até referência resolutiva (min)", yaxis_title="População no raio territorial")
            st.plotly_chart(fig, use_container_width=True)

            colunas = [
                "municipio", "regiao", "populacao_municipal", "populacao_no_raio", "municipios_no_raio",
                "tempo_hospital_resolutivo_min", "classe_acesso", "possui_hospital", "possui_hpp",
                "risco_sobreposicao", "score_pedido_hospital", "prioridade_analise", "decisao_preliminar", "recomendacao_tecnica",
            ]
            st.dataframe(f[colunas], use_container_width=True, hide_index=True)
            st.download_button(
                "Baixar ranking em CSV",
                data=f[colunas].to_csv(index=False).encode("utf-8-sig"),
                file_name="municipios_solicitantes_hospital.csv",
                mime="text/csv",
            )
        else:
            st.info("Nenhum município encontrado com os filtros aplicados.")

    with tab2:
        st.subheader("Leitura de um município específico")
        municipio = st.selectbox("Selecione o município", df["municipio"].tolist())
        r = df[df["municipio"] == municipio].iloc[0]

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            metric_card("População municipal", _fmt_int(r["populacao_municipal"]))
        with c2:
            metric_card("População no raio", _fmt_int(r["populacao_no_raio"]))
        with c3:
            metric_card("Tempo até referência", f"{int(r['tempo_hospital_resolutivo_min'])} min")
        with c4:
            metric_card("Score", r["score_pedido_hospital"])

        alert(f"Decisão preliminar: {r['decisao_preliminar'].upper()} — {r['recomendacao_tecnica']}")

        st.markdown("#### Evidências territoriais")
        st.write(r["justificativa"])

        st.markdown("#### Municípios considerados no raio territorial")
        st.write(r["municipios_considerados"])

        st.markdown("#### Hospitais no entorno")
        entorno = hospitais_entorno_municipio(municipio, raio_km=max(raio_hosp, 120))
        if entorno.empty:
            st.info("Nenhum hospital no entorno simulado.")
        else:
            st.dataframe(entorno, use_container_width=True, hide_index=True)

    with tab3:
        st.subheader("Comparação de alternativas")
        municipio_alt = st.selectbox("Município para comparar alternativas", df["municipio"].tolist(), key="municipio_alt")
        alt = alternativas_municipio(municipio_alt, raio_km=raio_pop)
        if alt.empty:
            st.warning("Não foi possível gerar alternativas para este município.")
        else:
            st.dataframe(alt, use_container_width=True, hide_index=True)
            st.markdown(
                """
                **Como interpretar:** a alternativa com maior adequação não necessariamente é a mais cara.
                Em muitos casos, a melhor decisão pública pode ser fortalecer uma referência regional,
                qualificar estabilização/remoção ou evitar duplicidade hospitalar entre municípios próximos.
                """
            )

    with tab4:
        st.subheader("Nota técnica preliminar")
        municipio_nota = st.selectbox("Município da nota técnica", df["municipio"].tolist(), key="municipio_nota")
        nota = nota_tecnica_municipio(municipio_nota, raio_km=raio_pop)
        st.markdown(nota)
        st.download_button(
            "Baixar nota técnica em Markdown",
            data=nota.encode("utf-8"),
            file_name=f"nota_tecnica_{municipio_nota.lower().replace(' ', '_')}.md",
            mime="text/markdown",
        )
