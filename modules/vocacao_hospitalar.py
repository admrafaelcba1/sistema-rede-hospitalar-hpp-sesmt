import streamlit as st
import plotly.express as px
from ui.layout import hero
from services.storage import load_table


def render():
    hero("Vocação e Hierarquização Hospitalar", "Comparação entre vocação atual e proposta para evitar duplicidade de investimentos e fortalecer a regionalização.")
    df = load_table("hospitais")
    c1, c2 = st.columns([1, 1])
    with c1:
        papel = st.multiselect("Papel na rede", sorted(df["papel_rede"].unique()))
    with c2:
        regiao = st.multiselect("Região", sorted(df["regiao"].unique()))
    f = df.copy()
    if papel:
        f = f[f["papel_rede"].isin(papel)]
    if regiao:
        f = f[f["regiao"].isin(regiao)]

    st.subheader("Mapa conceitual de vocação")
    for _, row in f.iterrows():
        st.markdown(
            f"""
            <div class="section-card">
                <strong>{row['nome']}</strong> — {row['municipio']} / {row['regiao']}<br>
                <span class="badge">Atual: {row['vocacao_atual']}</span>
                <span class="badge badge-green">Proposta: {row['vocacao_proposta']}</span>
                <span class="badge badge-yellow">{row['papel_rede']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    papel_df = f.groupby("papel_rede", as_index=False).agg(hospitais=("nome", "count"), populacao=("populacao_referencia", "sum"))
    fig = px.treemap(papel_df, path=["papel_rede"], values="populacao", color="hospitais", title="Hierarquização por população de referência")
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Tabela comparativa")
    st.dataframe(f[["nome", "municipio", "regiao", "vocacao_atual", "vocacao_proposta", "papel_rede", "capacidade_expansao", "situacao"]], use_container_width=True, hide_index=True)
