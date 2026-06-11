import streamlit as st
import pandas as pd
import plotly.express as px
from ui.layout import hero
from ui.cards import alert
from services.indicadores import matriz_priorizacao, fmt_money
from services.storage import load_table


def _impacto_por_intervencao(intervencao: str) -> float:
    return {
        "Ampliar 10 leitos de UTI adulto": 7.5,
        "Implantar hemodinâmica regional": 10.0,
        "Implantar tomógrafo regional": 5.0,
        "Implantar ressonância magnética": 4.5,
        "Fortalecer oncologia/quimioterapia": 9.0,
        "Estruturar linha de cuidado do AVC": 8.0,
        "Criar serviço regional de reabilitação": 4.0,
        "Fortalecer retaguarda de saúde mental": 5.5,
    }.get(intervencao, 3.0)


def _custo_por_intervencao(intervencao: str) -> float:
    return {
        "Ampliar 10 leitos de UTI adulto": 6_200_000,
        "Implantar hemodinâmica regional": 8_500_000,
        "Implantar tomógrafo regional": 3_200_000,
        "Implantar ressonância magnética": 5_800_000,
        "Fortalecer oncologia/quimioterapia": 18_000_000,
        "Estruturar linha de cuidado do AVC": 9_500_000,
        "Criar serviço regional de reabilitação": 4_200_000,
        "Fortalecer retaguarda de saúde mental": 3_800_000,
    }.get(intervencao, 2_000_000)


def render():
    hero(
        "Simulador de Cenários",
        "Simule intervenções regionais e veja o efeito esperado sobre o ranking de prioridade assistencial.",
    )
    base = matriz_priorizacao()
    regioes = base["regiao"].tolist()
    intervencoes = [
        "Ampliar 10 leitos de UTI adulto",
        "Implantar hemodinâmica regional",
        "Implantar tomógrafo regional",
        "Implantar ressonância magnética",
        "Fortalecer oncologia/quimioterapia",
        "Estruturar linha de cuidado do AVC",
        "Criar serviço regional de reabilitação",
        "Fortalecer retaguarda de saúde mental",
    ]

    c1, c2 = st.columns([1, 1])
    with c1:
        regiao = st.selectbox("Região para simulação", regioes)
    with c2:
        escolhidas = st.multiselect("Intervenções simuladas", intervencoes, default=["Ampliar 10 leitos de UTI adulto", "Implantar tomógrafo regional"])

    reducao = sum(_impacto_por_intervencao(x) for x in escolhidas)
    custo = sum(_custo_por_intervencao(x) for x in escolhidas)

    sim = base.copy()
    sim["score_pos_cenario"] = sim["score_prioridade"]
    sim.loc[sim["regiao"] == regiao, "score_pos_cenario"] = (sim.loc[sim["regiao"] == regiao, "score_prioridade"] - reducao).clip(lower=0)
    sim["reducao_score"] = (sim["score_prioridade"] - sim["score_pos_cenario"]).round(1)
    sim = sim.sort_values("score_pos_cenario", ascending=False)

    antes = float(base[base["regiao"] == regiao]["score_prioridade"].iloc[0])
    depois = float(sim[sim["regiao"] == regiao]["score_pos_cenario"].iloc[0])
    pos_antes = int(base.reset_index(drop=True).index[base.reset_index(drop=True)["regiao"] == regiao][0] + 1)
    pos_depois = int(sim.reset_index(drop=True).index[sim.reset_index(drop=True)["regiao"] == regiao][0] + 1)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Score antes", antes)
    c2.metric("Score após cenário", round(depois, 1), delta=round(depois - antes, 1))
    c3.metric("Posição no ranking", f"{pos_antes}ª → {pos_depois}ª")
    c4.metric("Custo estimado", fmt_money(custo))

    alert("📌 O simulador é deliberadamente simples nesta fase. Depois, ele pode usar produção real, fila, leitos CNES, custos unitários, tempo de deslocamento e impacto sanitário estimado.", "ok")

    comp = pd.DataFrame({
        "situação": ["Antes", "Após cenário"],
        "score": [antes, depois],
    })
    fig = px.bar(comp, x="situação", y="score", text="score", title=f"Efeito simulado em {regiao}")
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Ranking pós-cenário")
    st.dataframe(
        sim[["regiao", "populacao", "score_prioridade", "score_pos_cenario", "reducao_score", "classe_prioridade", "leitos_por_100k", "servicos_ausentes"]],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Intervenções escolhidas")
    if escolhidas:
        tabela = pd.DataFrame({
            "intervenção": escolhidas,
            "redução estimada de score": [_impacto_por_intervencao(x) for x in escolhidas],
            "custo estimado": [fmt_money(_custo_por_intervencao(x)) for x in escolhidas],
        })
        st.dataframe(tabela, use_container_width=True, hide_index=True)
    else:
        st.info("Selecione pelo menos uma intervenção para simular impacto.")
