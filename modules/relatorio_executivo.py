from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.relatorio_integrado import (
    FONTE_PADRAO,
    resumo_regional_df,
    hospitais_relatorio_df,
    hpp_base_expandida,
    relatorio_regiao_markdown,
    relatorio_hospital_markdown,
    relatorio_hpp_markdown,
    fontes_relatorio_df,
    roteiro_validacao_df,
    principais_lacunas_regiao,
    principais_linhas_regiao,
)
from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def _download_markdown(texto: str, nome: str, label: str):
    st.download_button(label, texto.encode("utf-8"), file_name=nome, mime="text/markdown")


def _download_csv(df: pd.DataFrame, nome: str, label: str):
    st.download_button(label, df.to_csv(index=False).encode("utf-8-sig"), file_name=nome, mime="text/csv")


def _fonte(texto: str = FONTE_PADRAO):
    st.caption(f"Fonte/metodologia: {texto}")


def _aba_painel_regional(reg: pd.DataFrame):
    st.subheader("Painel comparativo regional")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Regiões analisadas", len(reg))
    with c2:
        metric_card("Hospitais", int(reg["hospitais"].sum()))
    with c3:
        metric_card("HPP", int(reg["hpp"].sum()))
    with c4:
        metric_card("Municípios com acesso ruim", int(reg["municipios_acesso_ruim"].sum()))

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        metric_card("Leitos totais", int(reg["leitos_totais"].sum()))
    with c6:
        metric_card("UTI", int(reg["uti_total"].sum()))
    with c7:
        metric_card("Pop. baixa acessibilidade", f"{int(reg['pop_baixa_acessibilidade'].sum()):,}".replace(",", "."))
    with c8:
        metric_card("Regiões críticas/altas", int(reg["classe_prioridade"].isin(["crítica", "alta"]).sum()))

    st.markdown("#### Ranking regional de prioridade")
    fig = px.bar(
        reg.sort_values("score_prioridade_regional", ascending=True),
        x="score_prioridade_regional",
        y="regiao",
        color="classe_prioridade",
        orientation="h",
        hover_data=["hospitais", "hpp", "municipios_acesso_ruim", "hospitais_pressao_alta", "lacunas_altas_criticas", "linhas_criticas"],
        title="Score consolidado de prioridade regional",
    )
    fig.update_layout(height=560, xaxis_title="score", yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)
    _fonte("score composto demonstrativo com acessibilidade, capacidade, HPP, lacunas e linhas de cuidado. Fontes futuras: CNES, SIH/SUS, SIA/SUS, regulação, IBGE e validação SES/MT.")

    st.markdown("#### Matriz consolidada")
    cols = [
        "regiao", "classe_prioridade", "score_prioridade_regional", "hospitais", "hpp", "leitos_totais", "uti_total",
        "leitos_por_10mil_ref", "uti_por_100mil_ref", "municipios_acesso_ruim", "pop_baixa_acessibilidade",
        "tempo_max_min", "score_pressao_medio", "hospitais_pressao_alta", "hpp_ociosidade_alta",
        "lacunas_altas_criticas", "linhas_criticas", "custo_anual_estimado_mi", "gap_financiamento_mi",
    ]
    cols = [c for c in cols if c in reg.columns]
    st.dataframe(reg[cols], use_container_width=True, hide_index=True)
    _download_csv(reg[cols], "relatorio_resumo_regional.csv", "Baixar resumo regional em CSV")

    st.markdown("#### Alertas executivos preliminares")
    for _, r in reg.head(8).iterrows():
        if r["classe_prioridade"] in ["crítica", "alta"]:
            alert(
                f"{str(r['classe_prioridade']).upper()} | {r['regiao']}: "
                f"{int(r['municipios_acesso_ruim'])} município(s) com acesso ruim, "
                f"{int(r['hospitais_pressao_alta'])} hospital(is) em pressão alta, "
                f"{int(r.get('linhas_criticas', 0))} linha(s) críticas e "
                f"{int(r.get('lacunas_altas_criticas', 0))} lacuna(s) alta/crítica."
            )


