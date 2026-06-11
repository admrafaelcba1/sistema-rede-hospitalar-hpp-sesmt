from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.inventario_hospitalar import (
    FONTE_SIMULADA,
    ficha_markdown,
    ficha_tecnica_hospital,
    indicadores_inventario_df,
    inventario_expandido_df,
)
from ui.layout import hero, data_notice

try:
    from ui.cards import metric_card, alert
except Exception:
    def metric_card(label, value, help_text=None):
        st.metric(label, value, help=help_text)

    def alert(text, level="warn"):
        if level == "ok":
            st.success(text)
        elif level == "error":
            st.error(text)
        else:
            st.warning(text)


COLUNAS_BASE = [
    "nome",
    "cnes",
    "municipio",
    "regiao",
    "macrorregiao",
    "tipo",
    "gestao",
    "papel_rede",
    "perfil",
    "vocacao_atual",
    "vocacao_proposta",
    "leitos_totais",
    "uti_total",
    "pop_ref",
    "producao_anual",
    "ocupacao",
    "risco_qualidade_eficiencia",
    "situacao",
    "recomendacao_cadastro_mae",
]

COLUNAS_COMPLETAS = [
    "nome",
    "cnes",
    "municipio",
    "regiao",
    "macrorregiao",
    "endereco",
    "lat",
    "lon",
    "tipo",
    "gestao",
    "papel_rede",
    "perfil",
    "vocacao_atual",
    "vocacao_proposta",
    "leitos_clinicos",
    "leitos_cirurgicos",
    "uti_adulto",
    "uti_pediatrica",
    "uti_neonatal",
    "centro_cirurgico",
    "maternidade",
    "urgencia",
    "pop_ref",
    "municipios_ref",
    "producao_anual",
    "internacoes_estimadas",
    "ocupacao",
    "tempo_medio_permanencia_dias",
    "giro_leitos_ano",
    "leitos_por_10mil_pop_ref",
    "uti_por_100mil_pop_ref",
    "trabalhadores_estimados",
    "medicos_estimados",
    "enfermagem_estimado",
    "taxa_mortalidade_hospitalar_%",
    "taxa_infeccao_assistencial_%",
    "custo_anual_estimado_mi",
    "receita_anual_estimada_mi",
    "gap_financiamento_mi",
    "equipamentos_existentes_simulados",
    "equipamentos_necessarios_preliminares",
    "capacidade_indice",
    "expansao",
    "situacao",
]


def _download_csv(df: pd.DataFrame, nome: str, label: str):
    st.download_button(
        label,
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=nome,
        mime="text/csv",
    )


def _filtrar(df: pd.DataFrame) -> pd.DataFrame:
    c1, c2, c3, c4 = st.columns(4)
    regiao = c1.multiselect("Região", sorted(df["regiao"].dropna().unique()), key="inv_regiao")
    tipo = c2.multiselect("Tipo", sorted(df["tipo"].dropna().unique()), key="inv_tipo")
    situacao = c3.multiselect("Situação", sorted(df["situacao"].dropna().unique()), key="inv_situacao")
    papel = c4.multiselect("Papel preliminar", sorted(df["papel_rede"].dropna().unique()), key="inv_papel")

    busca = st.text_input(
        "Buscar por hospital, município, vocação, perfil, serviço ou recomendação",
        key="inv_busca",
        placeholder="Ex.: trauma, oncologia, Cuiabá, HPP, hemodinâmica...",
    )

    f = df.copy()
    if regiao:
        f = f[f["regiao"].isin(regiao)]
    if tipo:
        f = f[f["tipo"].isin(tipo)]
    if situacao:
        f = f[f["situacao"].isin(situacao)]
    if papel:
        f = f[f["papel_rede"].isin(papel)]
    if busca:
        termo = busca.lower().strip()
        campos = [
            "nome",
            "municipio",
            "perfil",
            "vocacao_atual",
            "vocacao_proposta",
            "servicos_ofertados",
            "equipamentos_existentes_simulados",
            "equipamentos_necessarios_preliminares",
            "recomendacao_cadastro_mae",
        ]
        mascara = pd.Series(False, index=f.index)
        for campo in campos:
            if campo in f.columns:
                mascara = mascara | f[campo].astype(str).str.lower().str.contains(termo, na=False)
        f = f[mascara]
    return f


