from __future__ import annotations

from io import StringIO
from typing import Dict, List

import pandas as pd


BASES_OFICIAIS: List[dict] = [
    {
        "ordem": 1,
        "base": "CNES — Estabelecimentos",
        "fonte_primaria": "CNES/DATASUS",
        "uso_no_sistema": "Inventário da rede hospitalar, HPP, natureza jurídica, gestão, localização e situação cadastral.",
        "modulos": "Inventário; HPP; Território; Relatório Executivo",
        "periodicidade_esperada": "Mensal",
        "granularidade": "Estabelecimento, município, região e macrorregião",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "Coordenadas e situação operacional devem ser validadas pela SES/MT, pois cadastro nominal não garante funcionamento real.",
    },
    {
        "ordem": 2,
        "base": "CNES — Leitos",
        "fonte_primaria": "CNES/DATASUS",
        "uso_no_sistema": "Leitos clínicos, cirúrgicos, UTI adulto, UTI pediátrica, UTI neonatal e suficiência regional.",
        "modulos": "Inventário; Capacidade x Demanda; Cenários; Relatório Executivo",
        "periodicidade_esperada": "Mensal",
        "granularidade": "Estabelecimento, tipo de leito, SUS/não SUS, município e região",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "Diferenciar leito existente, leito SUS e leito efetivamente operacional.",
    },
    {
        "ordem": 3,
        "base": "CNES — Equipamentos",
        "fonte_primaria": "CNES/DATASUS",
        "uso_no_sistema": "Tomógrafo, ressonância, mamógrafo, raio-X, hemodinâmica, acelerador linear, PET-CT e vazios diagnósticos.",
        "modulos": "Inventário; Lacunas; Linhas de Cuidado; Relatório Executivo",
        "periodicidade_esperada": "Mensal",
        "granularidade": "Estabelecimento, equipamento, status de uso, município e região",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "O equipamento cadastrado precisa ser confrontado com produção e status operacional real.",
    },
    {
        "ordem": 4,
        "base": "CNES — Profissionais",
        "fonte_primaria": "CNES/DATASUS",
        "uso_no_sistema": "Força de trabalho, especialistas disponíveis, escala mínima, equipes e capacidade de resolutividade.",
        "modulos": "Inventário; HPP; Lacunas; Linhas de Cuidado",
        "periodicidade_esperada": "Mensal",
        "granularidade": "Estabelecimento, CBO, vínculo, carga horária, município e região",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "Carga horária e vínculo não comprovam escala presencial; validar com unidades e regulação.",
    },
    {
        "ordem": 5,
        "base": "SIH/SUS — Internações hospitalares",
        "fonte_primaria": "SIH/SUS/DATASUS",
        "uso_no_sistema": "Internações, AIH, procedência, ocorrência, permanência média, mortalidade hospitalar, produção e fluxos.",
        "modulos": "Capacidade x Demanda; Lacunas; Linhas de Cuidado; Relatório Executivo",
        "periodicidade_esperada": "Mensal com consolidação posterior",
        "granularidade": "AIH, hospital, município de residência, município de ocorrência, CID/procedimento e competência",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "Separar município de residência e de internação para medir dependência regional.",
    },
    {
        "ordem": 6,
        "base": "SIA/SUS — Produção ambulatorial especializada",
        "fonte_primaria": "SIA/SUS/DATASUS",
        "uso_no_sistema": "Consultas especializadas, exames, APAC, terapias, procedimentos de média e alta complexidade.",
        "modulos": "Lacunas; Linhas de Cuidado; Relatório Executivo; Indicadores",
        "periodicidade_esperada": "Mensal",
        "granularidade": "Procedimento, estabelecimento, município, competência e quantidade aprovada/apresentada",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "Produção registrada não mede demanda reprimida; cruzar com regulação e filas.",
    },
    {
        "ordem": 7,
        "base": "Regulação estadual/municipal",
        "fonte_primaria": "Sistema estadual/municipal de regulação",
        "uso_no_sistema": "Fila, tempo de espera, demanda reprimida, gargalos por especialidade/procedimento e referência real.",
        "modulos": "Lacunas; Municípios Solicitantes; Planejamento Territorial; Relatório Executivo",
        "periodicidade_esperada": "Mensal ou tempo quase real, conforme sistema",
        "granularidade": "Solicitação, município de origem, procedimento, prioridade, data de entrada e situação",
        "status_no_prototipo": "Simulado",
        "prioridade": "Muito alta",
        "observacao": "É a principal fonte para diferenciar oferta nominal de acesso efetivo.",
    },
    {
        "ordem": 8,
        "base": "IBGE — População e projeções",
        "fonte_primaria": "IBGE",
        "uso_no_sistema": "Denominadores, crescimento populacional, pressão futura e horizontes de curto, médio e longo prazo.",
        "modulos": "Visão Geral; Capacidade; Planejamento Territorial; Relatório Executivo",
        "periodicidade_esperada": "Anual ou conforme revisão das projeções",
        "granularidade": "Município, idade, sexo, UF e agregações regionais",
        "status_no_prototipo": "Simulado",
        "prioridade": "Alta",
        "observacao": "Definir ano-base único para todos os cálculos do Plano Diretor.",
    },
    {
        "ordem": 9,
        "base": "SIM, SINASC e SINAN",
        "fonte_primaria": "Ministério da Saúde/DATASUS",
        "uso_no_sistema": "Mortalidade, nascimentos, agravos prioritários, linhas de cuidado e pressão epidemiológica.",
        "modulos": "Linhas de Cuidado; Lacunas; Relatório Executivo; Indicadores",
        "periodicidade_esperada": "Anual/mensal conforme base e consolidação",
        "granularidade": "Município de residência, causa, agravo, faixa etária, sexo e ano/competência",
        "status_no_prototipo": "Referencial metodológico",
        "prioridade": "Média",
        "observacao": "Usar com cuidado por defasagem, sub-registro e qualidade de preenchimento.",
    },
    {
        "ordem": 10,
        "base": "SIGTAP",
        "fonte_primaria": "Ministério da Saúde/DATASUS",
        "uso_no_sistema": "Classificação de procedimentos, complexidade, financiamento, compatibilidade e grupos/subgrupos.",
        "modulos": "Lacunas; Linhas de Cuidado; Indicadores; Relatório Executivo",
        "periodicidade_esperada": "Mensal/conforme atualização da tabela",
        "granularidade": "Procedimento, grupo, subgrupo, forma de organização e complexidade",
        "status_no_prototipo": "Referencial metodológico",
        "prioridade": "Média",
        "observacao": "Ajuda a diferenciar especialidade, procedimento e habilitação/financiamento.",
    },
    {
        "ordem": 11,
        "base": "Custos, contratos e financiamento SES/MT",
        "fonte_primaria": "SES/MT, FNS, contratos, convênios e execução orçamentária",
        "uso_no_sistema": "Sustentabilidade, custo por produção, gap de financiamento, investimentos e carteira de projetos.",
        "modulos": "Inventário; HPP; Capacidade; Planejamento; Relatório Executivo",
        "periodicidade_esperada": "Mensal/trimestral",
        "granularidade": "Unidade, contrato, fonte de recurso, projeto, região e competência",
        "status_no_prototipo": "Simulado",
        "prioridade": "Média",
        "observacao": "Padronizar o que é custeio, investimento, repasse, produção comprada e financiamento estadual.",
    },
    {
        "ordem": 12,
        "base": "Validação SES/MT dos HPP",
        "fonte_primaria": "Formulário próprio SES/MT, visita técnica e validação documental",
        "uso_no_sistema": "Funcionamento 24h, leitos operacionais, equipe real, serviços efetivos, ambulância, sala de estabilização e recomendação.",
        "modulos": "HPP; Planejamento Territorial; Recomendações; Relatório Executivo",
        "periodicidade_esperada": "Por ciclo de validação/visita técnica",
        "granularidade": "Unidade HPP, município, região e data da validação",
        "status_no_prototipo": "Formulário simulado",
        "prioridade": "Muito alta",
        "observacao": "Essencial para evitar decisão baseada apenas em cadastro nominal.",
    },
]

