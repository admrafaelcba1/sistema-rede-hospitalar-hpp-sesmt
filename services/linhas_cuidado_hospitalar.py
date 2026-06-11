from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import pandas as pd

from services.rede_hospitalar_dados import hospitais_df, municipios_df, acessibilidade_municipios, capacidade_demanda_df

try:
    from services.lacunas_assistenciais import matriz_lacunas_regional
except Exception:  # compatibilidade com instalações antigas
    matriz_lacunas_regional = None

FONTE_PROTOTIPO = (
    "Dados simulados do protótipo — substituir por CNES, SIH/SUS, SIA/SUS, SIGTAP, "
    "regulação/fila, contratualização, SIM, SINASC, SINAN, IBGE e validação SES/MT."
)

LINHAS_CUIDADO = [
    {
        "linha": "Materno-infantil",
        "grupo": "Rede estratégica",
        "servicos_chave": ["maternidade", "uti neonatal", "uti pediátrica", "obstetrícia", "alto risco"],
        "procedimentos_criticos": "parto de risco; UTI neonatal; UTI pediátrica; cirurgia obstétrica; transporte neonatal",
        "indicadores": "mortalidade infantil; razão de mortalidade materna; proporção de partos hospitalares; leitos obstétricos/UTI neonatal por população",
        "fontes": "SINASC, SIM, CNES, SIH/SUS, regulação, transporte sanitário e validação hospitalar SES/MT",
        "horizonte_2028": "qualificar maternidades de referência e retaguarda neonatal/pediátrica regional",
        "horizonte_2041": "rede materno-infantil hierarquizada por risco, com transporte e teleconsultoria regional",
        "peso": 1.15,
    },
    {
        "linha": "Cardiovascular",
        "grupo": "Alta complexidade",
        "servicos_chave": ["cardiologia", "hemodinâmica", "uti adulto", "cateterismo", "intervencionista"],
        "procedimentos_criticos": "hemodinâmica; cateterismo; angioplastia; suporte de UTI; avaliação cardiológica especializada",
        "indicadores": "mortalidade por doenças cardiovasculares; internações por doenças cardiovasculares; hemodinâmica por população; UTI adulto por população",
        "fontes": "SIM, SIH/SUS, SIA/SUS, CNES, SIGTAP, regulação/fila e contratualização",
        "horizonte_2028": "fortalecer polos com hemodinâmica regional ou fluxo formal para referência resolutiva",
        "horizonte_2041": "rede cardiovascular macrorregional com acesso oportuno e linhas de cuidado pactuadas",
        "peso": 1.25,
    },
    {
        "linha": "AVC e neurologia",
        "grupo": "Urgência tempo-dependente",
        "servicos_chave": ["avc", "neurologia", "neuro", "tomografia", "uti adulto"],
        "procedimentos_criticos": "tomografia 24h; protocolo AVC; trombólise; UTI adulto; neurocirurgia pactuada",
        "indicadores": "mortalidade por doenças cerebrovasculares; internações por AVC; tempo de acesso a hospital resolutivo; tomógrafos por população",
        "fontes": "SIM, SIH/SUS, SIA/SUS, CNES, regulação, SAMU/transporte e protocolos hospitalares",
        "horizonte_2028": "implantar/qualificar portas de AVC em polos regionais com TC 24h e fluxo regulado",
        "horizonte_2041": "rede de AVC regionalizada, com teleAVC, transporte oportuno e retaguarda de reabilitação",
        "peso": 1.25,
    },
    {
        "linha": "Trauma e causas externas",
        "grupo": "Urgência tempo-dependente",
        "servicos_chave": ["trauma", "ortopedia", "centro cirúrgico", "uti adulto", "urgência"],
        "procedimentos_criticos": "porta de urgência; sala vermelha; centro cirúrgico; ortopedia; UTI; imagem 24h",
        "indicadores": "taxa de internação por causas externas; mortalidade por lesão de trânsito; tempo até hospital resolutivo; leitos cirúrgicos/UTI por população",
        "fontes": "SIH/SUS, SIM, CNES, SAMU/transporte, regulação e dados de urgência/emergência",
        "horizonte_2028": "fortalecer trauma regional em eixos rodoviários e polos de maior pressão assistencial",
        "horizonte_2041": "rede estadual de trauma com hospitais de referência, retaguarda e transporte integrado",
        "peso": 1.20,
    },
    {
        "linha": "Oncologia",
        "grupo": "Alta complexidade",
        "servicos_chave": ["oncologia", "quimioterapia", "radioterapia", "neoplasia", "cirurgia oncológica"],
        "procedimentos_criticos": "consulta oncológica; biópsia; cirurgia oncológica; quimioterapia; radioterapia; cuidados paliativos",
        "indicadores": "mortalidade por neoplasias malignas; produção oncológica; radioterapia/quimioterapia por população; fila regulada",
        "fontes": "SIM, SIA/SUS, SIH/SUS, CNES, SIGTAP, APAC, regulação/fila e contratualização",
        "horizonte_2028": "reduzir dependência de polos distantes para diagnóstico e tratamento oncológico inicial",
        "horizonte_2041": "rede oncológica distribuída por macrorregião, com diagnóstico, tratamento e paliativos integrados",
        "peso": 1.25,
    },
    {
        "linha": "Nefrologia e hemodiálise",
        "grupo": "Alta complexidade/continuidade do cuidado",
        "servicos_chave": ["nefrologia", "hemodiálise", "diálise", "renal"],
        "procedimentos_criticos": "hemodiálise; nefrologia; acesso vascular; internação clínica de suporte; transporte regular",
        "indicadores": "oferta de hemodiálise por população; produção APAC; internações por doença renal; distância ao serviço",
        "fontes": "SIA/SUS, APAC, CNES, SIH/SUS, regulação/fila, transporte sanitário e contratualização",
        "horizonte_2028": "mapear dependência regional e ampliar capacidade onde houver deslocamento frequente excessivo",
        "horizonte_2041": "rede nefrológica regionalizada com transporte sustentável e prevenção integrada às linhas crônicas",
        "peso": 1.10,
    },
    {
        "linha": "Saúde mental",
        "grupo": "Rede especializada e crise",
        "servicos_chave": ["psiquiatria", "saúde mental", "leito psiquiátrico", "crise", "caps"],
        "procedimentos_criticos": "retaguarda de crise; leitos de saúde mental; ambulatório especializado; articulação CAPS/hospital",
        "indicadores": "internações por transtornos mentais; cobertura de serviços especializados; tempo de espera; leitos de retaguarda",
        "fontes": "CNES, SIH/SUS, SIA/SUS, RAPS estadual/municipal, regulação e dados de crise",
        "horizonte_2028": "definir retaguarda regional para crise e integração com CAPS e urgência/emergência",
        "horizonte_2041": "rede psicossocial territorial com retaguarda hospitalar pactuada e cuidado longitudinal",
        "peso": 1.05,
    },
    {
        "linha": "Reabilitação e pessoa com deficiência",
        "grupo": "Continuidade do cuidado",
        "servicos_chave": ["reabilitação", "fisioterapia", "ortopedia", "neurologia", "pcd"],
        "procedimentos_criticos": "reabilitação pós-AVC/trauma; fisioterapia; órteses/próteses; cuidado à pessoa com deficiência",
        "indicadores": "oferta de reabilitação por população; produção ambulatorial; demanda pós-trauma/AVC; fila regulada",
        "fontes": "SIA/SUS, CNES, regulação/fila, CER/serviços de reabilitação e dados de linhas AVC/trauma",
        "horizonte_2028": "organizar referência regional de reabilitação para trauma, AVC e pessoa com deficiência",
        "horizonte_2041": "rede de reabilitação integrada aos hospitais resolutivos e atenção domiciliar",
        "peso": 1.00,
    },
    {
        "linha": "Pessoa idosa e doenças crônicas",
        "grupo": "Crônicas e envelhecimento",
        "servicos_chave": ["clínica", "cardiologia", "endocrinologia", "nefrologia", "geriatria", "reabilitação"],
        "procedimentos_criticos": "clínica especializada; cardiologia; diabetes/hipertensão; nefrologia; reabilitação; retaguarda clínica",
        "indicadores": "proporção de pessoas idosas; mortalidade prematura por DCNT; internações por CSAP; leitos clínicos por população",
        "fontes": "IBGE, SIM, SIH/SUS, SIA/SUS, CNES, APS/e-SUS e regulação",
        "horizonte_2028": "reduzir internações evitáveis e qualificar retaguarda clínica regional",
        "horizonte_2041": "rede adaptada ao envelhecimento populacional e transição epidemiológica",
        "peso": 1.00,
    },
    {
        "linha": "Cuidados paliativos",
        "grupo": "Continuidade e qualidade do cuidado",
        "servicos_chave": ["paliativo", "oncologia", "clínica", "domiciliar", "retaguarda"],
        "procedimentos_criticos": "ambulatório de paliativos; retaguarda clínica; apoio domiciliar; oncologia integrada; manejo de sintomas",
        "indicadores": "mortalidade por DCNT/neoplasias; internações prolongadas; tempo médio de permanência; oferta de serviço paliativo",
        "fontes": "SIM, SIH/SUS, SIA/SUS, CNES, atenção domiciliar, oncologia e regulação",
        "horizonte_2028": "incluir paliativos na rede oncológica e na retaguarda dos hospitais regionais",
        "horizonte_2041": "linha estadual de cuidados paliativos integrada à rede hospitalar, APS e atenção domiciliar",
        "peso": 0.95,
    },
]


