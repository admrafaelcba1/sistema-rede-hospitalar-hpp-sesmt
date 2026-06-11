from __future__ import annotations

import plotly.express as px
import streamlit as st

from services.catalogo_indicadores import (
    catalogo_indicadores_df,
    fqi_campos_df,
    fontes_unicas_df,
)
from services.bases_oficiais import (
    bases_oficiais_df,
    checklist_validacao_df,
    cobertura_modulos_df,
    dicionario_campos_df,
    plano_implantacao_df,
    template_csv_bytes,
    template_dataframe,
    templates_df,
)
from ui.layout import hero, data_notice

try:
    from ui.cards import metric_card
except Exception:
    def metric_card(label, value, help_text=None):
        st.metric(label, value, help=help_text)


def _download_csv(df, nome: str, label: str, key: str | None = None):
    st.download_button(
        label,
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=nome,
        mime="text/csv",
        key=key or nome,
    )


def _aba_catalogo():
    df = catalogo_indicadores_df()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Indicadores catalogados", len(df))
    with c2:
        metric_card("Dimensões", df["dimensao"].nunique())
    with c3:
        metric_card("Com código Ripsa", int(df["codigo"].str.contains(".", regex=False).sum() - df["codigo"].str.contains("MAC.SES", regex=False).sum()))
    with c4:
        metric_card("Indicadores SES compostos", int(df["codigo"].str.contains("MAC.SES", regex=False).sum()))

    st.markdown("#### Catálogo metodológico")
    dimensoes = st.multiselect("Filtrar dimensão", sorted(df["dimensao"].unique()), key="ind_cat_dimensoes")
    status = st.multiselect("Filtrar status no protótipo", sorted(df["status_prototipo"].unique()), key="ind_cat_status")
    f = df.copy()
    if dimensoes:
        f = f[f["dimensao"].isin(dimensoes)]
    if status:
        f = f[f["status_prototipo"].isin(status)]

    cols = [
        "codigo",
        "indicador",
        "dimensao",
        "conceito",
        "formula",
        "fonte_primaria",
        "periodicidade",
        "granularidade",
        "uso_no_sistema",
        "telas",
        "limitacoes",
        "status_prototipo",
    ]
    st.dataframe(f[cols], use_container_width=True, hide_index=True)
    _download_csv(f[cols], "catalogo_indicadores_fontes_sesmt.csv", "Baixar catálogo em CSV", key="baixar_catalogo_indicadores")

    st.markdown("#### Indicadores por dimensão")
    resumo = df.groupby("dimensao", as_index=False).size().sort_values("size", ascending=False)
    fig = px.bar(resumo, x="dimensao", y="size", title="Quantidade de indicadores por dimensão")
    fig.update_layout(xaxis_tickangle=-25)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Fonte do gráfico: Catálogo metodológico interno do protótipo, inspirado na estrutura de fichas da Ripsa/Livro Verde e no documento de proposta PDR. Dados ainda simulados.")


def _aba_fqi():
    st.markdown("#### Estrutura recomendada de ficha de indicador")
    st.write(
        "A lógica desta tela segue a ideia de que cada indicador precisa ter conceito, interpretação, usos, limitações, fontes, fórmula, método, variáveis, granularidade e periodicidade. "
        "Isso evita gráficos sem fonte e facilita a substituição futura dos dados simulados por bases oficiais."
    )
    fqi = fqi_campos_df()
    st.dataframe(fqi, use_container_width=True, hide_index=True)

    st.markdown("#### Como aplicar no sistema")
    st.info(
        "Nas próximas telas, cada gráfico e tabela estratégica deve exibir: indicador, fonte esperada, fórmula resumida e observação de que os valores atuais são simulados. "
        "Quando CNES, SIH/SUS, SIA/SUS, SIM, SINASC, SINAN, regulação e bases estaduais forem conectados, a mesma estrutura será reaproveitada."
    )


