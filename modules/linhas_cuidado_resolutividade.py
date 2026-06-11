from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.linhas_cuidado_hospitalar import (
    catalogo_linhas_cuidado_df,
    matriz_linhas_regional_df,
    ranking_linhas_criticas,
    ficha_linha_regiao,
    plano_expansao_linhas_df,
    FONTE_PROTOTIPO,
)
from ui.layout import hero, data_notice

try:
    from ui.cards import metric_card, alert
except Exception:
    def metric_card(label, value, help_text=None):
        st.metric(label, value, help=help_text)
    def alert(text, level="warn"):
        if level == "ok":
            st.success(text)
        elif level == "error":
            st.error(text)
        else:
            st.warning(text)


def _csv_download(df: pd.DataFrame, nome: str, label: str):
    st.download_button(label, df.to_csv(index=False).encode("utf-8-sig"), file_name=nome, mime="text/csv")


def _fonte(texto: str = FONTE_PROTOTIPO):
    st.caption(f"Fonte: {texto}")


def _cards_matriz(df: pd.DataFrame):
    crit = df[df["prioridade"].isin(["crítica", "alta"])]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Linhas avaliadas", df["linha_cuidado"].nunique())
    with c2:
        metric_card("Regiões avaliadas", df["regiao"].nunique())
    with c3:
        metric_card("Pontos críticos/altos", len(crit))
    with c4:
        pop = int(crit["populacao_regional"].sum()) if not crit.empty else 0
        metric_card("Pop. em linhas críticas", f"{pop:,}".replace(",", "."))