def _cards_inventario(df: pd.DataFrame):
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Hospitais filtrados", len(df))
    with c2:
        metric_card("Leitos totais", f"{int(df['leitos_totais'].sum()):,}".replace(",", "."))
    with c3:
        metric_card("UTI total", f"{int(df['uti_total'].sum()):,}".replace(",", "."))
    with c4:
        metric_card("Pop. referência", f"{int(df['pop_ref'].sum()):,}".replace(",", "."))
    with c5:
        criticos = int(df["situacao"].isin(["sobrecarregado", "crítico"]).sum())
        metric_card("Sobrecarga/crítico", criticos)


def _aba_inventario():
    df = inventario_expandido_df()
    st.subheader("Cadastro-mãe da rede hospitalar")
    st.caption(
        "Esta versão reforça o inventário como base central do sistema. Os campos adicionais simulam produção, eficiência, qualidade, equipamentos, financiamento e papel preliminar na rede."
    )
    f = _filtrar(df)
    _cards_inventario(f)

    st.markdown("#### Inventário consolidado")
    colunas_visiveis = [c for c in COLUNAS_BASE if c in f.columns]
    st.dataframe(f[colunas_visiveis], use_container_width=True, hide_index=True)
    _download_csv(f[[c for c in COLUNAS_COMPLETAS if c in f.columns]], "inventario_hospitalar_consolidado.csv", "Baixar inventário completo em CSV")

    st.markdown("#### Rankings executivos")
    a, b = st.columns(2)
    with a:
        ranking = f.sort_values("capacidade_indice", ascending=False).head(15)
        if ranking.empty:
            st.info("Sem dados para o filtro selecionado.")
        else:
            fig = px.bar(
                ranking,
                x="capacidade_indice",
                y="nome",
                color="papel_rede",
                orientation="h",
                title="Ranking por capacidade instalada simulada",
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Fonte: {FONTE_SIMULADA}")
    with b:
        ranking_pop = f.sort_values("pop_ref", ascending=False).head(15)
        if ranking_pop.empty:
            st.info("Sem dados para o filtro selecionado.")
        else:
            fig2 = px.bar(
                ranking_pop,
                x="pop_ref",
                y="nome",
                color="situacao",
                orientation="h",
                title="Ranking por população referenciada",
            )
            fig2.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig2, use_container_width=True)
            st.caption(f"Fonte: {FONTE_SIMULADA}")

    st.markdown("#### Alertas automáticos do cadastro-mãe")
    sobre = f[(f["ocupacao"] >= 90) | (f["situacao"].isin(["sobrecarregado", "crítico"]))]
    ocio = f[(f["ocupacao"] <= 45) | (f["situacao"] == "ocioso")]
    lacuna_uti = f[(f["uti_total"] == 0) & (f["pop_ref"] >= 120000)]
    x, y, z = st.columns(3)
    with x:
        st.markdown("**Possível sobrecarga**")
        if sobre.empty:
            st.success("Nenhum hospital filtrado com sobrecarga simulada relevante.")
        for _, r in sobre.head(8).iterrows():
            alert(f"⚠️ {r['nome']} — ocupação {r['ocupacao']}%, situação {r['situacao']}, pop. ref. {int(r['pop_ref']):,}".replace(",", "."))
    with y:
        st.markdown("**Possível ociosidade**")
        if ocio.empty:
            st.success("Nenhum hospital filtrado com ociosidade simulada relevante.")
        for _, r in ocio.head(8).iterrows():
            alert(f"🟡 {r['nome']} — ocupação {r['ocupacao']}%, produção anual {int(r['producao_anual']):,}.".replace(",", "."))
    with z:
        st.markdown("**Lacuna estrutural preliminar**")
        if lacuna_uti.empty:
            st.success("Nenhum hospital filtrado com população de referência elevada e UTI zerada.")
        for _, r in lacuna_uti.head(8).iterrows():
            alert(f"🔴 {r['nome']} — pop. ref. {int(r['pop_ref']):,} sem UTI simulada; validar estabilização/UTI/pactuação.".replace(",", "."))