def _aba_fontes():
    st.markdown("#### Fontes oficiais esperadas")
    fontes = fontes_unicas_df()
    st.dataframe(fontes, use_container_width=True, hide_index=True)

    st.markdown("#### Organização por prioridade de implantação")
    prioridades = [
        {"prioridade": 1, "fonte": "CNES", "uso": "Hospitais, HPP, leitos, equipamentos, profissionais e natureza jurídica."},
        {"prioridade": 2, "fonte": "SIH/SUS", "uso": "Internações, AIH, produção hospitalar, procedência, permanência, mortalidade hospitalar e fluxo residência/ocorrência."},
        {"prioridade": 3, "fonte": "SIA/SUS", "uso": "Consultas especializadas, exames, APAC, terapias e produção ambulatorial de média/alta complexidade."},
        {"prioridade": 4, "fonte": "Regulação estadual/municipal", "uso": "Fila, demanda reprimida, tempo de espera, especialidades descobertas e gargalos reais."},
        {"prioridade": 5, "fonte": "IBGE", "uso": "População, crescimento, projeções e denominadores dos indicadores."},
        {"prioridade": 6, "fonte": "SIM/SINASC/SINAN", "uso": "Mortalidade, nascimentos, morbidade, linhas de cuidado e pressão epidemiológica."},
        {"prioridade": 7, "fonte": "Bases SES/MT", "uso": "Contratos, custos, transporte sanitário, validação dos HPP, visitas técnicas e regionalização."},
    ]
    st.dataframe(prioridades, use_container_width=True, hide_index=True)
    _download_csv(fontes, "fontes_oficiais_esperadas.csv", "Baixar fontes em CSV", key="baixar_fontes_oficiais")


