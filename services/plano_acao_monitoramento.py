from __future__ import annotations

from datetime import date
from typing import Callable, Dict, List

import pandas as pd


FONTE_PADRAO = (
    "Dados simulados do protótipo. Fontes oficiais esperadas: CNES, SIH/SUS, SIA/SUS/APAC, "
    "regulação/fila, IBGE/projeções populacionais, SIM, SINASC, SINAN/SIVEP, SIGTAP, custos/contratos "
    "e validação SES/MT."
)

HORIZONTES_PADRAO = {
    "Curto prazo": "1 a 2 anos — validação técnica, pactuação, fluxos, transporte sanitário e estabilização.",
    "Médio prazo": "3 a 5 anos — ampliação de capacidade, equipamentos, equipe e fortalecimento regional.",
    "Longo prazo": "6 a 15 anos — implantação estruturante, mudança de papel hospitalar e redesenho territorial.",
}


# -----------------------------------------------------------------------------
# Imports protegidos dos módulos analíticos existentes
# -----------------------------------------------------------------------------
def _safe_call(func: Callable, *args, **kwargs) -> pd.DataFrame:
    try:
        df = func(*args, **kwargs)
        return df if isinstance(df, pd.DataFrame) else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def _coletar_fontes_recomendacoes() -> List[pd.DataFrame]:
    frames: List[pd.DataFrame] = []

    try:
        from services.rede_hospitalar_dados import recomendacoes_estrategicas, recomendacoes_aglomeracoes
        frames.append(_normalizar_frame(_safe_call(recomendacoes_estrategicas), "rede hospitalar"))
        frames.append(_normalizar_frame(_safe_call(recomendacoes_aglomeracoes), "aglomeração populacional"))
    except Exception:
        pass

    try:
        from services.localizacao_hospitalar import recomendacoes_localizacao
        frames.append(_normalizar_frame(_safe_call(recomendacoes_localizacao), "matriz de localização"))
    except Exception:
        pass

    try:
        from services.solicitacoes_hospital import recomendacoes_solicitacoes
        frames.append(_normalizar_frame(_safe_call(recomendacoes_solicitacoes), "municípios solicitantes"))
    except Exception:
        pass

    try:
        from services.linhas_cuidado_hospitalar import recomendacoes_linhas_cuidado
        frames.append(_normalizar_frame(_safe_call(recomendacoes_linhas_cuidado), "linhas de cuidado"))
    except Exception:
        pass

    try:
        from services.capacidade_demanda_analitica import recomendacoes_capacidade
        frames.append(_normalizar_frame(_safe_call(recomendacoes_capacidade), "capacidade x demanda"))
    except Exception:
        pass

    try:
        from services.planejamento_integrado import recomendacoes_planejamento_integrado
        frames.append(_normalizar_frame(_safe_call(recomendacoes_planejamento_integrado), "planejamento territorial integrado"))
    except Exception:
        pass

    try:
        from services.simulador_rede import carteira_recomendada_top
        frames.append(_normalizar_frame(_recomendacoes_simulador(_safe_call(carteira_recomendada_top, 12)), "simulador territorial"))
    except Exception:
        pass

    return [f for f in frames if isinstance(f, pd.DataFrame) and not f.empty]


def _recomendacoes_simulador(cart: pd.DataFrame) -> pd.DataFrame:
    if cart.empty:
        return pd.DataFrame()
    rows = []
    for _, r in cart.iterrows():
        prioridade = str(r.get("prioridade", "")).lower()
        if prioridade not in {"crítica", "critica", "alta"}:
            continue
        rows.append(
            {
                "prioridade": "alta" if prioridade in {"crítica", "critica"} else "média",
                "regiao": r.get("regiao", r.get("região", "não informado")),
                "unidade": r.get("polo", r.get("polo/município", "não informado")),
                "recomendacao": f"avaliar {str(r.get('estrategia', 'intervenção territorial')).lower()}",
                "justificativa": (
                    f"Simulador territorial: população agregada estimada de {r.get('populacao_aglomerada_2026', r.get('populacao_agregada', 'n/i'))}; "
                    f"tempo atual {r.get('tempo_atual_min', r.get('tempo_hospital_resolutivo_min', 'n/i'))} min; "
                    f"ganho de acesso estimado para {r.get('populacao_com_ganho_de_acesso', 'n/i')} habitantes."
                ),
                "horizonte": r.get("horizonte", "Curto prazo"),
            }
        )
    return pd.DataFrame(rows)


