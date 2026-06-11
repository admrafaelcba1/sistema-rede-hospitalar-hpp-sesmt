import pandas as pd
import plotly.express as px
import streamlit as st

from ui.layout import hero, data_notice
try:
    from ui.cards import metric_card, alert
except Exception:
    def metric_card(label, value, delta=None):
        st.metric(label, value, delta=delta)
    def alert(text):
        st.warning(text)

from services.planejamento_integrado import (
    HORIZONTES,
    planejamento_integrado_df,
    carteira_decisao_territorial,
    resumo_por_tipo_decisao,
    obter_contexto_polo,
    nota_tecnica_polo,
)
from modules import (
    aglomeracao_populacional,
    matriz_localizacao_hospitalar,
    simulador_implantacao_hospitalar,
    municipios_solicitantes,
)


DETALHES = {
    "Aglomerações e polos": aglomeracao_populacional.render,
    "Matriz de localização": matriz_localizacao_hospitalar.render,
    "Simulador de implantação": simulador_implantacao_hospitalar.render,
    "Municípios solicitantes": municipios_solicitantes.render,
}


def _fonte():
    st.caption(
        "Fonte: dados simulados do protótipo. Lógica territorial baseada em população agregada, acessibilidade, "
        "oferta hospitalar, HPP, risco de sobreposição e solicitações municipais. Substituir por IBGE, CNES, SIH/SUS, "
        "SIA/SUS, regulação estadual, custos e validação SES/MT."
    )


def _filtrar(df: pd.DataFrame, prefixo: str) -> pd.DataFrame:
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        macro = st.multiselect(
            "Macrorregião",
            sorted(df["macrorregiao"].dropna().unique()),
            placeholder="Selecione macrorregiões",
            key=f"{prefixo}_macro",
        )
    with c2:
        prioridade = st.multiselect(
            "Prioridade integrada",
            sorted(df["classe_prioridade_integrada"].dropna().unique()),
            placeholder="Selecione prioridades",
            key=f"{prefixo}_prioridade",
        )
    with c3:
        decisao = st.multiselect(
            "Tipo de decisão",
            sorted(df["decisao_recomendada"].dropna().unique()),
            placeholder="Selecione decisões",
            key=f"{prefixo}_decisao",
        )
    with c4:
        horizonte = st.multiselect(
            "Horizonte",
            list(HORIZONTES.keys()),
            placeholder="Selecione horizontes",
            key=f"{prefixo}_horizonte",
        )
    f = df.copy()
    if macro:
        f = f[f["macrorregiao"].isin(macro)]
    if prioridade:
        f = f[f["classe_prioridade_integrada"].isin(prioridade)]
    if decisao:
        f = f[f["decisao_recomendada"].isin(decisao)]
    if horizonte:
        f = f[f["horizonte_recomendado"].isin(horizonte)]
    return f


def _cards_sintese(df: pd.DataFrame):
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Polos avaliados", len(df))
    with c2:
        metric_card("Prioridade crítica/alta", int(df["classe_prioridade_integrada"].isin(["crítica", "alta"]).sum()))
    with c3:
        metric_card("População agregada", f"{int(df['pop_aglomerada_raio'].sum()):,}".replace(",", "."))
    with c4:
        metric_card("Fortalecer referência", int(df["decisao_recomendada"].str.contains("Fortalecer", case=False, na=False).sum()))
    with c5:
        metric_card("Evitar duplicidade", int(df["decisao_recomendada"].str.contains("duplicidade", case=False, na=False).sum()))


