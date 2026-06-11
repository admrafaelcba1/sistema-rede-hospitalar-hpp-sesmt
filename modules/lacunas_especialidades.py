from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.lacunas_assistenciais import (
    cobertura_hospitalar_df,
    concentracao_servicos_df,
    lacunas_cuiaba_detalhadas,
    lacunas_municipio,
    matriz_lacunas_regional,
    nota_tecnica_lacunas_municipio,
    resumo_fontes_lacunas_df,
    resumo_lacunas_por_municipio,
)
from services.rede_hospitalar_dados import hospitais_df, municipios_df
from ui.layout import data_notice, hero

try:
    from ui.cards import alert, metric_card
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


# -----------------------------------------------------------------------------
# Módulo Lacunas de Especialidades e Procedimentos 2.0
# -----------------------------------------------------------------------------
# Reforços desta versão:
# - separa lacuna por especialidade, procedimento, equipamento, equipe, produção,
#   habilitação, escala e regulação;
# - melhora a leitura específica de Cuiabá e entorno metropolitano;
# - mostra concentração/dependência da Baixada Cuiabana;
# - coloca fonte e fórmula visíveis em tabelas e gráficos;
# - gera nota técnica preliminar por município.


def _baixar_csv(df: pd.DataFrame, nome: str, label: str):
    st.download_button(
        label,
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=nome,
        mime="text/csv",
        use_container_width=True,
    )


def _fonte(texto: str):
    st.caption(f"Fonte/nota metodológica: {texto}")


def _safe_plot(fig):
    try:
        st.plotly_chart(fig, use_container_width=True)
    except Exception as exc:
        st.warning(f"Não foi possível renderizar o gráfico. A tabela permanece disponível. Detalhe: {exc}")


def _status_cores(status: str) -> str:
    status = str(status).lower()
    if "lacuna" in status:
        return "🔴"
    if "parcial" in status:
        return "🟠"
    return "🟢"


def _cards_municipio(df: pd.DataFrame):
    if df.empty:
        st.warning("Sem dados para os filtros selecionados.")
        return
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Itens avaliados", len(df))
    with c2:
        metric_card("Lacunas", int(df["status"].astype(str).str.contains("lacuna", case=False, na=False).sum()))
    with c3:
        metric_card("Cobertura parcial", int(df["status"].astype(str).str.contains("parcial", case=False, na=False).sum()))
    with c4:
        metric_card("Alto/crítico", int(df["gravidade"].isin(["alto", "crítico"]).sum()))
    with c5:
        metric_card("Score médio", round(float(df["score_lacuna"].mean()), 1))


def _filtrar_lacunas(df: pd.DataFrame, prefixo: str = "") -> pd.DataFrame:
    c1, c2, c3 = st.columns(3)
    with c1:
        linhas = st.multiselect(
            "Linha de cuidado",
            sorted(df["linha_cuidado"].dropna().unique()),
            key=f"{prefixo}_linhas",
        )
    with c2:
        naturezas = st.multiselect(
            "Natureza da lacuna",
            sorted(df["natureza_lacuna"].dropna().unique()),
            key=f"{prefixo}_naturezas",
        )
    with c3:
        status = st.multiselect(
            "Status",
            sorted(df["status"].dropna().unique()),
            key=f"{prefixo}_status",
        )
    f = df.copy()
    if linhas:
        f = f[f["linha_cuidado"].isin(linhas)]
    if naturezas:
        f = f[f["natureza_lacuna"].isin(naturezas)]
    if status:
        f = f[f["status"].isin(status)]
    return f


