from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.capacidade_demanda_analitica import (
    DEFAULT_PARAMS,
    matriz_horizontes,
    metodologia_capacidade_df,
    preparar_capacidade_analitica,
    regioes_capacidade_analitica,
)
from ui.layout import hero, data_notice


FONTE_PADRAO = (
    "Fonte: dados simulados para protótipo. Fontes oficiais futuras: CNES, SIH/SUS, SIA/SUS, "
    "regulação/fila, IBGE/projeções, custos/contratos e validação SES/MT."
)

ROTULO_CURTO = "Curto prazo"
ROTULO_MEDIO = "Médio prazo"
ROTULO_LONGO = "Longo prazo"


def _metric(label: str, value, help_text: str | None = None):
    st.metric(label, value, help=help_text)


def _download(df: pd.DataFrame, file_name: str, label: str):
    st.download_button(
        label,
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=file_name,
        mime="text/csv",
        use_container_width=True,
    )


def _fmt_int(v) -> str:
    try:
        return f"{int(round(float(v))):,}".replace(",", ".")
    except Exception:
        return "0"


def _fmt_money(v) -> str:
    try:
        return f"R$ {float(v):,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ 0,0 mi"


def _parametros_sidebar() -> dict:
    with st.sidebar.expander("Parâmetros da capacidade x demanda", expanded=False):
        st.caption("Parâmetros apenas demonstrativos. Na versão oficial, devem ser pactuados tecnicamente pela SES/MT.")
        leitos = st.slider("Leitos-alvo por 100 mil habitantes", 100, 260, int(DEFAULT_PARAMS["leitos_100k_alvo"]), 5)
        uti = st.slider("UTI-alvo por 100 mil habitantes", 4, 25, int(DEFAULT_PARAMS["uti_100k_alvo"]), 1)
        ocup = st.slider("Ocupação segura de referência (%)", 70, 95, int(DEFAULT_PARAMS["ocupacao_segura"]), 1)
        prod = st.slider("Produção anual esperada por leito", 90, 260, int(DEFAULT_PARAMS["producao_leito_alvo"]), 5)
        tempo = st.slider("Tempo máximo crítico de acesso (min)", 60, 240, int(DEFAULT_PARAMS["tempo_critico_min"]), 10)
    return {
        "leitos_100k_alvo": leitos,
        "uti_100k_alvo": uti,
        "ocupacao_segura": ocup,
        "producao_leito_alvo": prod,
        "tempo_critico_min": tempo,
    }


def _filtrar(df: pd.DataFrame, key_prefix: str) -> pd.DataFrame:
    c1, c2, c3 = st.columns(3)
    with c1:
        regioes = st.multiselect(
            "Região",
            sorted(df["regiao"].dropna().unique()),
            placeholder="Selecione uma ou mais regiões",
            key=f"{key_prefix}_regiao",
        )
    with c2:
        classes = st.multiselect(
            "Classe de suficiência",
            sorted(df["classe_suficiencia"].dropna().unique()),
            placeholder="Selecione uma ou mais classes",
            key=f"{key_prefix}_classe",
        )
    with c3:
        tipos = st.multiselect(
            "Tipo de hospital",
            sorted(df["tipo"].dropna().unique()),
            placeholder="Selecione um ou mais tipos",
            key=f"{key_prefix}_tipo",
        ) if "tipo" in df.columns else []

    f = df.copy()
    if regioes:
        f = f[f["regiao"].isin(regioes)]
    if classes:
        f = f[f["classe_suficiencia"].isin(classes)]
    if tipos:
        f = f[f["tipo"].isin(tipos)]
    return f