def _aba_sintese(df: pd.DataFrame):
    st.subheader("Síntese integrada do planejamento territorial")
    st.write(
        "Esta aba cruza localização hospitalar, aglomeração populacional, HPP, acesso, sobreposição e solicitações municipais "
        "para orientar decisões de rede sem multiplicar telas no menu."
    )
    f = _filtrar(df, "sintese_pt")
    _cards_sintese(f)

    if f.empty:
        st.warning("Nenhum polo encontrado para os filtros selecionados.")
        return

    col1, col2 = st.columns([1.1, 1])
    with col1:
        resumo = resumo_por_tipo_decisao()
        if not resumo.empty:
            fig = px.bar(
                resumo,
                x="decisao_recomendada",
                y="polos",
                color="horizonte_recomendado",
                title="Polos por decisão recomendada e horizonte",
                text="polos",
            )
            fig.update_layout(xaxis_title="", yaxis_title="polos", height=430, xaxis_tickangle=-25)
            st.plotly_chart(fig, use_container_width=True)
            _fonte()
    with col2:
        ranking = f.head(10)[["municipio", "regiao", "score_territorial", "classe_prioridade_integrada", "decisao_recomendada", "horizonte_recomendado"]]
        st.markdown("**Top 10 polos por score territorial integrado**")
        st.dataframe(ranking, use_container_width=True, hide_index=True)

    st.markdown("### Matriz consolidada")
    cols = [
        "municipio", "regiao", "macrorregiao", "pop_aglomerada_raio", "municipios_no_raio",
        "tempo_hospital_resolutivo_min", "risco_sobreposicao", "score_territorial",
        "classe_prioridade_integrada", "decisao_recomendada", "horizonte_recomendado", "evidencia_resumida",
    ]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    st.download_button(
        "Baixar matriz integrada em CSV",
        f.to_csv(index=False).encode("utf-8-sig"),
        file_name="matriz_integrada_planejamento_territorial.csv",
        mime="text/csv",
        use_container_width=True,
        key="download_matriz_integrada_pt",
    )


def _aba_mapa_quadrantes(df: pd.DataFrame):
    st.subheader("Mapa e quadrantes de decisão territorial")
    st.write(
        "O mapa mostra polos candidatos. O quadrante ajuda a diferenciar implantação, fortalecimento, pactuação, qualificação de HPP e monitoramento."
    )
    f = _filtrar(df, "mapa_pt")
    if f.empty:
        st.warning("Nenhum registro para exibir.")
        return

    mapa = f.rename(columns={"lat": "latitude", "lon": "longitude"})
    st.map(mapa[["latitude", "longitude"]].dropna(), zoom=5)
    _fonte()

    fig = px.scatter(
        f,
        x="tempo_hospital_resolutivo_min",
        y="pop_aglomerada_raio",
        size="score_territorial",
        color="decisao_recomendada",
        hover_name="municipio",
        hover_data=["regiao", "classe_prioridade_integrada", "risco_sobreposicao", "horizonte_recomendado"],
        title="Quadrante: população agregada x tempo até hospital resolutivo",
    )
    fig.add_vline(x=120, line_dash="dash")
    fig.add_hline(y=110000, line_dash="dash")
    fig.update_layout(height=560, xaxis_title="Tempo até hospital resolutivo (min)", yaxis_title="População agregada no raio")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Leitura sugerida: alto tempo + alta população agregada exige estudo de arranjo regional; baixo tempo + hospitais próximos sugere pactuação e evitar duplicidade."
    )


