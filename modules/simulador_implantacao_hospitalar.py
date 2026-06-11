from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.layout import hero, data_notice
from services.simulador_rede import (
    carteira_opcoes_territoriais,
    carteira_recomendada_top,
    simular_polo,
    ESTRATEGIAS,
)


def _metric(label, value, help_text=None):
    st.metric(label, value, help=help_text)


def _format_moeda_mi(valor):
    try:
        return f"R$ {float(valor):,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "-"


def _texto_minuta(row: dict) -> str:
    return f"""
### Minuta técnica preliminar — {row.get('polo', '-')}

**Encaminhamento sugerido:** {row.get('encaminhamento_sugerido', '-')}

**Estratégia avaliada:** {row.get('estrategia', '-')}

**Justificativa territorial:** o polo de **{row.get('polo', '-')}** concentra uma população aglomerada estimada de **{int(row.get('populacao_aglomerada_2026', 0)):,} habitantes em 2026**, com projeção simulada de **{int(row.get('populacao_estimada_2041', 0)):,} habitantes em 2041**, considerando os municípios no raio territorial de análise. O tempo atual simulado até hospital resolutivo é de **{int(row.get('tempo_atual_min', 0))} minutos**, classificado como **{row.get('classe_acesso_atual', '-')}**.

**Impacto esperado:** a intervenção reduziria o tempo de acesso estimado para **{int(row.get('tempo_pos_intervencao_min', 0))} minutos**, beneficiando diretamente cerca de **{int(row.get('populacao_com_ganho_de_acesso', 0)):,} habitantes**. O custo preliminar estimado é de **{_format_moeda_mi(row.get('custo_estimado_milhoes', 0))}**, com custo aproximado de **R$ {float(row.get('custo_estimado_por_habitante_beneficiado', 0)):,.2f} por habitante beneficiado**.

**Próximo passo recomendado:** abrir estudo de viabilidade com dados oficiais de CNES, produção hospitalar, regulação, fluxo de pacientes, capacidade instalada real, custos, obras em andamento e validação regional SES/CIR/CIB.
""".replace(",", ".")


