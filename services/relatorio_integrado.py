from __future__ import annotations

from typing import Dict, List, Tuple

import pandas as pd

from services.rede_hospitalar_dados import (
    hospitais_df,
    hpp_df,
    acessibilidade_municipios,
    capacidade_demanda_df,
    pares_sobreposicao,
    recomendacoes_estrategicas,
)

try:
    from services.inventario_hospitalar import inventario_expandido_df
except Exception:  # compatibilidade com versões anteriores
    inventario_expandido_df = None

try:
    from services.lacunas_assistenciais import matriz_lacunas_regional, lacunas_municipio
except Exception:  # compatibilidade com versões anteriores
    matriz_lacunas_regional = None
    lacunas_municipio = None

try:
    from services.linhas_cuidado_hospitalar import matriz_linhas_regional_df, ranking_linhas_criticas
except Exception:  # compatibilidade com versões anteriores
    matriz_linhas_regional_df = None
    ranking_linhas_criticas = None

try:
    from services.catalogo_indicadores import catalogo_indicadores_df
except Exception:
    catalogo_indicadores_df = None


FONTE_PADRAO = (
    "Dados simulados do protótipo. Fontes oficiais esperadas: CNES, SIH/SUS, SIA/SUS/APAC, "
    "Regulação/Fila, IBGE, SIM, SINASC, SINAN/SIVEP, SIGTAP, contratos, custos e validação SES/MT."
)


def _as_int(value, default: int = 0) -> int:
    try:
        if pd.isna(value):
            return default
        return int(round(float(value)))
    except Exception:
        return default


