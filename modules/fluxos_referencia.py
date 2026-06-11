import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from ui.layout import hero
from services.storage import load_table
from services.indicadores import fmt_int


def render():
    hero(
        "Fluxos e Dependência Regional",
        "Mapa conceitual de dependência para serviços estratégicos e deslocamentos simulados entre regiões e polos.",
    )
    df = load_table("fluxos_referencia")

    servicos = st.multiselect("Serviços", sorted(df["servico"].unique()), default=["oncologia", "radioterapia", "neurocirurgia"])
    dep = st.multiselect("Dependência", sorted(df["dependencia"].unique()))
    f = df.copy()
    if servicos:
        f = f[f["servico"].isin(servicos)]
    if dep:
        f = f[f["dependencia"].isin(dep)]

    c1, c2, c3 = st.columns(3)
    c1.metric("Fluxos simulados", len(f))
    c2.metric("Regiões dependentes", f["origem"].nunique())
    c3.metric("Deslocamento médio", f"{int(f['deslocamento_km'].mean()) if not f.empty else 0} km")

    st.subheader("Diagrama de dependência assistencial")
    if not f.empty:
        labels = sorted(set(f["origem"].tolist() + f["destino"].tolist()))
        idx = {label: i for i, label in enumerate(labels)}
        sankey = go.Figure(
            data=[go.Sankey(
                node=dict(label=labels, pad=18, thickness=18),
                link=dict(
                    source=[idx[x] for x in f["origem"]],
                    target=[idx[x] for x in f["destino"]],
                    value=[max(1, int(x / 100)) for x in f["deslocamento_km"]],
                    customdata=f["servico"],
                    hovertemplate="%{source.label} → %{target.label}<br>Serviço: %{customdata}<br>Peso: %{value}<extra></extra>",
                ),
            )]
        )
        sankey.update_layout(height=520, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(sankey, use_container_width=True)

    st.subheader("Ranking de deslocamento simulado")
    resumo = f.groupby("origem", as_index=False).agg(
        fluxos=("servico", "count"),
        deslocamento_medio_km=("deslocamento_km", "mean"),
        maior_deslocamento_km=("deslocamento_km", "max"),
    )
    if not resumo.empty:
        resumo["deslocamento_medio_km"] = resumo["deslocamento_medio_km"].round(0).astype(int)
        fig = px.bar(resumo.sort_values("maior_deslocamento_km", ascending=False), x="origem", y="maior_deslocamento_km", text="maior_deslocamento_km", title="Maior deslocamento simulado por região")
        fig.update_layout(height=420, xaxis_tickangle=-35, margin=dict(l=10, r=10, t=55, b=90))
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(f.sort_values(["dependencia", "deslocamento_km"], ascending=[True, False]), use_container_width=True, hide_index=True)