TEMPLATES: Dict[str, dict] = {
    "cnes_hospitais": {
        "arquivo": "template_cnes_hospitais.csv",
        "descricao": "Cadastro base de hospitais e HPP, com localização, tipo, gestão e perfil assistencial.",
        "base_relacionada": "CNES — Estabelecimentos",
        "colunas": [
            "cnes", "nome_unidade", "municipio", "regiao_saude", "macrorregiao", "endereco",
            "latitude", "longitude", "tipo_unidade", "natureza_gestao", "perfil_assistencial",
            "vocacao_atual", "vocacao_proposta", "situacao", "fonte", "competencia", "observacoes",
        ],
        "exemplo": [
            "9999999", "Hospital Exemplo Regional", "Município Exemplo", "Região Exemplo", "Macrorregião Exemplo",
            "Endereço exemplo", -15.601, -56.097, "hospital regional", "estadual", "urgência, clínica, cirurgia",
            "retaguarda regional", "hospital regional resolutivo", "ativo", "CNES/validação SES", "2026-01", "Linha de exemplo; substituir por dados reais",
        ],
    },
    "cnes_leitos": {
        "arquivo": "template_cnes_leitos.csv",
        "descricao": "Leitos existentes, SUS e operacionais por estabelecimento e tipo.",
        "base_relacionada": "CNES — Leitos",
        "colunas": [
            "cnes", "nome_unidade", "municipio", "regiao_saude", "tipo_leito", "leitos_existentes",
            "leitos_sus", "leitos_operacionais_validados", "competencia", "fonte", "observacoes",
        ],
        "exemplo": ["9999999", "Hospital Exemplo Regional", "Município Exemplo", "Região Exemplo", "UTI adulto", 10, 8, 8, "2026-01", "CNES/validação SES", "Exemplo"],
    },
    "cnes_equipamentos": {
        "arquivo": "template_cnes_equipamentos.csv",
        "descricao": "Equipamentos estratégicos e status operacional por unidade.",
        "base_relacionada": "CNES — Equipamentos",
        "colunas": [
            "cnes", "nome_unidade", "municipio", "regiao_saude", "equipamento", "quantidade",
            "status_operacional", "vida_util_estimada", "necessidade_substituicao", "competencia", "fonte", "observacoes",
        ],
        "exemplo": ["9999999", "Hospital Exemplo Regional", "Município Exemplo", "Região Exemplo", "Tomógrafo", 1, "em uso", "adequada", "não", "2026-01", "CNES/validação SES", "Exemplo"],
    },
    "cnes_profissionais": {
        "arquivo": "template_cnes_profissionais.csv",
        "descricao": "Força de trabalho por estabelecimento, CBO, vínculo e carga horária.",
        "base_relacionada": "CNES — Profissionais",
        "colunas": [
            "cnes", "nome_unidade", "municipio", "regiao_saude", "cbo", "profissao_especialidade",
            "quantidade_profissionais", "carga_horaria_total", "vinculo", "escala_presencial_validada", "competencia", "fonte", "observacoes",
        ],
        "exemplo": ["9999999", "Hospital Exemplo Regional", "Município Exemplo", "Região Exemplo", "2251", "Médico cardiologista", 2, 40, "contratado", "não validada", "2026-01", "CNES/validação SES", "Exemplo"],
    },
    "sih_internacoes": {
        "arquivo": "template_sih_internacoes.csv",
        "descricao": "Produção hospitalar, internações, procedência, permanência e desfecho.",
        "base_relacionada": "SIH/SUS — Internações hospitalares",
        "colunas": [
            "competencia", "aih", "cnes", "nome_unidade", "municipio_ocorrencia", "municipio_residencia",
            "procedimento", "grupo_procedimento", "cid_principal", "dias_permanencia", "valor_aprovado",
            "desfecho", "carater_atendimento", "fonte", "observacoes",
        ],
        "exemplo": ["2026-01", "AIH_EXEMPLO", "9999999", "Hospital Exemplo Regional", "Município Exemplo", "Município Origem", "Procedimento exemplo", "Clínico", "I64", 5, 2500.00, "alta", "urgência", "SIH/SUS", "Exemplo"],
    },
    "sia_producao": {
        "arquivo": "template_sia_producao.csv",
        "descricao": "Consultas, exames, terapias e procedimentos ambulatoriais de média/alta complexidade.",
        "base_relacionada": "SIA/SUS — Produção ambulatorial especializada",
        "colunas": [
            "competencia", "cnes", "nome_unidade", "municipio", "regiao_saude", "procedimento",
            "grupo_procedimento", "quantidade_apresentada", "quantidade_aprovada", "valor_aprovado", "fonte", "observacoes",
        ],
        "exemplo": ["2026-01", "9999999", "Hospital Exemplo Regional", "Município Exemplo", "Região Exemplo", "Consulta especializada exemplo", "Atenção Especializada", 120, 110, 5500.00, "SIA/SUS", "Exemplo"],
    },
    "regulacao_filas": {
        "arquivo": "template_regulacao_filas.csv",
        "descricao": "Fila, demanda reprimida e tempo de espera por especialidade/procedimento.",
        "base_relacionada": "Regulação estadual/municipal",
        "colunas": [
            "data_solicitacao", "municipio_origem", "regiao_origem", "especialidade", "procedimento",
            "prioridade", "status_solicitacao", "dias_espera", "unidade_referencia", "municipio_referencia", "fonte", "observacoes",
        ],
        "exemplo": ["2026-01-10", "Município Origem", "Região Exemplo", "Cardiologia", "Hemodinâmica", "alta", "aguardando", 90, "Hospital Referência", "Cuiabá", "Regulação SES", "Exemplo"],
    },
    "validacao_hpp": {
        "arquivo": "template_validacao_hpp.csv",
        "descricao": "Validação própria dos HPP: estrutura real, escala, serviços, custo e necessidade de visita técnica.",
        "base_relacionada": "Validação SES/MT dos HPP",
        "colunas": [
            "data_validacao", "cnes", "nome_hpp", "municipio", "regiao_saude", "responsavel",
            "funciona_24h", "leitos_existentes", "leitos_operacionais", "equipe_medica_presente",
            "equipe_enfermagem_presente", "sala_estabilizacao", "ambulancia", "centro_cirurgico_ativo",
            "parto", "producao_media_mensal", "custo_mensal_estimado", "necessita_visita_tecnica", "fonte", "observacoes",
        ],
        "exemplo": ["2026-02-01", "8888888", "HPP Exemplo", "Município Exemplo", "Região Exemplo", "Responsável Exemplo", "sim", 20, 12, "parcial", "sim", "sim", "sim", "não", "não", 180, 450000.00, "sim", "Formulário SES/MT", "Exemplo"],
    },
}

