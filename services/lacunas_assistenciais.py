from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd

from services.catalogo_indicadores import fonte_curta, indicador_info
from services.rede_hospitalar_dados import hospitais_df, municipios_df


# -----------------------------------------------------------------------------
# Serviço de dados simulados para Lacunas de Especialidades e Procedimentos 2.0
# -----------------------------------------------------------------------------
# Objetivo desta camada:
# - demonstrar a lógica do sistema sem usar bases oficiais pesadas nesta fase;
# - separar "existência de hospital" de "oferta resolutiva real";
# - explicitar fonte esperada e fórmula/indicador em cada análise;
# - preparar substituição futura por CNES, SIH/SUS, SIA/SUS, SIGTAP, regulação,
#   habilitações, contratos e bases estaduais validadas.


@dataclass(frozen=True)
class ItemAssistencial:
    item: str
    grupo: str
    linha_cuidado: str
    natureza_lacuna: str
    indicador_codigo: str
    criticidade_base: int
    necessidade_capital: bool = False


ITEMS_ASSISTENCIAIS: list[ItemAssistencial] = [
    # Cardiovascular / AVC
    ItemAssistencial("Cardiologia clínica", "especialidade", "Cardiovascular", "especialidade", "COB.1.02", 55, True),
    ItemAssistencial("Hemodinâmica 24h", "serviço estratégico", "Cardiovascular", "equipamento/serviço", "MAC.SES.03", 90, True),
    ItemAssistencial("Cateterismo cardíaco", "procedimento", "Cardiovascular", "procedimento", "MAC.SES.03", 82, True),
    ItemAssistencial("Angioplastia primária", "procedimento", "Cardiovascular", "procedimento", "MAC.SES.03", 92, True),
    ItemAssistencial("Neurologia clínica", "especialidade", "AVC e neurologia", "especialidade", "COB.1.02", 65, True),
    ItemAssistencial("Linha AVC 24h", "serviço estratégico", "AVC e neurologia", "escala/fluxo", "MAC.SES.03", 90, True),
    ItemAssistencial("Trombólise AVC", "procedimento", "AVC e neurologia", "procedimento/escala", "MAC.SES.03", 88, True),
    ItemAssistencial("Trombectomia mecânica", "procedimento", "AVC e neurologia", "procedimento/equipe", "MAC.SES.03", 96, True),
    ItemAssistencial("Neurocirurgia", "especialidade", "AVC e neurologia", "especialidade/equipe", "MAC.SES.03", 92, True),
    ItemAssistencial("Neurocirurgia de urgência", "procedimento", "AVC e neurologia", "escala/equipe", "MAC.SES.03", 95, True),

    # Trauma e urgência
    ItemAssistencial("Ortopedia/trauma", "especialidade", "Trauma e causas externas", "especialidade", "MRB.4.01", 76, True),
    ItemAssistencial("Cirurgia ortopédica de alta complexidade", "procedimento", "Trauma e causas externas", "procedimento/equipe", "MRB.4.01", 84, True),
    ItemAssistencial("Tomografia 24h", "equipamento", "Trauma e causas externas", "equipamento/escala", "REC.2.03", 82, True),
    ItemAssistencial("Ressonância magnética hospitalar", "equipamento", "Diagnóstico por imagem", "equipamento/produção", "REC.2.03", 68, True),
    ItemAssistencial("Banco de sangue/suporte transfusional", "serviço estratégico", "Trauma e urgência", "serviço de apoio", "MAC.SES.03", 82, True),

    # Oncologia
    ItemAssistencial("Oncologia clínica", "especialidade", "Oncologia", "especialidade", "MRT.5.02", 86, True),
    ItemAssistencial("Quimioterapia", "serviço estratégico", "Oncologia", "serviço/habilitação", "MRT.5.02", 86, True),
    ItemAssistencial("Radioterapia", "serviço estratégico", "Oncologia", "equipamento/habilitação", "MRT.5.02", 96, True),
    ItemAssistencial("Cirurgia oncológica", "procedimento", "Oncologia", "procedimento/equipe", "MRT.5.02", 88, True),
    ItemAssistencial("PET-CT", "equipamento", "Oncologia", "equipamento", "REC.2.03", 80, True),
    ItemAssistencial("Cuidados paliativos especializados", "serviço estratégico", "Cuidados paliativos", "equipe/linha de cuidado", "MAC.SES.03", 76, True),

    # Materno-infantil / UTI
    ItemAssistencial("Obstetrícia alto risco", "especialidade", "Materno-infantil", "especialidade/equipe", "COB.2.01", 84, True),
    ItemAssistencial("Parto alto risco", "procedimento", "Materno-infantil", "procedimento/escala", "COB.2.01", 86, True),
    ItemAssistencial("UTI neonatal de referência", "serviço estratégico", "Materno-infantil", "leito/equipe", "REC.2.01", 88, True),
    ItemAssistencial("UTI pediátrica", "serviço estratégico", "Pediatria especializada", "leito/equipe", "REC.2.01", 84, True),
    ItemAssistencial("Pediatria especializada", "especialidade", "Pediatria especializada", "especialidade", "COB.1.02", 72, True),

    # Nefrologia / saúde mental / reabilitação
    ItemAssistencial("Nefrologia/hemodiálise", "serviço estratégico", "Nefrologia", "serviço/equipamento", "MAC.SES.03", 82, True),
    ItemAssistencial("Hemodiálise aguda", "procedimento", "Nefrologia", "procedimento/escala", "MAC.SES.03", 84, True),
    ItemAssistencial("Psiquiatria/leitos saúde mental", "serviço estratégico", "Saúde mental", "leito/equipe", "REC.2.01", 82, True),
    ItemAssistencial("Leito psiquiátrico integral", "serviço estratégico", "Saúde mental", "leito/equipe", "REC.2.01", 86, True),
    ItemAssistencial("Reabilitação especializada", "serviço estratégico", "Reabilitação", "equipe/serviço", "COB.1.02", 78, True),
    ItemAssistencial("Reabilitação pós-AVC", "procedimento", "Reabilitação", "equipe/linha de cuidado", "COB.1.02", 86, True),

    # Ambulatorial/cirúrgico especializado
    ItemAssistencial("Cirurgia vascular", "especialidade", "Doenças crônicas e vascular", "especialidade/equipe", "COB.2.01", 78, True),
    ItemAssistencial("Endocrinologia", "especialidade", "Doenças crônicas", "especialidade", "COB.1.02", 55, True),
    ItemAssistencial("Oftalmologia cirúrgica", "especialidade", "Oftalmologia", "especialidade/procedimento", "COB.2.01", 72, True),
    ItemAssistencial("Colonoscopia diagnóstica", "procedimento", "Diagnóstico especializado", "procedimento/produção", "COB.1.02", 64, True),
    ItemAssistencial("Endoscopia terapêutica", "procedimento", "Diagnóstico especializado", "procedimento/produção", "COB.1.02", 66, True),
]


