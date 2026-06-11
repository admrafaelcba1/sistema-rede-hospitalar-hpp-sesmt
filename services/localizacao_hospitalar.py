from __future__ import annotations

import pandas as pd

from services.rede_hospitalar_dados import (
    municipios_df,
    hospitais_df,
    hpp_df,
    haversine_km,
    acessibilidade_municipios,
    aglomeracoes_populacionais_df,
)


def _classe_score(score: float) -> str:
    if score >= 80:
        return "crítica"
    if score >= 65:
        return "alta"
    if score >= 50:
        return "moderada"
    return "baixa"


def _crescimento_peso(valor: str) -> int:
    return {"baixo": 0, "médio": 8, "alto": 16, "muito alto": 24}.get(str(valor).lower(), 8)


def _recomendacao(row: dict) -> str:
    if row["classe_prioridade"] == "crítica" and row["hospital_resolutivo_no_polo"] == "não":
        return "abrir estudo de viabilidade para novo hospital regional resolutivo"
    if row["classe_prioridade"] in ["crítica", "alta"] and row["hospital_resolutivo_no_polo"] == "sim":
        return "fortalecer hospital existente e ampliar papel regional"
    if row["possui_hpp"] == "sim" and row["classe_prioridade"] in ["alta", "moderada"]:
        return "avaliar qualificação do HPP como hospital local ou unidade de estabilização"
    if row["tempo_hospital_resolutivo_min"] >= 150:
        return "priorizar base de estabilização, remoção e pactuação regional"
    if row["risco_sobreposicao"] == "alto":
        return "evitar novo hospital; pactuar compartilhamento e especializar funções"
    return "monitorar crescimento e qualificar fluxos assistenciais"


def candidatos_localizacao_hospitalar(raio_km: float = 140) -> pd.DataFrame:
    """Gera matriz de decisão para potenciais polos hospitalares.

    A análise é simulada e combina: população em raio territorial, crescimento,
    dificuldade de acesso, presença/ausência de hospital resolutivo, existência de
    HPP, sobreposição com hospitais próximos e potencial de impacto regional.
    """
    municipios = municipios_df().copy()
    hospitais = hospitais_df().copy()
    hpp = hpp_df().copy()
    acesso = acessibilidade_municipios().copy()
    ag = aglomeracoes_populacionais_df(raio_km=raio_km).copy()

    hospitais_resolutivos = hospitais[hospitais["tipo"].isin(["estadual", "hospital regional", "filantrópico", "municipal"])]
    hosp_mun = hospitais.groupby("municipio", as_index=False).agg(
        hospitais=("nome", "count"),
        leitos=("leitos_totais", "sum"),
        uti=("uti_total", "sum"),
        tipos=("tipo", lambda x: "; ".join(sorted(set(map(str, x))))),
    )
    hpp_mun = hpp.groupby("municipio", as_index=False).agg(hpp=("nome", "count"), leitos_hpp=("leitos_operacionais", "sum"))

    rows = []
    for _, m in municipios.iterrows():
        polo = m["municipio"]
        ag_row = ag[ag["polo_candidato"] == polo]
        pop_ag = int(ag_row.iloc[0]["pop_aglomerada_120km"]) if not ag_row.empty else int(m["populacao"])
        qtd_mun = int(ag_row.iloc[0]["municipios_no_raio_120km"]) if not ag_row.empty else 1

        acesso_row = acesso[acesso["municipio"] == polo]
        tempo_resolutivo = float(acesso_row.iloc[0]["tempo_min"]) if not acesso_row.empty else 999
        classe_acesso = str(acesso_row.iloc[0]["acessibilidade"]) if not acesso_row.empty else "crítica"
        hospital_proximo = str(acesso_row.iloc[0]["hospital_mais_proximo"]) if not acesso_row.empty else "não identificado"

        hm = hosp_mun[hosp_mun["municipio"] == polo]
        hp = hpp_mun[hpp_mun["municipio"] == polo]
        possui_hospital = not hm.empty
        possui_hpp = not hp.empty
        hospital_resolutivo_no_polo = "não"
        if possui_hospital:
            tipos = str(hm.iloc[0]["tipos"])
            if any(t in tipos for t in ["hospital regional", "estadual", "filantrópico", "municipal"]):
                hospital_resolutivo_no_polo = "sim"

        # Avalia sobreposição: quantos hospitais resolutivos existem a até 90 km do polo.
        hospitais_perto = 0
        menor_dist_hosp = 999.0
        for _, h in hospitais_resolutivos.iterrows():
            km = haversine_km(m["lat"], m["lon"], h["lat"], h["lon"])
            menor_dist_hosp = min(menor_dist_hosp, km)
            if km <= 90:
                hospitais_perto += 1
        risco_sobreposicao = "alto" if hospitais_perto >= 2 else "moderado" if hospitais_perto == 1 else "baixo"

        pop_score = min(30, pop_ag / 12000)
        acesso_score = min(28, max(0, tempo_resolutivo - 45) / 4)
        crescimento_score = _crescimento_peso(m["crescimento"])
        vazios_score = 15 if hospital_resolutivo_no_polo == "não" else 4
        rede_score = 8 if possui_hpp else 0
        sobreposicao_penalidade = 18 if risco_sobreposicao == "alto" else 8 if risco_sobreposicao == "moderado" else 0
        score = round(max(0, min(100, pop_score + acesso_score + crescimento_score + vazios_score + rede_score - sobreposicao_penalidade)), 1)
        classe = _classe_score(score)

        row = {
            "polo_candidato": polo,
            "regiao": m["regiao"],
            "macrorregiao": m["macrorregiao"],
            "lat": float(m["lat"]),
            "lon": float(m["lon"]),
            "pop_municipio": int(m["populacao"]),
            "pop_aglomerada_raio": pop_ag,
            "municipios_no_raio": qtd_mun,
            "crescimento": m["crescimento"],
            "tempo_hospital_resolutivo_min": round(tempo_resolutivo, 0),
            "classe_acesso_atual": classe_acesso,
            "hospital_resolutivo_mais_proximo": hospital_proximo,
            "distancia_hospital_resolutivo_km": round(menor_dist_hosp, 1),
            "hospital_resolutivo_no_polo": hospital_resolutivo_no_polo,
            "possui_hpp": "sim" if possui_hpp else "não",
            "hospitais_resolutivos_ate_90km": hospitais_perto,
            "risco_sobreposicao": risco_sobreposicao,
            "score_localizacao": score,
            "classe_prioridade": classe,
        }
        row["recomendacao"] = _recomendacao(row)
        row["justificativa"] = (
            f"Polo com {pop_ag:,} habitantes no raio simulado de {int(raio_km)} km, "
            f"{qtd_mun} municípios próximos, crescimento {m['crescimento']}, "
            f"acesso atual {classe_acesso} e {hospitais_perto} hospital(is) resolutivo(s) até 90 km."
        ).replace(",", ".")
        rows.append(row)

    df = pd.DataFrame(rows)
    return df.sort_values(["score_localizacao", "pop_aglomerada_raio"], ascending=[False, False]).reset_index(drop=True)