def _as_float(value, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


def _safe_col(df: pd.DataFrame, col: str, default=0):
    if col not in df.columns:
        df[col] = default
    return df


def hospitais_base_expandida() -> pd.DataFrame:
    """Inventário hospitalar padronizado para relatórios."""
    if inventario_expandido_df is not None:
        try:
            df = inventario_expandido_df().copy()
        except Exception:
            df = hospitais_df().copy()
    else:
        df = hospitais_df().copy()

    for col, default in {
        "nome": "",
        "municipio": "",
        "regiao": "",
        "macrorregiao": "",
        "tipo": "",
        "situacao": "",
        "vocacao_atual": "",
        "vocacao_proposta": "",
        "perfil": "",
        "pop_ref": 0,
        "leitos_totais": 0,
        "uti_total": 0,
        "producao_anual": 0,
        "ocupacao": 0,
        "custo_anual_estimado_mi": 0,
        "receita_anual_estimada_mi": 0,
        "gap_financiamento_mi": 0,
        "tempo_medio_permanencia_dias": 0,
        "giro_leitos_ano": 0,
        "risco_qualidade_eficiencia": "não classificado",
        "papel_rede": "papel não classificado",
        "recomendacao_cadastro_mae": "Validar dados oficiais e consolidar papel na rede.",
        "equipamentos_existentes_simulados": "validar equipamentos",
        "equipamentos_necessarios_preliminares": "validar necessidade",
    }.items():
        _safe_col(df, col, default)

    return df


def hpp_base_expandida() -> pd.DataFrame:
    """Base de HPP com nomes de colunas compatibilizados para relatório."""
    df = hpp_df().copy()
    for col, default in {
        "nome": "",
        "cnes": "",
        "municipio": "",
        "regiao": "",
        "leitos_informados": 0,
        "leitos_operacionais": 0,
        "producao_anual": 0,
        "ocupacao": 0,
        "distancia_resolutivo_min": 0,
        "servicos_declarados": "",
        "servicos_realizados": "",
        "equipe_minima": "não informado",
        "funciona_24h": "não informado",
        "funcionamento_24h": "não informado",
        "centro_cirurgico_ativo": "não informado",
        "parto": "não informado",
        "sala_estabilizacao": "não informado",
        "ambulancia": "não informado",
        "custo_mensal": 0,
        "essencialidade": "não classificada",
        "ociosidade": "não classificada",
        "confiabilidade": "não informada",
        "recomendacao": "exige validação técnica",
    }.items():
        _safe_col(df, col, default)

    if "funcionamento_24h" in df.columns and "funciona_24h" in df.columns:
        df["funcionamento_24h"] = df["funcionamento_24h"].where(df["funcionamento_24h"].astype(str) != "não informado", df["funciona_24h"])

    df["custo_anual_estimado_mi"] = (pd.to_numeric(df["custo_mensal"], errors="coerce").fillna(0) * 12 / 1_000_000).round(2)
    df["custo_por_producao_estimada"] = (
        pd.to_numeric(df["custo_mensal"], errors="coerce").fillna(0) * 12 /
        pd.to_numeric(df["producao_anual"], errors="coerce").replace(0, pd.NA)
    ).round(0)
    return df


def linhas_regional_df() -> pd.DataFrame:
    if matriz_linhas_regional_df is None:
        return pd.DataFrame()
    try:
        return matriz_linhas_regional_df().copy()
    except Exception:
        return pd.DataFrame()


def lacunas_regional_df() -> pd.DataFrame:
    if matriz_lacunas_regional is None:
        return pd.DataFrame()
    try:
        return matriz_lacunas_regional().copy()
    except Exception:
        return pd.DataFrame()


def _rank_lacunas_por_regiao(lacunas: pd.DataFrame) -> pd.DataFrame:
    if lacunas.empty or "regiao" not in lacunas.columns:
        return pd.DataFrame(columns=["regiao", "lacunas_altas_criticas", "lacunas_total"])
    f = lacunas.copy()
    grav_col = "gravidade" if "gravidade" in f.columns else "classificacao"
    if grav_col not in f.columns:
        f[grav_col] = "não classificada"
    crit = f[f[grav_col].astype(str).str.lower().str.contains("crítica|alta|grave", regex=True, na=False)]
    total = f.groupby("regiao", as_index=False).size().rename(columns={"size": "lacunas_total"})
    altas = crit.groupby("regiao", as_index=False).size().rename(columns={"size": "lacunas_altas_criticas"})
    out = total.merge(altas, on="regiao", how="left")
    out["lacunas_altas_criticas"] = out["lacunas_altas_criticas"].fillna(0).astype(int)
    return out


def _rank_linhas_por_regiao(linhas: pd.DataFrame) -> pd.DataFrame:
    if linhas.empty or "regiao" not in linhas.columns:
        return pd.DataFrame(columns=["regiao", "linhas_criticas", "score_resolutividade_medio"])
    f = linhas.copy()
    if "classificacao" not in f.columns:
        f["classificacao"] = "não classificada"
    if "score_resolutividade" not in f.columns:
        f["score_resolutividade"] = 0
    crit = f[f["classificacao"].astype(str).str.lower().str.contains("crítica|alta insuficiência", regex=True, na=False)]
    score = f.groupby("regiao", as_index=False).agg(score_resolutividade_medio=("score_resolutividade", "mean"))
    altas = crit.groupby("regiao", as_index=False).size().rename(columns={"size": "linhas_criticas"})
    out = score.merge(altas, on="regiao", how="left")
    out["linhas_criticas"] = out["linhas_criticas"].fillna(0).astype(int)
    out["score_resolutividade_medio"] = out["score_resolutividade_medio"].round(1)
    return out


def resumo_regional_df() -> pd.DataFrame:
    """Resumo consolidado por região para decisão técnica."""
    h = hospitais_base_expandida()
    hp = hpp_base_expandida()
    acesso = acessibilidade_municipios().copy()
    cap = capacidade_demanda_df().copy()
    lac = _rank_lacunas_por_regiao(lacunas_regional_df())
    lin = _rank_linhas_por_regiao(linhas_regional_df())

    reg_h = h.groupby("regiao", as_index=False).agg(
        hospitais=("nome", "count"),
        leitos_totais=("leitos_totais", "sum"),
        uti_total=("uti_total", "sum"),
        producao_anual=("producao_anual", "sum"),
        pop_referencia=("pop_ref", "sum"),
        custo_anual_estimado_mi=("custo_anual_estimado_mi", "sum"),
        gap_financiamento_mi=("gap_financiamento_mi", "sum"),
        ocupacao_media=("ocupacao", "mean"),
    )
    reg_hp = hp.groupby("regiao", as_index=False).agg(
        hpp=("nome", "count"),
        hpp_baixa_essencialidade=("essencialidade", lambda s: int(s.astype(str).str.lower().isin(["baixa", "média"]).sum())),
        hpp_ociosidade_alta=("ociosidade", lambda s: int(s.astype(str).str.lower().str.contains("alta", na=False).sum())),
        custo_hpp_anual_mi=("custo_anual_estimado_mi", "sum"),
    )
    if not acesso.empty:
        acesso["acesso_ruim"] = acesso["acessibilidade"].isin(["difícil", "crítica"])
        reg_a = acesso.groupby("regiao", as_index=False).agg(
            municipios_total=("municipio", "count"),
            municipios_acesso_ruim=("acesso_ruim", "sum"),
            pop_baixa_acessibilidade=("populacao", lambda s: int(s[acesso.loc[s.index, "acesso_ruim"]].sum())),
            tempo_max_min=("tempo_min", "max"),
            tempo_medio_min=("tempo_min", "mean"),
        )
    else:
        reg_a = pd.DataFrame(columns=["regiao", "municipios_total", "municipios_acesso_ruim", "pop_baixa_acessibilidade", "tempo_max_min", "tempo_medio_min"])

    if not cap.empty:
        cap["pressao_alta"] = cap["classificacao"].isin(["crítico", "sobrecarregado"])
        reg_c = cap.groupby("regiao", as_index=False).agg(
            score_pressao_medio=("score_pressao", "mean"),
            hospitais_pressao_alta=("pressao_alta", "sum"),
        )
    else:
        reg_c = pd.DataFrame(columns=["regiao", "score_pressao_medio", "hospitais_pressao_alta"])

    regioes = sorted(set(reg_h.get("regiao", [])).union(set(reg_a.get("regiao", []))).union(set(reg_c.get("regiao", []))))
    out = pd.DataFrame({"regiao": regioes})
    for frame in [reg_h, reg_hp, reg_a, reg_c, lac, lin]:
        if not frame.empty:
            out = out.merge(frame, on="regiao", how="left")

    for col in [
        "hospitais", "leitos_totais", "uti_total", "producao_anual", "pop_referencia", "hpp",
        "hpp_baixa_essencialidade", "hpp_ociosidade_alta", "municipios_total", "municipios_acesso_ruim",
        "pop_baixa_acessibilidade", "tempo_max_min", "tempo_medio_min", "score_pressao_medio",
        "hospitais_pressao_alta", "lacunas_altas_criticas", "lacunas_total", "linhas_criticas",
        "score_resolutividade_medio", "custo_anual_estimado_mi", "gap_financiamento_mi", "custo_hpp_anual_mi",
        "ocupacao_media",
    ]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0)

    out["leitos_por_10mil_ref"] = (out["leitos_totais"] / out["pop_referencia"].replace(0, pd.NA) * 10000).fillna(0).round(2)
    out["uti_por_100mil_ref"] = (out["uti_total"] / out["pop_referencia"].replace(0, pd.NA) * 100000).fillna(0).round(2)

    def score(r: pd.Series) -> float:
        acesso_score = min(30, _as_float(r.get("municipios_acesso_ruim")) * 4 + _as_float(r.get("tempo_max_min")) / 20)
        pressao_score = min(25, _as_float(r.get("score_pressao_medio")) / 4 + _as_float(r.get("hospitais_pressao_alta")) * 3)
        hpp_score = min(15, _as_float(r.get("hpp_ociosidade_alta")) * 4 + _as_float(r.get("hpp_baixa_essencialidade")) * 2)
        lacuna_score = min(20, _as_float(r.get("lacunas_altas_criticas")) * 2 + _as_float(r.get("linhas_criticas")) * 3)
        capacidade_score = 10 if _as_float(r.get("leitos_por_10mil_ref")) < 2.0 else 4
        return round(acesso_score + pressao_score + hpp_score + lacuna_score + capacidade_score, 1)

    out["score_prioridade_regional"] = out.apply(score, axis=1)

    def classe(s: float) -> str:
        if s >= 72:
            return "crítica"
        if s >= 55:
            return "alta"
        if s >= 38:
            return "moderada"
        return "monitoramento"

    out["classe_prioridade"] = out["score_prioridade_regional"].apply(classe)
    return out.sort_values("score_prioridade_regional", ascending=False).reset_index(drop=True)


