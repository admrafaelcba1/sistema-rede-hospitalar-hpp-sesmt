from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.layout import hero, data_notice
from ui.cards import metric_card, alert
from services.localizacao_hospitalar import (
    candidatos_localizacao_hospitalar,
    municipios_no_raio_do_polo,
    hospitais_no_entorno_do_polo,
)


def _safe_map(df: pd.DataFrame):
    mapa = df.rename(columns={"lat": "latitude", "lon": "longitude"}).copy()
    mapa = mapa.dropna(subset=["latitude", "longitude"])
    if mapa.empty:
        st.warning("Não há coordenadas para exibir no mapa.")
        return
    st.map(mapa[["latitude", "longitude"]], zoom=5)


def _prioridade_badge(valor: str) -> str:
    cores = {
        "crítica": "🔴 crítica",
        "alta": "🟠 alta",
        "moderada": "🟡 moderada",
        "baixa": "🟢 baixa",
    }
    return cores.get(valor, valor)


def _texto_decisao(row: pd.Series, raio: int) -> str:
    return f"""
### Nota técnica preliminar — {row['polo_candidato']}

**Síntese:** o município de **{row['polo_candidato']}** aparece como polo candidato com prioridade **{row['classe_prioridade']}** e score **{row['score_localizacao']}** na matriz simulada de localização hospitalar.

**Base territorial:** o entorno simulado de **{raio} km** agrega aproximadamente **{int(row['pop_aglomerada_raio']):,} habitantes** e **{int(row['municipios_no_raio'])} municípios**, com crescimento predominante **{row['crescimento']}**.

**Acesso atual:** o tempo estimado até hospital resolutivo é de **{int(row['tempo_hospital_resolutivo_min'])} minutos**, classificado como **{row['classe_acesso_atual']}**. O hospital resolutivo mais próximo é **{row['hospital_resolutivo_mais_proximo']}**.

**Risco de duplicidade:** foram identificados **{int(row['hospitais_resolutivos_ate_90km'])} hospital(is) resolutivo(s) até 90 km**, com risco de sobreposição **{row['risco_sobreposicao']}**.

**Encaminhamento sugerido:** {row['recomendacao']}.

**Observação:** esta análise usa dados simulados e deve ser validada com CNES, SIH/SUS, SIA/SUS, regulação, fluxos reais, malha viária, tempo real de deslocamento, produção, ocupação, custos e pactuação regional.
""".replace(",", ".")