def municipios_no_raio_do_polo(polo: str, raio_km: float = 140) -> pd.DataFrame:
    municipios = municipios_df().copy()
    base = municipios[municipios["municipio"] == polo]
    if base.empty:
        return pd.DataFrame()
    p = base.iloc[0]
    rows = []
    for _, m in municipios.iterrows():
        km = haversine_km(p["lat"], p["lon"], m["lat"], m["lon"])
        if km <= raio_km:
            rows.append({
                "municipio": m["municipio"],
                "regiao": m["regiao"],
                "macrorregiao": m["macrorregiao"],
                "populacao": int(m["populacao"]),
                "crescimento": m["crescimento"],
                "distancia_ao_polo_km": round(km, 1),
            })
    return pd.DataFrame(rows).sort_values("distancia_ao_polo_km").reset_index(drop=True)


def hospitais_no_entorno_do_polo(polo: str, raio_km: float = 120) -> pd.DataFrame:
    municipios = municipios_df().copy()
    hospitais = hospitais_df().copy()
    base = municipios[municipios["municipio"] == polo]
    if base.empty:
        return pd.DataFrame()
    p = base.iloc[0]
    rows = []
    for _, h in hospitais.iterrows():
        km = haversine_km(p["lat"], p["lon"], h["lat"], h["lon"])
        if km <= raio_km:
            rows.append({
                "hospital": h["nome"],
                "municipio": h["municipio"],
                "tipo": h["tipo"],
                "situacao": h["situacao"],
                "leitos_totais": int(h["leitos_totais"]),
                "uti_total": int(h["uti_total"]),
                "distancia_ao_polo_km": round(km, 1),
            })
    return pd.DataFrame(rows).sort_values("distancia_ao_polo_km").reset_index(drop=True)


def recomendacoes_localizacao(top_n: int = 8) -> pd.DataFrame:
    df = candidatos_localizacao_hospitalar().head(top_n)
    rows = []
    for _, r in df.iterrows():
        if r["classe_prioridade"] in ["crítica", "alta"]:
            rows.append({
                "prioridade": "alta" if r["classe_prioridade"] == "crítica" else "média",
                "regiao": r["regiao"],
                "unidade": r["polo_candidato"],
                "recomendacao": r["recomendacao"],
                "justificativa": r["justificativa"],
                "horizonte": "2028-2041",
            })
    return pd.DataFrame(rows)
