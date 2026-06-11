from __future__ import annotations

from typing import Dict, List

import pandas as pd

from services.rede_hospitalar_dados import (
    acessibilidade_municipios,
    alertas_executivos_rede,
    capacidade_demanda_df,
    hpp_df,
    hospitais_df,
    indicadores_executivos,
    pares_sobreposicao,
)

try:
    from services.planejamento_integrado import planejamento_integrado_df, carteira_decisao_territorial
except Exception:  # compatibilidade com instalações incompletas
    planejamento_integrado_df = None
    carteira_decisao_territorial = None

try:
    from services.lacunas_assistenciais import matriz_lacunas_regional
except Exception:
    matriz_lacunas_regional = None

try:
    from services.linhas_cuidado_hospitalar import matriz_linhas_regional_df
except Exception:
    matriz_linhas_regional_df = None

try:
    from services.inventario_hospitalar import inventario_expandido_df
except Exception:
    inventario_expandido_df = None


FONTE_PADRAO = (
    "Dados simulados do protótipo. Fontes oficiais esperadas: CNES, SIH/SUS, SIA/SUS/APAC, "
    "regulação/fila, IBGE/projeções populacionais, SIM, SINASC, SINAN/SIVEP, SIGTAP, custos/contratos "
    "e validação SES/MT."
)

HORIZONTES = {
    "Curto prazo": "1 a 2 anos — pactuação, fluxos, transporte sanitário, estabilização e validação técnica.",
    "Médio prazo": "3 a 5 anos — ampliação de leitos, UTI, equipamentos, equipe e fortalecimento regional.",
    "Longo prazo": "6 a 15 anos — implantação estruturante, mudança de papel hospitalar e redesenho territorial.",
}


def _safe_int(value, default: int = 0) -> int:
    try:
        if pd.isna(value):
            return default
        return int(round(float(value)))
    except Exception:
        return default


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


def _hospital_base() -> pd.DataFrame:
    if inventario_expandido_df is not None:
        try:
            return inventario_expandido_df().copy()
        except Exception:
            pass
    return hospitais_df().copy()


def _lacunas_regional() -> pd.DataFrame:
    if matriz_lacunas_regional is None:
        return pd.DataFrame()
    try:
        return matriz_lacunas_regional().copy()
    except Exception:
        return pd.DataFrame()


def _linhas_regional() -> pd.DataFrame:
    if matriz_linhas_regional_df is None:
        return pd.DataFrame()
    try:
        return matriz_linhas_regional_df().copy()
    except Exception:
        return pd.DataFrame()


def _planejamento() -> pd.DataFrame:
    if planejamento_integrado_df is None:
        return pd.DataFrame()
    try:
        return planejamento_integrado_df().copy()
    except Exception:
        return pd.DataFrame()


def indicadores_painel_secretario() -> Dict[str, object]:
    ind = indicadores_executivos()
    h = _hospital_base()
    hp = hpp_df().copy()
    acesso = acessibilidade_municipios().copy()
    cap = capacidade_demanda_df().copy()
    plan = _planejamento()

    municipios_criticos = acesso[acesso.get("acessibilidade", "").astype(str).isin(["difícil", "crítica"])] if not acesso.empty else pd.DataFrame()
    hpp_decisao = hp[hp.get("recomendacao", "").astype(str).str.contains("converter|integrar|reavaliar|descontinuidade|visita", case=False, na=False)] if not hp.empty else pd.DataFrame()
    sobrecarregados = h[h.get("situacao", "").astype(str).str.contains("sobrecarregado|crítico", case=False, na=False)] if not h.empty else pd.DataFrame()
    ociosos = h[h.get("situacao", "").astype(str).str.contains("ocioso", case=False, na=False)] if not h.empty else pd.DataFrame()
    polos_criticos = plan[plan.get("classe_prioridade_integrada", "").astype(str).isin(["crítica", "alta"])] if not plan.empty else pd.DataFrame()

    return {
        "hospitais": ind.get("hospitais", len(h)),
        "hpp": ind.get("hpp", len(hp)),
        "municipios_acesso_dificil_critico": len(municipios_criticos),
        "pop_baixa_acessibilidade": ind.get("pop_baixa_acessibilidade", int(municipios_criticos.get("populacao", pd.Series(dtype=float)).sum() if not municipios_criticos.empty else 0)),
        "hospitais_sobrecarga_criticos": len(sobrecarregados),
        "hospitais_ociosidade": len(ociosos),
        "hpp_decisao": len(hpp_decisao),
        "polos_alta_prioridade": len(polos_criticos),
        "regioes_vazio": ind.get("regioes_vazio", 0),
        "deficit_leitos_2026": _safe_int(cap.get("deficit_leitos_2026", pd.Series(dtype=float)).sum()) if "deficit_leitos_2026" in cap.columns else None,
        "deficit_uti_2026": _safe_int(cap.get("deficit_uti_2026", pd.Series(dtype=float)).sum()) if "deficit_uti_2026" in cap.columns else None,
    }


