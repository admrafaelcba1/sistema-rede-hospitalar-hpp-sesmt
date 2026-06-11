from __future__ import annotations

import pandas as pd

from services.rede_hospitalar_dados import municipios_df, hospitais_df, hpp_df, haversine_km
from services.localizacao_hospitalar import (
    candidatos_localizacao_hospitalar,
    municipios_no_raio_do_polo,
    hospitais_no_entorno_do_polo,
)
from services.solicitacoes_hospital import municipios_solicitantes_df

try:
    from services.simulador_rede import carteira_recomendada_top
except Exception:  # pragma: no cover
    carteira_recomendada_top = None


HORIZONTES = {
    "Curto prazo": "1 a 2 anos — pactuação, qualificação de fluxo, estabilização, transporte e ajustes de perfil.",
    "Médio prazo": "3 a 5 anos — ampliação de capacidade, equipamentos, especialistas, leitos e fortalecimento regional.",
    "Longo prazo": "6 a 15 anos — novo arranjo assistencial, implantação estruturante e redesenho macrorregional.",
}


def _classe_prioridade(score: float) -> str:
    if score >= 80:
        return "crítica"
    if score >= 65:
        return "alta"
    if score >= 50:
        return "moderada"
    return "baixa"


def _horizonte_decisao(decisao: str, prioridade: str) -> str:
    decisao_l = str(decisao).lower()
    if "novo hospital" in decisao_l or "implantação" in decisao_l or "implantar" in decisao_l:
        return "Longo prazo"
    if "fortalecer" in decisao_l or "ampliar" in decisao_l:
        return "Médio prazo" if prioridade in ["alta", "crítica"] else "Curto prazo"
    if "evitar" in decisao_l or "duplicidade" in decisao_l or "pactuar" in decisao_l:
        return "Curto prazo"
    if "hpp" in decisao_l or "estabilização" in decisao_l or "transporte" in decisao_l:
        return "Curto prazo"
    return "Médio prazo"


def _decisao_principal(row: pd.Series) -> str:
    rec = str(row.get("recomendacao_localizacao", "")).lower()
    sol = str(row.get("decisao_preliminar", "")).lower()
    risco = str(row.get("risco_sobreposicao", "")).lower()
    tem_res = str(row.get("hospital_resolutivo_no_polo", "")).lower()
    tem_hpp = str(row.get("possui_hpp", "")).lower()
    tempo = float(row.get("tempo_hospital_resolutivo_min", 0) or 0)
    pop = int(row.get("pop_aglomerada_raio", 0) or 0)

    if "evitar" in sol or risco == "alto":
        return "Evitar duplicidade e pactuar referência regional"
    if ("novo hospital" in rec or "implantação" in rec or "estudar implantação" in sol) and pop >= 110000 and tempo >= 110:
        return "Estudar implantação regional estruturante"
    if tem_res == "sim" and row.get("classe_prioridade") in ["crítica", "alta"]:
        return "Fortalecer hospital existente como referência regional"
    if tem_hpp == "sim" and row.get("classe_prioridade") in ["alta", "moderada", "crítica"]:
        return "Qualificar HPP ou unidade local como estabilização/retaguarda"
    if tempo >= 120:
        return "Priorizar estabilização, transporte sanitário e fluxo pactuado"
    return "Monitorar crescimento, fluxos e evitar expansão sem evidência"