DICIONARIO_CAMPOS: List[dict] = [
    {"campo": "cnes", "descricao": "Código CNES do estabelecimento", "tipo_sugerido": "texto", "obrigatorio": "sim", "validacao": "7 caracteres ou conforme padrão CNES"},
    {"campo": "nome_unidade", "descricao": "Nome oficial ou validado da unidade", "tipo_sugerido": "texto", "obrigatorio": "sim", "validacao": "Não vazio"},
    {"campo": "municipio", "descricao": "Município de localização ou residência, conforme contexto", "tipo_sugerido": "texto", "obrigatorio": "sim", "validacao": "Padronizar grafia IBGE"},
    {"campo": "regiao_saude", "descricao": "Região de Saúde da SES/MT", "tipo_sugerido": "texto", "obrigatorio": "sim", "validacao": "Usar tabela oficial de regionalização"},
    {"campo": "macrorregiao", "descricao": "Macrorregião de saúde", "tipo_sugerido": "texto", "obrigatorio": "quando aplicável", "validacao": "Usar classificação SES/MT"},
    {"campo": "latitude", "descricao": "Latitude decimal da unidade", "tipo_sugerido": "número", "obrigatorio": "recomendado", "validacao": "Entre -20 e -7 para MT, aproximadamente"},
    {"campo": "longitude", "descricao": "Longitude decimal da unidade", "tipo_sugerido": "número", "obrigatorio": "recomendado", "validacao": "Entre -62 e -50 para MT, aproximadamente"},
    {"campo": "competencia", "descricao": "Mês/ano de referência do dado", "tipo_sugerido": "AAAA-MM", "obrigatorio": "sim", "validacao": "Formato 2026-01"},
    {"campo": "fonte", "descricao": "Fonte de origem ou validação do dado", "tipo_sugerido": "texto", "obrigatorio": "sim", "validacao": "Ex.: CNES, SIH/SUS, SIA/SUS, Regulação, Validação SES"},
    {"campo": "observacoes", "descricao": "Observações de validação, inconsistência ou regra aplicada", "tipo_sugerido": "texto", "obrigatorio": "não", "validacao": "Campo livre"},
]

