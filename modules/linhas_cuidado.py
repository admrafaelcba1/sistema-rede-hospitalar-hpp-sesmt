import streamlit as st
from ui.layout import hero
from services.storage import load_table


def render():
    hero("Linhas de Cuidado Prioritárias", "Situação atual, serviços existentes, gargalos, indicadores e investimentos necessários por linha de cuidado.")
    df = load_table("linhas_cuidado")
    prioridade = st.multiselect("Prioridade", sorted(df["prioridade"].unique()))
    f = df.copy()
    if prioridade:
        f = f[f["prioridade"].isin(prioridade)]

    for _, row in f.iterrows():
        with st.expander(f"{row['linha'].title()} — prioridade {row['prioridade']}", expanded=row["prioridade"] == "alta"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Situação atual**")
                st.write(row["situacao_atual"])
                st.markdown("**Serviços existentes**")
                st.write(row["servicos_existentes"])
                st.markdown("**Principais vazios**")
                st.write(row["principais_vazios"])
            with c2:
                st.markdown("**Gargalos**")
                st.write(row["gargalos"])
                st.markdown("**Indicadores sugeridos**")
                st.write(row["indicadores_sugeridos"])
                st.markdown("**Investimentos necessários**")
                st.write(row["investimentos_necessarios"])

    st.subheader("Tabela consolidada")
    st.dataframe(f, use_container_width=True, hide_index=True)