def hospitais_relatorio_df() -> pd.DataFrame:
    h = hospitais_base_expandida().copy()
    cap = capacidade_demanda_df().copy()
    cols_cap = [c for c in ["nome", "score_pressao", "classificacao", "tempo_medio", "tempo_max", "municipios_dependentes", "pop_total_pressao"] if c in cap.columns]
    if cols_cap and "nome" in cols_cap:
        h = h.merge(cap[cols_cap].drop_duplicates("nome"), on="nome", how="left", suffixes=("", "_cap"))
    for col in ["score_pressao", "classificacao", "tempo_medio", "tempo_max", "municipios_dependentes", "pop_total_pressao"]:
        _safe_col(h, col, 0 if col != "classificacao" else "não classificado")
    return h


def recomendacoes_regiao(regiao: str, limite: int = 8) -> pd.DataFrame:
    try:
        rec = recomendacoes_estrategicas().copy()
    except Exception:
        return pd.DataFrame()
    if rec.empty or "regiao" not in rec.columns:
        return pd.DataFrame()
    return rec[rec["regiao"] == regiao].head(limite).copy()


def principais_lacunas_regiao(regiao: str, limite: int = 8) -> pd.DataFrame:
    lac = lacunas_regional_df()
    if lac.empty or "regiao" not in lac.columns:
        return pd.DataFrame()
    f = lac[lac["regiao"] == regiao].copy()
    if f.empty:
        return f
    ordem = {"crítica": 1, "alta": 2, "grave": 2, "moderada": 3, "baixa": 4}
    grav = "gravidade" if "gravidade" in f.columns else "classificacao" if "classificacao" in f.columns else None
    if grav:
        f["_ordem"] = f[grav].astype(str).str.lower().map(ordem).fillna(9)
        f = f.sort_values("_ordem")
    return f.head(limite)