def _aba_suficiencia(df: pd.DataFrame):
    st.subheader("Suficiência de leitos e UTI")
    st.caption("Esta aba compara capacidade existente com uma necessidade estimada por parâmetro ajustável.")
    f = _filtrar(df, "suficiencia")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        _metric("Hospitais", len(f))
    with c2:
        _metric("Leitos existentes", _fmt_int(f["leitos_totais"].sum()))
    with c3:
        _metric("Deficit leitos — curto prazo", _fmt_int(f["deficit_leitos_2026"].sum()))
    with c4:
        _metric("UTI existentes", _fmt_int(f["uti_total"].sum()))
    with c5:
        _metric("Deficit UTI — curto prazo", _fmt_int(f["deficit_uti_2026"].sum()))

    fig = px.bar(
        f.sort_values("deficit_leitos_2026", ascending=False).head(18),
        x="deficit_leitos_2026",
        y="nome",
        color="classe_suficiencia",
        orientation="h",
        hover_data=["municipio", "regiao", "leitos_totais", "leitos_necessarios_2026", "deficit_uti_2026", "ocupacao"],
        title="Deficit estimado de leitos por hospital — curto prazo",
    )
    fig.update_layout(height=620, yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)
    st.caption(FONTE_PADRAO)

    fig2 = px.scatter(
        f,
        x="leitos_por_100k",
        y="uti_por_100k",
        size="pop_total_pressao",
        color="classe_suficiencia",
        hover_name="nome",
        hover_data=["municipio", "regiao", "deficit_leitos_2026", "deficit_uti_2026", "tempo_max"],
        title="Leitos por população x UTI por população",
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("Fonte do gráfico: indicadores REC.2.01 adaptado e MAC.SES.03; dados simulados no protótipo.")

    cols = [
        "nome", "municipio", "regiao", "tipo", "pop_total_pressao", "leitos_totais", "leitos_por_100k",
        "leitos_necessarios_2026", "deficit_leitos_2026", "uti_total", "uti_por_100k", "uti_necessaria_2026",
        "deficit_uti_2026", "ocupacao", "classe_suficiencia", "decisao_2028"
    ]
    st.dataframe(f[cols].sort_values("deficit_leitos_2026", ascending=False), use_container_width=True, hide_index=True)
    _download(f[cols], "suficiencia_leitos_uti.csv", "Baixar suficiência de leitos/UTI")


def _aba_pressao_urgencia(df: pd.DataFrame):
    st.subheader("Pressão sobre urgência, acesso e retaguarda")
    st.caption("Cruza ocupação, tempo máximo de acesso, deficit de UTI e deficit de leitos.")
    f = _filtrar(df, "urgencia")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _metric("Índice médio", round(f["indice_urgencia_acesso"].mean(), 1) if not f.empty else 0)
    with c2:
        _metric("Hospitais críticos/alta pressão", int(f["classe_suficiencia"].isin(["crítica", "alta pressão"]).sum()))
    with c3:
        _metric("Tempo máximo médio", f"{round(f['tempo_max'].mean(), 0) if not f.empty else 0:.0f} min")
    with c4:
        _metric("Ocupação média", f"{round(f['ocupacao'].mean(), 1) if not f.empty else 0:.1f}%")

    fig = px.scatter(
        f,
        x="tempo_max",
        y="ocupacao",
        size="deficit_leitos_2026",
        color="classe_suficiencia",
        hover_name="nome",
        hover_data=["municipio", "regiao", "deficit_uti_2026", "indice_urgencia_acesso", "decisao_2028"],
        title="Tempo máximo de acesso x ocupação hospitalar",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Fonte do gráfico: georreferenciamento/acessibilidade simulada + produção/ocupação simulada; fontes futuras: regulação, SIH/SUS, CNES e base territorial SES/MT.")

    st.markdown("#### Alertas prioritários")
    alertas = f.sort_values("indice_urgencia_acesso", ascending=False).head(10)
    for _, r in alertas.iterrows():
        if r["classe_suficiencia"] in ["crítica", "alta pressão"] or r["tempo_max"] >= 120:
            st.warning(
                f"{r['nome']} ({r['municipio']}) — {r['classe_suficiencia']}. "
                f"Ocupação: {r['ocupacao']:.0f}%; tempo máximo de acesso: {r['tempo_max']:.0f} min; "
                f"deficit estimado: {int(r['deficit_leitos_2026'])} leitos e {int(r['deficit_uti_2026'])} UTI. "
                f"Encaminhamento: {r['decisao_2028']}."
            )

    cols = ["nome", "municipio", "regiao", "ocupacao", "tempo_medio", "tempo_max", "deficit_leitos_2026", "deficit_uti_2026", "indice_urgencia_acesso", "classe_suficiencia", "decisao_2028"]
    st.dataframe(f[cols].sort_values("indice_urgencia_acesso", ascending=False), use_container_width=True, hide_index=True)


def _aba_eficiencia(df: pd.DataFrame):
    st.subheader("Eficiência hospitalar e possível ociosidade")
    st.caption("A leitura combina produção por leito, giro, tempo médio de permanência, ocupação e custo estimado.")
    f = _filtrar(df, "eficiencia")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _metric("Giro médio", round(f["giro_leitos_sim"].mean(), 1) if not f.empty else 0)
    with c2:
        _metric("TMP médio", round(f["tempo_medio_permanencia_sim"].mean(), 1) if not f.empty else 0)
    with c3:
        _metric("Uso capacidade médio", f"{round(f['indice_uso_capacidade'].mean(), 1) if not f.empty else 0:.1f}%")
    with c4:
        _metric("Custo anual estimado", _fmt_money(f["custo_anual_estimado_mi"].sum()))

    fig = px.scatter(
        f,
        x="indice_uso_capacidade",
        y="custo_por_internacao_sim",
        size="leitos_totais",
        color="classe_suficiencia",
        hover_name="nome",
        hover_data=["municipio", "regiao", "ocupacao", "giro_leitos_sim", "tempo_medio_permanencia_sim"],
        title="Uso da capacidade x custo por internação simulada",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Fonte do gráfico: custos e produção simulados; fontes futuras: SIH/SUS, contratos, contabilidade hospitalar, FNS/tesouro estadual e validação SES/MT.")

    fig2 = px.scatter(
        f,
        x="giro_leitos_sim",
        y="tempo_medio_permanencia_sim",
        size="producao_anual",
        color="ocupacao",
        hover_name="nome",
        title="Giro de leitos x tempo médio de permanência",
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("Fonte do gráfico: produção e ocupação simuladas; fontes futuras: SIH/SUS e censo hospitalar.")

    st.markdown("#### Hospitais com possível baixa eficiência/ociosidade")
    ocio = f[(f["classe_suficiencia"] == "possível ociosidade") | ((f["ocupacao"] < 50) & (f["indice_uso_capacidade"] < 65))]
    if ocio.empty:
        st.success("Nenhum hospital com sinal forte de ociosidade pelos parâmetros atuais.")
    else:
        st.dataframe(
            ocio[["nome", "municipio", "regiao", "ocupacao", "indice_uso_capacidade", "giro_leitos_sim", "tempo_medio_permanencia_sim", "custo_por_internacao_sim", "decisao_2028"]],
            use_container_width=True,
            hide_index=True,
        )


def _aba_regional(reg: pd.DataFrame):
    st.subheader("Ranking de regiões com maior risco de insuficiência")
    st.caption("Agregação regional da pressão hospitalar, deficit estimado, acesso e suficiência de leitos/UTI.")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _metric("Regiões", len(reg))
    with c2:
        _metric("Deficit leitos — curto prazo", _fmt_int(reg["deficit_leitos_2026"].sum()))
    with c3:
        _metric("Deficit UTI — curto prazo", _fmt_int(reg["deficit_uti_2026"].sum()))
    with c4:
        _metric("Custo anual estimado", _fmt_money(reg["custo_estimado_mi"].sum()))

    fig = px.bar(
        reg.sort_values("deficit_leitos_2026", ascending=False),
        x="regiao",
        y="deficit_leitos_2026",
        color="classe_regional",
        hover_data=["leitos_100k", "uti_100k", "ocupacao_media", "tempo_max", "deficit_uti_2026"],
        title="Deficit regional estimado de leitos — curto prazo",
    )
    fig.update_layout(xaxis_tickangle=-35, height=520)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Fonte: agregação regional simulada; fontes futuras: CNES, SIH/SUS, IBGE/projeções e validação SES/MT.")

    st.dataframe(reg.sort_values(["classe_regional", "deficit_leitos_2026"], ascending=[True, False]), use_container_width=True, hide_index=True)
    _download(reg, "risco_regional_capacidade.csv", "Baixar risco regional")


def _aba_horizontes(df: pd.DataFrame, params: dict):
    st.subheader("Horizontes de curto, médio e longo prazo")
    st.caption(
        "Organiza a leitura temporal do Plano Diretor: curto prazo, médio prazo e longo prazo. "
        "Os anos usados no protótipo são apenas referências demonstrativas e podem ser ajustados na etapa oficial."
    )
    mat = matriz_horizontes(params)

    resumo = (
        mat.groupby(["ordem", "prazo", "periodo"], as_index=False)
        .agg(deficit_leitos=("deficit_leitos", "sum"), leitos_necessarios=("leitos_necessarios", "sum"))
        .sort_values("ordem")
    )
    fig = px.line(
        resumo,
        x="prazo",
        y="deficit_leitos",
        markers=True,
        hover_data=["periodo", "leitos_necessarios"],
        title="Evolução do deficit total estimado de leitos por horizonte do Plano Diretor",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Fonte: projeção simulada conforme crescimento populacional; fonte oficial futura: IBGE/projeções e dados estaduais validados.")

    hospital = st.selectbox(
        "Selecionar hospital para análise por horizonte",
        sorted(df["nome"].unique()),
        key="horizonte_hospital_select",
    )
    fh = mat[mat["hospital"] == hospital].copy().sort_values("ordem")

    cols = ["prazo", "periodo", "hospital", "municipio", "regiao", "leitos_existentes", "leitos_necessarios", "deficit_leitos", "ocupacao_atual", "decisao"]
    st.dataframe(fh[cols], use_container_width=True, hide_index=True)

    texto = []
    for _, r in fh.iterrows():
        texto.append(
            f"- **{r['prazo']} ({r['periodo']})**: {int(r['leitos_necessarios'])} leitos necessários, "
            f"deficit estimado de {int(r['deficit_leitos'])}. Encaminhamento: {r['decisao']}."
        )
    st.markdown("\n".join(texto))

    _download(mat[cols + ["ano_referencia"]], "matriz_horizontes_capacidade.csv", "Baixar matriz de curto/médio/longo prazo")


def _aba_metodologia():
    st.subheader("Metodologia, fontes e limites")
    metodo = metodologia_capacidade_df()
    st.dataframe(metodo, use_container_width=True, hide_index=True)
    st.info(
        "Os indicadores desta tela foram organizados para manter fonte visível em gráficos e tabelas. "
        "Os valores continuam simulados, mas a lógica já está preparada para receber CNES, SIH/SUS, SIA/SUS, regulação, IBGE e custos."
    )
    st.markdown(
        """
        **Cuidados de interpretação**

        - Leito cadastrado não significa necessariamente leito operacional.
        - Ocupação baixa pode indicar ociosidade, mas também pode refletir restrição de equipe, perfil assistencial ou baixa contratualização.
        - Ocupação alta pode indicar eficiência, mas também risco de superlotação e dificuldade de acesso.
        - Deficit estimado não determina automaticamente construção; deve ser cruzado com acessibilidade, linhas de cuidado, HPP, transporte sanitário e força de trabalho.
        """
    )


def render():
    hero(
        "Capacidade x Demanda 2.0",
        "Análise decisória de suficiência de leitos, UTI, urgência, eficiência, ociosidade, risco regional e horizontes de curto, médio e longo prazo.",
    )
    data_notice()

    params = _parametros_sidebar()
    df = preparar_capacidade_analitica(params)
    reg = regioes_capacidade_analitica(params)

    abas = st.tabs([
        "Suficiência de leitos/UTI",
        "Urgência e acesso",
        "Eficiência e ociosidade",
        "Risco regional",
        "Curto, médio e longo prazo",
        "Metodologia e fontes",
    ])

    with abas[0]:
        _aba_suficiencia(df)
    with abas[1]:
        _aba_pressao_urgencia(df)
    with abas[2]:
        _aba_eficiencia(df)
    with abas[3]:
        _aba_regional(reg)
    with abas[4]:
        _aba_horizontes(df, params)
    with abas[5]:
        _aba_metodologia()