def ranking_prioridade_regional() -> pd.DataFrame:
    h = _hospital_base()
    acesso = acessibilidade_municipios().copy()
    cap = capacidade_demanda_df().copy()
    lac = _lacunas_regional()
    lin = _linhas_regional()
    plan = _planejamento()

    regioes = sorted(set(h.get("regiao", pd.Series(dtype=str)).dropna().astype(str).tolist()) |
                    set(acesso.get("regiao", pd.Series(dtype=str)).dropna().astype(str).tolist()))
    rows = []
    for regiao in regioes:
        hreg = h[h.get("regiao", "") == regiao] if not h.empty else pd.DataFrame()
        areg = acesso[acesso.get("regiao", "") == regiao] if not acesso.empty else pd.DataFrame()
        creg = cap[cap.get("regiao", "") == regiao] if not cap.empty else pd.DataFrame()
        preg = plan[plan.get("regiao", "") == regiao] if not plan.empty else pd.DataFrame()
        lreg = lac[lac.get("regiao", "") == regiao] if not lac.empty and "regiao" in lac.columns else pd.DataFrame()
        linreg = lin[lin.get("regiao", "") == regiao] if not lin.empty and "regiao" in lin.columns else pd.DataFrame()

        pop_critica = int(areg[areg.get("acessibilidade", "").astype(str).isin(["difícil", "crítica"])] .get("populacao", pd.Series(dtype=float)).sum()) if not areg.empty else 0
        tempo_max = _safe_float(areg.get("tempo_min", pd.Series(dtype=float)).max()) if not areg.empty else 0
        ocupacao_media = _safe_float(hreg.get("ocupacao", pd.Series(dtype=float)).mean()) if not hreg.empty else 0
        hospitais_criticos = int(hreg.get("situacao", pd.Series(dtype=str)).astype(str).str.contains("crítico|sobrecarregado", case=False, na=False).sum()) if not hreg.empty else 0
        hpp_qtd = int(hreg.get("tipo", pd.Series(dtype=str)).astype(str).str.contains("HPP", case=False, na=False).sum()) if not hreg.empty else 0
        lacunas_graves = int(lreg.get("gravidade", pd.Series(dtype=str)).astype(str).str.contains("crítica|alta|grave", case=False, na=False).sum()) if not lreg.empty and "gravidade" in lreg.columns else 0
        linhas_criticas = int(linreg.get("classificacao", pd.Series(dtype=str)).astype(str).str.contains("crítica|alta insuficiência", case=False, na=False).sum()) if not linreg.empty and "classificacao" in linreg.columns else 0
        score_plan = _safe_float(preg.get("score_territorial", pd.Series(dtype=float)).max()) if not preg.empty and "score_territorial" in preg.columns else 0
        score_cap = _safe_float(creg.get("score_pressao", pd.Series(dtype=float)).mean()) if not creg.empty and "score_pressao" in creg.columns else 0

        score = (
            min(pop_critica / 4000, 28)
            + min(tempo_max / 10, 24)
            + min(max(ocupacao_media - 75, 0) * 0.8, 18)
            + hospitais_criticos * 8
            + lacunas_graves * 2.8
            + linhas_criticas * 3.2
            + min(score_plan * 0.18, 18)
            + min(score_cap * 0.10, 10)
        )
        score = round(min(score, 100), 1)
        if score >= 80:
            classe = "crítica"
        elif score >= 65:
            classe = "alta"
        elif score >= 45:
            classe = "moderada"
        else:
            classe = "baixa"

        rows.append({
            "região": regiao,
            "score de prioridade": score,
            "classe": classe,
            "hospitais": len(hreg),
            "HPP": hpp_qtd,
            "hospitais críticos/sobrecarregados": hospitais_criticos,
            "população em baixa acessibilidade": pop_critica,
            "maior tempo até resolutivo (min)": round(tempo_max, 0),
            "ocupação média simulada (%)": round(ocupacao_media, 1),
            "lacunas graves simuladas": lacunas_graves,
            "linhas críticas": linhas_criticas,
            "maior score territorial": round(score_plan, 1),
            "leitura executiva": _leitura_regiao(score, pop_critica, hospitais_criticos, lacunas_graves, linhas_criticas),
        })
    return pd.DataFrame(rows).sort_values(["score de prioridade", "população em baixa acessibilidade"], ascending=[False, False]).reset_index(drop=True)