def _normalizar_frame(df: pd.DataFrame, origem: str) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame) or df.empty:
        return pd.DataFrame()
    out = df.copy()
    aliases = {
        "região": "regiao",
        "polo/município": "unidade",
        "decisão recomendada": "recomendacao",
        "decisao_recomendada": "recomendacao",
        "evidência": "justificativa",
        "evidencia": "justificativa",
        "ação": "recomendacao",
        "acao": "recomendacao",
    }
    for src, dst in aliases.items():
        if src in out.columns and dst not in out.columns:
            out[dst] = out[src]
    for col in ["prioridade", "regiao", "unidade", "recomendacao", "justificativa", "horizonte"]:
        if col not in out.columns:
            out[col] = "não informado"
    out["origem"] = origem
    out = out[["origem", "prioridade", "regiao", "unidade", "recomendacao", "justificativa", "horizonte"]].copy()
    out["prioridade"] = out["prioridade"].astype(str).str.lower().str.replace("critica", "crítica", regex=False)
    out["regiao"] = out["regiao"].astype(str)
    out["unidade"] = out["unidade"].astype(str)
    out["recomendacao"] = out["recomendacao"].astype(str)
    out["justificativa"] = out["justificativa"].astype(str)
    out["horizonte"] = out["horizonte"].astype(str).apply(normalizar_horizonte)
    return out


def normalizar_horizonte(valor: str) -> str:
    txt = str(valor or "").lower()
    if "longo" in txt or "2041" in txt or "15" in txt:
        return "Longo prazo"
    if "médio" in txt or "medio" in txt or "2029" in txt or "2031" in txt or "3 a 5" in txt:
        return "Médio prazo"
    if "curto" in txt or "2026" in txt or "2028" in txt or "1 a 2" in txt:
        return "Curto prazo"
    if "curto/médio" in txt or "curto/medio" in txt:
        return "Curto prazo"
    return "Curto prazo"


def prioridade_ordem(prioridade: str) -> int:
    p = str(prioridade).lower()
    if "crítica" in p or "critica" in p or "alta" in p:
        return 1
    if "média" in p or "media" in p or "moderada" in p:
        return 2
    if "baixa" in p:
        return 3
    return 4


def recomendacoes_consolidadas_df() -> pd.DataFrame:
    frames = _coletar_fontes_recomendacoes()
    if not frames:
        return pd.DataFrame(
            columns=["origem", "prioridade", "regiao", "unidade", "recomendacao", "justificativa", "horizonte"]
        )
    df = pd.concat(frames, ignore_index=True).drop_duplicates().reset_index(drop=True)
    df["ordem_prioridade"] = df["prioridade"].apply(prioridade_ordem)
    df = df.sort_values(["ordem_prioridade", "horizonte", "regiao", "unidade"]).drop(columns=["ordem_prioridade"])
    return df.reset_index(drop=True)


def _classificar_eixo(recomendacao: str, origem: str) -> str:
    texto = f"{recomendacao} {origem}".lower()
    if any(t in texto for t in ["uti", "leito", "capacidade", "ocupação", "ocupacao", "demanda"]):
        return "Capacidade hospitalar"
    if any(t in texto for t in ["hpp", "pequeno porte", "estabilização", "estabilizacao", "retaguarda"]):
        return "HPP e retaguarda"
    if any(t in texto for t in ["duplicidade", "sobreposição", "sobreposicao", "integrar", "pactuação", "pactuacao"]):
        return "Regionalização e pactuação"
    if any(t in texto for t in ["oncologia", "hemodinâmica", "hemodinamica", "avc", "trauma", "nefrologia", "linha"]):
        return "Linhas de cuidado e alta complexidade"
    if any(t in texto for t in ["transporte", "remoção", "remocao", "acesso", "tempo"]):
        return "Acesso, remoção e transporte"
    if any(t in texto for t in ["hospital regional", "implant", "fortalecer", "polo", "localização", "localizacao"]):
        return "Planejamento territorial"
    return "Gestão e validação técnica"