# Cobertura simulada por unidades do inventário. O item pode estar: "pleno" ou
# "parcial". A versão 2.0 diferencia serviço nominal de serviço resolutivo.
COBERTURA_BASE = {
    "Hospital Estadual Santa Casa": {
        "Cardiologia clínica": "pleno",
        "Hemodinâmica 24h": "parcial",
        "Cateterismo cardíaco": "pleno",
        "Angioplastia primária": "parcial",
        "Neurologia clínica": "pleno",
        "Linha AVC 24h": "parcial",
        "Trombólise AVC": "parcial",
        "Neurocirurgia": "pleno",
        "Neurocirurgia de urgência": "parcial",
        "Ortopedia/trauma": "pleno",
        "Tomografia 24h": "pleno",
        "Ressonância magnética hospitalar": "pleno",
        "Banco de sangue/suporte transfusional": "pleno",
        "Oncologia clínica": "pleno",
        "Quimioterapia": "pleno",
        "Cirurgia oncológica": "parcial",
        "Nefrologia/hemodiálise": "pleno",
        "Hemodiálise aguda": "parcial",
        "UTI neonatal de referência": "pleno",
        "UTI pediátrica": "pleno",
        "Pediatria especializada": "pleno",
        "Obstetrícia alto risco": "pleno",
        "Parto alto risco": "pleno",
        "Cirurgia vascular": "parcial",
        "Colonoscopia diagnóstica": "pleno",
        "Endoscopia terapêutica": "pleno",
        "Cuidados paliativos especializados": "parcial",
    },
    "Hospital Metropolitano": {
        "Ortopedia/trauma": "pleno",
        "Cirurgia ortopédica de alta complexidade": "pleno",
        "Tomografia 24h": "pleno",
        "Ressonância magnética hospitalar": "pleno",
        "UTI pediátrica": "parcial",
        "UTI neonatal de referência": "parcial",
        "Pediatria especializada": "parcial",
        "Endoscopia terapêutica": "parcial",
    },
    "Hospital Regional de Rondonópolis": {
        "Cardiologia clínica": "pleno",
        "Linha AVC 24h": "parcial",
        "Trombólise AVC": "parcial",
        "Ortopedia/trauma": "pleno",
        "Cirurgia ortopédica de alta complexidade": "parcial",
        "Tomografia 24h": "pleno",
        "Obstetrícia alto risco": "pleno",
        "Parto alto risco": "pleno",
        "UTI neonatal de referência": "pleno",
        "Pediatria especializada": "parcial",
    },
    "Hospital Regional de Sinop": {
        "Cardiologia clínica": "pleno",
        "Neurologia clínica": "parcial",
        "Linha AVC 24h": "parcial",
        "Trombólise AVC": "parcial",
        "Ortopedia/trauma": "pleno",
        "Tomografia 24h": "pleno",
        "Obstetrícia alto risco": "pleno",
        "Parto alto risco": "pleno",
        "UTI neonatal de referência": "pleno",
        "Nefrologia/hemodiálise": "parcial",
    },
    "Hospital Regional de Sorriso": {
        "Cardiologia clínica": "pleno",
        "Nefrologia/hemodiálise": "pleno",
        "Hemodiálise aguda": "parcial",
        "Ortopedia/trauma": "pleno",
        "Tomografia 24h": "pleno",
    },
    "Hospital São Lucas de Tangará": {
        "Cardiologia clínica": "pleno",
        "Ortopedia/trauma": "pleno",
        "Tomografia 24h": "pleno",
        "Obstetrícia alto risco": "pleno",
        "Parto alto risco": "pleno",
    },
    "Hospital Regional de Cáceres": {
        "Ortopedia/trauma": "pleno",
        "Tomografia 24h": "pleno",
        "Obstetrícia alto risco": "pleno",
        "Parto alto risco": "pleno",
        "UTI neonatal de referência": "pleno",
    },
    "Hospital Municipal Milton Pessoa Morbeck": {
        "Cardiologia clínica": "parcial",
        "Ortopedia/trauma": "pleno",
        "Tomografia 24h": "pleno",
    },
    "Hospital Regional de Alta Floresta": {"Ortopedia/trauma": "pleno", "Tomografia 24h": "pleno"},
    "Hospital Municipal de Juína": {"Obstetrícia alto risco": "pleno", "Tomografia 24h": "pleno"},
    "Hospital Regional de Água Boa": {"Ortopedia/trauma": "pleno", "Tomografia 24h": "pleno"},
    "Hospital Regional de Peixoto de Azevedo": {"Ortopedia/trauma": "pleno", "Tomografia 24h": "pleno"},
    "Hospital Municipal de Confresa": {"Obstetrícia alto risco": "pleno", "Tomografia 24h": "pleno"},
}