def _leitura_regiao(score: float, pop_critica: int, hospitais_criticos: int, lacunas_graves: int, linhas_criticas: int) -> str:
    if score >= 80:
        return "Decisão prioritária: combinar expansão/fortalecimento regional, fluxos e pactuação no curto prazo."
    if hospitais_criticos or linhas_criticas >= 3:
        return "Requer plano regional: capacidade, resolutividade e linhas críticas."
    if pop_critica > 0:
        return "Foco em acessibilidade: estabilização, transporte sanitário e referência pactuada."
    if lacunas_graves > 0:
        return "Foco em serviços: especialidades/procedimentos concentrados ou insuficientes."
    return "Monitorar crescimento e manter qualificação da rede."


def agenda_decisao_secretario() -> pd.DataFrame:
    rows: List[Dict[str, object]] = []
    reg = ranking_prioridade_regional().head(8)
    for _, r in reg.iterrows():
        if r["classe"] in ["crítica", "alta"]:
            rows.append({
                "prioridade": r["classe"],
                "horizonte": "Curto prazo" if r["classe"] == "crítica" else "Médio prazo",
                "tipo de decisão": "Plano regional integrado",
                "território/unidade": r["região"],
                "evidência": f"Score {r['score de prioridade']}; {r['população em baixa acessibilidade']:,} hab. em baixa acessibilidade; {r['linhas críticas']} linha(s) crítica(s).".replace(",", "."),
                "encaminhamento sugerido": r["leitura executiva"],
                "fonte/método": FONTE_PADRAO,
            })

    cap = capacidade_demanda_df().copy()
    if not cap.empty:
        for _, r in cap.head(6).iterrows():
            classe = str(r.get("classificacao", ""))
            if classe in ["crítico", "sobrecarregado"]:
                rows.append({
                    "prioridade": "crítica" if classe == "crítico" else "alta",
                    "horizonte": "Médio prazo",
                    "tipo de decisão": "Fortalecimento hospitalar",
                    "território/unidade": r.get("nome", "hospital"),
                    "evidência": f"Ocupação simulada {r.get('ocupacao', 0)}%; score de pressão {r.get('score_pressao', 0)}.",
                    "encaminhamento sugerido": "Avaliar ampliação de leitos/UTI, equipe, equipamentos, porta de urgência e fluxo regulado.",
                    "fonte/método": FONTE_PADRAO,
                })

    hp = hpp_df().copy()
    if not hp.empty:
        hp_dec = hp[hp.get("recomendacao", "").astype(str).str.contains("converter|integrar|reavaliar|descontinuidade|visita", case=False, na=False)]
        for _, r in hp_dec.head(6).iterrows():
            rec = str(r.get("recomendacao", "exige validação técnica"))
            prioridade = "alta" if any(x in rec.lower() for x in ["descontinuidade", "reavaliar", "integrar"]) else "moderada"
            rows.append({
                "prioridade": prioridade,
                "horizonte": "Curto prazo",
                "tipo de decisão": "HPP / validação de papel",
                "território/unidade": r.get("nome", "HPP"),
                "evidência": f"Ocupação {r.get('ocupacao', 0)}%; essencialidade {r.get('essencialidade', 'não classificada')}; ociosidade {r.get('ociosidade', 'não classificada')}.",
                "encaminhamento sugerido": rec,
                "fonte/método": FONTE_PADRAO,
            })

    plan = _planejamento()
    if not plan.empty:
        for _, r in plan.head(8).iterrows():
            if str(r.get("classe_prioridade_integrada", "")) in ["crítica", "alta"]:
                rows.append({
                    "prioridade": r.get("classe_prioridade_integrada", "alta"),
                    "horizonte": r.get("horizonte_recomendado", "Médio prazo"),
                    "tipo de decisão": "Decisão territorial",
                    "território/unidade": r.get("municipio", "polo"),
                    "evidência": r.get("evidencia_resumida", "evidência territorial simulada"),
                    "encaminhamento sugerido": r.get("decisao_recomendada", "avaliar decisão territorial"),
                    "fonte/método": FONTE_PADRAO,
                })

    if not rows:
        return pd.DataFrame(columns=["prioridade", "horizonte", "tipo de decisão", "território/unidade", "evidência", "encaminhamento sugerido", "fonte/método"])

    df = pd.DataFrame(rows).drop_duplicates(subset=["tipo de decisão", "território/unidade", "encaminhamento sugerido"])
    ordem = {"crítica": 1, "alta": 2, "moderada": 3, "baixa": 4}
    df["ordem"] = df["prioridade"].map(ordem).fillna(9)
    return df.sort_values(["ordem", "horizonte"]).drop(columns=["ordem"]).reset_index(drop=True)