def planejamento_integrado_df(raio_km: float = 140, raio_sobreposicao_km: float = 90) -> pd.DataFrame:
    """Consolida localização hospitalar, solicitações municipais e simulação territorial.

    A matriz é demonstrativa. Ela organiza evidências para orientar decisão técnica:
    construir, fortalecer, qualificar HPP, pactuar referência, evitar duplicidade ou monitorar.
    """
    loc = candidatos_localizacao_hospitalar(raio_km=raio_km).copy()
    sol = municipios_solicitantes_df(raio_pop_km=raio_km, raio_sobreposicao_km=raio_sobreposicao_km).copy()

    loc = loc.rename(columns={
        "polo_candidato": "municipio",
        "recomendacao": "recomendacao_localizacao",
        "justificativa": "justificativa_localizacao",
    })

    cols_sol = [
        "municipio", "score_pedido_hospital", "prioridade_analise", "decisao_preliminar",
        "recomendacao_tecnica", "justificativa", "risco_sobreposicao", "resolutivos_ate_90km",
    ]
    sol = sol[[c for c in cols_sol if c in sol.columns]].copy()
    sol = sol.rename(columns={
        "justificativa": "justificativa_solicitacao",
        "risco_sobreposicao": "risco_sobreposicao_solicitacao",
    })

    df = loc.merge(sol, on="municipio", how="left")
    if "risco_sobreposicao_solicitacao" in df.columns:
        df["risco_sobreposicao"] = df["risco_sobreposicao_solicitacao"].fillna(df.get("risco_sobreposicao", "baixo"))

    df["score_solicitacao"] = pd.to_numeric(df.get("score_pedido_hospital"), errors="coerce").fillna(0)
    df["score_territorial"] = (
        pd.to_numeric(df["score_localizacao"], errors="coerce").fillna(0) * 0.62
        + df["score_solicitacao"] * 0.38
    ).round(1)
    df["classe_prioridade_integrada"] = df["score_territorial"].apply(_classe_prioridade)
    df["decisao_recomendada"] = df.apply(_decisao_principal, axis=1)
    df["horizonte_recomendado"] = df.apply(lambda r: _horizonte_decisao(r["decisao_recomendada"], r["classe_prioridade_integrada"]), axis=1)

    df["evidencia_resumida"] = df.apply(
        lambda r: (
            f"{int(r['pop_aglomerada_raio']):,} hab. no raio simulado; "
            f"{int(r['municipios_no_raio'])} município(s); "
            f"acesso atual {r['classe_acesso_atual']} ({int(r['tempo_hospital_resolutivo_min'])} min); "
            f"sobreposição {r['risco_sobreposicao']}."
        ).replace(",", "."),
        axis=1,
    )
    df["fonte_metodo"] = "Dados simulados; lógica territorial baseada em população agregada, acessibilidade, oferta hospitalar, HPP, sobreposição e solicitações municipais."

    keep = [
        "municipio", "regiao", "macrorregiao", "lat", "lon", "pop_municipio", "pop_aglomerada_raio",
        "municipios_no_raio", "crescimento", "tempo_hospital_resolutivo_min", "classe_acesso_atual",
        "hospital_resolutivo_mais_proximo", "hospital_resolutivo_no_polo", "possui_hpp",
        "hospitais_resolutivos_ate_90km", "risco_sobreposicao", "score_localizacao",
        "score_solicitacao", "score_territorial", "classe_prioridade_integrada", "decisao_recomendada",
        "horizonte_recomendado", "evidencia_resumida", "recomendacao_localizacao", "decisao_preliminar",
        "recomendacao_tecnica", "fonte_metodo",
    ]
    keep = [c for c in keep if c in df.columns]
    return df[keep].sort_values(["score_territorial", "pop_aglomerada_raio"], ascending=[False, False]).reset_index(drop=True)


def carteira_decisao_territorial(raio_km: float = 140, raio_sobreposicao_km: float = 90) -> pd.DataFrame:
    df = planejamento_integrado_df(raio_km, raio_sobreposicao_km).copy()
    rows = []
    for _, r in df.iterrows():
        prioridade = r["classe_prioridade_integrada"]
        if prioridade == "baixa":
            continue
        decisao = r["decisao_recomendada"]
        custo = estimar_custo_decisao(decisao, prioridade)
        rows.append({
            "polo/município": r["municipio"],
            "região": r["regiao"],
            "macrorregião": r["macrorregiao"],
            "decisão recomendada": decisao,
            "prioridade": prioridade,
            "horizonte": r["horizonte_recomendado"],
            "população beneficiada estimada": int(r["pop_aglomerada_raio"]),
            "municípios considerados": int(r["municipios_no_raio"]),
            "tempo atual até resolutivo (min)": int(r["tempo_hospital_resolutivo_min"]),
            "custo preliminar estimado (R$ mi)": custo,
            "evidência": r["evidencia_resumida"],
        })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(["prioridade", "população beneficiada estimada"], ascending=[True, False]).reset_index(drop=True)


def estimar_custo_decisao(decisao: str, prioridade: str) -> float:
    d = str(decisao).lower()
    fator = 1.15 if prioridade == "crítica" else 1.0 if prioridade == "alta" else 0.82
    if "implantação" in d or "estruturante" in d:
        return round(155 * fator, 1)
    if "fortalecer" in d:
        return round(62 * fator, 1)
    if "hpp" in d or "estabilização" in d or "retaguarda" in d:
        return round(24 * fator, 1)
    if "transporte" in d or "fluxo" in d:
        return round(12 * fator, 1)
    if "duplicidade" in d or "pactuar" in d:
        return round(4.5 * fator, 1)
    return round(6 * fator, 1)


def resumo_por_tipo_decisao(raio_km: float = 140, raio_sobreposicao_km: float = 90) -> pd.DataFrame:
    df = planejamento_integrado_df(raio_km, raio_sobreposicao_km)
    if df.empty:
        return pd.DataFrame()
    return (
        df.groupby(["decisao_recomendada", "horizonte_recomendado"], as_index=False)
        .agg(
            polos=("municipio", "count"),
            populacao_agregada=("pop_aglomerada_raio", "sum"),
            score_medio=("score_territorial", "mean"),
            tempo_medio_min=("tempo_hospital_resolutivo_min", "mean"),
        )
        .assign(score_medio=lambda x: x["score_medio"].round(1), tempo_medio_min=lambda x: x["tempo_medio_min"].round(0))
        .sort_values(["score_medio", "populacao_agregada"], ascending=[False, False])
        .reset_index(drop=True)
    )


