
from __future__ import annotations

from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

from services.rede_hospitalar_dados import (
    hpp_df,
    matriz_decisao_hpp,
    salvar_validacao_hpp,
    validacoes_hpp_df,
)
from ui.layout import hero, data_notice

try:
    from ui.mapas_mt import tabela_premium
except Exception:
    def tabela_premium(df, *, height=420):
        st.dataframe(df, use_container_width=True, hide_index=True, height=height)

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


def _fmt_moeda(valor: float) -> str:
    return f"R$ {valor:,.0f}".replace(",", ".")


def _baixar_csv(df: pd.DataFrame, nome: str, label: str):
    csv = df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(label, csv, file_name=nome, mime="text/csv")


def _sim_nao(valor) -> str:
    texto = str(valor).strip().lower()
    if texto in ["sim", "s", "yes", "true", "1", "ativo", "completa"]:
        return "sim"
    if texto in ["não", "nao", "n", "no", "false", "0", "inativo", "não possui"]:
        return "não"
    return texto if texto else "não informado"


def _normalizar_colunas_hpp(df: pd.DataFrame) -> pd.DataFrame:
    """Garante compatibilidade entre versões do serviço de dados.

    A versão anterior do módulo esperava `funcionamento_24h`, mas a base simulada usa
    `funciona_24h`. Esta função cria aliases e valores padrão para evitar KeyError.
    """
    base = df.copy()

    if "funcionamento_24h" not in base.columns and "funciona_24h" in base.columns:
        base["funcionamento_24h"] = base["funciona_24h"]
    if "funciona_24h" not in base.columns and "funcionamento_24h" in base.columns:
        base["funciona_24h"] = base["funcionamento_24h"]

    defaults = {
        "funcionamento_24h": "não informado",
        "funciona_24h": "não informado",
        "equipe_minima": "não informado",
        "centro_cirurgico_ativo": "não informado",
        "parto": "não informado",
        "sala_estabilizacao": "não informado",
        "ambulancia": "não informado",
        "servicos_declarados": "não informado",
        "servicos_realizados": "não informado",
        "confiabilidade": "média",
        "recomendacao": "exige visita técnica/amostragem",
        "essencialidade": "média",
        "ociosidade": "moderada",
        "distancia_resolutivo_min": 0,
        "custo_mensal": 0,
        "leitos_informados": 0,
        "leitos_operacionais": 0,
        "producao_anual": 0,
        "ocupacao": 0,
        "regiao": "não informada",
        "municipio": "não informado",
        "cnes": "não informado",
        "nome": "HPP não identificado",
    }
    for col, val in defaults.items():
        if col not in base.columns:
            base[col] = val

    for col in ["funcionamento_24h", "funciona_24h", "equipe_minima", "centro_cirurgico_ativo", "parto", "sala_estabilizacao", "ambulancia"]:
        base[col] = base[col].apply(_sim_nao)

    return base


def _classificar_risco_hpp(df: pd.DataFrame) -> pd.DataFrame:
    base = _normalizar_colunas_hpp(df)
    base["risco_operacional"] = "moderado"
    base.loc[(base["funcionamento_24h"] == "não") | (base["equipe_minima"].isin(["não", "insuficiente"])), "risco_operacional"] = "alto"
    base.loc[(base["centro_cirurgico_ativo"] == "não") & (base["sala_estabilizacao"] == "não"), "risco_operacional"] = "alto"
    base.loc[(base["funcionamento_24h"] == "sim") & (base["equipe_minima"].isin(["sim", "completa"])) & (base["sala_estabilizacao"] == "sim"), "risco_operacional"] = "baixo"

    base["leitura_tecnica"] = base.apply(lambda r: _gerar_leitura_tecnica(r), axis=1)
    return base


def _gerar_leitura_tecnica(r) -> str:
    if r.get("essencialidade") in ["alta", "muito alta"] and float(r.get("distancia_resolutivo_min", 0) or 0) >= 120:
        return "HPP com importância territorial por isolamento/acesso difícil; priorizar qualificação mínima, estabilização e integração regional."
    if r.get("ociosidade") == "alta" and r.get("essencialidade") in ["baixa", "média"]:
        return "HPP com sinal de baixa utilização e baixa essencialidade; exige validação de produção, custo e alternativa regional antes de manter financiamento como hospital."
    if r.get("funcionamento_24h") != "sim" or r.get("equipe_minima") not in ["sim", "completa"]:
        return "HPP com fragilidade operacional; avaliar conversão para unidade de estabilização/retaguarda ou fortalecimento condicionado a equipe mínima."
    return "HPP com papel potencialmente adequado ao território, sujeito à validação de produção, qualidade assistencial e pactuação regional."