def pontos_mapa_decisao() -> pd.DataFrame:
    pontos = []
    h = _hospital_base()
    for _, r in h.iterrows():
        situacao = str(r.get("situacao", ""))
        if situacao.lower() in ["crítico", "sobrecarregado", "estratégico", "em expansão"]:
            pontos.append({
                "lat": r.get("lat"),
                "lon": r.get("lon"),
                "nome": r.get("nome"),
                "município": r.get("municipio"),
                "região": r.get("regiao"),
                "tipo": "Hospital estratégico/sobrecarga",
                "prioridade": "alta" if situacao != "crítico" else "crítica",
                "evidência": f"Situação {situacao}; ocupação {r.get('ocupacao', 0)}%.",
            })
    plan = _planejamento()
    if not plan.empty:
        for _, r in plan.head(12).iterrows():
            pontos.append({
                "lat": r.get("lat"),
                "lon": r.get("lon"),
                "nome": r.get("municipio"),
                "município": r.get("municipio"),
                "região": r.get("regiao"),
                "tipo": "Polo territorial candidato",
                "prioridade": r.get("classe_prioridade_integrada", "moderada"),
                "evidência": r.get("evidencia_resumida", "polo territorial simulado"),
            })
    acesso = acessibilidade_municipios().copy()
    if not acesso.empty:
        crit = acesso[acesso.get("acessibilidade", "").astype(str).isin(["difícil", "crítica"])].head(10)
        for _, r in crit.iterrows():
            pontos.append({
                "lat": r.get("lat"),
                "lon": r.get("lon"),
                "nome": r.get("municipio"),
                "município": r.get("municipio"),
                "região": r.get("regiao"),
                "tipo": "Município com acesso difícil/crítico",
                "prioridade": "crítica" if r.get("acessibilidade") == "crítica" else "alta",
                "evidência": f"Tempo até resolutivo: {r.get('tempo_min', 0)} min.",
            })
    df = pd.DataFrame(pontos)
    if not df.empty:
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
        df = df.dropna(subset=["lat", "lon"])
    return df