def render():
    hero(
        "Matriz de Localização Hospitalar",
        "Identifica polos candidatos para construção, fortalecimento ou reorganização hospitalar a partir de aglomeração populacional, acesso, crescimento e risco de duplicidade.",
    )
    data_notice()

    st.caption("Este módulo responde à pergunta: onde a concentração de municípios e população pode justificar hospital regional, fortalecimento de unidade existente ou outro arranjo assistencial?")

    raio = st.slider("Raio territorial simulado para agregação populacional", 80, 220, 140, 10, help="Usado para somar população e municípios próximos ao polo candidato.")

    try:
        df = candidatos_localizacao_hospitalar(raio_km=raio)
    except Exception as exc:
        st.error("Não foi possível calcular a matriz de localização hospitalar.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        return

    if df.empty:
        st.warning("Nenhum polo candidato encontrado.")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Polos avaliados", len(df))
    with c2:
        metric_card("Prioridade alta/crítica", int(df[df["classe_prioridade"].isin(["alta", "crítica"])].shape[0]))
    with c3:
        metric_card("Sem hospital resolutivo no polo", int((df["hospital_resolutivo_no_polo"] == "não").sum()))
    with c4:
        metric_card("Risco alto de sobreposição", int((df["risco_sobreposicao"] == "alto").sum()))

    st.divider()

    colf1, colf2, colf3 = st.columns(3)
    with colf1:
        macro = st.selectbox("Macrorregião", ["Todas"] + sorted(df["macrorregiao"].unique().tolist()))
    with colf2:
        prioridade = st.selectbox("Prioridade", ["Todas", "crítica", "alta", "moderada", "baixa"])
    with colf3:
        recomendacao = st.selectbox("Tipo de encaminhamento", ["Todos"] + sorted(df["recomendacao"].unique().tolist()))

    f = df.copy()
    if macro != "Todas":
        f = f[f["macrorregiao"] == macro]
    if prioridade != "Todas":
        f = f[f["classe_prioridade"] == prioridade]
    if recomendacao != "Todos":
        f = f[f["recomendacao"] == recomendacao]

    if f.empty:
        st.warning("Nenhum polo atende aos filtros selecionados.")
        return

    tab1, tab2, tab3, tab4 = st.tabs([
        "Mapa e ranking",
        "Comparação de critérios",
        "Análise do polo",
        "Nota técnica",
    ])

    with tab1:
        st.subheader("Polos candidatos no território")
        _safe_map(f)
        st.markdown("#### Ranking preliminar")
        ranking = f[[
            "polo_candidato", "regiao", "macrorregiao", "pop_aglomerada_raio", "municipios_no_raio",
            "tempo_hospital_resolutivo_min", "hospital_resolutivo_no_polo", "possui_hpp",
            "risco_sobreposicao", "score_localizacao", "classe_prioridade", "recomendacao",
        ]].copy()
        ranking["prioridade_visual"] = ranking["classe_prioridade"].apply(_prioridade_badge)
        st.dataframe(ranking, use_container_width=True, hide_index=True)
        st.download_button(
            "Baixar matriz em CSV",
            data=ranking.to_csv(index=False).encode("utf-8-sig"),
            file_name="matriz_localizacao_hospitalar_simulada.csv",
            mime="text/csv",
        )

    with tab2:
        st.subheader("Comparação de critérios de decisão")
        top = f.head(12).set_index("polo_candidato")
        st.bar_chart(top[["score_localizacao", "pop_aglomerada_raio", "tempo_hospital_resolutivo_min"]])
        st.caption("A escala dos indicadores é diferente; o gráfico serve para comparação visual preliminar. A decisão deve considerar a tabela e a nota técnica.")
        st.markdown("#### Alertas de decisão")
        for _, r in f.head(8).iterrows():
            alert(f"{r['polo_candidato']} | prioridade {r['classe_prioridade']} | {r['recomendacao']} Justificativa: {r['justificativa']}")

    with tab3:
        st.subheader("Análise detalhada do polo selecionado")
        polo = st.selectbox("Selecionar polo candidato", f["polo_candidato"].tolist())
        row = f[f["polo_candidato"] == polo].iloc[0]

        a1, a2, a3, a4 = st.columns(4)
        with a1:
            metric_card("Score", row["score_localizacao"], row["classe_prioridade"])
        with a2:
            metric_card("População no raio", f"{int(row['pop_aglomerada_raio']):,}".replace(",", "."))
        with a3:
            metric_card("Tempo até resolutivo", f"{int(row['tempo_hospital_resolutivo_min'])} min", row["classe_acesso_atual"])
        with a4:
            metric_card("Sobreposição", row["risco_sobreposicao"], f"{int(row['hospitais_resolutivos_ate_90km'])} hospital(is) até 90 km")

        st.success(row["recomendacao"])
        st.write(row["justificativa"])

        cmun, chosp = st.columns(2)
        with cmun:
            st.markdown("#### Municípios no raio territorial")
            municipios = municipios_no_raio_do_polo(polo, raio_km=raio)
            st.dataframe(municipios, use_container_width=True, hide_index=True)
        with chosp:
            st.markdown("#### Hospitais no entorno")
            hosp = hospitais_no_entorno_do_polo(polo, raio_km=120)
            if hosp.empty:
                st.warning("Nenhum hospital no entorno simulado de 120 km.")
            else:
                st.dataframe(hosp, use_container_width=True, hide_index=True)

    with tab4:
        st.subheader("Nota técnica preliminar para decisão")
        polo_nt = st.selectbox("Polo para nota técnica", f["polo_candidato"].tolist(), key="polo_nt")
        row = f[f["polo_candidato"] == polo_nt].iloc[0]
        texto = _texto_decisao(row, raio)
        st.markdown(texto)
        st.download_button(
            "Baixar nota técnica em Markdown",
            data=texto.encode("utf-8"),
            file_name=f"nota_tecnica_localizacao_{polo_nt.lower().replace(' ', '_')}.md",
            mime="text/markdown",
        )
