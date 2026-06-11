from __future__ import annotations

import math
from typing import Dict, Iterable

import numpy as np
import pandas as pd

from services.rede_hospitalar_dados import capacidade_demanda_df


DEFAULT_PARAMS = {
    "leitos_100k_alvo": 185,
    "uti_100k_alvo": 12,
    "ocupacao_segura": 85,
    "producao_leito_alvo": 185,
    "tempo_critico_min": 120,
}

HORIZONTES_PLANO_DIRETOR = [
    {
        "ordem": 1,
        "prazo": "Curto prazo",
        "periodo": "situação atual/primeiro ciclo",
        "ano_referencia": 2026,
        "campo_necessidade": "leitos_necessarios_2026",
        "campo_deficit": "deficit_leitos_2026",
    },
    {
        "ordem": 2,
        "prazo": "Médio prazo",
        "periodo": "ciclo intermediário de reorganização",
        "ano_referencia": 2028,
        "campo_necessidade": "leitos_necessarios_2028",
        "campo_deficit": "deficit_leitos_2028",
    },
    {
        "ordem": 3,
        "prazo": "Longo prazo",
        "periodo": "horizonte estruturante de 15 anos",
        "ano_referencia": 2041,
        "campo_necessidade": "leitos_necessarios_2041",
        "campo_deficit": "deficit_leitos_2041",
    },
]


def _safe_num(series: pd.Series, default: float = 0) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(default)


def _get_params(params: Dict[str, float] | None = None) -> Dict[str, float]:
    out = DEFAULT_PARAMS.copy()
    if params:
        out.update({k: v for k, v in params.items() if v is not None})
    return out


