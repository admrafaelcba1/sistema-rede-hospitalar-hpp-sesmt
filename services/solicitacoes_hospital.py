from __future__ import annotations

import pandas as pd

from services.rede_hospitalar_dados import (
    municipios_df,
    hospitais_df,
    hpp_df,
    acessibilidade_municipios,
    haversine_km,
)


def _classe_pop(pop: int) -> str:
    if pop >= 150_000:
        return "grande porte"
    if pop >= 70_000:
        return "porte médio-alto"
    if pop >= 35_000:
        return "porte médio"
    if pop >= 15_000:
        return "pequeno porte"
    return "muito pequeno porte"


def _score_crescimento(crescimento: str) -> int:
    return {"baixo": 0, "médio": 8, "alto": 16, "muito alto": 24}.get(str(crescimento).lower(), 8)


def _populacao_no_raio(municipio: str, raio_km: float) -> tuple[int, int, str]:
    m = municipios_df().copy()
    base = m[m["municipio"] == municipio]
    if base.empty:
        return 0, 0, ""
    p = base.iloc[0]
    membros = []
    for _, r in m.iterrows():
        km = haversine_km(p["lat"], p["lon"], r["lat"], r["lon"])
        if km <= raio_km:
            membros.append(r)
    df = pd.DataFrame(membros)
    if df.empty:
        return int(p["populacao"]), 1, municipio
    return int(df["populacao"].sum()), int(df["municipio"].nunique()), "; ".join(df["municipio"].tolist())


def _hospitais_no_raio(municipio: str, raio_km: float = 90) -> pd.DataFrame:
    m = municipios_df().copy()
    h = hospitais_df().copy()
    base = m[m["municipio"] == municipio]
    if base.empty:
        return pd.DataFrame()
    p = base.iloc[0]
    rows = []
    for _, r in h.iterrows():
        km = haversine_km(p["lat"], p["lon"], r["lat"], r["lon"])
        if km <= raio_km:
            rows.append(
                {
                    "hospital": r["nome"],
                    "municipio": r["municipio"],
                    "tipo": r["tipo"],
                    "situacao": r["situacao"],
                    "leitos_totais": int(r["leitos_totais"]),
                    "uti_total": int(r["uti_total"]),
                    "ocupacao": int(r["ocupacao"]),
                    "distancia_km": round(km, 1),
                }
            )
    cols = ["hospital", "municipio", "tipo", "situacao", "leitos_totais", "uti_total", "ocupacao", "distancia_km"]
    if not rows:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(rows, columns=cols).sort_values("distancia_km").reset_index(drop=True)


