from __future__ import annotations

import pandas as pd
import streamlit as st

try:
    import plotly.express as px
except Exception:  # pragma: no cover
    px = None

from services.plano_acao_monitoramento import (
    FONTE_PADRAO,
    gerar_pauta_markdown,
    governanca_monitoramento_df,
    indicadores_monitoramento_df,
    plano_acao_df,
    recomendacoes_consolidadas_df,
    resumo_executivo_df,
)
from ui.layout import data_notice, hero

try:
    from ui.cards import metric_card, alert
except Exception:
    def metric_card(label, value, delta=None):
        st.metric(label, value, delta=delta)

    def alert(text):
        st.warning(text)


def _fmt_int(v) -> str:
    try:
        return f"{int(v):,}".replace(",", ".")
    except Exception:
        return str(v)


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


def _filtrar_plano(df: pd.DataFrame, prefixo: str = "pa") -> pd.DataFrame:
    if df.empty:
        return df
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        eixos = st.multiselect(
            "Eixo",
            sorted(df["eixo"].dropna().unique()),
            placeholder="Selecione eixos",
            key=f"{prefixo}_eixo",
        )
    with c2:
        prioridade = st.multiselect(
            "Prioridade",
            sorted(df["prioridade"].dropna().unique()),
            placeholder="Selecione prioridades",
            key=f"{prefixo}_prioridade",
        )
    with c3:
        horizonte = st.multiselect(
            "Horizonte",
            sorted(df["horizonte"].dropna().unique()),
            placeholder="Selecione horizontes",
            key=f"{prefixo}_horizonte",
        )
    with c4:
        regiao = st.multiselect(
            "Região",
            sorted(df["regiao"].dropna().unique()),
            placeholder="Selecione regiões",
            key=f"{prefixo}_regiao",
        )

    f = df.copy()
    if eixos:
        f = f[f["eixo"].isin(eixos)]
    if prioridade:
        f = f[f["prioridade"].isin(prioridade)]
    if horizonte:
        f = f[f["horizonte"].isin(horizonte)]
    if regiao:
        f = f[f["regiao"].isin(regiao)]
    return f


def render():
    hero(
        "Recomendações Estratégicas e Plano de Ação",
        "Consolida recomendações dos módulos, transforma em plano monitorável e organiza governança, pactuação e acompanhamento da rede hospitalar.",
    )
    data_notice()

    st.info(
        "Este módulo não cria uma nova análise paralela. Ele organiza as recomendações já geradas pelo sistema em ações, responsáveis sugeridos, horizontes, fontes de validação e indicadores de monitoramento."
    )

    tabs = st.tabs(
        [
            "Recomendações consolidadas",
            "Plano de ação",
            "Governança e pactuação",
            "Monitoramento",
            "Pauta executiva",
            "Fontes e limites",
        ]
    )
    with tabs[0]:
        _tab_recomendacoes()
    with tabs[1]:
        _tab_plano_acao()
    with tabs[2]:
        _tab_governanca()
    with tabs[3]:
        _tab_monitoramento()
    with tabs[4]:
        _tab_pauta()
    with tabs[5]:
        _tab_fontes()


def _tab_recomendacoes():
    st.subheader("Recomendações consolidadas")
    df = recomendacoes_consolidadas_df()
    if df.empty:
        st.warning("Nenhuma recomendação disponível.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        origem = st.multiselect(
            "Origem analítica",
            sorted(df["origem"].dropna().unique()),
            placeholder="Selecione origens",
            key="rec21_origem",
        )
    with c2:
        prioridade = st.multiselect(
            "Prioridade",
            sorted(df["prioridade"].dropna().unique()),
            placeholder="Selecione prioridades",
            key="rec21_prioridade",
        )
    with c3:
        horizonte = st.multiselect(
            "Horizonte",
            sorted(df["horizonte"].dropna().unique()),
            placeholder="Selecione horizontes",
            key="rec21_horizonte",
        )

    f = df.copy()
    if origem:
        f = f[f["origem"].isin(origem)]
    if prioridade:
        f = f[f["prioridade"].isin(prioridade)]
    if horizonte:
        f = f[f["horizonte"].isin(horizonte)]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        metric_card("Recomendações", _fmt_int(len(f)))
    with k2:
        metric_card("Alta prioridade", _fmt_int(f["prioridade"].isin(["alta", "crítica", "critica"]).sum()))
    with k3:
        metric_card("Regiões", _fmt_int(f["regiao"].nunique()))
    with k4:
        metric_card("Origens analíticas", _fmt_int(f["origem"].nunique()))

    if px and not f.empty:
        fig = px.histogram(f, x="origem", color="prioridade", title="Recomendações por origem analítica")
        fig.update_layout(xaxis_title="", yaxis_title="quantidade", height=420, xaxis_tickangle=-25)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Fonte: regras simuladas dos módulos analíticos do protótipo. Validar com bases oficiais e análise técnica SES/MT.")

    st.dataframe(f, use_container_width=True, hide_index=True)
    _download_df(f, "Baixar recomendações consolidadas", "recomendacoes_consolidadas_v021.csv")