def preparar_capacidade_analitica(params: Dict[str, float] | None = None) -> pd.DataFrame:
    """Retorna a base hospitalar qualificada para análise de capacidade x demanda.

    Os valores atuais são simulados, mas a estrutura foi preparada para substituição
    por CNES, SIH/SUS, regulação/fila, custos e projeções populacionais.
    """
    p = _get_params(params)
    df = capacidade_demanda_df().copy()

    # Compatibilidade defensiva para versões anteriores da base simulada.
    for col, default in {
        "leitos_totais": 0,
        "uti_total": 0,
        "pop_total_pressao": 0,
        "pop_ref": 0,
        "pop_acesso": 0,
        "producao_anual": 0,
        "ocupacao": 0,
        "tempo_medio": 0,
        "tempo_max": 0,
        "score_pressao": 0,
    }.items():
        if col not in df.columns:
            df[col] = default
        df[col] = _safe_num(df[col], default)

    if "producao_por_leito" not in df.columns:
        df["producao_por_leito"] = df["producao_anual"] / df["leitos_totais"].replace(0, np.nan)
    df["producao_por_leito"] = _safe_num(df["producao_por_leito"], 0)

    if "classificacao" not in df.columns:
        df["classificacao"] = "não classificado"

    # Indicadores principais.
    df["leitos_por_100k"] = (df["leitos_totais"] / df["pop_total_pressao"].replace(0, np.nan) * 100000).round(1)
    df["uti_por_100k"] = (df["uti_total"] / df["pop_total_pressao"].replace(0, np.nan) * 100000).round(1)
    df["internacoes_100hab_sim"] = (df["producao_anual"] / df["pop_total_pressao"].replace(0, np.nan) * 100).round(2)
    df["giro_leitos_sim"] = (df["producao_anual"] / df["leitos_totais"].replace(0, np.nan)).round(1)
    df["tempo_medio_permanencia_sim"] = ((df["ocupacao"] / 100 * 365) / df["giro_leitos_sim"].replace(0, np.nan)).round(1)

    # Suficiência estimada.
    df["leitos_necessarios_2026"] = np.ceil(df["pop_total_pressao"] / 100000 * float(p["leitos_100k_alvo"])).fillna(0).astype(int)
    df["uti_necessaria_2026"] = np.ceil(df["pop_total_pressao"] / 100000 * float(p["uti_100k_alvo"])).fillna(0).astype(int)
    df["deficit_leitos_2026"] = (df["leitos_necessarios_2026"] - df["leitos_totais"]).clip(lower=0).round(0).astype(int)
    df["superavit_leitos_2026"] = (df["leitos_totais"] - df["leitos_necessarios_2026"]).clip(lower=0).round(0).astype(int)
    df["deficit_uti_2026"] = (df["uti_necessaria_2026"] - df["uti_total"]).clip(lower=0).round(0).astype(int)

    # Produção e eficiência simulada.
    df["producao_esperada_por_leitos"] = (df["leitos_totais"] * float(p["producao_leito_alvo"])).round(0).astype(int)
    df["gap_producao_sim"] = (df["producao_esperada_por_leitos"] - df["producao_anual"]).round(0).astype(int)
    df["indice_uso_capacidade"] = (df["producao_anual"] / df["producao_esperada_por_leitos"].replace(0, np.nan) * 100).round(1)

    # Custos simulados para apoiar comparação, não decisão final.
    df["custo_anual_estimado_mi"] = ((df["producao_anual"] * 2250 + df["leitos_totais"] * 90000 + df["uti_total"] * 850000) / 1_000_000).round(1)
    df["custo_por_internacao_sim"] = ((df["custo_anual_estimado_mi"] * 1_000_000) / df["producao_anual"].replace(0, np.nan)).round(0)

    # Pressão por urgência/acesso combina ocupação, UTI, tempo e deficit.
    df["indice_urgencia_acesso"] = (
        df["ocupacao"].clip(0, 120) * 0.42
        + df["tempo_max"].clip(0, 240) * 0.18
        + (df["deficit_uti_2026"] > 0).astype(int) * 12
        + (df["deficit_leitos_2026"] > 0).astype(int) * 10
    ).round(1)

    def classe_suficiencia(row: pd.Series) -> str:
        if row["deficit_leitos_2026"] >= 80 or row["deficit_uti_2026"] >= 10 or row["ocupacao"] >= 95:
            return "crítica"
        if row["deficit_leitos_2026"] >= 35 or row["deficit_uti_2026"] >= 5 or row["ocupacao"] >= 88:
            return "alta pressão"
        if row["deficit_leitos_2026"] > 0 or row["ocupacao"] >= 78:
            return "atenção"
        if row["ocupacao"] < 45 and row["indice_uso_capacidade"] < 55:
            return "possível ociosidade"
        return "adequada"

    df["classe_suficiencia"] = df.apply(classe_suficiencia, axis=1)

    def decisao_2028(row: pd.Series) -> str:
        if row["classe_suficiencia"] == "crítica":
            return "ampliar capacidade e reorganizar fluxos até 2028"
        if row["deficit_uti_2026"] >= 5:
            return "priorizar UTI e retaguarda clínica/cirúrgica"
        if row["tempo_max"] >= p["tempo_critico_min"] and row["ocupacao"] >= 85:
            return "fortalecer polo e transporte sanitário regional"
        if row["classe_suficiencia"] == "possível ociosidade":
            return "reavaliar perfil, contratualização e produção"
        if row["classe_suficiencia"] == "alta pressão":
            return "ampliar leitos seletivamente e qualificar gestão de leitos"
        return "manter, monitorar e qualificar produção"

    df["decisao_2028"] = df.apply(decisao_2028, axis=1)

    # Projeções simples para 2028 e 2041.
    if "crescimento" not in df.columns:
        df["crescimento"] = "médio"
    fator_crescimento = {"baixo": 1.03, "médio": 1.07, "alto": 1.12, "muito alto": 1.18}
    fator_2041 = {"baixo": 1.18, "médio": 1.34, "alto": 1.52, "muito alto": 1.75}
    df["fator_2028"] = df["crescimento"].map(fator_crescimento).fillna(1.07)
    df["fator_2041"] = df["crescimento"].map(fator_2041).fillna(1.34)
    df["leitos_necessarios_2028"] = np.ceil(df["leitos_necessarios_2026"] * df["fator_2028"]).astype(int)
    df["leitos_necessarios_2041"] = np.ceil(df["leitos_necessarios_2026"] * df["fator_2041"]).astype(int)
    df["deficit_leitos_2028"] = (df["leitos_necessarios_2028"] - df["leitos_totais"]).clip(lower=0).astype(int)
    df["deficit_leitos_2041"] = (df["leitos_necessarios_2041"] - df["leitos_totais"]).clip(lower=0).astype(int)

    df["recomendacao_2041"] = np.where(
        df["deficit_leitos_2041"] >= 120,
        "novo arranjo regional/expansão estruturante no horizonte de 15 anos",
        np.where(
            df["deficit_leitos_2041"] >= 50,
            "planejar ampliação progressiva e vocação regional",
            np.where(df["classe_suficiencia"] == "possível ociosidade", "redesenhar papel assistencial e integrar rede regional", "monitorar tendência e manter qualificação"),
        ),
    )

    # Preencher NaNs numéricos finais.
    for col in [
        "leitos_por_100k",
        "uti_por_100k",
        "internacoes_100hab_sim",
        "giro_leitos_sim",
        "tempo_medio_permanencia_sim",
        "indice_uso_capacidade",
        "custo_por_internacao_sim",
    ]:
        df[col] = _safe_num(df[col], 0)

    return df.sort_values(["classe_suficiencia", "indice_urgencia_acesso"], ascending=[True, False]).reset_index(drop=True)