def _instancia_decisoria(eixo: str, prioridade: str) -> str:
    if eixo in {"Regionalização e pactuação", "Planejamento territorial"}:
        return "CIR/CIB + Gabinete SES/MT"
    if eixo in {"HPP e retaguarda", "Gestão e validação técnica"}:
        return "Área técnica SES/MT + Escritório Regional"
    if eixo in {"Linhas de cuidado e alta complexidade", "Capacidade hospitalar"}:
        return "Gabinete SES/MT + área hospitalar/especializada"
    if eixo == "Acesso, remoção e transporte":
        return "Regulação/Transporte Sanitário + Escritório Regional"
    return "Gabinete SES/MT"


def _responsavel_sugerido(eixo: str) -> str:
    mapa = {
        "Capacidade hospitalar": "Superintendência/área hospitalar + regulação + planejamento",
        "HPP e retaguarda": "Área hospitalar + Escritório Regional + município gestor",
        "Regionalização e pactuação": "Gabinete SES/MT + CIR/CIB + Escritório Regional",
        "Linhas de cuidado e alta complexidade": "Área especializada/hospitalar + regulação + contratualização",
        "Acesso, remoção e transporte": "Regulação estadual + transporte sanitário + municípios de referência",
        "Planejamento territorial": "Planejamento SES/MT + área hospitalar + investimento/obras",
        "Gestão e validação técnica": "Equipe técnica SES/MT + núcleo de dados/monitoramento",
    }
    return mapa.get(eixo, "SES/MT")


def _indicador_monitoramento(eixo: str) -> str:
    mapa = {
        "Capacidade hospitalar": "leitos por 100 mil hab.; UTI por 100 mil hab.; ocupação; tempo médio de permanência; giro de leitos",
        "HPP e retaguarda": "produção mensal; ocupação; funcionamento 24h; escala médica; distância ao hospital resolutivo; custo por produção",
        "Regionalização e pactuação": "fluxos pactuados; municípios referenciados; tempo de deslocamento; duplicidades evitadas",
        "Linhas de cuidado e alta complexidade": "oferta por linha; procedimentos habilitados; produção SIA/SIH/APAC; fila/regulação; mortalidade específica",
        "Acesso, remoção e transporte": "tempo até hospital resolutivo; remoções; tempo resposta; população em baixa acessibilidade",
        "Planejamento territorial": "população agregada; crescimento populacional; distância; sobreposição; custo estimado; impacto esperado",
        "Gestão e validação técnica": "percentual de dados validados; visitas técnicas realizadas; inconsistências sanadas",
    }
    return mapa.get(eixo, "indicador definido pela área técnica")


def _fonte_validacao(eixo: str) -> str:
    mapa = {
        "Capacidade hospitalar": "CNES leitos/equipes; SIH/SUS; regulação; censo/validação hospitalar SES/MT",
        "HPP e retaguarda": "CNES; formulário de validação HPP; produção local; visita técnica; custos/contratos",
        "Regionalização e pactuação": "PDR/PPI; CIR/CIB; regulação; fluxos assistenciais; georreferenciamento",
        "Linhas de cuidado e alta complexidade": "CNES habilitações/equipamentos; SIH/SUS; SIA/SUS/APAC; SIGTAP; regulação/fila",
        "Acesso, remoção e transporte": "malha viária; regulação; transporte sanitário; georreferenciamento; IBGE",
        "Planejamento territorial": "IBGE/projeções; CNES; SIH/SUS; SIA/SUS; regulação; custos/obras; validação SES/MT",
        "Gestão e validação técnica": "dicionário de dados; templates CSV; validação SES/MT; auditoria amostral",
    }
    return mapa.get(eixo, FONTE_PADRAO)