PLANO_IMPLANTACAO: List[dict] = [
    {"fase": "1. Padronização", "objetivo": "Definir layouts, nomes de municípios, regionalização, competências e chaves de integração.", "entregavel": "Templates CSV e dicionário de dados", "risco": "Baixo", "prioridade": "Imediata"},
    {"fase": "2. Carga CNES", "objetivo": "Substituir cadastro simulado de hospitais, leitos, equipamentos e profissionais.", "entregavel": "Inventário hospitalar validado", "risco": "Médio", "prioridade": "Alta"},
    {"fase": "3. Produção SIH/SIA", "objetivo": "Trazer internações, produção ambulatorial, permanência, fluxos e procedimentos.", "entregavel": "Capacidade x demanda com produção real", "risco": "Médio", "prioridade": "Alta"},
    {"fase": "4. Regulação e filas", "objetivo": "Medir demanda reprimida e tempo de espera por especialidade/procedimento.", "entregavel": "Lacunas assistenciais reais", "risco": "Alto", "prioridade": "Muito alta"},
    {"fase": "5. Validação HPP", "objetivo": "Confirmar estrutura e funcionamento efetivo dos HPP.", "entregavel": "Matriz de decisão HPP validada", "risco": "Médio", "prioridade": "Muito alta"},
    {"fase": "6. Consolidação executiva", "objetivo": "Unificar dados reais em relatório e painel decisório.", "entregavel": "Painel do Secretário", "risco": "Médio", "prioridade": "Após validação"},
]