def matriz_perguntas_secretario() -> pd.DataFrame:
    agenda = agenda_decisao_secretario()
    reg = ranking_prioridade_regional()
    h = capacidade_demanda_df()
    hp = hpp_df()
    pares = pares_sobreposicao(90)
    plan = _planejamento()

    def _first(df: pd.DataFrame, col: str) -> str:
        if df.empty or col not in df.columns:
            return "validar dados"
        return str(df.iloc[0][col])

    return pd.DataFrame([
        {
            "pergunta executiva": "Onde investir primeiro?",
            "resposta preliminar": _first(reg, "região"),
            "evidência": "Maior combinação de acesso, pressão hospitalar, lacunas e linhas críticas.",
            "próximo passo": "Validar com CNES, SIH/SUS, regulação, custos e Escritório Regional.",
        },
        {
            "pergunta executiva": "Qual hospital fortalecer?",
            "resposta preliminar": _first(h, "nome"),
            "evidência": "Maior score de pressão assistencial ou ocupação crítica na simulação.",
            "próximo passo": "Conferir leitos ativos, produção real, equipe, UTI, fila e perfil assistencial.",
        },
        {
            "pergunta executiva": "Onde evitar duplicidade?",
            "resposta preliminar": f"{_first(pares, 'municipio_a')} / {_first(pares, 'municipio_b')}" if not pares.empty else "validar pares próximos",
            "evidência": "Hospitais próximos com potencial de sobreposição territorial.",
            "próximo passo": "Avaliar complementaridade, vocação e pactuação CIR/CIB antes de investimento duplicado.",
        },
        {
            "pergunta executiva": "Qual HPP exige decisão?",
            "resposta preliminar": _first(hp[hp.get('recomendacao', '').astype(str).str.contains('converter|integrar|reavaliar|descontinuidade|visita', case=False, na=False)] if not hp.empty else hp, "nome"),
            "evidência": "Combinação de baixa produção, ociosidade, essencialidade e distância até resolutivo.",
            "próximo passo": "Aplicar formulário de validação SES/MT e visita técnica se necessário.",
        },
        {
            "pergunta executiva": "Onde pode haver novo arranjo regional?",
            "resposta preliminar": _first(plan, "municipio"),
            "evidência": "Aglomeração populacional, tempo de acesso, crescimento e ausência/insuficiência de resolutividade.",
            "próximo passo": "Simular alternativas: hospital regional, fortalecimento de unidade existente, HPP qualificado ou transporte sanitário.",
        },
    ])


def minuta_reuniao_secretario(regiao_foco: str | None = None) -> str:
    ind = indicadores_painel_secretario()
    agenda = agenda_decisao_secretario()
    ranking = ranking_prioridade_regional()
    if regiao_foco and regiao_foco != "Todas":
        agenda_f = agenda[agenda["território/unidade"].astype(str).str.contains(regiao_foco, case=False, na=False) | agenda.get("evidência", pd.Series(dtype=str)).astype(str).str.contains(regiao_foco, case=False, na=False)]
        ranking_f = ranking[ranking["região"] == regiao_foco]
    else:
        agenda_f = agenda.head(12)
        ranking_f = ranking.head(5)

    linhas = [
        "# Painel do Secretário — Síntese Executiva da Rede Hospitalar",
        "",
        "## 1. Leitura geral",
        f"- Hospitais mapeados: {ind['hospitais']}",
        f"- HPP mapeados: {ind['hpp']}",
        f"- Municípios com acesso difícil/crítico: {ind['municipios_acesso_dificil_critico']}",
        f"- População estimada em baixa acessibilidade: {int(ind['pop_baixa_acessibilidade']):,}".replace(",", "."),
        f"- Polos territoriais de alta prioridade: {ind['polos_alta_prioridade']}",
        "",
        "## 2. Regiões prioritárias",
    ]
    for _, r in ranking_f.iterrows():
        linhas.append(f"- **{r['região']}** — classe {r['classe']}, score {r['score de prioridade']}: {r['leitura executiva']}")
    linhas += ["", "## 3. Agenda preliminar de decisão"]
    for _, r in agenda_f.iterrows():
        linhas.append(f"- **{r['prioridade'].upper()} | {r['horizonte']} | {r['tipo de decisão']}** — {r['território/unidade']}: {r['encaminhamento sugerido']} Evidência: {r['evidência']}")
    linhas += [
        "",
        "## 4. Validações antes de decisão",
        "- Conferir CNES: leitos ativos, equipamentos, profissionais e habilitações.",
        "- Conferir SIH/SUS e SIA/SUS: produção, internações, procedimentos e permanência média.",
        "- Conferir regulação/fila: demanda reprimida, tempo de espera e fluxos reais.",
        "- Conferir IBGE/projeções: população de referência, crescimento e envelhecimento.",
        "- Validar HPP por formulário SES/MT e visita técnica quando houver inconsistência.",
        "",
        f"**Fonte/método:** {FONTE_PADRAO}",
    ]
    return "\n".join(linhas)