def _risco_nao_acao(eixo: str) -> str:
    mapa = {
        "Capacidade hospitalar": "manutenção de sobrecarga, filas, ocupação insegura e risco de transferência tardia",
        "HPP e retaguarda": "financiamento de baixa resolutividade ou perda de retaguarda essencial em área isolada",
        "Regionalização e pactuação": "duplicidade de investimentos, disputa municipal e baixa integração regional",
        "Linhas de cuidado e alta complexidade": "continuidade de vazios em oncologia, cardio, AVC, trauma, nefrologia ou reabilitação",
        "Acesso, remoção e transporte": "população distante sem acesso oportuno e maior risco assistencial em urgências",
        "Planejamento territorial": "implantação sem base populacional/territorial ou perda de oportunidade de polo regional",
        "Gestão e validação técnica": "decisão baseada em dado incompleto, nominal ou não validado",
    }
    return mapa.get(eixo, "risco assistencial e gerencial não classificado")


def plano_acao_df() -> pd.DataFrame:
    rec = recomendacoes_consolidadas_df()
    if rec.empty:
        return pd.DataFrame()

    rows = []
    for idx, r in rec.reset_index(drop=True).iterrows():
        eixo = _classificar_eixo(r.get("recomendacao", ""), r.get("origem", ""))
        prioridade = str(r.get("prioridade", "não informado")).lower()
        horizonte = normalizar_horizonte(r.get("horizonte", "Curto prazo"))
        rows.append(
            {
                "id_acao": f"PA-{idx + 1:03d}",
                "eixo": eixo,
                "prioridade": prioridade,
                "horizonte": horizonte,
                "regiao": r.get("regiao", "não informado"),
                "unidade_territorio": r.get("unidade", "não informado"),
                "acao_recomendada": r.get("recomendacao", "não informado"),
                "justificativa": r.get("justificativa", "não informado"),
                "origem_analitica": r.get("origem", "não informado"),
                "instancia_decisoria": _instancia_decisoria(eixo, prioridade),
                "responsavel_sugerido": _responsavel_sugerido(eixo),
                "indicador_monitoramento": _indicador_monitoramento(eixo),
                "fonte_validacao": _fonte_validacao(eixo),
                "status_sugerido": "A iniciar — validar dados e pactuar encaminhamento",
                "marco_validacao": _marco_validacao(horizonte, prioridade),
                "risco_de_nao_agir": _risco_nao_acao(eixo),
            }
        )
    df = pd.DataFrame(rows)
    df["ordem_prioridade"] = df["prioridade"].apply(prioridade_ordem)
    df["ordem_horizonte"] = df["horizonte"].map({"Curto prazo": 1, "Médio prazo": 2, "Longo prazo": 3}).fillna(4)
    return df.sort_values(["ordem_prioridade", "ordem_horizonte", "regiao", "unidade_territorio"]).drop(
        columns=["ordem_prioridade", "ordem_horizonte"]
    ).reset_index(drop=True)


def _marco_validacao(horizonte: str, prioridade: str) -> str:
    if horizonte == "Curto prazo" and prioridade in {"alta", "crítica", "critica"}:
        return "validar em até 90 dias e submeter à pactuação/decisão"
    if horizonte == "Curto prazo":
        return "validar no ciclo semestral de monitoramento"
    if horizonte == "Médio prazo":
        return "incluir em programação físico-financeira de 3 a 5 anos"
    return "incluir em carteira estruturante e revisão quadrienal do Plano Diretor"


