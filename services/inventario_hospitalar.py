from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import pandas as pd

from services.rede_hospitalar_dados import (
    hospitais_df,
    acessibilidade_municipios,
    pares_sobreposicao,
)

try:
    from services.lacunas_assistenciais import lacunas_municipio, cobertura_hospitalar_df
except Exception:  # proteção para ambientes em que a tela de lacunas ainda não exista
    lacunas_municipio = None
    cobertura_hospitalar_df = None


FONTE_SIMULADA = "Dados simulados do protótipo — substituir por CNES, SIH/SUS, SIA/SUS, regulação, custos e validação SES/MT."


INDICADORES_INVENTARIO = [
    {
        "indicador": "Leitos por população de referência",
        "fonte_oficial_esperada": "CNES + estimativas/projeções populacionais IBGE",
        "formula": "Leitos totais / população de referência × 10.000",
        "uso_no_sistema": "Avaliar suficiência da capacidade instalada por hospital/região.",
        "limitacao_do_prototipo": "População de referência e leitos são simulados.",
    },
    {
        "indicador": "UTI por população de referência",
        "fonte_oficial_esperada": "CNES + IBGE",
        "formula": "Leitos de UTI / população de referência × 100.000",
        "uso_no_sistema": "Identificar insuficiência de terapia intensiva e priorizar expansão.",
        "limitacao_do_prototipo": "Não diferencia habilitação, disponibilidade real e bloqueio de leitos.",
    },
    {
        "indicador": "Produção anual simulada por leito",
        "fonte_oficial_esperada": "SIH/SUS, SIA/SUS, sistemas estaduais e contratualização",
        "formula": "Produção anual / leitos totais",
        "uso_no_sistema": "Sinalizar baixa produção, sobrecarga ou necessidade de qualificação do perfil assistencial.",
        "limitacao_do_prototipo": "Produção é fictícia e mistura produção ambulatorial/hospitalar demonstrativa.",
    },
    {
        "indicador": "Taxa de ocupação hospitalar",
        "fonte_oficial_esperada": "Censo hospitalar, SIH/SUS, gestão estadual e informação hospitalar local",
        "formula": "Paciente-dia / leito-dia disponível × 100",
        "uso_no_sistema": "Classificar ociosidade, adequação, atenção, sobrecarga e criticidade.",
        "limitacao_do_prototipo": "Indicador simulado, sem série histórica mensal.",
    },
    {
        "indicador": "Tempo médio de permanência",
        "fonte_oficial_esperada": "SIH/SUS, prontuário, sistema hospitalar estadual",
        "formula": "Total de dias de permanência / número de saídas hospitalares",
        "uso_no_sistema": "Identificar baixa eficiência, perfil de alta complexidade ou gargalo de retaguarda.",
        "limitacao_do_prototipo": "Valor estimado por regra de negócio demonstrativa.",
    },
    {
        "indicador": "Giro de leitos",
        "fonte_oficial_esperada": "SIH/SUS, censo hospitalar e saídas hospitalares",
        "formula": "Saídas hospitalares / leitos operacionais",
        "uso_no_sistema": "Avaliar produtividade assistencial dos leitos disponíveis.",
        "limitacao_do_prototipo": "Saídas hospitalares são estimadas a partir da produção simulada.",
    },
    {
        "indicador": "Mortalidade hospitalar simulada",
        "fonte_oficial_esperada": "SIH/SUS, SIM, prontuário, núcleo de segurança do paciente",
        "formula": "Óbitos hospitalares / saídas hospitalares × 100",
        "uso_no_sistema": "Sinalizar necessidade de qualificação assistencial e análise de risco ajustado.",
        "limitacao_do_prototipo": "Não há ajuste por gravidade/case-mix nesta versão.",
    },
    {
        "indicador": "Infecção relacionada à assistência simulada",
        "fonte_oficial_esperada": "CCIH, vigilância hospitalar, ANVISA e informação hospitalar local",
        "formula": "Eventos de infecção / saídas ou pacientes-dia × 100",
        "uso_no_sistema": "Apoiar análise de qualidade e segurança do paciente.",
        "limitacao_do_prototipo": "Indicador fictício, usado apenas para demonstrar painel de qualidade.",
    },
    {
        "indicador": "Custo anual estimado",
        "fonte_oficial_esperada": "Fundo Estadual/Municipal de Saúde, FNS, SIOPS, contratos, contabilidade hospitalar",
        "formula": "Estimativa por composição de leitos, UTI, urgência, maternidade e centro cirúrgico",
        "uso_no_sistema": "Avaliar sustentabilidade e priorização de investimentos.",
        "limitacao_do_prototipo": "Não representa custo real; exige validação econômico-financeira.",
    },
]