def _aba_leitura_municipal():
    st.subheader("Leitura municipal — lacunas reais não são apenas ausência de hospital")
    st.caption(
        "A versão 2.0 diferencia: especialidade, procedimento, equipamento, equipe, escala 24h, produção, habilitação/contratualização e regulação/fila."
    )

    municipios = sorted(municipios_df()["municipio"].dropna().unique())
    default = municipios.index("Cuiabá") if "Cuiabá" in municipios else 0
    municipio = st.selectbox("Município analisado", municipios, index=default)

    df = lacunas_municipio(municipio)
    f = _filtrar_lacunas(df, prefixo="mun")
    _cards_municipio(f)

    if municipio == "Cuiabá":
        alert(
            "🏥 Cuiabá aparece como polo concentrador. A leitura correta é verificar se cada serviço tem oferta resolutiva, escala, produção, habilitação e capacidade para a demanda regional/estadual — não apenas contar hospitais.",
            level="warn",
        )

    cols = [
        "item", "linha_cuidado", "grupo", "natureza_lacuna", "status", "status_detalhado",
        "gravidade", "score_lacuna", "hospitais_locais_com_oferta", "referencia_externa_simulada",
        "indicador_codigo", "indicador_nome", "fonte_esperada", "formula_referencia", "recomendacao",
    ]
    st.markdown("#### Matriz municipal qualificada")
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    _baixar_csv(f, f"lacunas_qualificadas_{municipio}.csv", "Baixar matriz municipal em CSV")
    _fonte("dados simulados; fontes esperadas: CNES, SIH/SUS, SIA/SUS, SIGTAP, regulação/fila, habilitações, contratos e IBGE.")

    c1, c2 = st.columns(2)
    with c1:
        resumo_status = f.groupby(["status", "linha_cuidado"], as_index=False).size()
        fig = px.bar(resumo_status, x="linha_cuidado", y="size", color="status", title="Status por linha de cuidado")
        fig.update_layout(xaxis_tickangle=-35)
        _safe_plot(fig)
        _fonte("matriz municipal simulada; status considera oferta local plena, parcial ou ausente.")
    with c2:
        resumo_nat = f.groupby(["natureza_lacuna", "gravidade"], as_index=False).size()
        fig2 = px.bar(resumo_nat, x="natureza_lacuna", y="size", color="gravidade", title="Natureza da lacuna por gravidade")
        fig2.update_layout(xaxis_tickangle=-35)
        _safe_plot(fig2)
        _fonte("classificação simulada conforme tipo da lacuna, criticidade do item e população municipal.")

    st.markdown("#### Alertas técnicos prioritários")
    prioritarios = f[f["gravidade"].isin(["alto", "crítico"])].sort_values("score_lacuna", ascending=False)
    if prioritarios.empty:
        st.success("Sem lacunas alto/críticas nos filtros selecionados.")
    else:
        for _, r in prioritarios.head(10).iterrows():
            alert(
                f"{_status_cores(r['status'])} **{r['item']}** — {r['linha_cuidado']} | {r['gravidade']} | {r['status_detalhado']}. Encaminhamento: {r['recomendacao']}",
                level="error" if r["gravidade"] == "crítico" else "warn",
            )


