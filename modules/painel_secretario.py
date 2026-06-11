from __future__ import annotations

import pandas as pd
import streamlit as st

try:
    import plotly.express as px
except Exception:  # pragma: no cover
    px = None

from services.painel_secretario import (
    FONTE_PADRAO,
    HORIZONTES,
    agenda_decisao_secretario,
    indicadores_painel_secretario,
    matriz_perguntas_secretario,
    minuta_reuniao_secretario,
    pontos_mapa_decisao,
    ranking_prioridade_regional,
)
from ui.layout import data_notice, hero


def _fmt_int(v) -> str:
    try:
        return f"{int(v):,}".replace(",", ".")
    except Exception:
        return str(v)


def _metric(label: str, value, help_text: str = ""):
    st.markdown(
        f"""
        <div class="metric-card">
            <span>{label}</span>
            <strong>{value}</strong>
            <small>{help_text}</small>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _download_df(df: pd.DataFrame, label: str, filename: str):
    if df.empty:
        return
    st.download_button(
        label,
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        use_container_width=True,
    )


def render():
    hero(
        "Painel do Secretário",
        "Síntese executiva para decisão territorial: onde investir, fortalecer, reorganizar, evitar duplicidade e validar HPP.",
    )
    data_notice()

    st.info(
        "Esta tela consolida os módulos já construídos. Ela não substitui a análise técnica detalhada; "
        "funciona como porta de entrada para reunião de decisão, pactuação regional e priorização de ações."
    )

    ind = indicadores_painel_secretario()
    c = st.columns(5)
    with c[0]: _metric("Hospitais", _fmt_int(ind["hospitais"]), "rede simulada")
    with c[1]: _metric("HPP", _fmt_int(ind["hpp"]), "pequeno porte")
    with c[2]: _metric("Acesso difícil/crítico", _fmt_int(ind["municipios_acesso_dificil_critico"]), "municípios")
    with c[3]: _metric("Pop. baixa acessibilidade", _fmt_int(ind["pop_baixa_acessibilidade"]), "estimativa")
    with c[4]: _metric("Polos alta prioridade", _fmt_int(ind["polos_alta_prioridade"]), "territorial")

    c2 = st.columns(4)
    with c2[0]: _metric("Hospitais críticos/sobrecarga", _fmt_int(ind["hospitais_sobrecarga_criticos"]), "capacidade/demanda")
    with c2[1]: _metric("Possível ociosidade", _fmt_int(ind["hospitais_ociosidade"]), "validar produção")
    with c2[2]: _metric("HPP exigem decisão", _fmt_int(ind["hpp_decisao"]), "validar papel")
    with c2[3]: _metric("Regiões com vazio", _fmt_int(ind["regioes_vazio"]), "baixa acessibilidade")

    tabs = st.tabs([
        "Síntese decisória",
        "Onde investir/fortalecer",
        "Onde reorganizar/evitar duplicidade",
        "Mapa de prioridades",
        "Agenda e pactuação",
        "Nota para reunião",
    ])

    with tabs[0]:
        _tab_sintese()
    with tabs[1]:
        _tab_investir()
    with tabs[2]:
        _tab_reorganizar()
    with tabs[3]:
        _tab_mapa()
    with tabs[4]:
        _tab_agenda()
    with tabs[5]:
        _tab_nota()


def _tab_sintese():
    st.subheader("Cinco perguntas que o painel deve responder")
    perguntas = matriz_perguntas_secretario()
    st.dataframe(perguntas, use_container_width=True, hide_index=True)

    st.subheader("Ranking regional de decisão")
    ranking = ranking_prioridade_regional()
    col1, col2 = st.columns([2, 1])
    with col1:
        if px is not None and not ranking.empty:
            fig = px.bar(
                ranking.head(10),
                x="score de prioridade",
                y="região",
                color="classe",
                orientation="h",
                title="Regiões por prioridade executiva",
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=430)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.bar_chart(ranking.set_index("região")[["score de prioridade"]])
        st.caption(FONTE_PADRAO)
    with col2:
        st.markdown("### Leitura executiva")
        if not ranking.empty:
            top = ranking.iloc[0]
            st.markdown(f"**Região mais prioritária:** {top['região']}")
            st.markdown(f"**Classe:** {top['classe']}")
            st.markdown(f"**Leitura:** {top['leitura executiva']}")
            st.markdown("**Próximo passo:** abrir relatório regional e validar fontes oficiais.")

    _download_df(ranking, "Baixar ranking regional CSV", "ranking_painel_secretario.csv")


def _tab_investir():
    st.subheader("Onde investir ou fortalecer")
    agenda = agenda_decisao_secretario()
    if agenda.empty:
        st.warning("Agenda vazia. Verifique se os módulos de dados simulados estão disponíveis.")
        return

    filtro = st.multiselect(
        "Tipo de decisão",
        sorted(agenda["tipo de decisão"].dropna().unique().tolist()),
        default=[x for x in sorted(agenda["tipo de decisão"].dropna().unique().tolist()) if x in ["Plano regional integrado", "Fortalecimento hospitalar", "Decisão territorial"]],
        placeholder="Selecione os tipos de decisão",
        key="painel_tipo_decisao_investir",
    )
    prioridade = st.multiselect(
        "Prioridade",
        sorted(agenda["prioridade"].dropna().unique().tolist()),
        default=[x for x in ["crítica", "alta"] if x in agenda["prioridade"].unique()],
        placeholder="Selecione prioridades",
        key="painel_prioridade_investir",
    )
    df = agenda.copy()
    if filtro:
        df = df[df["tipo de decisão"].isin(filtro)]
    if prioridade:
        df = df[df["prioridade"].isin(prioridade)]

    st.dataframe(df, use_container_width=True, hide_index=True)
    _download_df(df, "Baixar agenda de investimento/fortalecimento", "agenda_investir_fortalecer.csv")
    st.caption(FONTE_PADRAO)


def _tab_reorganizar():
    st.subheader("Onde reorganizar, pactuar ou evitar duplicidade")
    agenda = agenda_decisao_secretario()
    termos = "duplicidade|pactuar|HPP|validação|reestrutura|integrar|converter|descontinuidade|transporte|fluxo"
    df = agenda[
        agenda["tipo de decisão"].astype(str).str.contains("HPP|territorial", case=False, regex=True, na=False)
        | agenda["encaminhamento sugerido"].astype(str).str.contains(termos, case=False, regex=True, na=False)
    ].copy()
    if df.empty:
        st.info("Nenhuma ação de reorganização foi destacada nesta simulação.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        _download_df(df, "Baixar pauta de reorganização", "pauta_reorganizacao_rede.csv")

    st.markdown("### Como interpretar")
    st.markdown(
        "- **Evitar duplicidade** não significa negar acesso: significa avaliar se municípios próximos podem ser atendidos por uma referência regional mais resolutiva.\n"
        "- **HPP em decisão** não significa fechamento automático: significa validar essencialidade, produção real, equipe, 24h, sala de estabilização, ambulância e distância até resolutivo.\n"
        "- **Pactuação regional** deve envolver Escritório Regional, CIR/CIB, regulação, transporte sanitário e financiamento."
    )


def _tab_mapa():
    st.subheader("Mapa demonstrativo de prioridades")
    pontos = pontos_mapa_decisao()
    if pontos.empty:
        st.warning("Não há pontos georreferenciados para exibir.")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        tipos = st.multiselect(
            "Tipo de ponto",
            sorted(pontos["tipo"].unique().tolist()),
            default=sorted(pontos["tipo"].unique().tolist()),
            placeholder="Selecione tipos de ponto",
            key="painel_mapa_tipos",
        )
    with col2:
        prioridades = st.multiselect(
            "Prioridade",
            sorted(pontos["prioridade"].astype(str).unique().tolist()),
            default=sorted(pontos["prioridade"].astype(str).unique().tolist()),
            placeholder="Selecione prioridades",
            key="painel_mapa_prioridades",
        )
    with col3:
        regioes = st.multiselect(
            "Região",
            sorted(pontos["região"].dropna().astype(str).unique().tolist()),
            placeholder="Selecione regiões",
            key="painel_mapa_regioes",
        )

    df = pontos.copy()
    if tipos:
        df = df[df["tipo"].isin(tipos)]
    if prioridades:
        df = df[df["prioridade"].astype(str).isin(prioridades)]
    if regioes:
        df = df[df["região"].astype(str).isin(regioes)]

    st.map(df.rename(columns={"lat": "latitude", "lon": "longitude"}), latitude="latitude", longitude="longitude", use_container_width=True)
    st.dataframe(df[["nome", "município", "região", "tipo", "prioridade", "evidência"]], use_container_width=True, hide_index=True)
    st.caption(FONTE_PADRAO)


def _tab_agenda():
    st.subheader("Agenda de decisão e pactuação")
    st.markdown("### Horizontes do Plano Diretor")
    cols = st.columns(3)
    for i, (horizonte, desc) in enumerate(HORIZONTES.items()):
        with cols[i]:
            st.markdown(f"**{horizonte}**")
            st.caption(desc)

    agenda = agenda_decisao_secretario()
    horizonte = st.multiselect(
        "Filtrar por horizonte",
        sorted(agenda["horizonte"].dropna().unique().tolist()) if not agenda.empty else [],
        placeholder="Selecione horizontes",
        key="painel_agenda_horizonte",
    )
    prioridade = st.multiselect(
        "Filtrar por prioridade",
        sorted(agenda["prioridade"].dropna().unique().tolist()) if not agenda.empty else [],
        placeholder="Selecione prioridades",
        key="painel_agenda_prioridade",
    )
    df = agenda.copy()
    if horizonte:
        df = df[df["horizonte"].isin(horizonte)]
    if prioridade:
        df = df[df["prioridade"].isin(prioridade)]
    st.dataframe(df, use_container_width=True, hide_index=True)
    _download_df(df, "Baixar agenda de pactuação", "agenda_pactuacao_secretario.csv")


def _tab_nota():
    st.subheader("Nota para reunião")
    ranking = ranking_prioridade_regional()
    opcoes = ["Todas"] + (ranking["região"].tolist() if not ranking.empty else [])
    regiao = st.selectbox("Recorte da nota", opcoes, key="painel_nota_regiao")
    md = minuta_reuniao_secretario(regiao)
    st.markdown(md)
    st.download_button(
        "Baixar nota em Markdown",
        data=md.encode("utf-8"),
        file_name="nota_painel_secretario.md",
        mime="text/markdown",
        use_container_width=True,
    )
