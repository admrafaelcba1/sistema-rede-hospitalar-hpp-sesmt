from __future__ import annotations

import pandas as pd

# Catálogo metodológico do protótipo.
# Os dados numéricos continuam simulados. O objetivo deste arquivo é padronizar
# conceitos, fontes esperadas e fórmulas que serão usadas quando as bases oficiais
# forem conectadas ao sistema.

INDICADORES = [
    {
        "codigo": "DEM.1.01",
        "indicador": "População residente",
        "dimensao": "Demográfico",
        "conceito": "Número de pessoas residentes no território de referência.",
        "formula": "População residente total no território e ano de referência.",
        "fonte_primaria": "IBGE — Censo Demográfico, estimativas municipais e projeções populacionais.",
        "fonte_operacional_futura": "IBGE/SIDRA; projeções IBGE por município, sexo e idade.",
        "periodicidade": "Anual, conforme estimativas/projeções disponíveis.",
        "granularidade": "Município, Região de Saúde, Macrorregião e Estado.",
        "uso_no_sistema": "Base para população de referência, acessibilidade, cenários, demanda estimada e população descoberta.",
        "telas": "Visão Geral; Mapa Hospitalar; Aglomeração Populacional; Cenários; Municípios Solicitantes; Relatório Executivo",
        "limitacoes": "No protótipo, valores são simulados. Em produção, usar ano-base oficial e padronizar população de residência.",
        "status_prototipo": "Simulado",
    },
    {
        "codigo": "DEM.1.03",
        "indicador": "Taxa de crescimento anual da população",
        "dimensao": "Demográfico",
        "conceito": "Percentual de variação média anual da população residente em determinado território.",
        "formula": "((População final / População inicial)^(1/n) - 1) x 100.",
        "fonte_primaria": "IBGE — estimativas e projeções populacionais.",
        "fonte_operacional_futura": "IBGE — projeções populacionais municipais/UF; base estadual validada.",
        "periodicidade": "Anual ou por ciclos de projeção.",
        "granularidade": "Município, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Pressão futura, cenários 2028/2041 e identificação de regiões com crescimento acelerado e baixa capacidade hospitalar.",
        "telas": "Capacidade x Demanda; Cenários da Rede Hospitalar; Aglomeração Populacional; Matriz de Localização Hospitalar",
        "limitacoes": "Projeções podem variar conforme cenário demográfico e revisão metodológica.",
        "status_prototipo": "Simulado por classes de crescimento",
    },
    {
        "codigo": "REC.2.01",
        "indicador": "Leitos hospitalares por população",
        "dimensao": "Recursos — capacidade instalada",
        "conceito": "Razão entre o número de leitos hospitalares e a população em um território e ano de referência.",
        "formula": "(Número de leitos hospitalares / População residente) x 100.000.",
        "fonte_primaria": "CNES para leitos; IBGE para população.",
        "fonte_operacional_futura": "CNES/DATASUS — leitos existentes e SUS/não SUS; IBGE — população.",
        "periodicidade": "Mensal para CNES; anual para população de referência.",
        "granularidade": "Estabelecimento, Município, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Suficiência de leitos, pressão assistencial, vazios e necessidade de expansão.",
        "telas": "Inventário da Rede Hospitalar; Capacidade x Demanda; Cenários; Relatório Executivo",
        "limitacoes": "CNES registra disponibilidade declarada; deve ser validado com leitos efetivamente operacionais.",
        "status_prototipo": "Simulado com leitos fictícios",
    },
    {
        "codigo": "REC.2.02",
        "indicador": "Distribuição proporcional de leitos segundo natureza jurídica",
        "dimensao": "Recursos — capacidade instalada",
        "conceito": "Distribuição dos leitos hospitalares segundo natureza jurídica/gestão do estabelecimento.",
        "formula": "(Leitos por natureza jurídica / Total de leitos) x 100.",
        "fonte_primaria": "CNES/DATASUS.",
        "fonte_operacional_futura": "CNES — estabelecimento, leitos, natureza jurídica, esfera administrativa e vínculo SUS.",
        "periodicidade": "Mensal.",
        "granularidade": "Estabelecimento, Município, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Avaliar dependência de rede estadual, municipal, filantrópica e privada conveniada.",
        "telas": "Inventário da Rede Hospitalar; Capacidade x Demanda; Relatório Executivo",
        "limitacoes": "A natureza jurídica não substitui análise de contratualização e disponibilidade real ao SUS.",
        "status_prototipo": "Simulado",
    },
    {
        "codigo": "REC.2.03",
        "indicador": "Equipamentos de imagem por população",
        "dimensao": "Recursos — diagnóstico e imagem",
        "conceito": "Razão entre equipamentos de imagem em uso e população de referência.",
        "formula": "(Equipamentos de imagem em uso / População residente) x 100.000.",
        "fonte_primaria": "CNES para equipamentos; IBGE para população.",
        "fonte_operacional_futura": "CNES — equipamentos em uso; IBGE — população; validação SES para vida útil e operação real.",
        "periodicidade": "Mensal para CNES; anual para população/planejamento.",
        "granularidade": "Estabelecimento, Município, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Vazios diagnósticos, plano diretor de equipamentos e priorização de substituição/aquisição.",
        "telas": "Lacunas de Especialidades; Capacidade x Demanda; Recomendações Estratégicas; Relatório Executivo",
        "limitacoes": "Equipamento cadastrado pode não estar funcional, pode operar parcialmente ou não estar disponível para a rede pública.",
        "status_prototipo": "Simulado por oferta declarada",
    },
    {
        "codigo": "REC.1.01",
        "indicador": "Trabalhadores da saúde por população",
        "dimensao": "Recursos — força de trabalho",
        "conceito": "Razão entre trabalhadores de saúde e população em determinado território.",
        "formula": "(Número de trabalhadores da saúde / População residente) x base populacional definida.",
        "fonte_primaria": "CNES para profissionais; IBGE para população.",
        "fonte_operacional_futura": "CNES — profissionais por CBO, carga horária e estabelecimento; IBGE — população.",
        "periodicidade": "Mensal para CNES; anual para análises consolidadas.",
        "granularidade": "Estabelecimento, Município, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Diagnóstico da força de trabalho, suficiência de especialistas e risco de baixa resolutividade.",
        "telas": "Capacidade x Demanda; HPP; Lacunas de Especialidades; Relatório Executivo",
        "limitacoes": "Profissional cadastrado não garante escala efetiva, presença diária ou disponibilidade para o serviço analisado.",
        "status_prototipo": "Estimado/simulado",
    },
    {
        "codigo": "COB.2.01",
        "indicador": "Taxa de internações hospitalares SUS por 100 habitantes",
        "dimensao": "Cobertura — internações hospitalares",
        "conceito": "Número de internações hospitalares financiadas pelo SUS em relação à população residente.",
        "formula": "(Internações hospitalares SUS de residentes / População residente) x 100.",
        "fonte_primaria": "SIH/SUS para internações; IBGE para população.",
        "fonte_operacional_futura": "SIH/SUS — AIH por município de residência, ocorrência, especialidade e procedimento; IBGE — população.",
        "periodicidade": "Mensal, com consolidação anual recomendada.",
        "granularidade": "Município de residência, Município de ocorrência, Região de Saúde e Estabelecimento.",
        "uso_no_sistema": "Demanda hospitalar, produção, pressão assistencial e dependência regional.",
        "telas": "Capacidade x Demanda; Área de Influência Hospitalar; Relatório Executivo",
        "limitacoes": "Internação por residência e por ocorrência devem ser analisadas separadamente para evitar interpretação errada de fluxo.",
        "status_prototipo": "Simulado a partir da produção anual",
    },
    {
        "codigo": "COB.1.02",
        "indicador": "Razão de consultas médicas SUS na atenção especializada por 100 habitantes",
        "dimensao": "Cobertura — atenção especializada",
        "conceito": "Razão entre consultas médicas especializadas realizadas pelo SUS e população residente.",
        "formula": "(Consultas especializadas SUS / População residente) x 100.",
        "fonte_primaria": "SIA/SUS para produção ambulatorial; IBGE para população.",
        "fonte_operacional_futura": "SIA/SUS — BPA/APAC por procedimento e especialidade; regulação estadual/municipal para filas.",
        "periodicidade": "Mensal, com análise anual e por quadrimestre.",
        "granularidade": "Município, Região de Saúde, Estabelecimento e Especialidade.",
        "uso_no_sistema": "Lacunas de especialidades, policlínicas, ambulatórios e gargalos de acesso.",
        "telas": "Lacunas de Especialidades; Recomendações Estratégicas; Relatório Executivo",
        "limitacoes": "Produção registrada não mede fila reprimida nem necessidade não atendida.",
        "status_prototipo": "Simulado por cobertura local",
    },
    {
        "codigo": "MRB.4.01",
        "indicador": "Taxa de internação hospitalar SUS por causas externas",
        "dimensao": "Morbidade hospitalar",
        "conceito": "Internações hospitalares por causas externas financiadas pelo SUS em relação à população residente.",
        "formula": "(Internações SUS por causas externas / População residente) x 100.000.",
        "fonte_primaria": "SIH/SUS para internações; IBGE para população.",
        "fonte_operacional_futura": "SIH/SUS — CID-10/Capítulo XX; regulação; SAMU; rede de trauma.",
        "periodicidade": "Mensal/anual.",
        "granularidade": "Município de residência, ocorrência, hospital, região e macrorregião.",
        "uso_no_sistema": "Planejamento da linha de trauma, ortopedia, urgência, UTI e hospitais regionais resolutivos.",
        "telas": "Lacunas de Especialidades; Capacidade x Demanda; Cenários; Relatório Executivo",
        "limitacoes": "Depende de qualidade do registro da AIH e da codificação de causa/diagnóstico.",
        "status_prototipo": "Indicador de referência metodológica",
    },
    {
        "codigo": "MRB.4.02",
        "indicador": "Taxa de internação hospitalar SUS por condições sensíveis à APS",
        "dimensao": "Morbidade hospitalar",
        "conceito": "Internações por condições sensíveis à Atenção Primária financiadas pelo SUS em relação à população residente.",
        "formula": "(Internações SUS por CSAP / População residente) x 100.000.",
        "fonte_primaria": "SIH/SUS para internações; IBGE para população.",
        "fonte_operacional_futura": "SIH/SUS; lista brasileira de CSAP; dados da APS para análise integrada.",
        "periodicidade": "Mensal/anual.",
        "granularidade": "Município de residência, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Identificar pressão evitável sobre hospitais e interface com a APS.",
        "telas": "Capacidade x Demanda; Relatório Executivo; integração futura com Sistema APS",
        "limitacoes": "Não deve ser interpretado isoladamente como falha da APS; depende de perfil demográfico, acesso e codificação.",
        "status_prototipo": "Indicador de referência metodológica",
    },
    {
        "codigo": "MRT.5.02",
        "indicador": "Taxa de mortalidade por neoplasias malignas",
        "dimensao": "Mortalidade — DCNT",
        "conceito": "Óbitos por neoplasias malignas em relação à população residente.",
        "formula": "(Óbitos por neoplasias malignas / População residente) x 100.000.",
        "fonte_primaria": "SIM para óbitos; IBGE para população.",
        "fonte_operacional_futura": "SIM; SIH/SUS; SIA/SUS/APAC; registros hospitalares e regulação oncológica.",
        "periodicidade": "Anual, com defasagem de consolidação do SIM.",
        "granularidade": "Município, Região de Saúde, Macrorregião e Estado.",
        "uso_no_sistema": "Oncologia, quimioterapia, radioterapia, cirurgia oncológica e priorização de vazios.",
        "telas": "Lacunas de Especialidades; Cenários; Recomendações Estratégicas; Relatório Executivo",
        "limitacoes": "Mortalidade não mede acesso diretamente; deve ser cruzada com incidência, produção, filas e estágio de diagnóstico.",
        "status_prototipo": "Indicador de referência metodológica",
    },
    {
        "codigo": "MRT.5.04",
        "indicador": "Taxa de mortalidade por doenças cardiovasculares",
        "dimensao": "Mortalidade — DCNT",
        "conceito": "Óbitos por doenças cardiovasculares em relação à população residente.",
        "formula": "(Óbitos por doenças cardiovasculares / População residente) x 100.000.",
        "fonte_primaria": "SIM para óbitos; IBGE para população.",
        "fonte_operacional_futura": "SIM; SIH/SUS; SIA/SUS; regulação; serviços de cardiologia/hemodinâmica/AVC.",
        "periodicidade": "Anual, com defasagem de consolidação do SIM.",
        "granularidade": "Município, Região de Saúde, Macrorregião e Estado.",
        "uso_no_sistema": "Cardiologia, hemodinâmica, linha AVC, UTI, urgência e priorização regional.",
        "telas": "Lacunas de Especialidades; Capacidade x Demanda; Cenários; Relatório Executivo",
        "limitacoes": "Indicador de desfecho; deve ser interpretado com idade, acesso, APS, emergência e estrutura hospitalar.",
        "status_prototipo": "Indicador de referência metodológica",
    },
    {
        "codigo": "MRT.4.03",
        "indicador": "Taxa de mortalidade por lesão de trânsito",
        "dimensao": "Mortalidade — causas externas",
        "conceito": "Óbitos por lesão de trânsito em relação à população residente.",
        "formula": "(Óbitos por lesão de trânsito / População residente) x 100.000.",
        "fonte_primaria": "SIM para óbitos; IBGE para população.",
        "fonte_operacional_futura": "SIM; SIH/SUS; SAMU; trauma; dados rodoviários e de segurança pública.",
        "periodicidade": "Anual.",
        "granularidade": "Município, Região de Saúde, Macrorregião e Estado.",
        "uso_no_sistema": "Rede de trauma, urgência/emergência, ortopedia e localização de hospitais regionais.",
        "telas": "Lacunas de Especialidades; Mapa Hospitalar; Cenários; Relatório Executivo",
        "limitacoes": "Óbito pode ocorrer em município diferente da ocorrência do acidente ou da residência.",
        "status_prototipo": "Indicador de referência metodológica",
    },
    {
        "codigo": "MAC.SES.01",
        "indicador": "Tempo até hospital resolutivo mais próximo",
        "dimensao": "Acesso territorial",
        "conceito": "Tempo estimado de deslocamento do município até o hospital resolutivo mais próximo.",
        "formula": "Distância rodoviária ou geodésica ajustada / velocidade média regional.",
        "fonte_primaria": "Base georreferenciada SES/MT; CNES; malha viária; cálculo GIS/roteirização.",
        "fonte_operacional_futura": "CNES + coordenadas validadas + API/rotas rodoviárias + regionalização SES.",
        "periodicidade": "Atualização conforme rede, estradas e estabelecimentos.",
        "granularidade": "Município, comunidade, bairro, estabelecimento e região.",
        "uso_no_sistema": "Acessibilidade hospitalar, vazios, HPP essenciais, municípios solicitantes e localização hospitalar.",
        "telas": "Mapa Hospitalar; Área de Influência; HPP; Municípios Solicitantes; Matriz de Localização",
        "limitacoes": "No protótipo, tempo é simulado por distância aproximada. Em produção, deve usar roteamento real e condições sazonais.",
        "status_prototipo": "Simulado por coordenadas aproximadas",
    },
    {
        "codigo": "MAC.SES.02",
        "indicador": "Score de pressão assistencial hospitalar",
        "dimensao": "Gestão da rede hospitalar",
        "conceito": "Índice composto para priorizar hospitais sob pressão de demanda, ocupação, baixa oferta de leitos/UTI e distância territorial.",
        "formula": "Composição ponderada de ocupação, leitos por população, UTI, população de referência, produção e tempo máximo de acesso.",
        "fonte_primaria": "Indicador composto SES/MT a partir de CNES, SIH/SUS, regulação, população e georreferenciamento.",
        "fonte_operacional_futura": "CNES + SIH/SUS + regulação + IBGE + bases SES.",
        "periodicidade": "Mensal/trimestral, conforme atualização das bases.",
        "granularidade": "Hospital, Município, Região de Saúde e Macrorregião.",
        "uso_no_sistema": "Ranking de sobrecarga, risco de insuficiência e priorização de expansão.",
        "telas": "Capacidade x Demanda; Recomendações Estratégicas; Relatório Executivo",
        "limitacoes": "Índice composto exige validação técnica de pesos e sensibilidade antes de uso decisório.",
        "status_prototipo": "Simulado",
    },
    {
        "codigo": "MAC.SES.03",
        "indicador": "Índice de lacuna assistencial por especialidade/procedimento",
        "dimensao": "Vazios assistenciais",
        "conceito": "Sinaliza ausência ou baixa suficiência de oferta local/regional para especialidades, linhas e procedimentos estratégicos.",
        "formula": "Demanda esperada por linha/procedimento − oferta validada local/regional.",
        "fonte_primaria": "CNES, SIA/SUS, SIH/SUS, SIGTAP, regulação/fila e contratualização.",
        "fonte_operacional_futura": "CNES + SIA/SUS + SIH/SUS + regulação estadual + contratos/habilitações.",
        "periodicidade": "Mensal/trimestral.",
        "granularidade": "Município, Região de Saúde, Macrorregião, hospital, especialidade e procedimento.",
        "uso_no_sistema": "Lacunas de Cuiabá e polos, vazios regionais, investimentos e recomendações.",
        "telas": "Lacunas de Especialidades; Recomendações Estratégicas; Relatório Executivo",
        "limitacoes": "Requer separar oferta nominal, produção efetiva, escala, habilitação e fila regulada.",
        "status_prototipo": "Simulado por matriz de cobertura",
    },
]