def catalogo_linhas_cuidado_df() -> pd.DataFrame:
    return pd.DataFrame(LINHAS_CUIDADO)


def _texto_hospital(r: pd.Series) -> str:
    campos = [
        r.get("nome", ""), r.get("perfil", ""), r.get("vocacao_atual", ""), r.get("vocacao_proposta", ""),
        r.get("servicos_ofertados", ""), str(r.get("centro_cirurgico", "")), str(r.get("maternidade", "")), str(r.get("urgencia", "")),
    ]
    return " ".join(map(str, campos)).lower()


def _score_hospital_linha(r: pd.Series, servicos: List[str]) -> int:
    texto = _texto_hospital(r)
    pontos = 0
    for termo in servicos:
        termo_norm = termo.lower()
        if termo_norm in texto:
            pontos += 18
    # reforços estruturais
    if "uti adulto" in servicos and float(r.get("uti_adulto", 0) or 0) > 0:
        pontos += 12
    if "uti neonatal" in servicos and float(r.get("uti_neonatal", 0) or 0) > 0:
        pontos += 18
    if "uti pediátrica" in servicos and float(r.get("uti_pediatrica", 0) or 0) > 0:
        pontos += 14
    if "centro cirúrgico" in servicos and str(r.get("centro_cirurgico", "")).lower() == "sim":
        pontos += 12
    if "maternidade" in servicos and str(r.get("maternidade", "")).lower() == "sim":
        pontos += 15
    if "urgência" in servicos and str(r.get("urgencia", "")).lower() == "sim":
        pontos += 10
    if float(r.get("uti_total", 0) or 0) >= 20:
        pontos += 6
    if float(r.get("leitos_totais", 0) or 0) >= 120:
        pontos += 5
    return min(100, pontos)