def _aba_regiao(reg: pd.DataFrame):
    st.subheader("Relatório por Região de Saúde")
    regioes = reg["regiao"].tolist()
    regiao = st.selectbox("Escolha a região", regioes, key="relatorio_regiao_select")
    texto = relatorio_regiao_markdown(regiao)

    linha = reg[reg["regiao"] == regiao].iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Prioridade", linha["classe_prioridade"])
    with c2:
        metric_card("Score", round(float(linha["score_prioridade_regional"]), 1))
    with c3:
        metric_card("Acesso ruim", int(linha["municipios_acesso_ruim"]))
    with c4:
        metric_card("Hospitais pressão alta", int(linha["hospitais_pressao_alta"]))

    st.markdown(texto)
    _download_markdown(texto, f"relatorio_regional_{regiao.lower().replace(' ', '_')}.md", "Baixar relatório regional em Markdown")

    st.markdown("#### Lacunas prioritárias da região")
    lac = principais_lacunas_regiao(regiao, 10)
    if lac.empty:
        st.info("Sem matriz de lacunas disponível nesta instalação.")
    else:
        st.dataframe(lac.drop(columns=["_ordem"], errors="ignore"), use_container_width=True, hide_index=True)

    st.markdown("#### Linhas de cuidado críticas da região")
    lin = principais_linhas_regiao(regiao, 10)
    if lin.empty:
        st.info("Sem matriz de linhas de cuidado disponível nesta instalação.")
    else:
        cols = [c for c in ["linha_cuidado", "grupo", "score_resolutividade", "classificacao", "prioridade", "recomendacao_2028", "recomendacao_2041", "fontes_esperadas"] if c in lin.columns]
        st.dataframe(lin[cols], use_container_width=True, hide_index=True)


def _aba_hospital():
    st.subheader("Relatório por Hospital")
    h = hospitais_relatorio_df()
    busca = st.text_input("Buscar hospital, município, vocação ou tipo", "", key="busca_relatorio_hospital")
    f = h.copy()
    if busca.strip():
        termo = busca.strip().lower()
        alvo = f.astype(str).agg(" ".join, axis=1).str.lower()
        f = f[alvo.str.contains(termo, na=False)]

    colunas = [
        "nome", "municipio", "regiao", "tipo", "situacao", "papel_rede", "leitos_totais", "uti_total",
        "ocupacao", "score_pressao", "classificacao", "risco_qualidade_eficiencia", "recomendacao_cadastro_mae",
    ]
    colunas = [c for c in colunas if c in f.columns]
    st.dataframe(f[colunas], use_container_width=True, hide_index=True)
    _download_csv(f[colunas], "relatorio_hospitais_sintese.csv", "Baixar síntese hospitalar em CSV")

    nomes = f["nome"].tolist() if not f.empty else h["nome"].tolist()
    if not nomes:
        st.warning("Nenhum hospital encontrado.")
        return
    nome = st.selectbox("Gerar relatório do hospital", nomes, key="relatorio_hospital_select")
    texto = relatorio_hospital_markdown(nome)
    st.markdown(texto)
    _download_markdown(texto, f"relatorio_hospital_{nome.lower().replace(' ', '_')}.md", "Baixar relatório do hospital em Markdown")


