import plotly.express as px
import streamlit as st

from services.rede_hospitalar_dados import matriz_decisao_hpp
from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def render():
    hero("Matriz de Decisão dos HPP", "Pontuação preliminar dos HPP considerando isolamento, distância, produção real, estrutura mínima, segurança assistencial, custo/benefício e alternativa regional.")
    data_notice()
    df = matriz_decisao_hpp()
    classe = st.multiselect("Classificação", sorted(df["classificacao_matriz"].unique()))
    f = df[df["classificacao_matriz"].isin(classe)] if classe else df

    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("HPP avaliados", len(f))
    with c2: metric_card("Pontuação média", round(f["pontuacao"].mean(), 1))
    with c3: metric_card("Essencial/estratégico", int(f["classificacao_matriz"].isin(["essencial", "estratégico"]).sum()))
    with c4: metric_card("Visita/reavaliação", int(f["classificacao_matriz"].str.contains("visita|descontinuidade|ocioso|converter", case=False, na=False).sum()))

    fig = px.bar(f.sort_values("pontuacao"), x="pontuacao", y="nome", color="classificacao_matriz", orientation="h", title="Pontuação e classificação preliminar dos HPP")
    fig.update_layout(yaxis={"categoryorder":"total ascending"}, height=520)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(f[["nome","municipio","regiao","distancia_resolutivo_min","ocupacao","producao_anual","custo_mensal","essencialidade","ociosidade","confiabilidade","pontuacao","classificacao_matriz","recomendacao"]], use_container_width=True, hide_index=True)

    st.subheader("Encaminhamentos sugeridos")
    for _, r in f.iterrows():
        if r["classificacao_matriz"] in ["essencial", "estratégico"]:
            alert(f"🟢 {r['nome']}: manter/fortalecer papel territorial. Classificação: {r['classificacao_matriz']}.", level="ok")
        elif "visita" in r["classificacao_matriz"]:
            alert(f"🟠 {r['nome']}: dados inconclusivos. Priorizar visita técnica/amostragem antes de decisão.")
        else:
            alert(f"🟡 {r['nome']}: {r['classificacao_matriz']}. Recomendação preliminar: {r['recomendacao']}.")