def _aba_cuiaba():
    st.subheader("Cuiabá e entorno metropolitano — concentração não significa suficiência")
    st.caption(
        "Esta aba simula Cuiabá como polo com múltiplas unidades grandes/complementares e identifica lacunas que podem persistir por capacidade, escala, habilitação, produção ou fila."
    )

    df = lacunas_cuiaba_detalhadas()
    cobertura = cobertura_hospitalar_df()
    hospitais = hospitais_df()
    hospitais_entorno = hospitais[hospitais["regiao"].eq("Baixada Cuiabana")].copy()
    cobertura_entorno = cobertura[cobertura["regiao"].eq("Baixada Cuiabana")].copy()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Hospitais no inventário", hospitais_entorno["nome"].nunique())
    with c2:
        metric_card("Unidades/serviços simulados", cobertura_entorno["hospital"].nunique())
    with c3:
        metric_card("Itens com oferta plena", int(cobertura_entorno[cobertura_entorno["situacao_oferta"].eq("pleno")]["item"].nunique()))
    with c4:
        metric_card("Lacunas/parciais", int(df["status"].ne("coberto").sum()))

    with st.expander("Ver hospitais do inventário na Baixada Cuiabana", expanded=True):
        cols_h = ["nome", "municipio", "tipo", "perfil", "vocacao_atual", "vocacao_proposta", "leitos_totais", "uti_total", "ocupacao", "situacao"]
        cols_h = [c for c in cols_h if c in hospitais_entorno.columns]
        st.dataframe(hospitais_entorno[cols_h], use_container_width=True, hide_index=True)
        _fonte("inventário hospitalar simulado; substituir por CNES, contratos, produção, regulação e validação SES/MT.")

    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.markdown("#### Oferta simulada no entorno metropolitano")
        cols = ["hospital", "municipio", "tipo_hospital", "item", "linha_cuidado", "natureza_lacuna", "situacao_oferta", "fonte_cadastro", "indicador_codigo"]
        st.dataframe(cobertura_entorno[cols].sort_values(["hospital", "linha_cuidado", "item"]), use_container_width=True, hide_index=True)
        _baixar_csv(cobertura_entorno, "oferta_simulada_cuiaba_entorno.csv", "Baixar oferta simulada do entorno")
        _fonte("oferta simulada expandida; inclui inventário e unidades complementares simuladas apenas para demonstrar a lógica da capital como polo.")
    with c2:
        st.markdown("#### Lacunas e ofertas parciais em Cuiabá")
        lacunas = df[df["status"].ne("coberto")].copy()
        st.dataframe(
            lacunas[["item", "linha_cuidado", "natureza_lacuna", "status", "gravidade", "score_lacuna", "leitura_cuiaba", "pergunta_para_validacao"]],
            use_container_width=True,
            hide_index=True,
        )
        _fonte("lacunas simuladas; validar com fila, produção, escala, habilitação, contratualização e regulação estadual.")

    st.markdown("#### Principais perguntas de auditoria da oferta em Cuiabá")
    for _, r in df[df["status"].ne("coberto")].sort_values("score_lacuna", ascending=False).head(8).iterrows():
        alert(f"❓ **{r['item']}** — {r['pergunta_para_validacao']} | Fonte esperada: {r['fonte_esperada']}")

    st.markdown("#### Distribuição por natureza da lacuna")
    nat = df[df["status"].ne("coberto")].groupby(["natureza_lacuna", "gravidade"], as_index=False).size()
    if not nat.empty:
        fig = px.bar(nat, x="natureza_lacuna", y="size", color="gravidade", title="Cuiabá — lacunas/parcialidades por natureza")
        fig.update_layout(xaxis_tickangle=-35)
        _safe_plot(fig)
        _fonte("matriz simulada; natureza da lacuna separa ausência de equipe, equipamento, procedimento, produção, escala, habilitação ou regulação.")


