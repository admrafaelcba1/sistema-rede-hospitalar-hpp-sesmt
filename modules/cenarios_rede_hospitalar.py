import plotly.express as px
import streamlit as st

from services.rede_hospitalar_dados import cenarios_df
from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def render():
    hero("Cenários da Rede Hospitalar", "Visões para situação atual 2026, curto prazo 2028 e horizonte de 15 anos/2041.")
    data_notice()
    df = cenarios_df()
    cenario = st.radio("Cenário", ["2026", "2028", "2041"], horizontal=True)
    f = df[df["cenario"] == cenario]

    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("População ref.", f"{int(f['populacao_referencia'].sum()):,}".replace(",", "."))
    with c2: metric_card("Demanda estimada", f"{int(f['demanda_estimada'].sum()):,}".replace(",", "."))
    with c3: metric_card("Pressão média", f"{round(f['pressao_leitos_%'].mean(), 1)}%")
    with c4: metric_card("Novo arranjo", int((f["novo_arranjo"] == "sim").sum()), "unidades")

    fig = px.bar(f.sort_values("pressao_leitos_%", ascending=False).head(14), x="pressao_leitos_%", y="hospital", color="necessidade_expansao", orientation="h", title=f"Pressão sobre leitos — cenário {cenario}")
    fig.update_layout(yaxis={"categoryorder":"total ascending"}, height=560)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Hospitais que devem ampliar papel regional")
    ampliar = f[f["ampliar_papel_regional"] == "sim"]
    if ampliar.empty:
        st.success("Nenhum hospital marcado para ampliação de papel neste cenário simulado.")
    else:
        st.dataframe(ampliar[["hospital","regiao","populacao_referencia","demanda_estimada","pressao_leitos_%","necessidade_expansao"]], use_container_width=True, hide_index=True)

    st.subheader("Hospitais/HPP que podem ser reestruturados")
    reest = f[f["reestruturar"] == "sim"]
    st.dataframe(reest[["hospital","regiao","pressao_leitos_%","necessidade_expansao","novo_arranjo"]], use_container_width=True, hide_index=True)

    st.subheader("Leitura executiva")
    if cenario == "2026":
        alert("2026 deve servir como linha de base: validar CNES, leitos operacionais, produção, regulação e acessibilidade real.")
    elif cenario == "2028":
        alert("2028 deve priorizar fortalecimento de hospitais regionais sobrecarregados, UTI, portas de urgência e definição do papel dos HPP.")
    else:
        alert("No horizonte de 15 anos, o foco deve ser reorganizar a rede por polos resolutivos, evitando duplicidade em municípios próximos e garantindo acesso em territórios isolados.")
