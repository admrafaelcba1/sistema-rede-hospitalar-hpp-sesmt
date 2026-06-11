import streamlit as st
import plotly.express as px
from ui.layout import hero
from ui.cards import alert
from services.storage import load_table, EQUIPAMENTOS_TIPOS, REGIOES


def render():
    hero("Equipamentos Estratégicos e Diagnóstico por Imagem", "Cadastro de equipamentos, status operacional, vida útil e alertas de concentração ou ausência regional.")
    df = load_table("equipamentos")
    tipo = st.multiselect("Equipamento", sorted(EQUIPAMENTOS_TIPOS))
    regiao = st.multiselect("Região", [r[0] for r in REGIOES])
    f = df.copy()
    if tipo:
        f = f[f["equipamento"].isin(tipo)]
    if regiao:
        f = f[f["regiao"].isin(regiao)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Equipamentos cadastrados", int(f["quantidade"].sum()) if not f.empty else 0)
    c2.metric("Tipos presentes", f["equipamento"].nunique())
    c3.metric("Substituição necessária", int((f["necessidade_substituicao"] == "sim").sum()) if not f.empty else 0)
    c4.metric("Vida útil média", round(f["vida_util_estimada"].mean(), 1) if not f.empty else 0)

    st.subheader("Alertas automáticos")
    regs = [r[0] for r in REGIOES]
    for eq in ["tomógrafo", "ressonância magnética"]:
        presentes = df[df["equipamento"] == eq]["regiao"].unique().tolist()
        ausentes = [r for r in regs if r not in presentes]
        if ausentes:
            alert(f"⚠️ {len(ausentes)} regiões sem {eq}: {', '.join(ausentes[:5])}{'...' if len(ausentes)>5 else ''}.")
    crit = df[df["necessidade_substituicao"] == "sim"]
    if not crit.empty:
        alert(f"🔴 {len(crit)} equipamento(s) com vida útil crítica ou substituição necessária.")

    eq_reg = df.groupby(["regiao", "equipamento"], as_index=False)["quantidade"].sum()
    fig = px.bar(eq_reg, x="regiao", y="quantidade", color="equipamento", title="Distribuição de equipamentos por região")
    fig.update_layout(height=470, xaxis_tickangle=-35, margin=dict(l=10, r=10, t=55, b=90))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Cadastro/listagem")
    st.dataframe(f.sort_values(["regiao", "equipamento"]), use_container_width=True, hide_index=True)