def regioes_capacidade_analitica(params: Dict[str, float] | None = None) -> pd.DataFrame:
    df = preparar_capacidade_analitica(params)
    reg = df.groupby("regiao", as_index=False).agg(
        hospitais=("nome", "count"),
        pop_pressao=("pop_total_pressao", "sum"),
        leitos=("leitos_totais", "sum"),
        uti=("uti_total", "sum"),
        producao=("producao_anual", "sum"),
        deficit_leitos_2026=("deficit_leitos_2026", "sum"),
        deficit_uti_2026=("deficit_uti_2026", "sum"),
        deficit_leitos_2028=("deficit_leitos_2028", "sum"),
        deficit_leitos_2041=("deficit_leitos_2041", "sum"),
        tempo_max=("tempo_max", "max"),
        ocupacao_media=("ocupacao", "mean"),
        indice_urgencia_acesso=("indice_urgencia_acesso", "mean"),
        custo_estimado_mi=("custo_anual_estimado_mi", "sum"),
    )
    reg["leitos_100k"] = (reg["leitos"] / reg["pop_pressao"].replace(0, np.nan) * 100000).round(1)
    reg["uti_100k"] = (reg["uti"] / reg["pop_pressao"].replace(0, np.nan) * 100000).round(1)
    reg["internacoes_100hab_sim"] = (reg["producao"] / reg["pop_pressao"].replace(0, np.nan) * 100).round(2)
    reg["ocupacao_media"] = reg["ocupacao_media"].round(1)
    reg["indice_urgencia_acesso"] = reg["indice_urgencia_acesso"].round(1)

    def classe_regional(row: pd.Series) -> str:
        if row["deficit_leitos_2026"] >= 120 or row["deficit_uti_2026"] >= 12 or row["indice_urgencia_acesso"] >= 90:
            return "crítica"
        if row["deficit_leitos_2026"] >= 60 or row["deficit_uti_2026"] >= 6 or row["ocupacao_media"] >= 88:
            return "alta pressão"
        if row["deficit_leitos_2026"] > 0 or row["tempo_max"] >= 120:
            return "atenção"
        return "adequada"

    reg["classe_regional"] = reg.apply(classe_regional, axis=1)
    return reg.sort_values(["classe_regional", "deficit_leitos_2026"], ascending=[True, False]).reset_index(drop=True)


def matriz_horizontes(params: Dict[str, float] | None = None) -> pd.DataFrame:
    df = preparar_capacidade_analitica(params)
    rows = []
    for _, r in df.iterrows():
        for h in HORIZONTES_PLANO_DIRETOR:
            prazo = h["prazo"]
            decisao = r["recomendacao_2041"] if prazo == "Longo prazo" else r["decisao_2028"]
            rows.append(
                {
                    "ordem": h["ordem"],
                    "prazo": prazo,
                    "periodo": h["periodo"],
                    "ano_referencia": h["ano_referencia"],
                    "hospital": r["nome"],
                    "municipio": r["municipio"],
                    "regiao": r["regiao"],
                    "leitos_existentes": int(r["leitos_totais"]),
                    "leitos_necessarios": int(r[h["campo_necessidade"]]),
                    "deficit_leitos": int(r[h["campo_deficit"]]),
                    "ocupacao_atual": float(r["ocupacao"]),
                    "decisao": decisao,
                }
            )
    return pd.DataFrame(rows)