def principais_linhas_regiao(regiao: str, limite: int = 8) -> pd.DataFrame:
    lin = linhas_regional_df()
    if lin.empty or "regiao" not in lin.columns:
        return pd.DataFrame()
    f = lin[lin["regiao"] == regiao].copy()
    if f.empty:
        return f
    if "score_resolutividade" in f.columns:
        f = f.sort_values("score_resolutividade")
    return f.head(limite)


def relatorio_regiao_markdown(regiao: str) -> str:
    resumo = resumo_regional_df()
    linha = resumo[resumo["regiao"] == regiao]
    r = linha.iloc[0].to_dict() if not linha.empty else {"regiao": regiao}

    h = hospitais_relatorio_df()
    hp = hpp_base_expandida()
    acesso = acessibilidade_municipios()
    ps = pares_sobreposicao(90)
    rh = h[h["regiao"] == regiao].copy()
    rhp = hp[hp["regiao"] == regiao].copy()
    ra = acesso[acesso["regiao"] == regiao].copy()
    lac = principais_lacunas_regiao(regiao, 6)
    lin = principais_linhas_regiao(regiao, 6)
    rec = recomendacoes_regiao(regiao, 6)
    sobre = ps[(ps["municipio_a"].isin(rh["municipio"])) | (ps["municipio_b"].isin(rh["municipio"]))] if not ps.empty and not rh.empty else pd.DataFrame()

    hospitais_relevantes = ", ".join(rh.sort_values("leitos_totais", ascending=False)["nome"].head(5).tolist()) if not rh.empty else "não informado"
    hpp_relevantes = ", ".join(rhp["nome"].head(5).tolist()) if not rhp.empty else "não informado"
    municipios_criticos = ", ".join(ra[ra["acessibilidade"].isin(["difícil", "crítica"])].sort_values("tempo_min", ascending=False)["municipio"].head(6).tolist()) if not ra.empty else "não informado"
    lacunas_txt = "; ".join([str(x) for x in (lac.get("item", lac.get("linha_cuidado", pd.Series(dtype=str))).head(5).tolist())]) if not lac.empty else "validar lacunas após carga oficial"
    linhas_txt = "; ".join(lin.get("linha_cuidado", pd.Series(dtype=str)).head(5).tolist()) if not lin.empty else "validar linhas após carga oficial"
    rec_txt = "\n".join([f"- {row.get('recomendacao', 'recomendação')} — {row.get('justificativa', 'sem justificativa detalhada')}" for _, row in rec.iterrows()]) or "- Validar dados oficiais antes de pactuar investimentos."

    return f"""
# Relatório Executivo Regional — {regiao}

## 1. Síntese da situação
A região apresenta **{_as_int(r.get('hospitais'))} hospital(is)** e **{_as_int(r.get('hpp'))} HPP**, com **{_as_int(r.get('leitos_totais'))} leitos totais simulados** e **{_as_int(r.get('uti_total'))} leitos de UTI**. O score regional de prioridade é **{_as_float(r.get('score_prioridade_regional')):.1f}**, com classificação **{r.get('classe_prioridade', 'não classificada')}**.

## 2. Hospitais e papel na rede
Hospitais com maior relevância/capacidade no recorte simulado: **{hospitais_relevantes}**.

A análise deve consolidar o papel de cada unidade como hospital local, regional, macrorregional, estadual estratégico ou alta complexidade, evitando duplicidade de investimento e fortalecendo fluxos resolutivos.

## 3. HPP e retaguarda territorial
HPP identificados: **{hpp_relevantes}**. Foram sinalizados **{_as_int(r.get('hpp_ociosidade_alta'))} HPP com ociosidade alta simulada** e **{_as_int(r.get('hpp_baixa_essencialidade'))} com essencialidade baixa/média**. A decisão deve considerar isolamento geográfico, distância ao hospital resolutivo, funcionamento 24h, equipe, produção, custo e necessidade de visita técnica.

## 4. Acessibilidade hospitalar
A região possui **{_as_int(r.get('municipios_acesso_ruim'))} município(s)** com acesso difícil/crítico e população estimada de **{_as_int(r.get('pop_baixa_acessibilidade')):,} habitantes** em baixa acessibilidade no protótipo. Maior tempo estimado: **{_as_int(r.get('tempo_max_min'))} minutos**. Municípios prioritários: **{municipios_criticos}**.

## 5. Capacidade x demanda
A pressão média dos hospitais é **{_as_float(r.get('score_pressao_medio')):.1f}**, com **{_as_int(r.get('hospitais_pressao_alta'))} hospital(is)** em situação crítica/sobrecarregada no protótipo. Leitos por 10 mil habitantes de referência: **{_as_float(r.get('leitos_por_10mil_ref')):.2f}**; UTI por 100 mil habitantes: **{_as_float(r.get('uti_por_100mil_ref')):.2f}**.

## 6. Lacunas de especialidades/procedimentos
Principais lacunas simuladas: **{lacunas_txt}**. Esta leitura deve ser substituída futuramente por CNES, habilitações, SIA/SUS, SIH/SUS, SIGTAP, regulação e contratualização.

## 7. Linhas de cuidado
Linhas de cuidado com menor resolutividade simulada: **{linhas_txt}**. Priorizar leitura integrada de materno-infantil, cardiovascular, AVC, trauma, oncologia, nefrologia, saúde mental, reabilitação, pessoa idosa e cuidados paliativos.

## 8. Sobreposição e desenho territorial
Foram identificados **{len(sobre)} par(es)** de hospitais próximos com potencial de análise de sobreposição/complementaridade. A recomendação não é fechamento automático, mas definição de papel, vocação, complementaridade e pactuação regional.

## 9. Recomendações preliminares para 2028
{rec_txt}

## 10. Recomendações estruturantes para 2041
- Consolidar rede hierarquizada, com hospitais regionais resolutivos e HPP essenciais qualificados.
- Reduzir vazios de UTI, diagnóstico, oncologia, neuro/AVC, trauma, hemodinâmica e reabilitação.
- Evitar implantação de hospitais municipais isolados quando houver alternativa regional mais resolutiva.
- Integrar planejamento hospitalar a transporte sanitário, regulação, telessaúde/teleUTI e projeções populacionais.

## 11. Fontes e limitações
{FONTE_PADRAO}

Este relatório é demonstrativo e não deve fundamentar decisão administrativa sem substituição por dados oficiais e validação técnica da SES/MT.
""".strip()


