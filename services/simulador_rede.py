from __future__ import annotations

import pandas as pd

from services.rede_hospitalar_dados import (
    aglomeracoes_populacionais_df,
    municipios_do_aglomerado,
    hospitais_df,
    hpp_df,
)


ESTRATEGIAS = {
    "Novo hospital regional resolutivo": {
        "tipo": "implantação",
        "custo_base_milhoes": 145,
        "tempo_alvo_min": 60,
        "ganho_resolutividade": 0.78,
        "horizonte": "2028-2041",
        "descricao": "Implantação de hospital regional com urgência, clínica, cirurgia, diagnóstico e leitos de suporte.",
    },
    "Fortalecer hospital existente": {
        "tipo": "fortalecimento",
        "custo_base_milhoes": 58,
        "tempo_alvo_min": 75,
        "ganho_resolutividade": 0.56,
        "horizonte": "2028",
        "descricao": "Ampliação de leitos, centro cirúrgico, diagnóstico, escala médica e retaguarda regional.",
    },
    "Qualificar HPP como hospital local": {
        "tipo": "qualificação HPP",
        "custo_base_milhoes": 22,
        "tempo_alvo_min": 95,
        "ganho_resolutividade": 0.36,
        "horizonte": "2028",
        "descricao": "Qualificação de HPP essencial como hospital local com estabilização, observação e retaguarda pactuada.",
    },
    "Unidade de estabilização + transporte sanitário": {
        "tipo": "rede de acesso",
        "custo_base_milhoes": 11,
        "tempo_alvo_min": 120,
        "ganho_resolutividade": 0.24,
        "horizonte": "imediato-2028",
        "descricao": "Sala de estabilização, ambulância, teleapoio, protocolo de remoção e referência regional organizada.",
    },
}


def _classe_acesso(tempo_min: float) -> str:
    if tempo_min <= 60:
        return "adequada"
    if tempo_min <= 120:
        return "atenção"
    if tempo_min <= 240:
        return "difícil"
    return "crítica"


def _multiplicador_crescimento(crescimento: str) -> float:
    return {
        "baixo": 0.95,
        "médio": 1.00,
        "alto": 1.12,
        "muito alto": 1.22,
    }.get(str(crescimento).lower(), 1.0)