def municipios_solicitantes_df(raio_pop_km: float = 120, raio_sobreposicao_km: float = 90) -> pd.DataFrame:
    """Matriz simulada para avaliar pedidos municipais de hospital próprio.

    A lógica não decide sozinha. Ela organiza evidências para responder se o pedido
    deveria caminhar para hospital próprio, fortalecimento de referência regional,
    qualificação de HPP, unidade de estabilização ou pactuação/transporte sanitário.
    """
    municipios = municipios_df().copy()
    hospitais = hospitais_df().copy()
    hpp = hpp_df().copy()
    acesso = acessibilidade_municipios().copy()

    hosp_por_mun = hospitais.groupby("municipio", as_index=False).agg(
        hospitais_existentes=("nome", "count"),
        leitos_existentes=("leitos_totais", "sum"),
        uti_existente=("uti_total", "sum"),
        tipos=("tipo", lambda x: "; ".join(sorted(set(map(str, x))))),
        situacoes=("situacao", lambda x: "; ".join(sorted(set(map(str, x))))),
    )
    hpp_por_mun = hpp.groupby("municipio", as_index=False).agg(
        hpp_existentes=("nome", "count"),
        recomendacao_hpp=("recomendacao", lambda x: "; ".join(sorted(set(map(str, x))))),
        essencialidade_hpp=("essencialidade", lambda x: "; ".join(sorted(set(map(str, x))))),
    )

    rows = []
    for _, mun in municipios.iterrows():
        nome = mun["municipio"]
        pop_raio, qtd_mun, lista_mun = _populacao_no_raio(nome, raio_pop_km)

        acesso_row = acesso[acesso["municipio"] == nome]
        if not acesso_row.empty:
            tempo = float(acesso_row.iloc[0]["tempo_min"])
            classe_acesso = str(acesso_row.iloc[0]["acessibilidade"])
            hosp_ref = str(acesso_row.iloc[0]["hospital_mais_proximo"])
        else:
            tempo = 999.0
            classe_acesso = "crítica"
            hosp_ref = "não identificado"

        hosp_local = hosp_por_mun[hosp_por_mun["municipio"] == nome]
        hppl = hpp_por_mun[hpp_por_mun["municipio"] == nome]
        possui_hospital = not hosp_local.empty
        possui_hpp = not hppl.empty
        tipos = str(hosp_local.iloc[0]["tipos"]) if possui_hospital else "sem hospital"
        situacoes = str(hosp_local.iloc[0]["situacoes"]) if possui_hospital else "sem hospital"
        leitos = int(hosp_local.iloc[0]["leitos_existentes"]) if possui_hospital else 0
        uti = int(hosp_local.iloc[0]["uti_existente"]) if possui_hospital else 0

        hospitais_perto = _hospitais_no_raio(nome, raio_sobreposicao_km)
        qtd_hosp_perto = int(hospitais_perto.shape[0])
        resolutivos_perto = int(hospitais_perto[hospitais_perto["tipo"].isin(["estadual", "hospital regional", "filantrópico", "municipal"])].shape[0]) if not hospitais_perto.empty else 0
        risco_sobreposicao = "alto" if resolutivos_perto >= 2 else "moderado" if resolutivos_perto == 1 and tempo <= 90 else "baixo"

        pop_score = min(30, pop_raio / 12000)
        acesso_score = min(30, max(0, tempo - 45) / 4)
        crescimento_score = _score_crescimento(mun["crescimento"])
        hpp_score = 8 if possui_hpp else 0
        vazio_score = 15 if not possui_hospital else 4 if uti == 0 else 0
        sobreposicao_penalidade = 24 if risco_sobreposicao == "alto" else 10 if risco_sobreposicao == "moderado" else 0
        score = round(max(0, min(100, pop_score + acesso_score + crescimento_score + hpp_score + vazio_score - sobreposicao_penalidade)), 1)

        if score >= 80:
            prioridade = "crítica"
        elif score >= 65:
            prioridade = "alta"
        elif score >= 48:
            prioridade = "moderada"
        else:
            prioridade = "baixa"

        if possui_hospital and ("sobrecarregado" in situacoes or "crítico" in situacoes):
            recomendacao = "fortalecer hospital existente; não criar estrutura paralela"
            decisao = "fortalecer referência existente"
        elif risco_sobreposicao == "alto":
            recomendacao = "não recomendar hospital próprio; pactuar compartilhamento regional"
            decisao = "evitar duplicidade"
        elif not possui_hospital and prioridade in ["crítica", "alta"] and pop_raio >= 110000 and tempo >= 120:
            recomendacao = "abrir estudo de viabilidade para hospital regional ou arranjo resolutivo"
            decisao = "estudar implantação regional"
        elif possui_hpp and prioridade in ["alta", "moderada"]:
            recomendacao = "avaliar qualificação do HPP como hospital local/estabilização"
            decisao = "qualificar HPP"
        elif tempo >= 120 and pop_raio < 90000:
            recomendacao = "priorizar estabilização, transporte sanitário e referência pactuada"
            decisao = "estabilização e transporte"
        elif possui_hospital:
            recomendacao = "manter hospital, qualificar perfil e evitar expansão sem demanda comprovada"
            decisao = "qualificar perfil"
        else:
            recomendacao = "não justificar hospital próprio neste momento; monitorar crescimento e fluxos"
            decisao = "não priorizar hospital próprio"

        rows.append(
            {
                "municipio": nome,
                "regiao": mun["regiao"],
                "macrorregiao": mun["macrorregiao"],
                "populacao_municipal": int(mun["populacao"]),
                "porte_populacional": _classe_pop(int(mun["populacao"])),
                "crescimento": mun["crescimento"],
                "populacao_no_raio": int(pop_raio),
                "municipios_no_raio": int(qtd_mun),
                "municipios_considerados": lista_mun,
                "tempo_hospital_resolutivo_min": round(tempo, 0),
                "classe_acesso": classe_acesso,
                "hospital_resolutivo_mais_proximo": hosp_ref,
                "possui_hospital": "sim" if possui_hospital else "não",
                "possui_hpp": "sim" if possui_hpp else "não",
                "tipos_existentes": tipos,
                "situacao_rede_local": situacoes,
                "leitos_existentes": leitos,
                "uti_existente": uti,
                "hospitais_ate_90km": qtd_hosp_perto,
                "resolutivos_ate_90km": resolutivos_perto,
                "risco_sobreposicao": risco_sobreposicao,
                "score_pedido_hospital": score,
                "prioridade_analise": prioridade,
                "decisao_preliminar": decisao,
                "recomendacao_tecnica": recomendacao,
                "justificativa": (
                    f"{nome} possui {int(mun['populacao']):,} habitantes e {pop_raio:,} habitantes no raio simulado de {int(raio_pop_km)} km. "
                    f"O acesso ao hospital resolutivo mais próximo é {classe_acesso}, com tempo estimado de {int(tempo)} min. "
                    f"Há {resolutivos_perto} hospital(is) resolutivo(s) a até {int(raio_sobreposicao_km)} km."
                ).replace(",", "."),
            }
        )
    return pd.DataFrame(rows).sort_values(["score_pedido_hospital", "populacao_no_raio"], ascending=[False, False]).reset_index(drop=True)