def _classificar_resolutividade(score: float, acesso_ruim: int, pop: float, linha: str) -> str:
    if score < 35 and (pop >= 120000 or acesso_ruim >= 2):
        return "crítica"
    if score < 50:
        return "alta insuficiência"
    if score < 70:
        return "moderada"
    return "adequada"


def _prioridade(classe: str, pop: float, crescimento: str) -> str:
    if classe == "crítica" and pop >= 180000:
        return "crítica"
    if classe in ["crítica", "alta insuficiência"]:
        return "alta"
    if classe == "moderada" or crescimento in ["alto", "muito alto"]:
        return "média"
    return "baixa"


def _recomendacao_linha(linha: str, classe: str, regiao: str) -> str:
    if classe == "adequada":
        return "manter, monitorar produção e qualificar indicadores de resultado"
    base = {
        "Materno-infantil": "qualificar maternidade de referência, UTI neonatal/pediátrica e transporte inter-hospitalar",
        "Cardiovascular": "fortalecer cardiologia regional, hemodinâmica ou fluxo regulado para polo resolutivo",
        "AVC e neurologia": "implantar/qualificar porta de AVC com tomografia 24h, protocolo clínico e teleconsultoria",
        "Trauma e causas externas": "fortalecer trauma regional, ortopedia, centro cirúrgico e UTI em eixo de maior acesso",
        "Oncologia": "reduzir dependência externa para diagnóstico/tratamento inicial e pactuar quimio/radioterapia",
        "Nefrologia e hemodiálise": "avaliar ampliação de diálise/hemodiálise ou transporte sanitário regular pactuado",
        "Saúde mental": "definir retaguarda regional para crise e integração com CAPS/urgência",
        "Reabilitação e pessoa com deficiência": "estruturar referência regional de reabilitação pós-AVC, trauma e PcD",
        "Pessoa idosa e doenças crônicas": "organizar retaguarda clínica e reduzir internações evitáveis por condições crônicas",
        "Cuidados paliativos": "incorporar paliativos à oncologia, clínica e atenção domiciliar regional",
    }
    return base.get(linha, "revisar oferta regional, fluxos, capacidade instalada e fila regulada")