def carteira_opcoes_territoriais(raio_km: float = 120) -> pd.DataFrame:
    """Gera carteira simulada de opções territoriais para polos hospitalares.

    A função cruza aglomeração populacional, tempo atual até referência resolutiva,
    hospital existente no polo, presença de HPP e crescimento populacional.
    """
    ag = aglomeracoes_populacionais_df(raio_km=raio_km).copy()
    hosp = hospitais_df().copy()
    hp = hpp_df().copy()

    rows = []
    for _, r in ag.iterrows():
        polo = r["polo_candidato"]
        pop = int(r["pop_aglomerada_120km"])
        tempo_atual = float(r["tempo_ate_hospital_resolutivo_min"])
        crescimento = str(r["crescimento_predominante"])
        mult = _multiplicador_crescimento(crescimento)
        hosp_polo = hosp[hosp["municipio"] == polo]
        hpp_polo = hp[hp["municipio"] == polo]
        tem_hospital = not hosp_polo.empty
        tem_hpp = not hpp_polo.empty or (tem_hospital and "HPP" in "; ".join(hosp_polo["tipo"].astype(str).tolist()))

        for estrategia, cfg in ESTRATEGIAS.items():
            # Regras de elegibilidade para evitar opções absurdas no protótipo.
            if estrategia == "Novo hospital regional resolutivo" and tem_hospital and int(r["leitos_existentes_no_polo"]) >= 80:
                continue
            if estrategia == "Fortalecer hospital existente" and not tem_hospital:
                continue
            if estrategia == "Qualificar HPP como hospital local" and not tem_hpp:
                continue

            tempo_alvo = cfg["tempo_alvo_min"]
            tempo_pos = min(tempo_atual, tempo_alvo)
            reducao_tempo = max(0, tempo_atual - tempo_pos)
            pop_2028 = int(pop * (1.08 if crescimento in ["alto", "muito alto"] else 1.04))
            pop_2041 = int(pop * (1.45 if crescimento == "muito alto" else 1.34 if crescimento == "alto" else 1.20))

            escala_pop = min(1.55, max(0.75, pop / 140000))
            isolamento = 1 + min(0.45, max(0, tempo_atual - 90) / 300)
            custo = round(cfg["custo_base_milhoes"] * escala_pop * isolamento, 1)

            ganho_pop = int(pop * cfg["ganho_resolutividade"] * (1 if tempo_atual > 60 else 0.55))
            ganho_score = min(100, (reducao_tempo * 0.34) + (pop / 12000) + (r["score_potencial"] * 0.45))
            custo_por_hab = round((custo * 1_000_000) / max(ganho_pop, 1), 2)

            if ganho_score >= 78:
                prioridade = "crítica"
            elif ganho_score >= 64:
                prioridade = "alta"
            elif ganho_score >= 48:
                prioridade = "moderada"
            else:
                prioridade = "baixa"

            if estrategia == "Novo hospital regional resolutivo":
                decisao = "avaliar estudo de viabilidade técnica, econômica e assistencial"
            elif estrategia == "Fortalecer hospital existente":
                decisao = "priorizar plano de fortalecimento e contratualização de papel regional"
            elif estrategia == "Qualificar HPP como hospital local":
                decisao = "validar essencialidade territorial e qualificar como ponto de estabilização/retaguarda"
            else:
                decisao = "organizar acesso, transporte sanitário e referência regional antes de ampliar estrutura hospitalar"

            rows.append({
                "polo": polo,
                "regiao": r["regiao"],
                "macrorregiao": r["macrorregiao"],
                "estrategia": estrategia,
                "tipo_intervencao": cfg["tipo"],
                "horizonte": cfg["horizonte"],
                "populacao_aglomerada_2026": pop,
                "populacao_estimada_2028": pop_2028,
                "populacao_estimada_2041": pop_2041,
                "municipios_no_raio": int(r["municipios_no_raio_120km"]),
                "tempo_atual_min": round(tempo_atual, 0),
                "tempo_pos_intervencao_min": round(tempo_pos, 0),
                "reducao_tempo_min": round(reducao_tempo, 0),
                "classe_acesso_atual": _classe_acesso(tempo_atual),
                "classe_acesso_pos": _classe_acesso(tempo_pos),
                "hospital_existente_no_polo": "sim" if tem_hospital else "não",
                "hpp_no_polo": "sim" if tem_hpp else "não",
                "leitos_existentes_no_polo": int(r["leitos_existentes_no_polo"]),
                "uti_existente_no_polo": int(r["uti_existente_no_polo"]),
                "crescimento": crescimento,
                "custo_estimado_milhoes": custo,
                "populacao_com_ganho_de_acesso": ganho_pop,
                "custo_estimado_por_habitante_beneficiado": custo_por_hab,
                "score_decisao": round(ganho_score, 1),
                "prioridade": prioridade,
                "encaminhamento_sugerido": decisao,
                "descricao_intervencao": cfg["descricao"],
            })

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values(["score_decisao", "populacao_com_ganho_de_acesso"], ascending=[False, False]).reset_index(drop=True)


def simular_polo(polo: str, estrategia: str, raio_km: float = 120) -> dict:
    carteira = carteira_opcoes_territoriais(raio_km=raio_km)
    if carteira.empty:
        return {}
    filtrado = carteira[(carteira["polo"] == polo) & (carteira["estrategia"] == estrategia)]
    if filtrado.empty:
        return {}
    r = filtrado.iloc[0].to_dict()
    municipios = municipios_do_aglomerado(polo, raio_km=raio_km)
    r["municipios_cobertos"] = municipios
    return r


def carteira_recomendada_top(n: int = 12) -> pd.DataFrame:
    df = carteira_opcoes_territoriais()
    if df.empty:
        return df
    # Evita repetir a mesma estratégia muitas vezes para o mesmo polo na carteira executiva.
    ordem = {"crítica": 4, "alta": 3, "moderada": 2, "baixa": 1}
    df["_ordem"] = df["prioridade"].map(ordem).fillna(0)
    out = (
        df.sort_values(["_ordem", "score_decisao", "custo_estimado_por_habitante_beneficiado"], ascending=[False, False, True])
        .drop_duplicates(subset=["polo"], keep="first")
        .head(n)
        .drop(columns=["_ordem"])
        .reset_index(drop=True)
    )
    return out