CHECKLIST_VALIDACAO: List[dict] = [
    {"item": "Municípios padronizados", "pergunta": "Todos os municípios usam a grafia/código IBGE oficial?", "responsavel_sugerido": "Equipe de dados/planejamento"},
    {"item": "Regiões padronizadas", "pergunta": "A regionalização bate com a norma vigente da SES/MT?", "responsavel_sugerido": "Regionalização/Planejamento"},
    {"item": "CNES ativo", "pergunta": "A unidade está ativa e com tipo correto?", "responsavel_sugerido": "CNES/Área técnica"},
    {"item": "Leitos operacionais", "pergunta": "Os leitos cadastrados estão de fato disponíveis e com equipe?", "responsavel_sugerido": "Regulação/Hospital/Visita técnica"},
    {"item": "Equipamento em uso", "pergunta": "O equipamento cadastrado está funcionando e produzindo?", "responsavel_sugerido": "Área técnica/Unidade"},
    {"item": "Produção compatível", "pergunta": "A produção SIH/SIA é compatível com a capacidade informada?", "responsavel_sugerido": "Controle e avaliação"},
    {"item": "Fila regulada", "pergunta": "A lacuna aparece também na fila/tempo de espera?", "responsavel_sugerido": "Regulação"},
    {"item": "HPP validado", "pergunta": "Há formulário ou visita confirmando funcionamento 24h, equipe e serviços?", "responsavel_sugerido": "SES/Escritório Regional"},
]


def bases_oficiais_df() -> pd.DataFrame:
    return pd.DataFrame(BASES_OFICIAIS).sort_values("ordem")


def templates_df() -> pd.DataFrame:
    rows = []
    for key, meta in TEMPLATES.items():
        rows.append({
            "template_id": key,
            "arquivo": meta["arquivo"],
            "descricao": meta["descricao"],
            "base_relacionada": meta["base_relacionada"],
            "colunas_obrigatorias": ", ".join(meta["colunas"]),
            "qtd_colunas": len(meta["colunas"]),
        })
    return pd.DataFrame(rows)


def template_dataframe(template_id: str, incluir_exemplo: bool = True) -> pd.DataFrame:
    meta = TEMPLATES[template_id]
    df = pd.DataFrame(columns=meta["colunas"])
    if incluir_exemplo:
        df.loc[0] = meta["exemplo"]
    return df


def template_csv_bytes(template_id: str, incluir_exemplo: bool = True) -> bytes:
    df = template_dataframe(template_id, incluir_exemplo=incluir_exemplo)
    return df.to_csv(index=False).encode("utf-8-sig")


def dicionario_campos_df() -> pd.DataFrame:
    return pd.DataFrame(DICIONARIO_CAMPOS)


def plano_implantacao_df() -> pd.DataFrame:
    return pd.DataFrame(PLANO_IMPLANTACAO)


def checklist_validacao_df() -> pd.DataFrame:
    return pd.DataFrame(CHECKLIST_VALIDACAO)


def cobertura_modulos_df() -> pd.DataFrame:
    bases = bases_oficiais_df()
    linhas = []
    for _, row in bases.iterrows():
        for modulo in str(row["modulos"]).split(";"):
            linhas.append({
                "modulo": modulo.strip(),
                "base": row["base"],
                "fonte_primaria": row["fonte_primaria"],
                "prioridade": row["prioridade"],
                "status_no_prototipo": row["status_no_prototipo"],
            })
    return pd.DataFrame(linhas).sort_values(["modulo", "prioridade", "base"])