def matriz_linhas_regional_df() -> pd.DataFrame:
    hospitais = hospitais_df().copy()
    municipios = municipios_df().copy()
    acesso = acessibilidade_municipios().copy()
    cap = capacidade_demanda_df().copy()
    linhas = catalogo_linhas_cuidado_df()

    rows = []
    for regiao, mun_reg in municipios.groupby("regiao"):
        hosp_reg = hospitais[hospitais["regiao"] == regiao].copy()
        acesso_reg = acesso[acesso["regiao"] == regiao].copy()
        cap_reg = cap[cap["regiao"] == regiao].copy()
        pop = float(mun_reg["populacao"].sum())
        acesso_ruim = int(acesso_reg[acesso_reg["acessibilidade"].isin(["difícil", "crítica"])].shape[0]) if not acesso_reg.empty else 0
        tempo_max = float(acesso_reg["tempo_min"].max()) if not acesso_reg.empty else 0
        crescimento = "muito alto" if "muito alto" in set(mun_reg["crescimento"]) else ("alto" if "alto" in set(mun_reg["crescimento"]) else "médio")
        pressao_media = float(cap_reg["score_pressao"].mean()) if not cap_reg.empty and "score_pressao" in cap_reg.columns else 0

        for _, lin in linhas.iterrows():
            scores = []
            hospitais_referencia = []
            for _, h in hosp_reg.iterrows():
                score_h = _score_hospital_linha(h, lin["servicos_chave"])
                if score_h >= 45:
                    hospitais_referencia.append(h["nome"])
                scores.append(score_h)
            melhor_score = max(scores) if scores else 0
            # penaliza acesso difícil e sobrecarga regional, mas evita zerar polos com hospital forte.
            score_ajustado = max(0, min(100, melhor_score - acesso_ruim * 4 - max(0, pressao_media - 80) * 0.25))
            classe = _classificar_resolutividade(score_ajustado, acesso_ruim, pop, lin["linha"])
            prioridade = _prioridade(classe, pop, crescimento)
            rows.append({
                "regiao": regiao,
                "macrorregiao": mun_reg["macrorregiao"].mode().iloc[0] if "macrorregiao" in mun_reg.columns and not mun_reg["macrorregiao"].empty else "",
                "linha_cuidado": lin["linha"],
                "grupo": lin["grupo"],
                "populacao_regional": int(pop),
                "hospitais_mapeados": int(len(hosp_reg)),
                "hospitais_referencia_simulada": "; ".join(hospitais_referencia[:4]) if hospitais_referencia else "sem referência regional simulada",
                "score_resolutividade": round(score_ajustado, 1),
                "classificacao": classe,
                "prioridade": prioridade,
                "municipios_acesso_dificil_critico": acesso_ruim,
                "tempo_maximo_acesso_min": round(tempo_max, 0),
                "pressao_media_rede": round(pressao_media, 1),
                "crescimento_predominante": crescimento,
                "procedimentos_criticos": lin["procedimentos_criticos"],
                "indicadores_referencia": lin["indicadores"],
                "fontes_esperadas": lin["fontes"],
                "recomendacao_2028": _recomendacao_linha(lin["linha"], classe, regiao),
                "horizonte_2041": lin["horizonte_2041"],
                "fonte_prototipo": FONTE_PROTOTIPO,
            })
    return pd.DataFrame(rows)