def alternativas_municipio(municipio: str, raio_km: float = 120) -> pd.DataFrame:
    base = municipios_solicitantes_df(raio_pop_km=raio_km)
    row = base[base["municipio"] == municipio]
    if row.empty:
        return pd.DataFrame()
    r = row.iloc[0]
    alternativas = [
        {
            "alternativa": "Hospital próprio municipal",
            "adequacao": "baixa" if r["risco_sobreposicao"] in ["alto", "moderado"] else "moderada",
            "custo_relativo": "muito alto",
            "risco": "duplicidade e baixa escala" if r["risco_sobreposicao"] != "baixo" else "sustentabilidade operacional",
            "quando faria sentido": "somente com escala regional comprovada, distância crítica e pactuação intermunicipal",
        },
        {
            "alternativa": "Hospital regional resolutivo",
            "adequacao": "alta" if r["decisao_preliminar"] == "estudar implantação regional" else "moderada",
            "custo_relativo": "alto",
            "risco": "implantação sem carteira regional clara",
            "quando faria sentido": "quando o polo agrega vários municípios, população relevante e acesso ruim",
        },
        {
            "alternativa": "Fortalecer hospital existente",
            "adequacao": "alta" if r["possui_hospital"] == "sim" else "baixa",
            "custo_relativo": "médio/alto",
            "risco": "ampliar sem resolver fluxo regional",
            "quando faria sentido": "quando já existe unidade com vocação, leitos, porta de urgência ou possibilidade de expansão",
        },
        {
            "alternativa": "Qualificar HPP/local como estabilização",
            "adequacao": "alta" if r["possui_hpp"] == "sim" else "moderada",
            "custo_relativo": "médio",
            "risco": "baixa resolutividade se não houver transporte e retaguarda",
            "quando faria sentido": "para municípios isolados, com acesso demorado, mas sem escala para hospital regional completo",
        },
        {
            "alternativa": "Pactuação regional + transporte sanitário",
            "adequacao": "alta" if r["risco_sobreposicao"] in ["alto", "moderado"] or r["populacao_no_raio"] < 90000 else "moderada",
            "custo_relativo": "baixo/médio",
            "risco": "depender de referência sobrecarregada",
            "quando faria sentido": "quando há hospital resolutivo próximo ou escala populacional insuficiente para novo hospital",
        },
    ]
    return pd.DataFrame(alternativas)