def recomendacoes_capacidade(params: Dict[str, float] | None = None) -> pd.DataFrame:
    df = preparar_capacidade_analitica(params)
    rows = []
    for _, r in df.iterrows():
        if r["classe_suficiencia"] in ["crítica", "alta pressão"] or r["deficit_uti_2026"] > 0:
            prioridade = "alta" if r["classe_suficiencia"] == "crítica" or r["deficit_uti_2026"] >= 5 else "média"
            rows.append(
                {
                    "prioridade": prioridade,
                    "regiao": r["regiao"],
                    "unidade": r["nome"],
                    "recomendacao": r["decisao_2028"],
                    "justificativa": (
                        f"Capacidade x demanda: deficit estimado de {int(r['deficit_leitos_2026'])} leitos e "
                        f"{int(r['deficit_uti_2026'])} UTI no curto prazo; ocupação simulada {float(r['ocupacao']):.0f}% "
                        f"e tempo máximo de acesso {float(r['tempo_max']):.0f} min."
                    ),
                    "horizonte": "curto/médio prazo",
                }
            )
        elif r["classe_suficiencia"] == "possível ociosidade":
            rows.append(
                {
                    "prioridade": "média",
                    "regiao": r["regiao"],
                    "unidade": r["nome"],
                    "recomendacao": "reavaliar perfil, produção e contratualização",
                    "justificativa": (
                        f"Possível ociosidade: ocupação simulada {float(r['ocupacao']):.0f}%, "
                        f"uso da capacidade {float(r['indice_uso_capacidade']):.0f}% e custo por internação estimado R$ {float(r['custo_por_internacao_sim']):,.0f}."
                    ).replace(",", "."),
                    "horizonte": "curto/médio prazo",
                }
            )
    return pd.DataFrame(rows)


def metodologia_capacidade_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "indicador": "Leitos hospitalares por população",
                "referencia": "REC.2.01 — Livro Verde/Ripsa",
                "formula_no_prototipo": "leitos totais / população de pressão x 100.000",
                "fonte_futura": "CNES leitos + IBGE/projeções populacionais + pactuação/regulação SES/MT",
                "uso": "medir suficiência regional de capacidade instalada",
                "limite": "leito cadastrado não garante leito operacional; requer validação local",
            },
            {
                "indicador": "Taxa de internações hospitalares SUS",
                "referencia": "COB.2.01 — Livro Verde/Ripsa",
                "formula_no_prototipo": "produção anual simulada / população de pressão x 100",
                "fonte_futura": "SIH/SUS por residência e por local de internação",
                "uso": "aproximar demanda e produção hospitalar",
                "limite": "não mede demanda reprimida nem fila regulatória",
            },
            {
                "indicador": "Giro de leitos",
                "referencia": "Indicador gerencial hospitalar — PDR/SES",
                "formula_no_prototipo": "produção anual / leitos totais",
                "fonte_futura": "SIH/SUS, censo hospitalar, produção estadual e validação hospitalar",
                "uso": "avaliar eficiência de uso da capacidade",
                "limite": "depende do perfil assistencial e da complexidade dos casos",
            },
            {
                "indicador": "Tempo médio de permanência",
                "referencia": "Indicador gerencial hospitalar — PDR/SES",
                "formula_no_prototipo": "dias ocupados estimados / saídas hospitalares simuladas",
                "fonte_futura": "SIH/SUS, prontuário/produção hospitalar, censo hospitalar",
                "uso": "identificar risco de baixa rotatividade, complexidade elevada ou gargalo de alta",
                "limite": "precisa ser analisado por clínica, procedimento e complexidade",
            },
            {
                "indicador": "Deficit estimado de leitos/UTI",
                "referencia": "Indicador composto MAC.SES.03 — protótipo",
                "formula_no_prototipo": "necessidade estimada por parâmetro ajustável - capacidade existente",
                "fonte_futura": "CNES, IBGE, regulação, SIH/SUS e parâmetros pactuados pela SES/MT",
                "uso": "apoiar carteira de expansão e reorganização até curto, médio e longo prazo",
                "limite": "não substitui estudo assistencial, sanitário, econômico e de força de trabalho",
            },
        ]
    )