def _aba_matriz_regional():
    st.subheader("Matriz regional de lacunas qualificadas")
    matriz = matriz_lacunas_regional()

    c1, c2, c3 = st.columns(3)
    with c1:
        regioes = st.multiselect("Região", sorted(matriz["regiao"].dropna().unique()))
    with c2:
        linhas = st.multiselect("Linha de cuidado", sorted(matriz["linha_cuidado"].dropna().unique()))
    with c3:
        status = st.multiselect("Status regional", sorted(matriz["status"].dropna().unique()))

    f = matriz.copy()
    if regioes:
        f = f[f["regiao"].isin(regioes)]
    if linhas:
        f = f[f["linha_cuidado"].isin(linhas)]
    if status:
        f = f[f["status"].isin(status)]

    _cards_municipio(f.rename(columns={"status": "status"}) if not f.empty else f)

    cols = [
        "regiao", "item", "linha_cuidado", "natureza_lacuna", "status", "gravidade", "score_lacuna",
        "hospitais_referencia_simulada", "populacao_referencia_regional", "indicador_codigo", "fonte_esperada", "formula_referencia", "recomendacao",
    ]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    _baixar_csv(f, "matriz_regional_lacunas_qualificadas.csv", "Baixar matriz regional em CSV")
    _fonte("matriz regional simulada; substituir por oferta CNES, produção SIH/SIA, regulação/fila e habilitações.")

    st.markdown("#### Ranking regional por score médio de lacuna")
    ranking = f.groupby("regiao", as_index=False).agg(
        score_medio=("score_lacuna", "mean"),
        lacunas=("status", lambda s: int(s.astype(str).str.contains("lacuna", case=False).sum())),
        parciais=("status", lambda s: int(s.astype(str).str.contains("parcial", case=False).sum())),
        pop_ref=("populacao_referencia_regional", "max"),
    ).sort_values("score_medio", ascending=False)
    st.dataframe(ranking, use_container_width=True, hide_index=True)
    if not ranking.empty:
        fig = px.bar(ranking, x="regiao", y="score_medio", color="lacunas", title="Score médio de lacunas por região")
        fig.update_layout(xaxis_tickangle=-35)
        _safe_plot(fig)
        _fonte("score composto simulado conforme criticidade, ausência/parcialidade de oferta e população regional.")


def _aba_concentracao():
    st.subheader("Concentração, dependência e risco de referência externa")
    df = concentracao_servicos_df()

    c1, c2, c3 = st.columns(3)
    with c1:
        linhas = st.multiselect("Linha de cuidado", sorted(df["linha_cuidado"].dropna().unique()), key="conc_linhas")
    with c2:
        conc = st.multiselect("Concentração", sorted(df["concentracao"].dropna().unique()), key="conc_conc")
    with c3:
        dep = st.multiselect("Dependência de Cuiabá", sorted(df["dependencia_cuiaba"].dropna().unique()), key="conc_dep")

    f = df.copy()
    if linhas:
        f = f[f["linha_cuidado"].isin(linhas)]
    if conc:
        f = f[f["concentracao"].isin(conc)]
    if dep:
        f = f[f["dependencia_cuiaba"].isin(dep)]

    st.dataframe(
        f[[
            "item", "linha_cuidado", "natureza_lacuna", "regioes_com_alguma_oferta", "regioes_com_oferta_plena",
            "hospitais_com_alguma_oferta", "hospitais_com_oferta_plena", "regioes_plenas", "concentracao", "dependencia_cuiaba",
            "indicador_codigo", "fonte_esperada",
        ]],
        use_container_width=True,
        hide_index=True,
    )
    _baixar_csv(f, "concentracao_dependencia_lacunas.csv", "Baixar concentração/dependência em CSV")
    _fonte("oferta simulada por hospital/região; dependência de Cuiabá indica serviços com baixa distribuição de oferta plena fora da Baixada Cuiabana.")

    c1, c2 = st.columns(2)
    with c1:
        resumo = f.groupby(["concentracao", "linha_cuidado"], as_index=False).size()
        fig = px.bar(resumo, x="linha_cuidado", y="size", color="concentracao", title="Concentração por linha de cuidado")
        fig.update_layout(xaxis_tickangle=-35)
        _safe_plot(fig)
        _fonte("indicador simulado de concentração assistencial por quantidade de regiões com oferta plena.")
    with c2:
        dep_r = f.groupby(["dependencia_cuiaba", "linha_cuidado"], as_index=False).size()
        fig2 = px.bar(dep_r, x="linha_cuidado", y="size", color="dependencia_cuiaba", title="Dependência da Baixada Cuiabana")
        fig2.update_layout(xaxis_tickangle=-35)
        _safe_plot(fig2)
        _fonte("dependência simulada; validar com produção por ocorrência/residência, regulação e fluxos reais.")