def _tab_plano_acao():
    st.subheader("Plano de ação monitorável")
    df = plano_acao_df()
    if df.empty:
        st.warning("Nenhuma ação disponível.")
        return

    f = _filtrar_plano(df, "plano21")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        metric_card("Ações", _fmt_int(len(f)))
    with k2:
        metric_card("Curto prazo", _fmt_int((f["horizonte"] == "Curto prazo").sum()))
    with k3:
        metric_card("Alta prioridade", _fmt_int(f["prioridade"].isin(["alta", "crítica", "critica"]).sum()))
    with k4:
        metric_card("Eixos", _fmt_int(f["eixo"].nunique()))

    cols = [
        "id_acao",
        "eixo",
        "prioridade",
        "horizonte",
        "regiao",
        "unidade_territorio",
        "acao_recomendada",
        "instancia_decisoria",
        "responsavel_sugerido",
        "status_sugerido",
        "marco_validacao",
    ]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    _download_df(f, "Baixar plano de ação completo", "plano_acao_monitoramento_v021.csv")

    st.markdown("#### Primeiras ações sugeridas")
    for _, r in f.head(10).iterrows():
        alert(
            f"{r['id_acao']} | {str(r['prioridade']).upper()} | {r['unidade_territorio']} — {r['acao_recomendada']} "
            f"({r['horizonte']}). Instância: {r['instancia_decisoria']}."
        )


def _tab_governanca():
    st.subheader("Governança, pactuação e responsabilização")
    st.write(
        "A tabela abaixo organiza uma proposta inicial de governança para transformar recomendação em decisão acompanhável. "
        "Ela deve ser ajustada conforme a estrutura real da SES/MT, escritórios regionais, CIR, CIB, hospitais e municípios."
    )
    gov = governanca_monitoramento_df()
    st.dataframe(gov, use_container_width=True, hide_index=True)
    _download_df(gov, "Baixar matriz de governança", "governanca_monitoramento_v021.csv")

    plano = plano_acao_df()
    if not plano.empty and px:
        resumo = plano.groupby(["instancia_decisoria", "horizonte"]).size().reset_index(name="ações")
        fig = px.bar(resumo, x="instancia_decisoria", y="ações", color="horizonte", title="Ações por instância decisória")
        fig.update_layout(xaxis_title="", yaxis_title="ações", height=440, xaxis_tickangle=-25)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Fonte: plano de ação gerado por regras simuladas do protótipo.")


def _tab_monitoramento():
    st.subheader("Monitoramento por eixo")
    ind = indicadores_monitoramento_df()
    if ind.empty:
        st.warning("Nenhum indicador disponível.")
        return
    st.dataframe(ind, use_container_width=True, hide_index=True)
    _download_df(ind, "Baixar indicadores de monitoramento", "indicadores_monitoramento_v021.csv")

    resumo = resumo_executivo_df()
    if not resumo.empty and px:
        fig = px.bar(resumo, x="eixo", y="quantidade", color="horizonte", facet_col="prioridade", title="Ações por eixo, horizonte e prioridade")
        fig.update_layout(xaxis_title="", yaxis_title="ações", height=500, xaxis_tickangle=-25)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Fonte: plano de ação e monitoramento gerado pelo protótipo.")


def _tab_pauta():
    st.subheader("Pauta executiva para reunião")
    plano = plano_acao_df()
    if plano.empty:
        st.warning("Nenhuma pauta disponível.")
        return

    limite = st.slider("Quantidade de ações na pauta", 5, 25, 12, key="pauta21_limite")
    prioridade_foco = st.multiselect(
        "Filtrar prioridade da pauta",
        sorted(plano["prioridade"].dropna().unique()),
        default=[p for p in ["alta", "crítica"] if p in set(plano["prioridade"])],
        placeholder="Selecione prioridades",
        key="pauta21_prioridade",
    )
    f = plano.copy()
    if prioridade_foco:
        f = f[f["prioridade"].isin(prioridade_foco)]
    markdown = gerar_pauta_markdown(f, limite=limite)
    st.markdown(markdown)
    st.download_button(
        "Baixar pauta executiva em Markdown",
        data=markdown.encode("utf-8"),
        file_name="pauta_executiva_plano_acao_v021.md",
        mime="text/markdown",
        use_container_width=True,
    )


def _tab_fontes():
    st.subheader("Fontes, limites e validação")
    st.markdown(
        f"""
        **Fonte geral do protótipo:** {FONTE_PADRAO}

        **Como interpretar:** este módulo converte recomendações simuladas em ações monitoráveis. Ele não substitui análise técnica,
        pactuação regional, visita de campo, estudo de viabilidade, contratualização, análise jurídica ou avaliação econômico-financeira.

        **Fontes oficiais esperadas para validação:**
        - CNES: estabelecimentos, leitos, equipamentos, equipes e profissionais;
        - SIH/SUS: internações, permanência, produção hospitalar, AIH e mortalidade hospitalar;
        - SIA/SUS/APAC: consultas, exames, procedimentos especializados, oncologia, hemodiálise e terapias;
        - Regulação: fila, demanda reprimida, tempo de espera, transferências e fluxos;
        - IBGE/projeções: população, envelhecimento, crescimento e distribuição territorial;
        - SIM, SINASC, SINAN/SIVEP: perfil epidemiológico, mortalidade e agravos prioritários;
        - SIGTAP: procedimento, complexidade e financiamento;
        - SES/MT: custos, contratos, visitas técnicas, validação HPP e pactuações CIR/CIB.
        """
    )

    st.warning(
        "As ações devem ser revisadas por equipe técnica antes de uso institucional. Dados simulados não devem fundamentar decisão administrativa real."
    )