def ranking_linhas_criticas(limit: int = 20) -> pd.DataFrame:
    df = matriz_linhas_regional_df()
    ordem_prio = {"crítica": 4, "alta": 3, "média": 2, "baixa": 1}
    ordem_class = {"crítica": 4, "alta insuficiência": 3, "moderada": 2, "adequada": 1}
    df["peso_prioridade"] = df["prioridade"].map(ordem_prio).fillna(0)
    df["peso_classificacao"] = df["classificacao"].map(ordem_class).fillna(0)
    df["score_risco_linha"] = (
        df["peso_prioridade"] * 25
        + df["peso_classificacao"] * 12
        + df["populacao_regional"] / 20000
        + df["municipios_acesso_dificil_critico"] * 5
        + df["pressao_media_rede"].fillna(0) * 0.15
        - df["score_resolutividade"].fillna(0) * 0.18
    ).round(1)
    return df.sort_values("score_risco_linha", ascending=False).head(limit).reset_index(drop=True)


def ficha_linha_regiao(linha: str, regiao: str) -> Dict[str, object]:
    matriz = matriz_linhas_regional_df()
    recorte = matriz[(matriz["linha_cuidado"] == linha) & (matriz["regiao"] == regiao)]
    if recorte.empty:
        return {}
    row = recorte.iloc[0].to_dict()
    hospitais = hospitais_df()
    hosp_reg = hospitais[hospitais["regiao"] == regiao].copy()
    servicos = catalogo_linhas_cuidado_df().set_index("linha").loc[linha, "servicos_chave"]
    hosp_reg["score_linha"] = hosp_reg.apply(lambda r: _score_hospital_linha(r, servicos), axis=1)
    return {
        "resumo": row,
        "hospitais": hosp_reg.sort_values("score_linha", ascending=False),
        "servicos_chave": servicos,
    }


def plano_expansao_linhas_df() -> pd.DataFrame:
    rank = ranking_linhas_criticas(80)
    rows = []
    for _, r in rank.iterrows():
        if r["prioridade"] not in ["crítica", "alta", "média"]:
            continue
        if r["prioridade"] == "crítica":
            prazo = "curto prazo — até 2028"
            tipo = "intervenção estruturante"
        elif r["prioridade"] == "alta":
            prazo = "médio prazo — 2029 a 2031"
            tipo = "fortalecimento regional"
        else:
            prazo = "monitoramento e qualificação"
            tipo = "ajuste incremental"
        rows.append({
            "linha_cuidado": r["linha_cuidado"],
            "regiao": r["regiao"],
            "prioridade": r["prioridade"],
            "classificacao": r["classificacao"],
            "prazo_sugerido": prazo,
            "tipo_intervencao": tipo,
            "acao_2028": r["recomendacao_2028"],
            "diretriz_2041": r["horizonte_2041"],
            "populacao_referencia": r["populacao_regional"],
            "hospitais_referencia_simulada": r["hospitais_referencia_simulada"],
            "indicadores_monitoramento": r["indicadores_referencia"],
            "fontes": r["fontes_esperadas"],
        })
    return pd.DataFrame(rows)


def recomendacoes_linhas_cuidado() -> pd.DataFrame:
    plano = plano_expansao_linhas_df()
    if plano.empty:
        return pd.DataFrame(columns=["prioridade", "regiao", "unidade", "recomendacao", "justificativa", "horizonte"])
    rows = []
    for _, r in plano[plano["prioridade"].isin(["crítica", "alta"])].head(20).iterrows():
        horizonte = "2028" if str(r["prazo_sugerido"]).startswith("curto") else "2029-2031"
        rows.append({
            "prioridade": "alta" if r["prioridade"] == "crítica" else "média",
            "regiao": r["regiao"],
            "unidade": f"{r['regiao']} — {r['linha_cuidado']}",
            "recomendacao": r["acao_2028"],
            "justificativa": (
                f"Linha de cuidado {r['linha_cuidado']} classificada como {r['classificacao']} "
                f"para população regional estimada de {int(r['populacao_referencia']):,} habitantes. "
                f"Indicadores de monitoramento: {r['indicadores_monitoramento']}."
            ).replace(",", "."),
            "horizonte": horizonte,
        })
    return pd.DataFrame(rows)