def governanca_monitoramento_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "instancia": "Gabinete SES/MT",
                "papel": "priorizar decisões estratégicas, validar carteira e orientar pactuação",
                "produto": "agenda decisória, despacho, priorização de investimentos",
                "periodicidade": "mensal/bimestral para temas críticos",
            },
            {
                "instancia": "Áreas técnicas hospitalar, especializada, regulação e planejamento",
                "papel": "validar dados, qualificar recomendações e detalhar viabilidade técnica",
                "produto": "nota técnica, estudo regional, plano de ação por eixo",
                "periodicidade": "mensal no ciclo de implantação",
            },
            {
                "instancia": "Escritórios Regionais de Saúde",
                "papel": "apoiar validação territorial, fluxos, visita técnica e diálogo com municípios",
                "produto": "relatório regional e evidências de campo",
                "periodicidade": "trimestral ou conforme pauta CIR",
            },
            {
                "instancia": "CIR/CIB",
                "papel": "pactuar referências, fluxos, integração regional e carteira estratégica",
                "produto": "resolução, deliberação, ata e encaminhamentos pactuados",
                "periodicidade": "conforme calendário de pactuação",
            },
            {
                "instancia": "Hospitais/HPP/municípios gestores",
                "papel": "validar capacidade real, produção, equipe, escala, equipamentos, custos e gargalos",
                "produto": "formulário de validação, evidência documental e plano de adequação",
                "periodicidade": "semestral ou por visita técnica",
            },
        ]
    )


def indicadores_monitoramento_df() -> pd.DataFrame:
    plano = plano_acao_df()
    if plano.empty:
        return pd.DataFrame()
    rows = []
    for eixo, g in plano.groupby("eixo"):
        rows.append(
            {
                "eixo": eixo,
                "acoes": len(g),
                "prioridade_alta": int(g["prioridade"].isin(["alta", "crítica", "critica"]).sum()),
                "indicadores": _indicador_monitoramento(eixo),
                "fontes": _fonte_validacao(eixo),
                "uso": "monitorar execução, impacto e necessidade de revisão de decisão",
            }
        )
    return pd.DataFrame(rows).sort_values(["prioridade_alta", "acoes"], ascending=False)


def resumo_executivo_df() -> pd.DataFrame:
    plano = plano_acao_df()
    if plano.empty:
        return pd.DataFrame()
    return (
        plano.groupby(["horizonte", "eixo", "prioridade"], dropna=False)
        .size()
        .reset_index(name="quantidade")
        .sort_values(["horizonte", "quantidade"], ascending=[True, False])
    )


def gerar_pauta_markdown(plano: pd.DataFrame | None = None, limite: int = 12) -> str:
    if plano is None:
        plano = plano_acao_df()
    if plano.empty:
        return "# Plano de ação e monitoramento\n\nNenhuma ação disponível."

    top = plano.head(limite)
    hoje = date.today().strftime("%d/%m/%Y")
    linhas = [
        "# Plano de Ação e Monitoramento — Rede Hospitalar, HPP e Acessibilidade Assistencial",
        "",
        f"Data de geração: {hoje}",
        "",
        "## Finalidade",
        "Organizar recomendações do sistema em ações monitoráveis, com horizonte, instância decisória, fontes de validação e indicadores de acompanhamento.",
        "",
        "## Ações prioritárias",
    ]
    for _, r in top.iterrows():
        linhas.extend(
            [
                f"### {r['id_acao']} — {r['unidade_territorio']}",
                f"- Região: {r['regiao']}",
                f"- Eixo: {r['eixo']}",
                f"- Prioridade: {r['prioridade']}",
                f"- Horizonte: {r['horizonte']}",
                f"- Ação recomendada: {r['acao_recomendada']}",
                f"- Justificativa: {r['justificativa']}",
                f"- Instância decisória: {r['instancia_decisoria']}",
                f"- Responsável sugerido: {r['responsavel_sugerido']}",
                f"- Indicadores de monitoramento: {r['indicador_monitoramento']}",
                f"- Fontes de validação: {r['fonte_validacao']}",
                f"- Marco de validação: {r['marco_validacao']}",
                f"- Risco de não agir: {r['risco_de_nao_agir']}",
                "",
            ]
        )
    linhas.extend(
        [
            "## Observação metodológica",
            FONTE_PADRAO,
            "",
            "As ações são preliminares e dependem de validação técnica, territorial, assistencial, jurídica, financeira e de pactuação regional.",
        ]
    )
    return "\n".join(linhas)