def relatorio_hospital_markdown(nome: str) -> str:
    h = hospitais_relatorio_df()
    row = h[h["nome"] == nome]
    if row.empty:
        return f"# Relatório Hospitalar — {nome}\n\nHospital não encontrado na base simulada."
    r = row.iloc[0]
    return f"""
# Relatório Hospitalar — {r.get('nome')}

## 1. Identificação
- Município: **{r.get('municipio')}**
- Região: **{r.get('regiao')}**
- Macrorregião: **{r.get('macrorregiao')}**
- Tipo: **{r.get('tipo')}**
- Situação: **{r.get('situacao')}**
- Papel preliminar na rede: **{r.get('papel_rede')}**

## 2. Capacidade instalada
- Leitos totais: **{_as_int(r.get('leitos_totais'))}**
- UTI total: **{_as_int(r.get('uti_total'))}**
- População de referência: **{_as_int(r.get('pop_ref')):,}**
- Produção anual simulada: **{_as_int(r.get('producao_anual')):,}**
- Ocupação simulada: **{_as_float(r.get('ocupacao')):.1f}%**

## 3. Vocação e serviços
- Perfil assistencial: **{r.get('perfil')}**
- Vocação atual: **{r.get('vocacao_atual')}**
- Vocação proposta: **{r.get('vocacao_proposta')}**
- Equipamentos existentes simulados: **{r.get('equipamentos_existentes_simulados')}**
- Equipamentos necessários preliminares: **{r.get('equipamentos_necessarios_preliminares')}**

## 4. Eficiência, qualidade e sustentabilidade
- Tempo médio de permanência simulado: **{_as_float(r.get('tempo_medio_permanencia_dias')):.1f} dias**
- Giro de leitos simulado: **{_as_float(r.get('giro_leitos_ano')):.1f}**
- Custo anual estimado: **R$ {_as_float(r.get('custo_anual_estimado_mi')):.1f} milhões**
- Receita anual estimada: **R$ {_as_float(r.get('receita_anual_estimada_mi')):.1f} milhões**
- Gap de financiamento estimado: **R$ {_as_float(r.get('gap_financiamento_mi')):.1f} milhões**
- Risco de qualidade/eficiência: **{r.get('risco_qualidade_eficiencia')}**

## 5. Pressão assistencial
- Score de pressão: **{_as_float(r.get('score_pressao')):.1f}**
- Classificação: **{r.get('classificacao')}**
- Tempo máximo dos municípios dependentes: **{_as_int(r.get('tempo_max'))} min**
- Municípios dependentes simulados: **{_as_int(r.get('municipios_dependentes'))}**

## 6. Recomendação preliminar
{r.get('recomendacao_cadastro_mae')}

## 7. Fontes e limitações
{FONTE_PADRAO}
""".strip()