# Camada complementar para simular Cuiabá como grande polo com múltiplos hospitais
# e serviços, sem alterar o inventário-mãe do sistema nesta fase.
OFERTA_COMPLEMENTAR_CUIABA = [
    {"hospital": "Hospital Universitário/Ensino — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "ensino/contratualizado", "item": "Endocrinologia", "situacao_oferta": "pleno"},
    {"hospital": "Hospital Universitário/Ensino — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "ensino/contratualizado", "item": "Psiquiatria/leitos saúde mental", "situacao_oferta": "parcial"},
    {"hospital": "Hospital Especializado Oncologia — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "especializado/contratualizado", "item": "Radioterapia", "situacao_oferta": "parcial"},
    {"hospital": "Hospital Especializado Oncologia — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "especializado/contratualizado", "item": "PET-CT", "situacao_oferta": "parcial"},
    {"hospital": "Hospital Privado Conveniado — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "privado conveniado", "item": "Oftalmologia cirúrgica", "situacao_oferta": "parcial"},
    {"hospital": "Centro de Reabilitação Estadual — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "centro especializado", "item": "Reabilitação especializada", "situacao_oferta": "pleno"},
    {"hospital": "Centro de Reabilitação Estadual — simulado", "municipio": "Cuiabá", "regiao": "Baixada Cuiabana", "macrorregiao": "Centro", "tipo_hospital": "centro especializado", "item": "Reabilitação pós-AVC", "situacao_oferta": "parcial"},
]


DEMANDA_MUNICIPAL_ESPECIFICA = {
    "Cuiabá": [item.item for item in ITEMS_ASSISTENCIAIS if item.necessidade_capital],
    "Várzea Grande": [
        "Cardiologia clínica", "Ortopedia/trauma", "Cirurgia ortopédica de alta complexidade", "Tomografia 24h",
        "Ressonância magnética hospitalar", "UTI pediátrica", "UTI neonatal de referência", "Pediatria especializada",
        "Obstetrícia alto risco", "Parto alto risco", "Reabilitação pós-AVC", "Endoscopia terapêutica",
    ],
    "Rondonópolis": [
        "Cardiologia clínica", "Hemodinâmica 24h", "Cateterismo cardíaco", "Angioplastia primária",
        "Linha AVC 24h", "Trombólise AVC", "Ortopedia/trauma", "Cirurgia ortopédica de alta complexidade",
        "Tomografia 24h", "Ressonância magnética hospitalar", "Obstetrícia alto risco", "Parto alto risco",
        "UTI neonatal de referência", "Oncologia clínica", "Quimioterapia", "Nefrologia/hemodiálise",
    ],
    "Sinop": [
        "Cardiologia clínica", "Hemodinâmica 24h", "Cateterismo cardíaco", "Linha AVC 24h", "Trombólise AVC",
        "Neurologia clínica", "Ortopedia/trauma", "Tomografia 24h", "Ressonância magnética hospitalar",
        "Obstetrícia alto risco", "Parto alto risco", "UTI neonatal de referência", "Oncologia clínica", "Nefrologia/hemodiálise",
    ],
}


def _item_map() -> dict[str, ItemAssistencial]:
    return {i.item: i for i in ITEMS_ASSISTENCIAIS}


def _indicador_item(item: str) -> dict:
    meta = _item_map().get(item)
    codigo = meta.indicador_codigo if meta else "MAC.SES.03"
    info = indicador_info(codigo) or {}
    return {
        "indicador_codigo": codigo,
        "indicador_nome": info.get("indicador", "Índice de lacuna assistencial por especialidade/procedimento"),
        "fonte_esperada": info.get("fonte_operacional_futura", "CNES + SIH/SUS + SIA/SUS + SIGTAP + regulação/fila + contratos/habilitações."),
        "fonte_primaria": info.get("fonte_primaria", "Bases oficiais do SUS e validação SES/MT."),
        "formula_referencia": info.get("formula", "Demanda esperada − oferta validada."),
        "periodicidade": info.get("periodicidade", "Mensal/trimestral."),
        "granularidade": info.get("granularidade", "Município, região, hospital, especialidade e procedimento."),
        "limitacoes": info.get("limitacoes", "Dado simulado; requer validação de oferta real, escala, produção, habilitação e fila."),
        "fonte_resumida": fonte_curta(codigo),
    }


def _base_hospitais_complementar() -> pd.DataFrame:
    rows = []
    hospitais = hospitais_df()
    for _, h in hospitais.iterrows():
        cobertura = COBERTURA_BASE.get(h["nome"], {})
        for item, situacao in cobertura.items():
            meta = _item_map().get(item)
            ind = _indicador_item(item)
            rows.append({
                "hospital": h["nome"],
                "municipio": h["municipio"],
                "regiao": h["regiao"],
                "macrorregiao": h.get("macrorregiao", "não informada"),
                "tipo_hospital": h["tipo"],
                "fonte_cadastro": "inventário hospitalar simulado",
                "item": item,
                "grupo": meta.grupo if meta else "serviço",
                "linha_cuidado": meta.linha_cuidado if meta else "não classificada",
                "natureza_lacuna": meta.natureza_lacuna if meta else "não classificada",
                "situacao_oferta": situacao,
                "oferta_resolutiva": "sim" if situacao == "pleno" else "parcial",
                **ind,
            })
    for row in OFERTA_COMPLEMENTAR_CUIABA:
        meta = _item_map().get(row["item"])
        ind = _indicador_item(row["item"])
        rows.append({
            **row,
            "fonte_cadastro": "oferta complementar simulada para demonstrar Cuiabá como polo",
            "grupo": meta.grupo if meta else "serviço",
            "linha_cuidado": meta.linha_cuidado if meta else "não classificada",
            "natureza_lacuna": meta.natureza_lacuna if meta else "não classificada",
            "oferta_resolutiva": "sim" if row["situacao_oferta"] == "pleno" else "parcial",
            **ind,
        })
    return pd.DataFrame(rows)


def cobertura_hospitalar_df() -> pd.DataFrame:
    """Oferta simulada expandida, com fonte/indicador em cada item."""
    df = _base_hospitais_complementar()
    if df.empty:
        return pd.DataFrame(columns=[
            "hospital", "municipio", "regiao", "item", "grupo", "linha_cuidado", "situacao_oferta", "indicador_codigo"
        ])
    return df.sort_values(["regiao", "municipio", "hospital", "linha_cuidado", "item"]).reset_index(drop=True)


def demanda_esperada_municipio(municipio: str) -> list[str]:
    if municipio in DEMANDA_MUNICIPAL_ESPECIFICA:
        return DEMANDA_MUNICIPAL_ESPECIFICA[municipio]

    m = municipios_df()
    row = m[m["municipio"].eq(municipio)]
    pop = int(row["populacao"].iloc[0]) if not row.empty else 0
    crescimento = str(row["crescimento"].iloc[0]) if not row.empty and "crescimento" in row.columns else "médio"

    demanda = [
        "Cardiologia clínica",
        "Ortopedia/trauma",
        "Tomografia 24h",
        "Obstetrícia alto risco",
        "Parto alto risco",
        "UTI neonatal de referência",
        "Pediatria especializada",
        "Nefrologia/hemodiálise",
        "Hemodiálise aguda",
        "Linha AVC 24h",
        "Trombólise AVC",
        "Reabilitação pós-AVC",
    ]
    if pop >= 50000:
        demanda += ["Ressonância magnética hospitalar", "Neurologia clínica", "Cirurgia ortopédica de alta complexidade"]
    if pop >= 90000 or crescimento in ["alto", "muito alto"]:
        demanda += ["Oncologia clínica", "Quimioterapia", "Banco de sangue/suporte transfusional"]
    if pop >= 180000:
        demanda += ["Hemodinâmica 24h", "Cateterismo cardíaco", "Angioplastia primária"]
    return list(dict.fromkeys(demanda))


def _populacao_municipal(municipio: str) -> int:
    m = municipios_df()
    row = m[m["municipio"].eq(municipio)]
    if row.empty:
        return 0
    return int(row["populacao"].iloc[0])


def _classificar_status(ofertas: pd.DataFrame, item: str) -> tuple[str, str, str]:
    item_ofertas = ofertas[ofertas["item"].eq(item)]
    if item_ofertas.empty:
        return "lacuna", "não identificado", "não há oferta local simulada"
    if (item_ofertas["situacao_oferta"] == "pleno").any():
        hospitais = "; ".join(item_ofertas[item_ofertas["situacao_oferta"] == "pleno"]["hospital"].head(5).tolist())
        return "coberto", hospitais or "não identificado", "oferta plena simulada"
    hospitais = "; ".join(item_ofertas["hospital"].head(5).tolist())
    return "cobertura parcial", hospitais or "não identificado", "oferta nominal/parcial; validar escala, produção e fila"


def _gravidade_e_score(item: ItemAssistencial, status: str, municipio: str) -> tuple[str, int]:
    pop = _populacao_municipal(municipio)
    bonus_pop = 8 if pop >= 250000 else (5 if pop >= 90000 else 0)
    if status == "coberto":
        score = max(8, min(35, int(item.criticidade_base * 0.25)))
    elif status == "cobertura parcial":
        score = min(82, int(item.criticidade_base * 0.68) + bonus_pop)
    else:
        score = min(100, item.criticidade_base + bonus_pop)

    if score >= 88:
        return "crítico", score
    if score >= 72:
        return "alto", score
    if score >= 48:
        return "moderado", score
    return "baixo", score


def _recomendacao(item: ItemAssistencial, status: str, gravidade: str, municipio: str) -> str:
    if status == "coberto":
        return "Monitorar produção, fila, escala, habilitação e qualidade; manter acompanhamento periódico."
    if item.natureza_lacuna.startswith("equipamento"):
        return "Validar equipamento em uso no CNES, vida útil, produção e disponibilidade SUS; avaliar aquisição, substituição ou pactuação regional."
    if "equipe" in item.natureza_lacuna or "escala" in item.natureza_lacuna:
        return "Verificar escala presencial/sobreaviso, equipe mínima e produção; avaliar contratação, teleapoio, pactuação ou referência formal."
    if item.linha_cuidado in ["Oncologia", "Cardiovascular", "AVC e neurologia"] and gravidade in ["alto", "crítico"]:
        return "Priorizar estudo de habilitação/contratualização e fluxo regional; avaliar fortalecimento do polo ou referência macrorregional."
    if municipio == "Cuiabá":
        return "Apesar da concentração hospitalar, validar se a oferta é suficiente para demanda estadual regulada; separar fila local, regional e macrorregional."
    return "Validar demanda, fila e oferta regional; avaliar implantação, fortalecimento de referência existente ou transporte sanitário regulado."


def _referencias_externas(item: str, municipio: str, limit: int = 5) -> str:
    cobertura = cobertura_hospitalar_df()
    ref = cobertura[(cobertura["item"].eq(item)) & (~cobertura["municipio"].eq(municipio))]
    ref = ref.sort_values(["situacao_oferta", "regiao"], ascending=[True, True])
    if ref.empty:
        return "não identificada no protótipo"
    return "; ".join([f"{r.hospital} ({r.municipio})" for r in ref.head(limit).itertuples()])


def lacunas_municipio(municipio: str = "Cuiabá") -> pd.DataFrame:
    ofertas = cobertura_hospitalar_df()
    ofertas_local = ofertas[ofertas["municipio"].eq(municipio)]
    demanda = demanda_esperada_municipio(municipio)
    pop = _populacao_municipal(municipio)

    rows = []
    mapa = _item_map()
    for item_nome in demanda:
        item = mapa.get(item_nome)
        if item is None:
            item = ItemAssistencial(item_nome, "serviço", "não classificada", "não classificada", "MAC.SES.03", 65)
        status, hospitais_locais, evidencia = _classificar_status(ofertas_local, item_nome)
        gravidade, score = _gravidade_e_score(item, status, municipio)
        meta = _indicador_item(item_nome)
        rows.append({
            "municipio": municipio,
            "populacao_municipal": pop,
            "item": item_nome,
            "grupo": item.grupo,
            "linha_cuidado": item.linha_cuidado,
            "natureza_lacuna": item.natureza_lacuna,
            "status": status,
            "status_detalhado": evidencia,
            "gravidade": gravidade,
            "score_lacuna": score,
            "hospitais_locais_com_oferta": hospitais_locais,
            "referencia_externa_simulada": _referencias_externas(item_nome, municipio),
            "recomendacao": _recomendacao(item, status, gravidade, municipio),
            "tipo_fonte_atual": "dado simulado do protótipo",
            **meta,
        })
    return pd.DataFrame(rows).sort_values(["score_lacuna", "linha_cuidado", "item"], ascending=[False, True, True]).reset_index(drop=True)


def lacunas_cuiaba_detalhadas() -> pd.DataFrame:
    df = lacunas_municipio("Cuiabá")
    # Campos adicionais para leitura executiva específica da capital.
    def leitura(r):
        if r["status"] == "coberto":
            return "Oferta local simulada; validar capacidade real para demanda estadual."
        if r["status"] == "cobertura parcial":
            return "Há oferta parcial/nominal; risco de fila, escala incompleta ou capacidade insuficiente."
        return "Sem oferta local simulada para item esperado; validar se depende de referência externa."

    out = df.copy()
    out["leitura_cuiaba"] = out.apply(leitura, axis=1)
    out["pergunta_para_validacao"] = out["item"].apply(
        lambda x: f"Existe oferta SUS regulada, escala efetiva e produção suficiente para {x}?"
    )
    return out


def matriz_lacunas_regional() -> pd.DataFrame:
    hospitais = hospitais_df()
    cobertura = cobertura_hospitalar_df()
    municipios = municipios_df()
    rows = []
    regioes = sorted(set(municipios["regiao"].dropna().tolist()) | set(hospitais["regiao"].dropna().tolist()))
    for regiao in regioes:
        ofertas_reg = cobertura[cobertura["regiao"].eq(regiao)]
        mun_reg = municipios[municipios["regiao"].eq(regiao)]
        pop_reg = int(mun_reg["populacao"].sum()) if not mun_reg.empty else 0
        for item in ITEMS_ASSISTENCIAIS:
            item_ofertas = ofertas_reg[ofertas_reg["item"].eq(item.item)]
            if item_ofertas.empty:
                status = "lacuna regional"
                hospitais = "não identificado"
            elif (item_ofertas["situacao_oferta"] == "pleno").any():
                status = "oferta regional"
                hospitais = "; ".join(item_ofertas["hospital"].head(4).tolist())
            else:
                status = "oferta parcial regional"
                hospitais = "; ".join(item_ofertas["hospital"].head(4).tolist())

            gravidade, score = _gravidade_e_score(item, "coberto" if status == "oferta regional" else ("cobertura parcial" if "parcial" in status else "lacuna"), regiao)
            # ajuste regional por população
            if pop_reg >= 300000 and status != "oferta regional":
                score = min(100, score + 8)
                gravidade = "crítico" if score >= 88 else ("alto" if score >= 72 else gravidade)
            meta = _indicador_item(item.item)
            rows.append({
                "regiao": regiao,
                "item": item.item,
                "grupo": item.grupo,
                "linha_cuidado": item.linha_cuidado,
                "natureza_lacuna": item.natureza_lacuna,
                "status": status,
                "possui_oferta_simulada": "sim" if status == "oferta regional" else ("parcial" if "parcial" in status else "não"),
                "hospitais_referencia_simulada": hospitais,
                "gravidade": gravidade,
                "score_lacuna": score,
                "populacao_referencia_regional": pop_reg,
                "recomendacao": _recomendacao(item, "coberto" if status == "oferta regional" else ("cobertura parcial" if "parcial" in status else "lacuna"), gravidade, regiao),
                "tipo_fonte_atual": "dado simulado do protótipo",
                **meta,
            })
    return pd.DataFrame(rows).sort_values(["score_lacuna", "regiao"], ascending=[False, True]).reset_index(drop=True)


def concentracao_servicos_df() -> pd.DataFrame:
    cobertura = cobertura_hospitalar_df()
    rows = []
    for item in ITEMS_ASSISTENCIAIS:
        oferta_item = cobertura[cobertura["item"].eq(item.item)]
        regioes = sorted(oferta_item["regiao"].dropna().unique().tolist())
        hospitais = sorted(oferta_item["hospital"].dropna().unique().tolist())
        oferta_plena = oferta_item[oferta_item["situacao_oferta"].eq("pleno")]
        regioes_plenas = sorted(oferta_plena["regiao"].dropna().unique().tolist())
        if len(regioes_plenas) <= 1 and item.criticidade_base >= 80:
            concentracao = "muito concentrado"
        elif len(regioes_plenas) <= 2:
            concentracao = "concentrado"
        else:
            concentracao = "distribuído"
        rows.append({
            "item": item.item,
            "grupo": item.grupo,
            "linha_cuidado": item.linha_cuidado,
            "natureza_lacuna": item.natureza_lacuna,
            "regioes_com_alguma_oferta": len(regioes),
            "regioes_com_oferta_plena": len(regioes_plenas),
            "hospitais_com_alguma_oferta": len(hospitais),
            "hospitais_com_oferta_plena": int(oferta_plena["hospital"].nunique()),
            "regioes_plenas": "; ".join(regioes_plenas) if regioes_plenas else "não identificada",
            "concentracao": concentracao,
            "dependencia_cuiaba": "alta" if "Baixada Cuiabana" in regioes_plenas and len(regioes_plenas) <= 2 else "moderada/baixa",
            **_indicador_item(item.item),
        })
    return pd.DataFrame(rows).sort_values(["concentracao", "linha_cuidado", "item"]).reset_index(drop=True)


def resumo_lacunas_por_municipio() -> pd.DataFrame:
    rows = []
    for municipio in sorted(municipios_df()["municipio"].dropna().unique()):
        df = lacunas_municipio(municipio)
        rows.append({
            "municipio": municipio,
            "populacao": _populacao_municipal(municipio),
            "itens_avaliados": len(df),
            "lacunas": int(df["status"].eq("lacuna").sum()),
            "ofertas_parciais": int(df["status"].eq("cobertura parcial").sum()),
            "itens_criticos": int(df["gravidade"].eq("crítico").sum()),
            "score_medio_lacuna": round(float(df["score_lacuna"].mean()), 1) if not df.empty else 0,
            "principais_lacunas": "; ".join(df[df["status"].ne("coberto")].head(5)["item"].tolist()),
        })
    return pd.DataFrame(rows).sort_values("score_medio_lacuna", ascending=False).reset_index(drop=True)


def resumo_fontes_lacunas_df() -> pd.DataFrame:
    rows = []
    for item in ITEMS_ASSISTENCIAIS:
        rows.append({
            "item": item.item,
            "grupo": item.grupo,
            "linha_cuidado": item.linha_cuidado,
            "natureza_lacuna": item.natureza_lacuna,
            **_indicador_item(item.item),
        })
    return pd.DataFrame(rows).sort_values(["linha_cuidado", "grupo", "item"]).reset_index(drop=True)


def nota_tecnica_lacunas_municipio(municipio: str) -> str:
    df = lacunas_municipio(municipio)
    pop = _populacao_municipal(municipio)
    criticas = df[df["gravidade"].isin(["crítico", "alto"])]
    parciais = df[df["status"].eq("cobertura parcial")]
    cobertos = df[df["status"].eq("coberto")]

    linhas = [
        f"# Nota técnica preliminar — Lacunas de especialidades e procedimentos — {municipio}",
        "",
        "## Aviso metodológico",
        "Dados simulados para demonstração. Antes de uso decisório, substituir por CNES, SIH/SUS, SIA/SUS, SIGTAP, regulação/fila, habilitações, contratos e validação SES/MT.",
        "",
        "## Síntese municipal",
        f"- População simulada de referência: {pop:,}".replace(",", "."),
        f"- Itens avaliados: {len(df)}",
        f"- Itens cobertos: {len(cobertos)}",
        f"- Coberturas parciais: {len(parciais)}",
        f"- Lacunas alto/críticas: {len(criticas)}",
        "",
        "## Principais lacunas para validação",
    ]
    if criticas.empty:
        linhas.append("- Não foram identificadas lacunas alto/críticas no protótipo.")
    else:
        for _, r in criticas.head(12).iterrows():
            linhas.append(f"- **{r['item']}** ({r['linha_cuidado']}): {r['gravidade']} — {r['recomendacao']}")
    linhas += [
        "",
        "## Perguntas de validação",
        "- Existe oferta SUS regulada para o item analisado?",
        "- A oferta é nominal ou possui escala efetiva?",
        "- Há produção registrada compatível com a população de referência?",
        "- Há fila reprimida ou referência informal para outro território?",
        "- A habilitação/contratualização cobre a demanda local e regional?",
        "",
        "## Fontes esperadas",
        "CNES, SIH/SUS, SIA/SUS, SIGTAP, regulação/fila, contratos/habilitações, IBGE e validação SES/MT.",
    ]
    return "\n".join(linhas)