def _aba_hpp():
    st.subheader("Relatório por HPP")
    hp = hpp_base_expandida()
    regiao = st.multiselect("Filtrar região", sorted(hp["regiao"].dropna().unique()), key="relatorio_hpp_regiao")
    recomendacao = st.multiselect("Filtrar recomendação", sorted(hp["recomendacao"].dropna().unique()), key="relatorio_hpp_rec")
    f = hp.copy()
    if regiao:
        f = f[f["regiao"].isin(regiao)]
    if recomendacao:
        f = f[f["recomendacao"].isin(recomendacao)]

    cols = [
        "nome", "municipio", "regiao", "leitos_operacionais", "producao_anual", "ocupacao", "distancia_resolutivo_min",
        "funcionamento_24h", "equipe_minima", "essencialidade", "ociosidade", "confiabilidade", "custo_anual_estimado_mi", "recomendacao",
    ]
    cols = [c for c in cols if c in f.columns]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    _download_csv(f[cols], "relatorio_hpp_sintese.csv", "Baixar síntese HPP em CSV")

    nomes = f["nome"].tolist() if not f.empty else hp["nome"].tolist()
    if not nomes:
        st.warning("Nenhum HPP encontrado.")
        return
    nome = st.selectbox("Gerar relatório do HPP", nomes, key="relatorio_hpp_select")
    texto = relatorio_hpp_markdown(nome)
    st.markdown(texto)
    _download_markdown(texto, f"relatorio_hpp_{nome.lower().replace(' ', '_')}.md", "Baixar relatório do HPP em Markdown")


def _aba_comparativo(reg: pd.DataFrame):
    st.subheader("Comparativos executivos")
    eixo = st.selectbox(
        "Indicador para comparar",
        [
            "score_prioridade_regional", "leitos_por_10mil_ref", "uti_por_100mil_ref", "municipios_acesso_ruim",
            "pop_baixa_acessibilidade", "hospitais_pressao_alta", "hpp_ociosidade_alta", "lacunas_altas_criticas", "linhas_criticas",
        ],
    )
    fig = px.bar(reg.sort_values(eixo, ascending=False), x="regiao", y=eixo, color="classe_prioridade", title=f"Comparativo regional — {eixo}")
    fig.update_layout(xaxis_tickangle=-35, height=520)
    st.plotly_chart(fig, use_container_width=True)
    _fonte()

    fig2 = px.scatter(
        reg,
        x="leitos_por_10mil_ref",
        y="score_prioridade_regional",
        size="pop_baixa_acessibilidade",
        color="classe_prioridade",
        hover_name="regiao",
        hover_data=["municipios_acesso_ruim", "hospitais_pressao_alta", "linhas_criticas", "lacunas_altas_criticas"],
        title="Suficiência de leitos x prioridade regional",
    )
    st.plotly_chart(fig2, use_container_width=True)
    _fonte("relação demonstrativa entre capacidade instalada e prioridade regional; validar com CNES, SIH/SUS e população IBGE.")


def _aba_fontes():
    st.subheader("Fontes, metodologia e roteiro de validação")
    st.info(
        "Esta tela transforma o relatório em instrumento técnico auditável: cada bloco deve indicar fonte, uso, limitação e etapa de validação antes da decisão administrativa."
    )
    fontes = fontes_relatorio_df()
    st.dataframe(fontes, use_container_width=True, hide_index=True)
    _download_csv(fontes, "fontes_relatorio_executivo.csv", "Baixar fontes do relatório em CSV")

    st.markdown("#### Roteiro de validação para substituir dados simulados")
    roteiro = roteiro_validacao_df()
    st.dataframe(roteiro, use_container_width=True, hide_index=True)
    _download_csv(roteiro, "roteiro_validacao_dados_oficiais.csv", "Baixar roteiro de validação em CSV")

    st.markdown("#### Observação metodológica")
    st.caption(FONTE_PADRAO)


def render():
    hero(
        "Relatório Executivo Integrado",
        "Síntese regional, hospitalar e HPP para despacho, pactuação, visita técnica e planejamento 2028/2041.",
    )
    data_notice()

    reg = resumo_regional_df()
    if reg.empty:
        st.warning("Não foi possível montar o resumo regional. Verifique se os arquivos de dados simulados estão disponíveis.")
        return

    tabs = st.tabs([
        "Painel regional",
        "Relatório por região",
        "Relatório por hospital",
        "Relatório por HPP",
        "Comparativos",
        "Fontes e validação",
    ])
    with tabs[0]:
        _aba_painel_regional(reg)
    with tabs[1]:
        _aba_regiao(reg)
    with tabs[2]:
        _aba_hospital()
    with tabs[3]:
        _aba_hpp()
    with tabs[4]:
        _aba_comparativo(reg)
    with tabs[5]:
        _aba_fontes()