EQUIPAMENTOS_PADRAO = {
    "estadual": ["tomógrafo", "raio-X digital", "ultrassom", "ressonância", "central de esterilização"],
    "hospital regional": ["tomógrafo", "raio-X digital", "ultrassom", "laboratório 24h"],
    "filantrópico": ["tomógrafo", "raio-X digital", "ultrassom"],
    "municipal": ["raio-X digital", "ultrassom", "laboratório básico"],
    "privado conveniado": ["tomógrafo", "raio-X digital", "ultrassom"],
    "HPP": ["raio-X", "laboratório básico", "sala de estabilização"],
}


def _sim_nao(valor) -> bool:
    return str(valor).strip().lower() in {"sim", "s", "true", "1"}


def _classificar_papel_rede(r: pd.Series) -> str:
    tipo = str(r.get("tipo", "")).lower()
    pop = float(r.get("pop_ref", 0) or 0)
    uti = float(r.get("uti_total", 0) or 0)
    leitos = float(r.get("leitos_totais", 0) or 0)
    voc = f"{r.get('vocacao_atual','')} {r.get('vocacao_proposta','')} {r.get('perfil','')}".lower()

    if "alta complexidade" in voc or (pop >= 900000 and uti >= 40):
        return "Hospital Estadual Estratégico / Alta Complexidade"
    if pop >= 450000 or uti >= 20:
        return "Hospital Macrorregional ou Regional Resolutivo"
    if tipo == "hospital regional" or pop >= 180000:
        return "Hospital Regional"
    if tipo == "hpp" or leitos <= 35:
        return "HPP / Hospital Local"
    return "Hospital Local ou Complementar"


def _recomendacao_cadastro_mae(r: pd.Series) -> str:
    tipo = str(r.get("tipo", ""))
    ocupacao = float(r.get("ocupacao", 0) or 0)
    uti = float(r.get("uti_total", 0) or 0)
    pop = float(r.get("pop_ref", 0) or 0)
    papel = str(r.get("papel_rede", ""))
    leitos_por_10mil = float(r.get("leitos_por_10mil_pop_ref", 0) or 0)

    if tipo == "HPP" and ocupacao < 35:
        return "Validar produção real, essencialidade territorial e possibilidade de conversão/retaguarda qualificada."
    if ocupacao >= 92 and pop >= 250000:
        return "Priorizar estudo de expansão até 2028, regulação de fluxos e reforço de equipe/equipamentos."
    if uti == 0 and pop >= 120000:
        return "Avaliar leitos de estabilização avançada, UTI regional ou pactuação formal com referência próxima."
    if "Alta Complexidade" in papel and leitos_por_10mil < 2.5:
        return "Revisar suficiência de leitos frente à população referenciada e às linhas de cuidado estratégicas."
    if ocupacao <= 45 and tipo != "HPP":
        return "Reavaliar vocação, contratualização, produção e inserção na rede regional."
    return "Manter monitoramento, qualificar dados e consolidar papel assistencial pactuado."


def _equipamentos_simulados(r: pd.Series) -> str:
    tipo = str(r.get("tipo", "")).strip()
    equipamentos = list(EQUIPAMENTOS_PADRAO.get(tipo, ["raio-X", "ultrassom"]))
    serv = str(r.get("servicos_ofertados", "")).lower()
    if "oncologia" in serv:
        equipamentos.append("equipamentos oncológicos/infusão")
    if "hemodinâmica" in serv or "cardiologia" in serv:
        equipamentos.append("hemodinâmica ou suporte cardiovascular")
    if "avc" in serv or "neuro" in serv:
        equipamentos.append("tomografia 24h / suporte neurológico")
    if float(r.get("uti_total", 0) or 0) > 0:
        equipamentos.append("monitores multiparamétricos e ventiladores")
    return "; ".join(dict.fromkeys(equipamentos))