FQI_CAMPOS = [
    {"campo": "Código", "uso_no_sistema": "Identifica o indicador em tabelas, gráficos, relatórios e downloads."},
    {"campo": "Título completo/resumido", "uso_no_sistema": "Padroniza nomes dos indicadores nos painéis."},
    {"campo": "Conceito", "uso_no_sistema": "Explica o que está sendo medido."},
    {"campo": "Interpretação", "uso_no_sistema": "Orienta leitura executiva e técnica."},
    {"campo": "Usos", "uso_no_sistema": "Define em quais decisões o indicador pode apoiar."},
    {"campo": "Limitações", "uso_no_sistema": "Evita uso indevido e conclusões apressadas."},
    {"campo": "Fontes de dados", "uso_no_sistema": "Aparece em tabelas, gráficos e relatórios."},
    {"campo": "Fórmula de cálculo", "uso_no_sistema": "Dá transparência e reprodutibilidade."},
    {"campo": "Método de cálculo", "uso_no_sistema": "Documenta como o sistema deve calcular quando a base real entrar."},
    {"campo": "Variáveis/categorias", "uso_no_sistema": "Permite filtros por território, sexo, idade, estabelecimento ou linha de cuidado."},
    {"campo": "Granularidade", "uso_no_sistema": "Define se o dado é municipal, regional, hospitalar ou estadual."},
    {"campo": "Periodicidade", "uso_no_sistema": "Informa quando o indicador precisa ser atualizado."},
]