def relatorio_hpp_markdown(nome: str) -> str:
    hp = hpp_base_expandida()
    row = hp[hp["nome"] == nome]
    if row.empty:
        return f"# Relatório HPP — {nome}\n\nHPP não encontrado na base simulada."
    r = row.iloc[0]
    return f"""
# Relatório HPP — {r.get('nome')}

## 1. Identificação
- CNES fictício: **{r.get('cnes')}**
- Município: **{r.get('municipio')}**
- Região: **{r.get('regiao')}**

## 2. Estrutura e funcionamento
- Leitos informados: **{_as_int(r.get('leitos_informados'))}**
- Leitos operacionais estimados: **{_as_int(r.get('leitos_operacionais'))}**
- Funcionamento 24h: **{r.get('funcionamento_24h')}**
- Equipe mínima: **{r.get('equipe_minima')}**
- Sala de estabilização: **{r.get('sala_estabilizacao')}**
- Ambulância: **{r.get('ambulancia')}**
- Centro cirúrgico ativo: **{r.get('centro_cirurgico_ativo')}**
- Parto: **{r.get('parto')}**

## 3. Produção, custo e essencialidade
- Produção anual simulada: **{_as_int(r.get('producao_anual')):,}**
- Taxa de ocupação simulada: **{_as_float(r.get('ocupacao')):.1f}%**
- Distância até hospital resolutivo: **{_as_int(r.get('distancia_resolutivo_min'))} min**
- Custo anual estimado: **R$ {_as_float(r.get('custo_anual_estimado_mi')):.2f} milhões**
- Essencialidade territorial: **{r.get('essencialidade')}**
- Grau de ociosidade: **{r.get('ociosidade')}**
- Confiabilidade dos dados: **{r.get('confiabilidade')}**

## 4. Serviços
- Serviços declarados: **{r.get('servicos_declarados')}**
- Serviços efetivamente realizados: **{r.get('servicos_realizados')}**

## 5. Recomendação preliminar
**{r.get('recomendacao')}**

A decisão final deve considerar visita técnica, validação de produção, escala médica, equipe de enfermagem, segurança assistencial, custo/benefício e alternativa regional.

## 6. Fontes e limitações
{FONTE_PADRAO}
""".strip()


