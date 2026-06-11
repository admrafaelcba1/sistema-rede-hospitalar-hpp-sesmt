import plotly.express as px
import streamlit as st

from services.rede_hospitalar_dados import hospitais_df, acessibilidade_municipios, pares_sobreposicao
from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def render():
    hero("Mapa Hospitalar e Acessibilidade", "Hospitais georreferenciados, tempo simulado dos municípios até hospital resolutivo e sinais de vazios/sobreposição.")
    data_notice()

    h = hospitais_df()
    a = acessibilidade_municipios()
    modo = st.radio("Camada do mapa", ["Hospitais", "Municípios por acessibilidade"], horizontal=True)
    if modo == "Hospitais":
        fig = px.scatter_mapbox(
            h, lat="lat", lon="lon", size="pop_ref", color="tipo", hover_name="nome",
            hover_data=["municipio","regiao","leitos_totais","uti_total","ocupacao","situacao"],
            zoom=4.3, height=620, title="Hospitais mapeados — tamanho por população de referência"
        )
    else:
        fig = px.scatter_mapbox(
            a, lat="lat", lon="lon", size="populacao", color="acessibilidade", hover_name="municipio",
            hover_data=["regiao","hospital_mais_proximo","distancia_km","tempo_min"],
            zoom=4.3, height=620, title="Municípios classificados por tempo estimado até hospital resolutivo"
        )
    fig.update_layout(mapbox_style="open-street-map", margin={"r":0,"t":45,"l":0,"b":0})
    st.plotly_chart(fig, use_container_width=True)

    k1, k2, k3, k4 = st.columns(4)
    with k1: metric_card("Adequada", int((a["acessibilidade"] == "adequada").sum()), "até 60 min")
    with k2: metric_card("Atenção", int((a["acessibilidade"] == "atenção").sum()), "1 a 2h")
    with k3: metric_card("Difícil", int((a["acessibilidade"] == "difícil").sum()), "2 a 4h")
    with k4: metric_card("Crítica", int((a["acessibilidade"] == "crítica").sum()), "> 4h")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Municípios com pior acesso")
        st.dataframe(a[["municipio","regiao","populacao","hospital_mais_proximo","distancia_km","tempo_min","acessibilidade"]].head(15), use_container_width=True, hide_index=True)
    with c2:
        st.subheader("Municípios/hospitais próximos: possível compartilhamento")
        pares = pares_sobreposicao(90)
        st.dataframe(pares, use_container_width=True, hide_index=True)

    st.subheader("Leitura automática")
    for _, r in a[a["tempo_min"] > 120].head(6).iterrows():
        alert(f"🔴 Vazio/acesso difícil: {r['municipio']} depende de {r['hospital_mais_proximo']} com tempo estimado de {int(r['tempo_min'])} min.")
    for _, r in pares_sobreposicao(90).head(4).iterrows():
        alert(f"🔁 Possível sobreposição: {r['hospital_a']} e {r['hospital_b']} estão a {r['distancia_km']} km. Avaliar vocação complementar antes de investir em duplicidade.")