def _aba_ficha():
    df = inventario_expandido_df()
    st.subheader("Ficha técnica do hospital")
    st.caption("Selecione uma unidade para visualizar identificação, capacidade, área de influência, serviços, lacunas, custos e recomendação preliminar.")

    nomes = df.sort_values(["tipo", "nome"])["nome"].tolist()
    nome = st.selectbox("Hospital", nomes, key="ficha_hospital_nome")
    ficha = ficha_tecnica_hospital(nome)
    h = ficha["hospital"]

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Leitos", int(h["leitos_totais"]))
    with c2:
        metric_card("UTI", int(h["uti_total"]))
    with c3:
        metric_card("Ocupação", f"{h['ocupacao']}%")
    with c4:
        metric_card("Pop. ref.", f"{int(h['pop_ref']):,}".replace(",", "."))
    with c5:
        metric_card("Risco", h["risco_qualidade_eficiencia"])

    st.markdown(f"### {h['nome']}")
    st.write(f"**Município:** {h['municipio']} | **Região:** {h['regiao']} | **Macrorregião:** {h['macrorregiao']} | **CNES fictício:** {h['cnes']}")
    st.write(f"**Papel preliminar na rede:** {h['papel_rede']}")
    st.write(f"**Vocação atual:** {h['vocacao_atual']}")
    st.write(f"**Vocação proposta:** {h['vocacao_proposta']}")

    t1, t2, t3, t4, t5 = st.tabs([
        "Capacidade e produção",
        "Serviços e equipamentos",
        "Território e influência",
        "Eficiência/financiamento",
        "Recomendação e nota",
    ])

    with t1:
        st.dataframe(
            pd.DataFrame([
                {
                    "leitos_clinicos": h["leitos_clinicos"],
                    "leitos_cirurgicos": h["leitos_cirurgicos"],
                    "uti_adulto": h["uti_adulto"],
                    "uti_pediatrica": h["uti_pediatrica"],
                    "uti_neonatal": h["uti_neonatal"],
                    "leitos_por_10mil_pop_ref": h["leitos_por_10mil_pop_ref"],
                    "uti_por_100mil_pop_ref": h["uti_por_100mil_pop_ref"],
                    "producao_anual": h["producao_anual"],
                    "internacoes_estimadas": h["internacoes_estimadas"],
                    "taxa_ocupacao_%": h["ocupacao"],
                    "tempo_medio_permanencia_dias": h["tempo_medio_permanencia_dias"],
                    "giro_leitos_ano": h["giro_leitos_ano"],
                }
            ]),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Fonte: {FONTE_SIMULADA}")

    with t2:
        st.markdown("#### Serviços e equipamentos simulados")
        st.write(f"**Serviços ofertados:** {h['servicos_ofertados']}")
        st.write(f"**Equipamentos existentes simulados:** {h['equipamentos_existentes_simulados']}")
        st.write(f"**Equipamentos/necessidades preliminares:** {h['equipamentos_necessarios_preliminares']}")
        cobertura = ficha["cobertura"]
        if isinstance(cobertura, pd.DataFrame) and not cobertura.empty:
            st.markdown("#### Cobertura por especialidade/procedimento no protótipo")
            st.dataframe(cobertura, use_container_width=True, hide_index=True)
        else:
            st.info("Sem cobertura detalhada cadastrada para esta unidade no protótipo. Validar com CNES, habilitações, produção e contratualização.")
        st.caption(f"Fonte: {FONTE_SIMULADA}")

    with t3:
        st.markdown("#### Área de influência simulada")
        influencia = ficha["area_influencia"]
        st.dataframe(influencia, use_container_width=True, hide_index=True)
        st.markdown("#### Sobreposição territorial próxima")
        sobre = ficha["sobreposicoes"]
        if isinstance(sobre, pd.DataFrame) and not sobre.empty:
            st.dataframe(sobre, use_container_width=True, hide_index=True)
        else:
            st.success("Sem sobreposição simulada relevante no raio analisado.")
        st.caption(f"Fonte: {FONTE_SIMULADA}")

    with t4:
        st.markdown("#### Eficiência, qualidade e sustentabilidade simuladas")
        st.dataframe(
            pd.DataFrame([
                {
                    "trabalhadores_estimados": h["trabalhadores_estimados"],
                    "medicos_estimados": h["medicos_estimados"],
                    "enfermagem_estimado": h["enfermagem_estimado"],
                    "forca_trabalho_por_1000_pop_ref": h["forca_trabalho_por_1000_pop_ref"],
                    "mortalidade_hospitalar_%": h["taxa_mortalidade_hospitalar_%"],
                    "infeccao_assistencial_%": h["taxa_infeccao_assistencial_%"],
                    "risco_qualidade_eficiencia": h["risco_qualidade_eficiencia"],
                    "custo_anual_estimado_mi": h["custo_anual_estimado_mi"],
                    "receita_anual_estimada_mi": h["receita_anual_estimada_mi"],
                    "gap_financiamento_mi": h["gap_financiamento_mi"],
                    "custo_por_producao_estimada": h["custo_por_producao_estimada"],
                }
            ]),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Fonte: {FONTE_SIMULADA}")

    with t5:
        st.markdown("#### Recomendação preliminar")
        alert(f"📌 {h['recomendacao_cadastro_mae']}")
        lacunas = ficha["lacunas_municipio"]
        if isinstance(lacunas, pd.DataFrame) and not lacunas.empty:
            st.markdown("#### Lacunas simuladas no município da unidade")
            st.dataframe(lacunas[[c for c in ["item", "grupo", "gravidade", "recomendacao"] if c in lacunas.columns]].head(12), use_container_width=True, hide_index=True)
        md = ficha_markdown(nome)
        st.download_button(
            "Baixar ficha técnica em Markdown",
            data=md.encode("utf-8"),
            file_name=f"ficha_tecnica_{nome.replace(' ', '_').lower()}.md",
            mime="text/markdown",
        )
        with st.expander("Prévia da nota técnica"):
            st.markdown(md)


def _aba_perfil_servicos():
    df = inventario_expandido_df()
    st.subheader("Perfil assistencial, vocação e serviços")

    linhas = []
    for _, r in df.iterrows():
        servicos = [s.strip() for s in str(r.get("servicos_ofertados", "")).split(";") if s.strip()]
        for serv in servicos:
            linhas.append({
                "hospital": r["nome"],
                "municipio": r["municipio"],
                "regiao": r["regiao"],
                "tipo": r["tipo"],
                "papel_rede": r["papel_rede"],
                "servico": serv,
                "vocacao_proposta": r["vocacao_proposta"],
            })
    serv_df = pd.DataFrame(linhas)

    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.markdown("#### Matriz de serviços por hospital")
        st.dataframe(serv_df, use_container_width=True, hide_index=True)
        _download_csv(serv_df, "servicos_por_hospital.csv", "Baixar matriz de serviços em CSV")
    with c2:
        if not serv_df.empty:
            top = serv_df.groupby("servico", as_index=False).agg(hospitais=("hospital", "nunique")).sort_values("hospitais", ascending=False)
            fig = px.bar(top.head(15), x="hospitais", y="servico", orientation="h", title="Serviços mais presentes no inventário simulado")
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Fonte: {FONTE_SIMULADA}")

    st.markdown("#### Comparação vocação atual x proposta")
    st.dataframe(
        df[["nome", "municipio", "tipo", "papel_rede", "perfil", "vocacao_atual", "vocacao_proposta", "recomendacao_cadastro_mae"]],
        use_container_width=True,
        hide_index=True,
    )


def _aba_eficiencia():
    df = inventario_expandido_df()
    st.subheader("Eficiência, qualidade e sustentabilidade")
    st.caption("Este painel reúne variáveis simuladas que futuramente deverão ser substituídas por SIH/SUS, SIA/SUS, sistemas hospitalares, custos, CCIH e validação SES/MT.")

    c1, c2, c3 = st.columns(3)
    with c1:
        fig = px.scatter(
            df,
            x="ocupacao",
            y="giro_leitos_ano",
            size="leitos_totais",
            color="risco_qualidade_eficiencia",
            hover_name="nome",
            title="Ocupação x giro de leitos",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Fonte: {FONTE_SIMULADA}")
    with c2:
        fig2 = px.scatter(
            df,
            x="producao_anual",
            y="custo_por_producao_estimada",
            size="pop_ref",
            color="tipo",
            hover_name="nome",
            title="Produção x custo unitário estimado",
        )
        st.plotly_chart(fig2, use_container_width=True)
        st.caption(f"Fonte: {FONTE_SIMULADA}")
    with c3:
        risco = df.groupby("risco_qualidade_eficiencia", as_index=False).agg(hospitais=("nome", "count"))
        fig3 = px.bar(risco, x="risco_qualidade_eficiencia", y="hospitais", title="Hospitais por risco qualidade/eficiência")
        st.plotly_chart(fig3, use_container_width=True)
        st.caption(f"Fonte: {FONTE_SIMULADA}")

    st.markdown("#### Tabela de eficiência e qualidade")
    cols = [
        "nome", "municipio", "tipo", "ocupacao", "tempo_medio_permanencia_dias", "giro_leitos_ano",
        "taxa_mortalidade_hospitalar_%", "taxa_infeccao_assistencial_%", "risco_qualidade_eficiencia",
        "custo_anual_estimado_mi", "receita_anual_estimada_mi", "gap_financiamento_mi", "custo_por_producao_estimada",
        "recomendacao_cadastro_mae",
    ]
    st.dataframe(df[[c for c in cols if c in df.columns]].sort_values(["risco_qualidade_eficiencia", "ocupacao"], ascending=[True, False]), use_container_width=True, hide_index=True)


def _aba_metodologia():
    st.subheader("Metodologia e fontes do inventário")
    st.info(
        "O inventário foi organizado para receber fontes oficiais em etapas futuras. Nesta versão, os dados são fictícios, mas os campos já seguem uma lógica compatível com CNES, SIH/SUS, SIA/SUS, regulação, custos, CCIH e validação SES/MT."
    )
    ind = indicadores_inventario_df()
    st.dataframe(ind, use_container_width=True, hide_index=True)
    _download_csv(ind, "indicadores_inventario_hospitalar.csv", "Baixar catálogo do inventário em CSV")

    st.markdown("#### Fontes oficiais esperadas")
    st.markdown(
        """
- **CNES**: estabelecimentos, leitos, equipamentos, habilitações, natureza jurídica e profissionais.
- **SIH/SUS**: internações, AIH, permanência, saídas, mortalidade hospitalar e produção hospitalar.
- **SIA/SUS**: consultas, exames, procedimentos especializados e produção ambulatorial.
- **Regulação estadual/municipal**: filas, solicitações, tempo de espera, origem/destino e demanda reprimida.
- **IBGE**: população residente, estimativas e projeções por município/UF.
- **Sistemas hospitalares/SES**: ocupação, censo hospitalar, custo, contrato, escala, equipamentos e situação operacional.
- **CCIH/Segurança do Paciente**: infecção relacionada à assistência, eventos adversos e protocolos.
        """
    )


def render():
    hero(
        "Inventário da Rede Hospitalar",
        "Cadastro-mãe dos hospitais, com ficha técnica, capacidade instalada, perfil assistencial, eficiência, qualidade, equipamentos e fontes.",
    )
    data_notice()

    abas = st.tabs([
        "Inventário consolidado",
        "Ficha técnica do hospital",
        "Perfil e serviços",
        "Eficiência e qualidade",
        "Metodologia e fontes",
    ])
    with abas[0]:
        _aba_inventario()
    with abas[1]:
        _aba_ficha()
    with abas[2]:
        _aba_perfil_servicos()
    with abas[3]:
        _aba_eficiencia()
    with abas[4]:
        _aba_metodologia()