def render():
    hero(
        "Simulador de Implantação e Reorganização Hospitalar",
        "Compara alternativas territoriais para novo hospital, fortalecimento de unidade existente, qualificação de HPP ou rede de estabilização e transporte.",
    )
    data_notice()

    try:
        carteira = carteira_opcoes_territoriais()
    except Exception as exc:
        st.error("Não foi possível carregar o simulador territorial.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        return

    if carteira.empty:
        st.warning("Não há opções territoriais calculadas para o simulador.")
        return

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        _metric("Opções avaliadas", len(carteira))
    with col2:
        _metric("Polos candidatos", carteira["polo"].nunique())
    with col3:
        _metric("Prioridade alta/crítica", int(carteira[carteira["prioridade"].isin(["alta", "crítica"])].shape[0]))
    with col4:
        pop = int(carteira_recomendada_top()["populacao_com_ganho_de_acesso"].sum())
        _metric("População com ganho potencial", f"{pop:,}".replace(",", "."))

    st.divider()

    tab1, tab2, tab3, tab4 = st.tabs([
        "Carteira territorial",
        "Simular por polo",
        "Comparar horizontes",
        "Minuta para decisão",
    ])

    with tab1:
        st.subheader("Carteira territorial preliminar")
        st.caption("Ranking das opções de reorganização, considerando população aglomerada, tempo de acesso, crescimento, estrutura existente, custo e ganho estimado.")

        c1, c2, c3 = st.columns(3)
        with c1:
            macros = ["Todas"] + sorted(carteira["macrorregiao"].dropna().unique().tolist())
            macro = st.selectbox("Macrorregião", macros, key="sim_macro")
        with c2:
            prioridades = ["Todas"] + ["crítica", "alta", "moderada", "baixa"]
            prioridade = st.selectbox("Prioridade", prioridades, key="sim_prioridade")
        with c3:
            estrategias = ["Todas"] + list(ESTRATEGIAS.keys())
            estrategia = st.selectbox("Estratégia", estrategias, key="sim_estrategia")

        df = carteira.copy()
        if macro != "Todas":
            df = df[df["macrorregiao"] == macro]
        if prioridade != "Todas":
            df = df[df["prioridade"] == prioridade]
        if estrategia != "Todas":
            df = df[df["estrategia"] == estrategia]

        mostrar = df[[
            "polo", "regiao", "macrorregiao", "estrategia", "prioridade",
            "populacao_aglomerada_2026", "populacao_estimada_2041",
            "tempo_atual_min", "tempo_pos_intervencao_min", "reducao_tempo_min",
            "custo_estimado_milhoes", "populacao_com_ganho_de_acesso",
            "custo_estimado_por_habitante_beneficiado", "score_decisao", "encaminhamento_sugerido",
        ]]
        st.dataframe(mostrar, use_container_width=True, hide_index=True)

        csv = mostrar.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Baixar carteira territorial em CSV",
            data=csv,
            file_name="carteira_territorial_hospitalar_simulada.csv",
            mime="text/csv",
        )

        top = carteira_recomendada_top().copy()
        if not top.empty:
            st.markdown("#### Top recomendações por polo")
            chart = top.set_index("polo")[["score_decisao"]]
            st.bar_chart(chart)

    with tab2:
        st.subheader("Simulação individual por polo")
        colp, cole = st.columns([1, 1])
        with colp:
            polo = st.selectbox("Polo candidato", sorted(carteira["polo"].unique().tolist()), key="sim_polo")
        opcoes_polo = carteira[carteira["polo"] == polo]["estrategia"].unique().tolist()
        with cole:
            estrategia_polo = st.selectbox("Intervenção", opcoes_polo, key="sim_intervencao")

        resultado = simular_polo(polo, estrategia_polo)
        if not resultado:
            st.warning("Essa combinação não possui simulação disponível.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                _metric("Tempo atual", f"{int(resultado['tempo_atual_min'])} min", resultado["classe_acesso_atual"])
            with c2:
                _metric("Tempo pós-intervenção", f"{int(resultado['tempo_pos_intervencao_min'])} min", resultado["classe_acesso_pos"])
            with c3:
                _metric("Custo estimado", _format_moeda_mi(resultado["custo_estimado_milhoes"]))
            with c4:
                _metric("Score de decisão", resultado["score_decisao"])

            st.markdown("#### Leitura técnica")
            st.write(resultado["descricao_intervencao"])
            st.success(resultado["encaminhamento_sugerido"])

            municipios = resultado.get("municipios_cobertos")
            if isinstance(municipios, pd.DataFrame) and not municipios.empty:
                st.markdown("#### Municípios no raio territorial simulado")
                st.dataframe(municipios, use_container_width=True, hide_index=True)

    with tab3:
        st.subheader("Comparação de pressão populacional por horizonte")
        top = carteira_recomendada_top(15)
        if top.empty:
            st.warning("Sem carteira recomendada para comparação.")
        else:
            horizonte = top[["polo", "populacao_aglomerada_2026", "populacao_estimada_2028", "populacao_estimada_2041"]].set_index("polo")
            st.bar_chart(horizonte)
            st.caption("A comparação é simulada e serve para demonstrar a lógica de planejamento 2026, 2028 e 2041.")
            st.dataframe(top[[
                "polo", "estrategia", "prioridade", "populacao_aglomerada_2026", "populacao_estimada_2028",
                "populacao_estimada_2041", "tempo_atual_min", "tempo_pos_intervencao_min", "custo_estimado_milhoes",
            ]], use_container_width=True, hide_index=True)

    with tab4:
        st.subheader("Minuta de encaminhamento para decisão")
        top = carteira_recomendada_top()
        if top.empty:
            st.warning("Nenhuma recomendação disponível para minuta.")
        else:
            escolha = st.selectbox(
                "Selecione uma recomendação",
                [f"{r.polo} — {r.estrategia}" for r in top.itertuples()],
                key="sim_minuta_escolha",
            )
            polo_sel, estrategia_sel = escolha.split(" — ", 1)
            row = top[(top["polo"] == polo_sel) & (top["estrategia"] == estrategia_sel)].iloc[0].to_dict()
            texto = _texto_minuta(row)
            st.markdown(texto)
            st.download_button(
                "Baixar minuta em Markdown",
                data=texto.encode("utf-8"),
                file_name=f"minuta_decisao_{polo_sel.lower().replace(' ', '_')}.md",
                mime="text/markdown",
            )