def _aba_ranking_municipal():
    st.subheader("Ranking municipal de lacunas estratégicas")
    df = resumo_lacunas_por_municipio()
    st.dataframe(df, use_container_width=True, hide_index=True)
    _baixar_csv(df, "ranking_municipal_lacunas.csv", "Baixar ranking municipal")
    _fonte("ranking simulado; avalia a demanda esperada por porte/crescimento e a oferta local simulada.")

    fig = px.scatter(
        df,
        x="populacao",
        y="score_medio_lacuna",
        size="itens_criticos",
        color="lacunas",
        hover_name="municipio",
        title="População x score médio de lacunas",
    )
    _safe_plot(fig)
    _fonte("população simulada do protótipo; score calculado a partir da matriz de lacunas local.")


def _aba_fontes():
    st.subheader("Fontes, fórmulas e preparação para dados oficiais")
    fontes = resumo_fontes_lacunas_df()
    st.dataframe(
        fontes[[
            "item", "linha_cuidado", "grupo", "natureza_lacuna", "indicador_codigo", "indicador_nome",
            "fonte_primaria", "fonte_esperada", "formula_referencia", "granularidade", "periodicidade", "limitacoes",
        ]],
        use_container_width=True,
        hide_index=True,
    )
    _baixar_csv(fontes, "fontes_metodologia_lacunas.csv", "Baixar catálogo de fontes das lacunas")

    st.markdown("#### Como substituir a simulação por dado oficial")
    st.info(
        "1) CNES: estabelecimentos, habilitações, leitos, equipamentos e profissionais.  "
        "2) SIA/SUS e SIH/SUS: produção por procedimento, município de residência e ocorrência.  "
        "3) SIGTAP: identificação dos procedimentos e complexidade.  "
        "4) Regulação/fila: demanda reprimida e tempo de espera.  "
        "5) Contratos/habilitações SES/MS: oferta efetivamente pactuada.  "
        "6) IBGE: denominadores populacionais e projeções."
    )
    _fonte("estrutura metodológica inspirada no catálogo de indicadores e nas fichas de qualificação da Ripsa/Livro Verde; dados desta tela continuam simulados.")


def _aba_nota_tecnica():
    st.subheader("Nota técnica preliminar")
    municipios = sorted(municipios_df()["municipio"].dropna().unique())
    default = municipios.index("Cuiabá") if "Cuiabá" in municipios else 0
    municipio = st.selectbox("Município para nota técnica", municipios, index=default, key="nota_lacunas_mun")
    texto = nota_tecnica_lacunas_municipio(municipio)
    st.markdown(texto)
    st.download_button(
        "Baixar nota técnica em Markdown",
        texto.encode("utf-8"),
        file_name=f"nota_tecnica_lacunas_{municipio}.md",
        mime="text/markdown",
        use_container_width=True,
    )


def render():
    hero(
        "Lacunas de Especialidades e Procedimentos 2.0",
        "Identifica especialidades, serviços, equipamentos, equipes, escalas, procedimentos e produção potencialmente descobertos, inclusive em polos com vários hospitais.",
    )
    data_notice()

    st.info(
        "Esta tela responde à pergunta: o território tem hospital, mas resolve quais problemas de média e alta complexidade? A análise separa oferta plena, oferta parcial e lacuna assistencial."
    )

    abas = st.tabs([
        "Leitura municipal",
        "Cuiabá e entorno",
        "Matriz regional",
        "Concentração e dependência",
        "Ranking municipal",
        "Fontes e metodologia",
        "Nota técnica",
    ])
    with abas[0]:
        _aba_leitura_municipal()
    with abas[1]:
        _aba_cuiaba()
    with abas[2]:
        _aba_matriz_regional()
    with abas[3]:
        _aba_concentracao()
    with abas[4]:
        _aba_ranking_municipal()
    with abas[5]:
        _aba_fontes()
    with abas[6]:
        _aba_nota_tecnica()