def catalogo_indicadores_df() -> pd.DataFrame:
    return pd.DataFrame(INDICADORES)


def fqi_campos_df() -> pd.DataFrame:
    return pd.DataFrame(FQI_CAMPOS)


def indicadores_por_tela_df(tela: str | None = None) -> pd.DataFrame:
    df = catalogo_indicadores_df()
    if tela:
        mask = df["telas"].str.contains(tela, case=False, na=False)
        return df[mask].copy()
    return df.copy()


def indicador_info(codigo: str) -> dict:
    for item in INDICADORES:
        if item["codigo"] == codigo:
            return item.copy()
    return {}


def fonte_curta(codigo: str) -> str:
    item = indicador_info(codigo)
    if not item:
        return "Fonte: dados simulados do protótipo; substituir por base oficial validada."
    return f"Fonte esperada: {item['fonte_primaria']} | Fórmula: {item['formula']}"


def fontes_unicas_df() -> pd.DataFrame:
    df = catalogo_indicadores_df()
    rows = []
    for fonte in sorted(set(df["fonte_primaria"].str.split(";").explode().str.strip())):
        if fonte:
            usos = df[df["fonte_primaria"].str.contains(fonte.split(" — ")[0], case=False, na=False)]["indicador"].tolist()
            rows.append({"fonte": fonte, "indicadores_relacionados": "; ".join(usos[:8])})
    return pd.DataFrame(rows)