def obter_contexto_polo(polo: str, raio_km: float = 140) -> dict:
    df = planejamento_integrado_df(raio_km)
    row = df[df["municipio"] == polo]
    municipios = municipios_no_raio_do_polo(polo, raio_km=raio_km)
    hospitais = hospitais_no_entorno_do_polo(polo, raio_km=120)
    hpps = hpp_df()
    hpps_polo = hpps[hpps["municipio"].isin(municipios["municipio"].tolist())] if not municipios.empty else pd.DataFrame()
    return {
        "polo": row.iloc[0].to_dict() if not row.empty else {},
        "municipios": municipios,
        "hospitais": hospitais,
        "hpps": hpps_polo,
    }


def nota_tecnica_polo(polo: str, raio_km: float = 140) -> str:
    ctx = obter_contexto_polo(polo, raio_km)
    r = ctx.get("polo", {})
    if not r:
        return "Polo não encontrado."
    municipios = ctx["municipios"]
    hospitais = ctx["hospitais"]
    hpps = ctx["hpps"]
    municipios_lista = ", ".join(municipios["municipio"].head(12).tolist()) if not municipios.empty else "não identificado"
    hospitais_lista = ", ".join(hospitais["hospital"].head(8).tolist()) if not hospitais.empty else "sem hospital no entorno simulado"
    hpp_lista = ", ".join(hpps["nome"].head(8).tolist()) if not hpps.empty else "sem HPP identificado no raio simulado"

    return f"""# Nota técnica preliminar — Planejamento Territorial da Rede Hospitalar

## Polo/município avaliado
**{polo}** — Região de Saúde: **{r.get('regiao', 'não informado')}** | Macrorregião: **{r.get('macrorregiao', 'não informado')}**

## Síntese territorial
- População municipal simulada: **{int(r.get('pop_municipio', 0)):,} habitantes**
- População agregada no raio simulado: **{int(r.get('pop_aglomerada_raio', 0)):,} habitantes**
- Municípios considerados no raio: **{int(r.get('municipios_no_raio', 0))}**
- Tempo estimado até hospital resolutivo: **{int(r.get('tempo_hospital_resolutivo_min', 0))} minutos**
- Classe de acesso atual: **{r.get('classe_acesso_atual', 'não informado')}**
- Risco de sobreposição: **{r.get('risco_sobreposicao', 'não informado')}**

## Decisão preliminar recomendada
**{r.get('decisao_recomendada', 'não informado')}**

Prioridade integrada: **{r.get('classe_prioridade_integrada', 'não informado')}**  
Horizonte recomendado: **{r.get('horizonte_recomendado', 'não informado')}**

## Evidências consideradas
{r.get('evidencia_resumida', '')}

Municípios no raio simulado: {municipios_lista}.

Hospitais no entorno simulado: {hospitais_lista}.

HPP identificados no raio simulado: {hpp_lista}.

## Encaminhamentos sugeridos
1. Validar a população de referência e os fluxos reais de deslocamento.
2. Conferir CNES, leitos, equipamentos, habilitações, produção SIH/SIA e dados de regulação.
3. Avaliar se a demanda exige implantação, fortalecimento, qualificação de HPP, transporte sanitário ou pactuação regional.
4. Submeter a análise para validação técnica SES/MT e pactuação regional quando aplicável.

## Fontes e limitações
Dados simulados e coordenadas aproximadas. A lógica metodológica combina população agregada, acessibilidade, oferta hospitalar, HPP, risco de sobreposição e solicitações municipais. Substituir por IBGE, CNES, SIH/SUS, SIA/SUS, regulação estadual, dados financeiros e validação de campo antes de decisão.
""".replace(",", ".")


def recomendacoes_planejamento_integrado(top_n: int = 12) -> pd.DataFrame:
    df = carteira_decisao_territorial().head(top_n)
    if df.empty:
        return pd.DataFrame()
    prioridade_map = {"crítica": "alta", "alta": "alta", "moderada": "média", "baixa": "baixa"}
    rows = []
    for _, r in df.iterrows():
        rows.append({
            "prioridade": prioridade_map.get(r["prioridade"], "média"),
            "regiao": r["região"],
            "unidade": r["polo/município"],
            "recomendacao": r["decisão recomendada"],
            "justificativa": r["evidência"],
            "horizonte": r["horizonte"],
        })
    return pd.DataFrame(rows)