def hospitais_entorno_municipio(municipio: str, raio_km: float = 120) -> pd.DataFrame:
    return _hospitais_no_raio(municipio, raio_km)


def recomendacoes_solicitacoes(top_n: int = 10) -> pd.DataFrame:
    df = municipios_solicitantes_df().head(top_n)
    rows = []
    for _, r in df.iterrows():
        if r["prioridade_analise"] in ["crítica", "alta"] or r["risco_sobreposicao"] == "alto":
            rows.append(
                {
                    "prioridade": "alta" if r["prioridade_analise"] == "crítica" else "média",
                    "regiao": r["regiao"],
                    "unidade": r["municipio"],
                    "recomendacao": r["recomendacao_tecnica"],
                    "justificativa": r["justificativa"],
                    "horizonte": "2026-2028",
                }
            )
    return pd.DataFrame(rows)


def nota_tecnica_municipio(municipio: str, raio_km: float = 120) -> str:
    df = municipios_solicitantes_df(raio_pop_km=raio_km)
    row = df[df["municipio"] == municipio]
    if row.empty:
        return "Município não encontrado na base simulada."
    r = row.iloc[0]
    alt = alternativas_municipio(municipio, raio_km)
    alternativas_txt = "\n".join(
        [f"- **{a['alternativa']}**: adequação {a['adequacao']}; custo {a['custo_relativo']}; risco: {a['risco']}." for _, a in alt.iterrows()]
    )
    return f"""# Nota técnica preliminar — solicitação de hospital em {municipio}

## 1. Leitura territorial
- Município: **{r['municipio']}**
- Região de Saúde: **{r['regiao']}**
- Macrorregião: **{r['macrorregiao']}**
- População municipal simulada: **{int(r['populacao_municipal']):,} habitantes**
- População no raio territorial simulado de {int(raio_km)} km: **{int(r['populacao_no_raio']):,} habitantes**
- Municípios considerados no raio: **{r['municipios_no_raio']}**
- Crescimento populacional: **{r['crescimento']}**

## 2. Acesso hospitalar
- Hospital resolutivo mais próximo: **{r['hospital_resolutivo_mais_proximo']}**
- Tempo estimado até referência resolutiva: **{int(r['tempo_hospital_resolutivo_min'])} min**
- Classe de acesso: **{r['classe_acesso']}**

## 3. Rede existente e risco de duplicidade
- Possui hospital no município: **{r['possui_hospital']}**
- Possui HPP: **{r['possui_hpp']}**
- Leitos existentes: **{int(r['leitos_existentes'])}**
- UTI existente: **{int(r['uti_existente'])}**
- Hospitais resolutivos até 90 km: **{int(r['resolutivos_ate_90km'])}**
- Risco de sobreposição: **{r['risco_sobreposicao']}**

## 4. Resultado da matriz simulada
- Score do pedido hospitalar: **{r['score_pedido_hospital']}**
- Prioridade de análise: **{r['prioridade_analise']}**
- Decisão preliminar: **{r['decisao_preliminar']}**

## 5. Recomendação técnica preliminar
**{r['recomendacao_tecnica']}**

Justificativa: {r['justificativa']}

## 6. Alternativas analisadas
{alternativas_txt}

## 7. Observação metodológica
Esta nota usa dados simulados e coordenadas aproximadas. Antes de qualquer decisão, substituir por CNES, SIH/SUS, SIA/SUS, regulação, produção estadual, custos, transporte sanitário, validação in loco e pactuação regional.
""".replace(",", ".")