def _filtros_hpp(df: pd.DataFrame) -> pd.DataFrame:
    with st.expander("Filtros dos HPP", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            regioes = st.multiselect("Região", sorted(df["regiao"].dropna().unique()))
        with c2:
            recs = st.multiselect("Recomendação", sorted(df["recomendacao"].dropna().unique()))
        with c3:
            essencialidade = st.multiselect("Essencialidade", sorted(df["essencialidade"].dropna().unique()))
        with c4:
            ociosidade = st.multiselect("Ociosidade", sorted(df["ociosidade"].dropna().unique()))

    f = df.copy()
    if regioes:
        f = f[f["regiao"].isin(regioes)]
    if recs:
        f = f[f["recomendacao"].isin(recs)]
    if essencialidade:
        f = f[f["essencialidade"].isin(essencialidade)]
    if ociosidade:
        f = f[f["ociosidade"].isin(ociosidade)]
    return f


def _cards_gerais(df: pd.DataFrame):
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("HPP avaliados", len(df))
    with c2:
        metric_card("Leitos informados", int(df["leitos_informados"].sum()))
    with c3:
        metric_card("Leitos operacionais", int(df["leitos_operacionais"].sum()))
    with c4:
        metric_card("Ociosidade alta", int((df["ociosidade"] == "alta").sum()))
    with c5:
        metric_card("Custo mensal", f"R$ {df['custo_mensal'].sum()/1_000_000:.1f} mi")


def _aba_visao_geral(df: pd.DataFrame):
    st.subheader("Visão geral dos HPP")
    _cards_gerais(df)

    col1, col2 = st.columns([1.1, 1])
    with col1:
        st.markdown("#### Tabela consolidada")
        cols = [
            "nome", "cnes", "municipio", "regiao", "leitos_informados", "leitos_operacionais",
            "producao_anual", "ocupacao", "distancia_resolutivo_min", "essencialidade",
            "ociosidade", "confiabilidade", "recomendacao", "risco_operacional",
        ]
        tabela_premium(df[cols], height=420)
        _baixar_csv(df[cols], "hpp_consolidado.csv", "Baixar HPP consolidado em CSV")

    with col2:
        st.markdown("#### Leitura técnica automática")
        for _, r in df.sort_values(["essencialidade", "ociosidade"], ascending=[False, True]).head(8).iterrows():
            nivel = "ok" if r["essencialidade"] in ["alta", "muito alta"] and r["ociosidade"] != "alta" else "warn"
            alert(f"🏥 **{r['nome']}** — {r['leitura_tecnica']}", level=nivel)

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(
            df.sort_values("ocupacao"),
            x="ocupacao",
            y="nome",
            color="essencialidade",
            orientation="h",
            title="Taxa de ocupação estimada dos HPP",
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=520)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.scatter(
            df,
            x="distancia_resolutivo_min",
            y="ocupacao",
            size="leitos_operacionais",
            color="recomendacao",
            hover_name="nome",
            title="Distância até hospital resolutivo x ocupação",
        )
        st.plotly_chart(fig2, use_container_width=True)


def _aba_estrutura_servicos(df: pd.DataFrame):
    st.subheader("Estrutura mínima e serviços efetivos")
    cols = [
        "nome", "municipio", "regiao", "funcionamento_24h", "equipe_minima", "centro_cirurgico_ativo",
        "parto", "sala_estabilizacao", "ambulancia", "servicos_declarados", "servicos_realizados",
        "risco_operacional", "recomendacao",
    ]
    tabela_premium(df[cols], height=420)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("#### Funcionamento 24h")
        st.plotly_chart(px.pie(df, names="funcionamento_24h"), use_container_width=True)
    with c2:
        st.markdown("#### Equipe mínima")
        st.plotly_chart(px.pie(df, names="equipe_minima"), use_container_width=True)
    with c3:
        st.markdown("#### Risco operacional")
        st.plotly_chart(px.pie(df, names="risco_operacional"), use_container_width=True)

    st.markdown("#### Pontos de atenção")
    problemas = df[(df["risco_operacional"] == "alto") | (df["confiabilidade"].isin(["baixa", "média"]))]
    if problemas.empty:
        st.success("Nenhum HPP filtrado apresenta risco operacional alto ou baixa confiabilidade simulada.")
    else:
        for _, r in problemas.iterrows():
            alert(
                f"⚠️ {r['nome']} ({r['municipio']}): risco operacional {r['risco_operacional']}, "
                f"confiabilidade {r['confiabilidade']}. Recomenda-se validação técnica antes de decisão estrutural."
            )


def _aba_validacao_hpp():
    st.subheader("Formulário de validação dos HPP")
    st.caption("Este formulário foi incorporado ao módulo HPP para evitar fragmentação do menu. Os registros continuam sendo salvos em `data/validacao_hpp.csv`.")

    hp = _normalizar_colunas_hpp(hpp_df())
    with st.form("form_validacao_hpp_integrado"):
        c1, c2 = st.columns(2)
        with c1:
            unidade = st.selectbox("Identificação da unidade", sorted(hp["nome"].unique()))
            responsavel = st.text_input("Responsável pelas informações")
            leitos_existentes = st.number_input("Leitos existentes", min_value=0, value=20)
            leitos_operacionais = st.number_input("Leitos operacionais", min_value=0, value=14)
            escala_medica = st.selectbox("Escala médica", ["completa", "parcial", "insuficiente", "não informada"])
            equipe_enfermagem = st.selectbox("Equipe de enfermagem", ["completa", "parcial", "insuficiente", "não informada"])
            funciona_24h = st.selectbox("Funcionamento 24h", ["sim", "não", "parcial"])
            centro_cirurgico = st.selectbox("Centro cirúrgico", ["ativo", "inativo", "não possui"])
            maternidade = st.selectbox("Maternidade/parto", ["realiza parto", "eventual", "não realiza"])
            estabilizacao = st.selectbox("Sala de estabilização", ["sim", "não", "parcial"])
            ambulancia = st.selectbox("Ambulância", ["sim", "não", "compartilhada"])
            producao_mensal = st.number_input("Produção média mensal", min_value=0, value=250)
            custo = st.number_input("Custo mensal estimado (R$)", min_value=0, value=500000, step=10000)
            visita = st.checkbox("Necessidade de visita técnica")
        with c2:
            estrutura = st.text_area("Estrutura física")
            profissionais = st.text_area("Profissionais disponíveis")
            servicos = st.text_area("Serviços realmente ofertados")
            equipamentos = st.text_area("Equipamentos disponíveis")
            atendimentos = st.text_area("Principais atendimentos")
            municipios = st.text_area("Municípios atendidos")
            dificuldades = st.text_area("Dificuldades operacionais")
            observacoes = st.text_area("Observações")

        enviado = st.form_submit_button("Salvar validação")

    if enviado:
        salvar_validacao_hpp({
            "data_registro": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "unidade": unidade,
            "responsavel": responsavel,
            "estrutura_fisica": estrutura,
            "leitos_existentes": leitos_existentes,
            "leitos_operacionais": leitos_operacionais,
            "profissionais": profissionais,
            "escala_medica": escala_medica,
            "equipe_enfermagem": equipe_enfermagem,
            "funcionamento_24h": funciona_24h,
            "servicos_ofertados": servicos,
            "equipamentos": equipamentos,
            "centro_cirurgico": centro_cirurgico,
            "maternidade_parto": maternidade,
            "sala_estabilizacao": estabilizacao,
            "ambulancia": ambulancia,
            "producao_media_mensal": producao_mensal,
            "principais_atendimentos": atendimentos,
            "municipios_atendidos": municipios,
            "dificuldades": dificuldades,
            "custo_mensal": custo,
            "observacoes": observacoes,
            "necessidade_visita_tecnica": "sim" if visita else "não",
        })
        st.success("Validação salva com sucesso.")

    registros = validacoes_hpp_df()
    st.markdown("#### Registros salvos")
    if registros.empty:
        st.info("Ainda não há registros de validação salvos.")
    else:
        tabela_premium(registros, height=360)
        _baixar_csv(registros, "validacoes_hpp.csv", "Baixar validações em CSV")


def _aba_matriz_decisao():
    st.subheader("Matriz de decisão dos HPP")
    matriz = matriz_decisao_hpp()
    if matriz.empty:
        st.warning("A matriz de decisão não retornou dados.")
        return

    matriz = matriz.copy()
    # Compatibilidade entre versões: o serviço usa `classificacao_matriz`,
    # enquanto versões anteriores desta tela buscavam `classificacao`.
    if "classificacao" not in matriz.columns and "classificacao_matriz" in matriz.columns:
        matriz["classificacao"] = matriz["classificacao_matriz"]
    if "classificacao_matriz" not in matriz.columns and "classificacao" in matriz.columns:
        matriz["classificacao_matriz"] = matriz["classificacao"]
    if "classificacao" not in matriz.columns:
        matriz["classificacao"] = "não classificado"
        matriz["classificacao_matriz"] = "não classificado"

    classe = st.multiselect(
        "Classificação",
        sorted(matriz["classificacao"].dropna().astype(str).unique()),
        placeholder="Selecione uma ou mais classificações",
        key="hpp_matriz_classificacao",
    )
    f = matriz[matriz["classificacao"].astype(str).isin(classe)] if classe else matriz

    tabela_premium(f, height=430)
    _baixar_csv(f, "matriz_decisao_hpp.csv", "Baixar matriz em CSV")

    if {"pontuacao", "nome", "classificacao"}.issubset(f.columns):
        fig = px.bar(
            f.sort_values("pontuacao"),
            x="pontuacao",
            y="nome",
            color="classificacao",
            orientation="h",
            title="Pontuação da matriz de decisão",
        )
        fig.update_layout(height=540, xaxis_title="Pontuação", yaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Interpretação")
    st.write(
        "A classificação é preliminar e deve ser confrontada com vistoria técnica, CNES, produção real, custo, regulação e pactuação regional. "
        "O objetivo é separar HPP essenciais por isolamento dos HPP frágeis/ociosos em áreas com alternativa regional próxima."
    )

def _aba_sintese_tecnica(df: pd.DataFrame):
    st.subheader("Síntese técnica dos HPP")
    regioes = sorted(df["regiao"].dropna().unique())
    regiao = st.selectbox("Selecionar região para síntese", regioes)
    fr = df[df["regiao"] == regiao]

    essenciais = fr[fr["essencialidade"].isin(["alta", "muito alta"])]
    ociosos = fr[(fr["ociosidade"] == "alta") | (fr["recomendacao"].str.contains("integrar|descontinuidade|reavaliar", case=False, na=False))]
    risco = fr[fr["risco_operacional"] == "alto"]

    texto = f"""
# Síntese técnica preliminar — HPP — {regiao}

Esta síntese usa dados simulados para demonstrar a lógica de análise dos Hospitais de Pequeno Porte.

## Panorama
- HPP avaliados na região: {len(fr)}
- Leitos informados: {int(fr['leitos_informados'].sum())}
- Leitos operacionais estimados: {int(fr['leitos_operacionais'].sum())}
- Custo mensal estimado: {_fmt_moeda(fr['custo_mensal'].sum())}

## HPP com maior essencialidade territorial
{chr(10).join([f"- {r['nome']} ({r['municipio']}): essencialidade {r['essencialidade']}, distância até resolutivo {int(r['distancia_resolutivo_min'])} min, recomendação: {r['recomendacao']}." for _, r in essenciais.iterrows()]) or "- Nenhum HPP filtrado com essencialidade alta/muito alta."}

## HPP com sinal de ociosidade, fragilidade ou necessidade de reavaliação
{chr(10).join([f"- {r['nome']} ({r['municipio']}): ociosidade {r['ociosidade']}, risco operacional {r['risco_operacional']}, recomendação: {r['recomendacao']}." for _, r in ociosos.iterrows()]) or "- Nenhum HPP filtrado com sinal relevante de ociosidade/reavaliação."}

## Risco operacional
{chr(10).join([f"- {r['nome']} ({r['municipio']}): verificar funcionamento 24h, equipe mínima, sala de estabilização e segurança assistencial." for _, r in risco.iterrows()]) or "- Nenhum HPP filtrado classificado como alto risco operacional."}

## Encaminhamento preliminar
1. Validar dados com CNES, produção real, regulação, custos e visita técnica.
2. Diferenciar HPP essencial por isolamento de HPP ocioso em área com hospital resolutivo próximo.
3. Avaliar conversão de unidades frágeis para estabilização/retaguarda quando houver alternativa regional segura.
4. Fortalecer HPP essenciais com equipe mínima, sala de estabilização, remoção e integração ao hospital regional.
""".strip()

    st.markdown(texto)
    st.download_button("Baixar síntese em Markdown", texto.encode("utf-8"), file_name=f"sintese_hpp_{regiao}.md", mime="text/markdown")


def render():
    hero(
        "HPP — Hospitais de Pequeno Porte",
        "Módulo consolidado para analisar essencialidade territorial, ociosidade, estrutura mínima, validação de campo e matriz de decisão dos HPP.",
    )
    data_notice()

    try:
        df = _classificar_risco_hpp(hpp_df())
    except Exception as exc:
        st.error("Não foi possível carregar a base de HPP.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        return

    f = _filtros_hpp(df)
    if f.empty:
        st.warning("Nenhum HPP encontrado com os filtros selecionados.")
        return

    abas = st.tabs([
        "Visão geral",
        "Estrutura e serviços",
        "Validação dos HPP",
        "Matriz de decisão",
        "Síntese técnica",
    ])

    with abas[0]:
        _aba_visao_geral(f)
    with abas[1]:
        _aba_estrutura_servicos(f)
    with abas[2]:
        _aba_validacao_hpp()
    with abas[3]:
        _aba_matriz_decisao()
    with abas[4]:
        _aba_sintese_tecnica(f)