def _aba_decisoes_polo(df: pd.DataFrame, raio_km: float):
    st.subheader("Decisão por polo/município")
    polos = df["municipio"].tolist()
    selecionado = st.selectbox("Selecione o polo ou município", polos, key="select_polo_planejamento_integrado")
    ctx = obter_contexto_polo(selecionado, raio_km=raio_km)
    r = ctx.get("polo", {})
    if not r:
        st.warning("Polo não encontrado.")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Score integrado", r.get("score_territorial", 0))
    with c2:
        metric_card("Prioridade", r.get("classe_prioridade_integrada", "-"))
    with c3:
        metric_card("Pop. agregada", f"{int(r.get('pop_aglomerada_raio', 0)):,}".replace(",", "."))
    with c4:
        metric_card("Tempo resolutivo", f"{int(r.get('tempo_hospital_resolutivo_min', 0))} min")

    st.markdown(
        f"""
        <div class="decision-card">
            <div class="decision-title">{r.get('decisao_recomendada', 'Decisão não informada')}</div>
            <div class="decision-line"><b>Horizonte:</b> {r.get('horizonte_recomendado', '-')}</div>
            <div class="decision-line"><b>Evidência:</b> {r.get('evidencia_resumida', '')}</div>
            <div class="decision-line"><b>Hospital resolutivo mais próximo:</b> {r.get('hospital_resolutivo_mais_proximo', '-')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["Municípios no raio", "Hospitais no entorno", "HPP no raio"])
    with tab1:
        st.dataframe(ctx["municipios"], use_container_width=True, hide_index=True)
    with tab2:
        st.dataframe(ctx["hospitais"], use_container_width=True, hide_index=True)
    with tab3:
        hpps = ctx["hpps"]
        if hpps.empty:
            st.info("Nenhum HPP identificado no raio simulado.")
        else:
            cols = [c for c in ["nome", "municipio", "regiao", "leitos_operacionais", "ocupacao", "essencialidade", "ociosidade", "recomendacao"] if c in hpps.columns]
            st.dataframe(hpps[cols], use_container_width=True, hide_index=True)

    nota = nota_tecnica_polo(selecionado, raio_km=raio_km)
    with st.expander("Nota técnica preliminar do polo"):
        st.markdown(nota)
        st.download_button(
            "Baixar nota técnica em Markdown",
            nota.encode("utf-8"),
            file_name=f"nota_tecnica_planejamento_{selecionado.lower().replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
            key="download_nota_polo_planejamento",
        )


def _aba_carteira(raio_km: float, raio_sobreposicao_km: float):
    st.subheader("Carteira territorial por tipo de decisão")
    cart = carteira_decisao_territorial(raio_km, raio_sobreposicao_km)
    if cart.empty:
        st.warning("Carteira vazia para os parâmetros selecionados.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        filtro_decisao = st.multiselect(
            "Decisão",
            sorted(cart["decisão recomendada"].dropna().unique()),
            placeholder="Selecione decisões",
            key="carteira_decisao_pt",
        )
    with c2:
        filtro_prioridade = st.multiselect(
            "Prioridade",
            sorted(cart["prioridade"].dropna().unique()),
            placeholder="Selecione prioridades",
            key="carteira_prioridade_pt",
        )
    with c3:
        filtro_horizonte = st.multiselect(
            "Horizonte",
            list(HORIZONTES.keys()),
            placeholder="Selecione horizontes",
            key="carteira_horizonte_pt",
        )

    f = cart.copy()
    if filtro_decisao:
        f = f[f["decisão recomendada"].isin(filtro_decisao)]
    if filtro_prioridade:
        f = f[f["prioridade"].isin(filtro_prioridade)]
    if filtro_horizonte:
        f = f[f["horizonte"].isin(filtro_horizonte)]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        metric_card("Projetos/decisões", len(f))
    with k2:
        metric_card("População beneficiada", f"{int(f['população beneficiada estimada'].sum()):,}".replace(",", ".") if not f.empty else 0)
    with k3:
        metric_card("Custo preliminar", f"R$ {float(f['custo preliminar estimado (R$ mi)'].sum()):,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".") if not f.empty else "R$ 0")
    with k4:
        metric_card("Horizontes", f["horizonte"].nunique() if not f.empty else 0)

    if not f.empty:
        fig = px.bar(
            f,
            x="polo/município",
            y="população beneficiada estimada",
            color="decisão recomendada",
            title="População beneficiada por decisão territorial",
        )
        fig.update_layout(height=460, xaxis_title="", yaxis_title="população", xaxis_tickangle=-35)
        st.plotly_chart(fig, use_container_width=True)
        _fonte()
        st.dataframe(f, use_container_width=True, hide_index=True)
        st.download_button(
            "Baixar carteira territorial em CSV",
            f.to_csv(index=False).encode("utf-8-sig"),
            file_name="carteira_territorial_decisoes.csv",
            mime="text/csv",
            use_container_width=True,
            key="download_carteira_territorial",
        )


def _aba_analises_detalhadas():
    st.subheader("Análises detalhadas")
    st.info(
        "As análises abaixo continuam disponíveis, mas agora ficam dentro do bloco Planejamento Territorial da Rede para reduzir repetição no menu."
    )
    escolha = st.radio(
        "Escolha a análise detalhada",
        list(DETALHES.keys()),
        horizontal=True,
        key="planejamento_detalhes_selector_v2",
    )
    try:
        DETALHES[escolha]()
    except Exception as exc:
        st.error(f"Erro ao carregar análise detalhada: {escolha}")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")


def _aba_metodologia():
    st.subheader("Metodologia de decisão territorial")
    st.markdown(
        """
        A análise integrada usa dados simulados para demonstrar uma lógica de planejamento territorial da rede hospitalar.

        **Critérios combinados:**
        - população municipal e população agregada no raio territorial;
        - quantidade de municípios próximos ao polo;
        - tempo estimado até hospital resolutivo;
        - presença de hospital resolutivo no polo;
        - presença de HPP e potencial de qualificação;
        - risco de sobreposição hospitalar;
        - crescimento populacional;
        - solicitações municipais de hospital;
        - decisão mais eficiente: construir, fortalecer, qualificar HPP, pactuar, transportar ou monitorar.

        **Horizontes usados:**
        - **Curto prazo:** 1 a 2 anos;
        - **Médio prazo:** 3 a 5 anos;
        - **Longo prazo:** 6 a 15 anos.

        **Fontes oficiais futuras:** IBGE, CNES, SIH/SUS, SIA/SUS, regulação estadual, produção hospitalar, custos, contratos, SIGTAP, malha viária e validação SES/MT.
        """
    )
    met = pd.DataFrame([
        {"critério": "População agregada", "uso": "dimensionar escala regional mínima", "fonte futura": "IBGE / projeções populacionais"},
        {"critério": "Tempo até hospital resolutivo", "uso": "classificar acessibilidade hospitalar", "fonte futura": "malha viária, georreferenciamento, CNES"},
        {"critério": "Oferta hospitalar", "uso": "identificar hospital resolutivo, HPP, UTI e leitos", "fonte futura": "CNES / validação SES"},
        {"critério": "Produção e ocupação", "uso": "avaliar ociosidade ou sobrecarga", "fonte futura": "SIH/SUS, SIA/SUS, produção estadual"},
        {"critério": "Solicitação municipal", "uso": "avaliar pedido de hospital próprio versus arranjo regional", "fonte futura": "processos administrativos, CIR/CIB, estudos municipais"},
        {"critério": "Custo preliminar", "uso": "comparar alternativas de investimento", "fonte futura": "orçamento SES, FNS, contratos, obras e equipamentos"},
    ])
    st.dataframe(met, use_container_width=True, hide_index=True)


def render():
    hero(
        "Planejamento Territorial da Rede Hospitalar 2.0",
        "Síntese integrada para decidir onde construir, fortalecer, qualificar HPP, pactuar referência, evitar duplicidade ou monitorar crescimento.",
    )
    data_notice()

    with st.expander("Parâmetros territoriais da análise", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            raio_km = st.slider(
                "Raio territorial para população agregada",
                min_value=80,
                max_value=220,
                value=140,
                step=10,
                key="pt_integrado_raio_pop",
            )
        with c2:
            raio_sobreposicao = st.slider(
                "Raio para risco de sobreposição hospitalar",
                min_value=50,
                max_value=140,
                value=90,
                step=10,
                key="pt_integrado_raio_sobreposicao",
            )
        st.caption("Parâmetros demonstrativos. Na versão com dados reais, usar malha viária, tempos reais de deslocamento e pactuação regional.")

    try:
        df = planejamento_integrado_df(raio_km=raio_km, raio_sobreposicao_km=raio_sobreposicao)
    except Exception as exc:
        st.error("Erro ao preparar a matriz integrada de planejamento territorial.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        return

    abas = st.tabs([
        "Síntese integrada",
        "Mapa e quadrantes",
        "Decisão por polo",
        "Carteira territorial",
        "Análises detalhadas",
        "Metodologia",
    ])
    with abas[0]:
        _aba_sintese(df)
    with abas[1]:
        _aba_mapa_quadrantes(df)
    with abas[2]:
        _aba_decisoes_polo(df, raio_km)
    with abas[3]:
        _aba_carteira(raio_km, raio_sobreposicao)
    with abas[4]:
        _aba_analises_detalhadas()
    with abas[5]:
        _aba_metodologia()