def inventario_expandido_df() -> pd.DataFrame:
    """Retorna inventário hospitalar com indicadores simulados de gestão, eficiência e qualidade."""
    df = hospitais_df().copy()

    # Compatibilidade caso a base simulada anterior não tenha algum campo esperado.
    for col in ["leitos_totais", "uti_total", "producao_por_leito", "servicos_ofertados"]:
        if col not in df.columns:
            if col == "leitos_totais":
                df[col] = df[["leitos_clinicos", "leitos_cirurgicos", "uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum(axis=1)
            elif col == "uti_total":
                df[col] = df[["uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum(axis=1)
            elif col == "producao_por_leito":
                df[col] = (df["producao_anual"] / df["leitos_totais"].replace(0, 1)).round(1)
            else:
                df[col] = "clínica; estabilização"

    tipo_fator_internacao = {
        "estadual": 0.24,
        "hospital regional": 0.30,
        "filantrópico": 0.25,
        "municipal": 0.28,
        "privado conveniado": 0.22,
        "HPP": 0.38,
    }
    df["internacoes_estimadas"] = df.apply(
        lambda r: int(float(r["producao_anual"]) * tipo_fator_internacao.get(str(r["tipo"]), 0.26)), axis=1
    )

    base_perm = {
        "estadual": 5.6,
        "hospital regional": 4.7,
        "filantrópico": 4.9,
        "municipal": 3.6,
        "privado conveniado": 3.8,
        "HPP": 2.4,
    }
    df["tempo_medio_permanencia_dias"] = df.apply(
        lambda r: round(base_perm.get(str(r["tipo"]), 4.0) + max(0, float(r["ocupacao"]) - 85) / 30, 1), axis=1
    )
    df["giro_leitos_ano"] = (df["internacoes_estimadas"] / df["leitos_totais"].replace(0, 1)).round(1)
    df["leitos_por_10mil_pop_ref"] = (df["leitos_totais"] / df["pop_ref"].replace(0, 1) * 10000).round(2)
    df["uti_por_100mil_pop_ref"] = (df["uti_total"] / df["pop_ref"].replace(0, 1) * 100000).round(2)

    df["trabalhadores_estimados"] = df.apply(
        lambda r: int(r["leitos_totais"] * 3.1 + r["uti_total"] * 4.8 + (18 if _sim_nao(r.get("urgencia")) else 0) + (10 if _sim_nao(r.get("maternidade")) else 0)),
        axis=1,
    )
    df["medicos_estimados"] = df.apply(lambda r: int(r["leitos_totais"] * 0.34 + r["uti_total"] * 0.9 + (8 if _sim_nao(r.get("urgencia")) else 0)), axis=1)
    df["enfermagem_estimado"] = (df["trabalhadores_estimados"] * 0.56).astype(int)
    df["forca_trabalho_por_1000_pop_ref"] = (df["trabalhadores_estimados"] / df["pop_ref"].replace(0, 1) * 1000).round(2)

    df["taxa_mortalidade_hospitalar_%"] = df.apply(
        lambda r: round(1.2 + (0.9 if r["tipo"] in ["estadual", "hospital regional"] else 0.4) + max(0, r["ocupacao"] - 85) * 0.035 + (0.35 if r["uti_total"] > 0 else 0), 2),
        axis=1,
    )
    df["taxa_infeccao_assistencial_%"] = df.apply(
        lambda r: round(0.8 + r["uti_total"] * 0.018 + max(0, r["ocupacao"] - 80) * 0.025 + (0.3 if _sim_nao(r.get("centro_cirurgico")) else 0), 2),
        axis=1,
    )

    df["custo_anual_estimado_mi"] = df.apply(
        lambda r: round(
            r["leitos_clinicos"] * 0.38
            + r["leitos_cirurgicos"] * 0.58
            + r["uti_total"] * 2.15
            + (8.0 if _sim_nao(r.get("urgencia")) else 0)
            + (5.0 if _sim_nao(r.get("maternidade")) else 0)
            + (6.0 if _sim_nao(r.get("centro_cirurgico")) else 0),
            1,
        ),
        axis=1,
    )
    receita_fator = {
        "estadual": 0.88,
        "hospital regional": 0.84,
        "filantrópico": 0.78,
        "municipal": 0.70,
        "privado conveniado": 0.82,
        "HPP": 0.62,
    }
    df["receita_anual_estimada_mi"] = df.apply(lambda r: round(r["custo_anual_estimado_mi"] * receita_fator.get(str(r["tipo"]), 0.78), 1), axis=1)
    df["gap_financiamento_mi"] = (df["custo_anual_estimado_mi"] - df["receita_anual_estimada_mi"]).round(1)
    df["custo_por_producao_estimada"] = (df["custo_anual_estimado_mi"] * 1_000_000 / df["producao_anual"].replace(0, 1)).round(0).astype(int)

    df["papel_rede"] = df.apply(_classificar_papel_rede, axis=1)
    df["equipamentos_existentes_simulados"] = df.apply(_equipamentos_simulados, axis=1)
    df["equipamentos_necessarios_preliminares"] = df.apply(_equipamentos_necessarios, axis=1)
    df["risco_qualidade_eficiencia"] = df.apply(_risco_qualidade_eficiencia, axis=1)
    df["recomendacao_cadastro_mae"] = df.apply(_recomendacao_cadastro_mae, axis=1)

    ordem = {
        "crítico": 5,
        "sobrecarregado": 4,
        "estratégico": 3,
        "em expansão": 3,
        "adequado": 2,
        "ocioso": 1,
    }
    df["prioridade_revisao_cadastro"] = df["situacao"].map(ordem).fillna(2).astype(int)
    df.loc[df["risco_qualidade_eficiencia"] == "alto", "prioridade_revisao_cadastro"] += 1
    return df


def _equipamentos_necessarios(r: pd.Series) -> str:
    necessidades: List[str] = []
    serv = str(r.get("servicos_ofertados", "")).lower()
    pop = float(r.get("pop_ref", 0) or 0)
    tipo = str(r.get("tipo", ""))
    uti = float(r.get("uti_total", 0) or 0)

    if pop >= 250000 and "tom" not in str(r.get("equipamentos_existentes_simulados", "")).lower():
        necessidades.append("tomógrafo 24h")
    if ("oncologia" in serv or pop >= 500000) and "radioterapia" not in serv:
        necessidades.append("avaliar radioterapia/oncologia conforme fila regional")
    if ("cardiologia" in serv or pop >= 300000) and "hemodin" not in serv:
        necessidades.append("avaliar hemodinâmica regional")
    if uti == 0 and pop >= 120000:
        necessidades.append("leitos de UTI ou estabilização avançada")
    if tipo == "HPP":
        necessidades.append("validar sala de estabilização, ambulância e escala 24h")
    return "; ".join(necessidades) if necessidades else "sem necessidade crítica simulada"


def _risco_qualidade_eficiencia(r: pd.Series) -> str:
    pontos = 0
    if float(r.get("ocupacao", 0) or 0) >= 92:
        pontos += 2
    if float(r.get("tempo_medio_permanencia_dias", 0) or 0) >= 5.5:
        pontos += 1
    if float(r.get("taxa_mortalidade_hospitalar_%", 0) or 0) >= 3.2:
        pontos += 1
    if float(r.get("taxa_infeccao_assistencial_%", 0) or 0) >= 2.5:
        pontos += 1
    if float(r.get("ocupacao", 0) or 0) <= 40 and str(r.get("tipo", "")) != "HPP":
        pontos += 1
    if pontos >= 4:
        return "alto"
    if pontos >= 2:
        return "moderado"
    return "baixo"


def indicadores_inventario_df() -> pd.DataFrame:
    return pd.DataFrame(INDICADORES_INVENTARIO)


def ficha_tecnica_hospital(nome_hospital: str) -> Dict[str, pd.DataFrame | pd.Series | str]:
    inv = inventario_expandido_df()
    selecionado = inv[inv["nome"] == nome_hospital]
    if selecionado.empty:
        raise ValueError(f"Hospital não encontrado: {nome_hospital}")
    hospital = selecionado.iloc[0]

    acesso = acessibilidade_municipios()
    influencia = acesso[acesso["hospital_mais_proximo"] == nome_hospital].copy()
    if influencia.empty:
        refs = [x.strip() for x in str(hospital.get("municipios_ref", "")).split(";") if x.strip()]
        influencia = pd.DataFrame({
            "municipio": refs or [hospital["municipio"]],
            "observacao": "Município pactuado no cadastro simulado; validar com regulação e referências reais.",
        })

    pares = pares_sobreposicao(110)
    if not pares.empty:
        sobre = pares[(pares["hospital_a"] == nome_hospital) | (pares["hospital_b"] == nome_hospital)].copy()
    else:
        sobre = pd.DataFrame(columns=["hospital_a", "municipio_a", "hospital_b", "municipio_b", "distancia_km", "leitura"])

    cobertura = pd.DataFrame()
    if cobertura_hospitalar_df is not None:
        try:
            cobertura = cobertura_hospitalar_df()
            cobertura = cobertura[cobertura["hospital"] == nome_hospital].copy()
        except Exception:
            cobertura = pd.DataFrame()

    lacunas = pd.DataFrame()
    if lacunas_municipio is not None:
        try:
            lacunas = lacunas_municipio(str(hospital["municipio"]))
            lacunas = lacunas[lacunas["status"].astype(str).str.contains("lacuna", case=False, na=False)].copy()
        except Exception:
            lacunas = pd.DataFrame()

    return {
        "hospital": hospital,
        "area_influencia": influencia,
        "sobreposicoes": sobre,
        "cobertura": cobertura,
        "lacunas_municipio": lacunas,
        "fonte": FONTE_SIMULADA,
    }


def ficha_markdown(nome_hospital: str) -> str:
    ficha = ficha_tecnica_hospital(nome_hospital)
    h = ficha["hospital"]
    influencia = ficha["area_influencia"]
    sobre = ficha["sobreposicoes"]
    lacunas = ficha["lacunas_municipio"]

    municipios_influencia = ", ".join(influencia["municipio"].astype(str).head(12).tolist()) if not influencia.empty and "municipio" in influencia.columns else "validar"
    lacunas_txt = ", ".join(lacunas["item"].astype(str).head(8).tolist()) if not lacunas.empty and "item" in lacunas.columns else "sem lacuna simulada relevante no recorte"
    sobre_txt = "sem sobreposição crítica no raio simulado"
    if not sobre.empty:
        pares_txt = []
        for _, r in sobre.head(5).iterrows():
            outro = r["hospital_b"] if r["hospital_a"] == nome_hospital else r["hospital_a"]
            pares_txt.append(f"{outro} ({r['distancia_km']} km)")
        sobre_txt = "; ".join(pares_txt)

    return f"""# Ficha técnica preliminar — {h['nome']}

> Dados simulados/fictícios. Substituir por CNES, SIH/SUS, SIA/SUS, regulação, custos e validação SES/MT antes de qualquer decisão.

## Identificação
- Município: {h['municipio']}
- Região de saúde: {h['regiao']}
- Macrorregião: {h['macrorregiao']}
- CNES fictício: {h['cnes']}
- Tipo: {h['tipo']}
- Gestão: {h['gestao']}
- Papel preliminar na rede: {h['papel_rede']}

## Capacidade instalada simulada
- Leitos totais: {int(h['leitos_totais'])}
- UTI total: {int(h['uti_total'])}
- Leitos por 10 mil habitantes de referência: {h['leitos_por_10mil_pop_ref']}
- UTI por 100 mil habitantes de referência: {h['uti_por_100mil_pop_ref']}
- População de referência: {int(h['pop_ref']):,}

## Produção, eficiência e qualidade
- Produção anual simulada: {int(h['producao_anual']):,}
- Internações estimadas: {int(h['internacoes_estimadas']):,}
- Taxa de ocupação simulada: {h['ocupacao']}%
- Tempo médio de permanência simulado: {h['tempo_medio_permanencia_dias']} dias
- Giro de leitos estimado: {h['giro_leitos_ano']}
- Mortalidade hospitalar simulada: {h['taxa_mortalidade_hospitalar_%']}%
- Infecção relacionada à assistência simulada: {h['taxa_infeccao_assistencial_%']}%
- Risco qualidade/eficiência: {h['risco_qualidade_eficiencia']}

## Território e rede
- Municípios/área de influência simulada: {municipios_influencia}
- Sobreposições próximas: {sobre_txt}
- Lacunas prioritárias no município: {lacunas_txt}

## Vocação
- Perfil assistencial atual: {h['perfil']}
- Vocação atual: {h['vocacao_atual']}
- Vocação proposta: {h['vocacao_proposta']}

## Equipamentos e financiamento
- Equipamentos existentes simulados: {h['equipamentos_existentes_simulados']}
- Equipamentos/necessidades preliminares: {h['equipamentos_necessarios_preliminares']}
- Custo anual estimado: R$ {h['custo_anual_estimado_mi']} mi
- Receita anual estimada: R$ {h['receita_anual_estimada_mi']} mi
- Gap estimado: R$ {h['gap_financiamento_mi']} mi

## Recomendação preliminar
{h['recomendacao_cadastro_mae']}

## Fonte/metodologia
{FONTE_SIMULADA}
""".replace(",", ".")