def fontes_relatorio_df() -> pd.DataFrame:
    base = [
        {
            "bloco": "Capacidade instalada",
            "indicadores": "leitos, UTI, equipamentos, natureza, habilitações, força de trabalho",
            "fontes_oficiais_esperadas": "CNES; validação SES/MT; contratos/habilitações",
            "uso_no_relatorio": "dimensionar suficiência, papel regional e necessidade de expansão",
        },
        {
            "bloco": "Produção e eficiência",
            "indicadores": "internações, produção ambulatorial/hospitalar, ocupação, permanência média, giro de leitos",
            "fontes_oficiais_esperadas": "SIH/SUS; SIA/SUS/APAC; sistemas estaduais; censo hospitalar",
            "uso_no_relatorio": "identificar sobrecarga, ociosidade, baixa eficiência e gargalos",
        },
        {
            "bloco": "Acessibilidade territorial",
            "indicadores": "tempo/distância até hospital resolutivo, população descoberta, área de influência",
            "fontes_oficiais_esperadas": "IBGE; georreferenciamento SES/MT; malha viária; regulação/remoções",
            "uso_no_relatorio": "identificar vazios, isolamento e necessidade de transporte sanitário/polos regionais",
        },
        {
            "bloco": "Lacunas assistenciais",
            "indicadores": "especialidades ausentes, procedimentos descobertos, serviços estratégicos",
            "fontes_oficiais_esperadas": "CNES; SIGTAP; SIA/SUS; SIH/SUS; regulação; contratualização",
            "uso_no_relatorio": "separar existência de hospital de resolutividade real por serviço/procedimento",
        },
        {
            "bloco": "Linhas de cuidado",
            "indicadores": "resolutividade materno-infantil, cardiovascular, AVC, trauma, oncologia, nefrologia, saúde mental e reabilitação",
            "fontes_oficiais_esperadas": "CNES; SIH/SUS; SIA/SUS/APAC; SIM; SINASC; SINAN/SIVEP; regulação",
            "uso_no_relatorio": "priorizar expansão e reorganização por necessidade clínica e epidemiológica",
        },
        {
            "bloco": "Sustentabilidade financeira",
            "indicadores": "custo, receita, repasses, gap de financiamento e custo por produção",
            "fontes_oficiais_esperadas": "FNS; SIOPS; fundos estadual/municipais; contratos; contabilidade hospitalar",
            "uso_no_relatorio": "apoiar carteira de investimentos, custeio e pactuação interfederativa",
        },
    ]
    df = pd.DataFrame(base)
    if catalogo_indicadores_df is not None:
        try:
            cat = catalogo_indicadores_df()
            # Apenas sinaliza que há catálogo, sem depender de colunas específicas.
            df["referencia_metodologica"] = "Catálogo interno inspirado na lógica Ripsa/Livro Verde; ver tela Indicadores, Fontes e Metodologia."
        except Exception:
            df["referencia_metodologica"] = "Catálogo interno de fontes e indicadores."
    else:
        df["referencia_metodologica"] = "Catálogo interno de fontes e indicadores."
    return df


def roteiro_validacao_df() -> pd.DataFrame:
    rows = [
        [1, "Validar cadastro de hospitais e HPP", "CNES + validação SES/MT", "nome, CNES, endereço, coordenadas, tipo, gestão, leitos, UTI, serviços"],
        [2, "Validar produção e ocupação", "SIH/SUS + SIA/SUS + censo hospitalar", "internações, consultas, exames, saídas, permanência, ocupação e giro"],
        [3, "Validar serviços estratégicos", "CNES + habilitações + SIGTAP + regulação", "oncologia, hemodinâmica, AVC, neurocirurgia, trauma, nefrologia, reabilitação"],
        [4, "Validar HPP", "formulário SES/MT + visita técnica", "funcionamento 24h, equipe, serviços reais, custo, segurança e essencialidade"],
        [5, "Validar acessibilidade", "georreferenciamento + malha viária + regulação/remoção", "tempo real de deslocamento, vazios, áreas de influência e transporte"],
        [6, "Validar custos e financiamento", "FNS, SIOPS, contratos, fundos de saúde", "custeio, receita, contrapartidas, repasses e sustentabilidade"],
        [7, "Consolidar recomendações", "CIR/CIB + áreas técnicas SES/MT", "fortalecer, ampliar, converter, integrar, pactuar ou visitar tecnicamente"],
    ]
    return pd.DataFrame(rows, columns=["etapa", "ação", "fonte/ator", "o que validar"])