def _aba_matriz():
    matriz = matriz_linhas_regional_df()
    st.subheader("Matriz de resolutividade por região e linha de cuidado")
    st.caption(
        "Esta leitura cruza oferta hospitalar simulada, serviços-chave, UTI, centro cirúrgico, maternidade, acessibilidade territorial e pressão assistencial. "
        "O objetivo é saber se a região possui rede resolutiva para cada linha prioritária, e não apenas se possui hospital."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        regioes = st.multiselect("Região de saúde", sorted(matriz["regiao"].dropna().unique()))
    with col2:
        linhas = st.multiselect("Linha de cuidado", sorted(matriz["linha_cuidado"].dropna().unique()))
    with col3:
        prioridade = st.multiselect("Prioridade", ["crítica", "alta", "média", "baixa"])

    f = matriz.copy()
    if regioes:
        f = f[f["regiao"].isin(regioes)]
    if linhas:
        f = f[f["linha_cuidado"].isin(linhas)]
    if prioridade:
        f = f[f["prioridade"].isin(prioridade)]

    _cards_matriz(f)

    st.markdown("#### Tabela executiva")
    cols = [
        "regiao", "macrorregiao", "linha_cuidado", "grupo", "populacao_regional", "score_resolutividade",
        "classificacao", "prioridade", "hospitais_referencia_simulada", "municipios_acesso_dificil_critico",
        "pressao_media_rede", "recomendacao_2028", "fontes_esperadas",
    ]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    _csv_download(f, "matriz_linhas_cuidado_resolutividade.csv", "Baixar matriz em CSV")
    _fonte()

    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.markdown("#### Mapa de calor — score de resolutividade")
        heat = f.pivot_table(index="linha_cuidado", columns="regiao", values="score_resolutividade", aggfunc="mean")
        if not heat.empty:
            fig = px.imshow(
                heat,
                text_auto=True,
                aspect="auto",
                color_continuous_scale="RdYlGn",
                title="Quanto menor o score, maior a insuficiência simulada",
            )
            fig.update_layout(height=560)
            st.plotly_chart(fig, use_container_width=True)
            _fonte("matriz simulada de resolutividade por linha; fontes futuras: CNES, SIH/SUS, SIA/SUS, regulação, SIM/SINASC/SINAN e IBGE.")
        else:
            st.info("Nenhum dado para os filtros selecionados.")
    with c2:
        st.markdown("#### Prioridade por linha")
        resumo = f.groupby(["linha_cuidado", "prioridade"], as_index=False).size()
        if not resumo.empty:
            fig2 = px.bar(resumo, x="linha_cuidado", y="size", color="prioridade", title="Quantidade de regiões por prioridade")
            fig2.update_layout(xaxis_tickangle=-35, height=560)
            st.plotly_chart(fig2, use_container_width=True)
            _fonte("classificação simulada a partir de oferta, acesso, pressão e população regional.")


def _aba_ranking():
    st.subheader("Ranking de linhas críticas para decisão")
    rank = ranking_linhas_criticas(40)
    _cards_matriz(rank)

    st.dataframe(
        rank[[
            "regiao", "linha_cuidado", "prioridade", "classificacao", "score_risco_linha", "score_resolutividade",
            "populacao_regional", "municipios_acesso_dificil_critico", "hospitais_referencia_simulada", "recomendacao_2028"
        ]],
        use_container_width=True,
        hide_index=True,
    )
    _csv_download(rank, "ranking_linhas_criticas.csv", "Baixar ranking em CSV")
    _fonte()

    st.markdown("#### Alertas prioritários")
    for _, r in rank.head(10).iterrows():
        level = "error" if r["prioridade"] == "crítica" else "warn"
        alert(
            f"**{r['regiao']} — {r['linha_cuidado']}** | prioridade {r['prioridade']}. "
            f"Score de resolutividade: {r['score_resolutividade']}. Encaminhamento: {r['recomendacao_2028']}",
            level=level,
        )


def _aba_ficha():
    st.subheader("Ficha técnica da linha de cuidado por região")
    matriz = matriz_linhas_regional_df()
    linhas = sorted(matriz["linha_cuidado"].dropna().unique())
    regioes = sorted(matriz["regiao"].dropna().unique())
    c1, c2 = st.columns(2)
    with c1:
        linha = st.selectbox("Linha de cuidado", linhas)
    with c2:
        regiao = st.selectbox("Região de saúde", regioes)

    ficha = ficha_linha_regiao(linha, regiao)
    if not ficha:
        st.warning("Ficha não encontrada para o recorte selecionado.")
        return
    r = ficha["resumo"]
    hosp = ficha["hospitais"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Score resolutividade", r["score_resolutividade"])
    with c2:
        metric_card("Classificação", r["classificacao"])
    with c3:
        metric_card("Prioridade", r["prioridade"])
    with c4:
        metric_card("População regional", f"{int(r['populacao_regional']):,}".replace(",", "."))

    st.markdown("#### Leitura técnica")
    st.info(
        f"A linha **{linha}** na região **{regiao}** foi classificada como **{r['classificacao']}**. "
        f"A referência simulada é: {r['hospitais_referencia_simulada']}. "
        f"Encaminhamento até 2028: {r['recomendacao_2028']}."
    )

    st.markdown("#### Serviços e procedimentos críticos")
    st.write(f"**Serviços-chave:** {', '.join(ficha['servicos_chave'])}")
    st.write(f"**Procedimentos críticos:** {r['procedimentos_criticos']}")
    st.write(f"**Indicadores de referência:** {r['indicadores_referencia']}")
    st.write(f"**Fontes esperadas:** {r['fontes_esperadas']}")

    st.markdown("#### Hospitais da região e aderência simulada à linha")
    cols = ["nome", "municipio", "tipo", "leitos_totais", "uti_total", "ocupacao", "situacao", "score_linha", "servicos_ofertados", "vocacao_proposta"]
    st.dataframe(hosp[cols], use_container_width=True, hide_index=True)
    _fonte("inventário hospitalar simulado + matriz de serviços-chave por linha de cuidado.")

    minuta = f"""# Ficha técnica preliminar — {linha} | {regiao}

## Classificação
- Score de resolutividade: {r['score_resolutividade']}
- Classificação: {r['classificacao']}
- Prioridade: {r['prioridade']}
- População regional estimada: {int(r['populacao_regional']):,}

## Referência simulada
{r['hospitais_referencia_simulada']}

## Procedimentos críticos
{r['procedimentos_criticos']}

## Encaminhamento até 2028
{r['recomendacao_2028']}

## Diretriz 2041
{r['horizonte_2041']}

## Indicadores e fontes
Indicadores: {r['indicadores_referencia']}

Fontes esperadas: {r['fontes_esperadas']}

Observação: dados simulados para demonstração. Substituir por CNES, SIH/SUS, SIA/SUS, regulação/fila, SIM/SINASC/SINAN, IBGE e validação SES/MT.
"""
    st.download_button("Baixar ficha em Markdown", minuta.encode("utf-8"), file_name=f"ficha_{linha}_{regiao}.md", mime="text/markdown")


def _aba_plano():
    st.subheader("Plano preliminar por linha de cuidado — 2028 e 2041")
    plano = plano_expansao_linhas_df()
    col1, col2, col3 = st.columns(3)
    with col1:
        prazo = st.multiselect("Prazo sugerido", sorted(plano["prazo_sugerido"].dropna().unique()))
    with col2:
        prioridade = st.multiselect("Prioridade", sorted(plano["prioridade"].dropna().unique()))
    with col3:
        linha = st.multiselect("Linha", sorted(plano["linha_cuidado"].dropna().unique()))

    f = plano.copy()
    if prazo:
        f = f[f["prazo_sugerido"].isin(prazo)]
    if prioridade:
        f = f[f["prioridade"].isin(prioridade)]
    if linha:
        f = f[f["linha_cuidado"].isin(linha)]

    st.dataframe(f, use_container_width=True, hide_index=True)
    _csv_download(f, "plano_linhas_cuidado_2028_2041.csv", "Baixar plano em CSV")
    _fonte()

    if not f.empty:
        fig = px.bar(
            f.groupby(["prazo_sugerido", "linha_cuidado"], as_index=False).size(),
            x="prazo_sugerido",
            y="size",
            color="linha_cuidado",
            title="Ações por prazo e linha de cuidado",
        )
        st.plotly_chart(fig, use_container_width=True)
        _fonte("plano preliminar gerado por regras simuladas de resolutividade, acesso, população e pressão assistencial.")

    st.info(
        "Este plano não substitui pactuação técnica. Ele serve para organizar a discussão: qual linha de cuidado precisa de expansão, qual hospital pode assumir papel regional, onde há dependência externa e quais indicadores devem ser validados."
    )


def _aba_catalogo():
    st.subheader("Catálogo das linhas, indicadores e fontes")
    cat = catalogo_linhas_cuidado_df()
    st.dataframe(cat, use_container_width=True, hide_index=True)
    _csv_download(cat, "catalogo_linhas_cuidado.csv", "Baixar catálogo em CSV")
    _fonte("estrutura metodológica inspirada no Plano Diretor e no Livro Verde/Ripsa; dados numéricos seguem simulados.")

    with st.expander("Como interpretar esta tela"):
        st.markdown(
            """
- **Linha de cuidado**: conjunto de serviços e fluxos necessários para resolver um problema prioritário de saúde.
- **Resolutividade**: capacidade regional simulada de atender a linha com estrutura, equipe, equipamentos, acesso e referência.
- **Classificação crítica/alta**: não significa ausência total de cuidado; indica necessidade de validação e possível fortalecimento.
- **Fontes esperadas**: indicam onde o dado real deverá ser buscado quando o protótipo deixar de usar dados fictícios.
            """
        )


def render():
    hero(
        "Linhas de Cuidado e Resolutividade Hospitalar",
        "Análise territorial por linha prioritária: materno-infantil, cardiovascular, AVC, trauma, oncologia, nefrologia, saúde mental, reabilitação, crônicas e paliativos.",
    )
    data_notice()

    abas = st.tabs([
        "Matriz regional",
        "Ranking crítico",
        "Ficha da linha",
        "Plano 2028/2041",
        "Indicadores e fontes",
    ])
    with abas[0]:
        _aba_matriz()
    with abas[1]:
        _aba_ranking()
    with abas[2]:
        _aba_ficha()
    with abas[3]:
        _aba_plano()
    with abas[4]:
        _aba_catalogo()