def _aba_mapeamento_telas():
    df = catalogo_indicadores_df()
    telas = sorted({t.strip() for linha in df["telas"].dropna() for t in linha.split(";")})
    tela = st.selectbox("Selecionar tela/módulo", telas, key="ind_tela_modulo")
    f = df[df["telas"].str.contains(tela, case=False, na=False)]

    st.markdown(f"#### Indicadores associados a: {tela}")
    st.dataframe(
        f[["codigo", "indicador", "formula", "fonte_primaria", "uso_no_sistema", "limitacoes", "status_prototipo"]],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Observação para gráficos")
    st.warning(
        "Quando uma tela gerar gráfico, a legenda visual não substitui a fonte. A fonte deve aparecer abaixo do gráfico ou em expander metodológico, especialmente em telas executivas."
    )


def _aba_bases_oficiais():
    st.markdown("### Preparação para bases oficiais")
    st.write(
        "Esta aba organiza a passagem do protótipo com dados simulados para uma versão alimentada por bases oficiais e validação SES/MT. "
        "A ideia é não conectar bases pesadas agora, mas deixar claro o que entra, onde entra, qual fonte usar e quais cuidados validar."
    )

    bases = bases_oficiais_df()
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Bases mapeadas", len(bases))
    with c2:
        metric_card("Prioridade alta/muito alta", int(bases["prioridade"].isin(["Alta", "Muito alta"]).sum()))
    with c3:
        metric_card("Fontes primárias", bases["fonte_primaria"].nunique())
    with c4:
        metric_card("Módulos cobertos", cobertura_modulos_df()["modulo"].nunique())

    prioridades = st.multiselect(
        "Filtrar prioridade",
        sorted(bases["prioridade"].unique()),
        default=[],
        key="bases_prioridade",
        placeholder="Selecione uma ou mais prioridades",
    )
    f = bases.copy()
    if prioridades:
        f = f[f["prioridade"].isin(prioridades)]

    st.dataframe(
        f[[
            "ordem", "base", "fonte_primaria", "uso_no_sistema", "modulos", "periodicidade_esperada",
            "granularidade", "prioridade", "observacao",
        ]],
        use_container_width=True,
        hide_index=True,
    )
    _download_csv(f, "bases_oficiais_mapeadas_sesmt.csv", "Baixar mapeamento de bases", key="baixar_bases_oficiais")

    st.markdown("#### Cobertura por módulo")
    cobertura = cobertura_modulos_df()
    modulo = st.multiselect(
        "Filtrar módulo",
        sorted(cobertura["modulo"].unique()),
        key="bases_modulos",
        placeholder="Selecione um ou mais módulos",
    )
    fc = cobertura.copy()
    if modulo:
        fc = fc[fc["modulo"].isin(modulo)]
    st.dataframe(fc, use_container_width=True, hide_index=True)


def _aba_templates():
    st.markdown("### Templates CSV para substituição dos dados simulados")
    st.info(
        "Os templates abaixo são modelos mínimos. Eles não substituem ETL oficial, mas ajudam a padronizar as primeiras cargas manuais ou validadas pela SES/MT. "
        "Cada arquivo possui uma linha de exemplo simulada, que deve ser removida ou substituída antes da carga real."
    )

    templates = templates_df()
    st.dataframe(templates, use_container_width=True, hide_index=True)
    _download_csv(templates, "indice_templates_bases_oficiais.csv", "Baixar índice dos templates", key="baixar_indice_templates")

    template_id = st.selectbox(
        "Selecionar template para visualizar/baixar",
        templates["template_id"].tolist(),
        format_func=lambda x: f"{x} — {templates.loc[templates['template_id'] == x, 'arquivo'].iloc[0]}",
        key="templates_select",
    )
    incluir_exemplo = st.checkbox("Incluir linha de exemplo simulada", value=True, key="templates_exemplo")
    df_template = template_dataframe(template_id, incluir_exemplo=incluir_exemplo)
    st.dataframe(df_template, use_container_width=True, hide_index=True)

    arquivo = templates.loc[templates["template_id"] == template_id, "arquivo"].iloc[0]
    st.download_button(
        "Baixar template selecionado",
        template_csv_bytes(template_id, incluir_exemplo=incluir_exemplo),
        file_name=arquivo,
        mime="text/csv",
        key=f"baixar_template_{template_id}",
    )

    st.markdown("#### Dicionário mínimo de campos comuns")
    dicionario = dicionario_campos_df()
    st.dataframe(dicionario, use_container_width=True, hide_index=True)
    _download_csv(dicionario, "dicionario_campos_comuns.csv", "Baixar dicionário de campos", key="baixar_dicionario_campos")


def _aba_roteiro_implantacao():
    st.markdown("### Roteiro de implantação das bases oficiais")
    plano = plano_implantacao_df()
    st.dataframe(plano, use_container_width=True, hide_index=True)

    fig = px.bar(
        plano,
        x="fase",
        y=[1] * len(plano),
        color="prioridade",
        title="Sequência sugerida de implantação das bases oficiais",
    )
    fig.update_yaxes(visible=False)
    fig.update_layout(xaxis_tickangle=-25, showlegend=True)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Fonte do gráfico: roteiro técnico interno do protótipo, elaborado a partir das fontes esperadas para o Plano Diretor e da estrutura metodológica dos indicadores.")

    st.markdown("### Checklist de validação antes de decisão")
    checklist = checklist_validacao_df()
    st.dataframe(checklist, use_container_width=True, hide_index=True)
    _download_csv(plano, "roteiro_implantacao_bases_oficiais.csv", "Baixar roteiro de implantação", key="baixar_roteiro_implantacao")
    _download_csv(checklist, "checklist_validacao_dados.csv", "Baixar checklist de validação", key="baixar_checklist_validacao")


def render():
    hero(
        "Indicadores, Fontes e Metodologia",
        "Catálogo metodológico, fontes oficiais esperadas, templates de dados e roteiro para substituir dados simulados por bases reais.",
    )
    data_notice()

    abas = st.tabs([
        "Catálogo",
        "Ficha do indicador",
        "Fontes oficiais",
        "Por tela/módulo",
        "Bases oficiais",
        "Templates CSV",
        "Roteiro de implantação",
    ])
    with abas[0]:
        _aba_catalogo()
    with abas[1]:
        _aba_fqi()
    with abas[2]:
        _aba_fontes()
    with abas[3]:
        _aba_mapeamento_telas()
    with abas[4]:
        _aba_bases_oficiais()
    with abas[5]:
        _aba_templates()
    with abas[6]:
        _aba_roteiro_implantacao()
