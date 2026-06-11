import streamlit as st
import plotly.express as px

from services.rede_hospitalar_dados import area_influencia_df, hospitais_df
from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def render():
    hero("Área de Influência Hospitalar", "Municípios referenciados, população coberta, distância média/máxima e vazios na área de cada hospital.")
    data_notice()
    df = area_influencia_df()
    hospitais = ["Todos"] + sorted(df["hospital"].unique())
    escolhido = st.selectbox("Hospital", hospitais)
    f = df if escolhido == "Todos" else df[df["hospital"] == escolhido]

    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("Hospitais", f["hospital"].nunique())
    with c2: metric_card("Pop. coberta", f"{int(f['populacao_coberta'].sum()):,}".replace(",", "."))
    with c3: metric_card("Distância média", f"{round(f['distancia_media_min'].mean(),0)} min" if not f.empty else "0")
    with c4: metric_card("Distância máxima", f"{int(f['distancia_maxima_min'].max())} min" if not f.empty else "0")

    st.dataframe(f, use_container_width=True, hide_index=True)

    if escolhido != "Todos" and not f.empty:
        r = f.iloc[0]
        st.subheader("Síntese da área de influência")
        alert(f"🏥 {r['hospital']} cobre população estimada de {int(r['populacao_coberta']):,}, distância média de {int(r['distancia_media_min'])} min e máxima de {int(r['distancia_maxima_min'])} min.".replace(",", "."))
        st.markdown(f"**Serviços ofertados:** {r['servicos']}")
        st.markdown(f"**Situação:** {r['situacao_area']}")
        st.markdown(f"**Vazios:** {r['vazios']}")
    else:
        fig = px.bar(f.sort_values("populacao_coberta", ascending=False), x="populacao_coberta", y="hospital", color="situacao_area", orientation="h", title="População coberta por área de influência")
        fig.update_layout(yaxis={"categoryorder":"total ascending"}, height=560)
        st.plotly_chart(fig, use_container_width=True)
