from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "database" / "mac_sesmt.db"
DB_VERSION = 2

REGIOES = [
    ("Baixada Cuiabana", "Cuiabá", 1045000, "Centro Estadual"),
    ("Sul Mato-Grossense", "Rondonópolis", 520000, "Macrorregião Sul"),
    ("Norte Mato-Grossense", "Sinop", 610000, "Macrorregião Norte"),
    ("Médio Norte", "Tangará da Serra", 355000, "Macrorregião Médio Norte"),
    ("Oeste Mato-Grossense", "Cáceres", 310000, "Macrorregião Oeste"),
    ("Araguaia Xingu", "Barra do Garças", 290000, "Macrorregião Leste"),
    ("Vale do Peixoto", "Peixoto de Azevedo", 185000, "Macrorregião Norte"),
    ("Teles Pires", "Sorriso", 330000, "Macrorregião Norte"),
    ("Garças Araguaia", "Água Boa", 210000, "Macrorregião Leste"),
    ("Noroeste Mato-Grossense", "Juína", 170000, "Macrorregião Noroeste"),
    ("Centro Norte", "Diamantino", 215000, "Macrorregião Centro Norte"),
    ("Alto Tapajós", "Alta Floresta", 180000, "Macrorregião Norte"),
]

HOSPITAIS = [
    ("Hospital Estadual Santa Casa", "Cuiabá", "Baixada Cuiabana", "estadual", "estadual", "hospital geral e alta complexidade", "oncologia e retaguarda cirúrgica", "oncologia, trauma e cardiologia", 1045000, 145, 82, 42, 10, 18, "sim", "sim", "sim", "alta", "estratégico", "Hospital Estadual Estratégico"),
    ("Hospital Metropolitano", "Várzea Grande", "Baixada Cuiabana", "estadual", "estadual", "hospital geral", "cirurgia eletiva", "retaguarda macrorregional e ortopedia", 740000, 110, 65, 30, 6, 8, "sim", "não", "sim", "média", "ativo", "Hospital Macrorregional"),
    ("Hospital Regional de Rondonópolis", "Rondonópolis", "Sul Mato-Grossense", "regional", "estadual", "hospital regional", "urgência e clínica médica", "trauma, AVC e UTI regional", 520000, 120, 55, 24, 6, 8, "sim", "sim", "sim", "alta", "estratégico", "Hospital Regional"),
    ("Hospital Regional de Sinop", "Sinop", "Norte Mato-Grossense", "regional", "estadual", "hospital regional", "urgência e cirurgias", "alta complexidade regional", 610000, 130, 62, 28, 4, 8, "sim", "sim", "sim", "alta", "estratégico", "Hospital Macrorregional"),
    ("Hospital Regional de Cáceres", "Cáceres", "Oeste Mato-Grossense", "regional", "estadual", "hospital regional", "maternidade e urgência", "materno-infantil e trauma regional", 310000, 82, 30, 12, 4, 6, "sim", "sim", "sim", "média", "em ampliação", "Hospital Regional"),
    ("Hospital Regional de Alta Floresta", "Alta Floresta", "Alto Tapajós", "regional", "estadual", "hospital regional", "urgência regional", "retaguarda regional e UTI", 180000, 62, 18, 8, 0, 0, "sim", "sim", "sim", "média", "crítico", "Hospital Regional"),
    ("Hospital Regional de Sorriso", "Sorriso", "Teles Pires", "regional", "estadual", "hospital regional", "urgência e clínica", "cardiologia regional e diagnóstico", 330000, 86, 34, 16, 0, 4, "sim", "sim", "sim", "alta", "estratégico", "Hospital Regional"),
    ("Hospital Municipal de Barra do Garças", "Barra do Garças", "Araguaia Xingu", "municipal", "municipal", "hospital geral", "urgência municipal", "hospital regional de apoio", 290000, 58, 18, 8, 0, 0, "sim", "sim", "sim", "média", "crítico", "Hospital Local"),
    ("Hospital Regional de Água Boa", "Água Boa", "Garças Araguaia", "regional", "estadual", "hospital regional", "clínica e obstetrícia", "retaguarda regional e trauma leve", 210000, 60, 20, 10, 0, 0, "sim", "sim", "sim", "baixa", "ativo", "Hospital Regional"),
    ("Hospital Municipal de Juína", "Juína", "Noroeste Mato-Grossense", "municipal", "municipal", "hospital geral", "urgência e obstetrícia", "retaguarda regional e saúde mental", 170000, 52, 16, 6, 0, 0, "sim", "sim", "sim", "baixa", "crítico", "Hospital Local"),
    ("Hospital São Lucas", "Tangará da Serra", "Médio Norte", "filantrópico", "municipal/contratualizado", "hospital geral", "cirurgias e obstetrícia", "trauma regional e UTI", 355000, 76, 28, 12, 2, 4, "sim", "sim", "sim", "média", "ativo", "Hospital Regional"),
    ("Hospital Regional de Peixoto", "Peixoto de Azevedo", "Vale do Peixoto", "regional", "estadual", "hospital geral", "urgência regional", "retaguarda e diagnóstico", 185000, 55, 14, 6, 0, 0, "sim", "sim", "sim", "média", "crítico", "Hospital Regional"),
    ("Hospital Regional de Diamantino", "Diamantino", "Centro Norte", "regional", "estadual", "hospital geral", "retaguarda clínica", "maternidade e cirurgias regionais", 215000, 64, 22, 8, 0, 4, "sim", "sim", "sim", "média", "ativo", "Hospital Regional"),
]

ESPECIALIDADES = ["cardiologia", "neurologia", "ortopedia", "oncologia", "nefrologia", "psiquiatria", "ginecologia/obstetrícia", "pediatria especializada", "endocrinologia", "oftalmologia", "reabilitação"]
SERVICOS_AC = ["oncologia", "radioterapia", "quimioterapia", "hemodinâmica", "cardiologia intervencionista", "neurologia/AVC", "neurocirurgia", "trauma", "nefrologia/hemodiálise", "UTI", "reabilitação", "cuidados paliativos"]
EQUIPAMENTOS_TIPOS = ["tomógrafo", "ressonância magnética", "mamógrafo", "ultrassom", "raio-X digital", "hemodinâmica", "acelerador linear", "angiografia", "PET-CT"]
VAZIOS = ["UTI", "oncologia", "hemodinâmica", "neurocirurgia", "trauma", "AVC", "nefrologia", "radioterapia", "exames de imagem", "reabilitação", "saúde mental"]
LINHAS = ["materno-infantil", "cardiovascular", "AVC", "trauma", "oncologia", "nefrologia", "saúde mental", "doenças crônicas", "pessoa idosa", "pessoa com deficiência", "reabilitação", "cuidados paliativos"]


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def _current_version(conn) -> int:
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS app_meta (chave TEXT PRIMARY KEY, valor TEXT)")
    row = cur.execute("SELECT valor FROM app_meta WHERE chave='db_version'").fetchone()
    try:
        return int(row[0]) if row else 0
    except Exception:
        return 0


def init_db(force: bool = False):
    if force and DB_PATH.exists():
        DB_PATH.unlink()
    with get_conn() as conn:
        version = _current_version(conn)
        if version < DB_VERSION:
            _reset_schema(conn)
        if pd.read_sql_query("SELECT COUNT(*) as n FROM regioes", conn)["n"].iloc[0] == 0:
            seed(conn)
        conn.execute("INSERT OR REPLACE INTO app_meta (chave, valor) VALUES ('db_version', ?)", (str(DB_VERSION),))
        conn.commit()


def _reset_schema(conn):
    cur = conn.cursor()
    for table in ["regioes", "hospitais", "especialidades", "alta_complexidade", "equipamentos", "vazios", "linhas_cuidado", "investimentos", "fluxos_referencia", "premissas_planejamento"]:
        cur.execute(f"DROP TABLE IF EXISTS {table}")
    cur.execute("CREATE TABLE IF NOT EXISTS app_meta (chave TEXT PRIMARY KEY, valor TEXT)")
    cur.execute("CREATE TABLE regioes (regiao TEXT PRIMARY KEY, polo TEXT, populacao INTEGER, macrorregiao TEXT)")
    cur.execute("""
        CREATE TABLE hospitais (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, municipio TEXT, regiao TEXT,
            tipo_hospital TEXT, natureza_gestao TEXT, perfil_assistencial TEXT,
            vocacao_atual TEXT, vocacao_proposta TEXT, populacao_referencia INTEGER,
            leitos_clinicos INTEGER, leitos_cirurgicos INTEGER, uti_adulto INTEGER,
            uti_pediatrica INTEGER, uti_neonatal INTEGER, porta_urgencia TEXT,
            maternidade TEXT, centro_cirurgico TEXT, capacidade_expansao TEXT,
            situacao TEXT, papel_rede TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE especialidades (
            id INTEGER PRIMARY KEY AUTOINCREMENT, regiao TEXT, especialidade TEXT,
            oferta INTEGER, demanda_estimativa INTEGER, dependencia_externa TEXT, polo_referencia TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE alta_complexidade (
            id INTEGER PRIMARY KEY AUTOINCREMENT, servico TEXT, regiao TEXT, possui INTEGER,
            populacao_descoberta INTEGER, prioridade TEXT, observacao TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE equipamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, equipamento TEXT, unidade TEXT, municipio TEXT,
            regiao TEXT, quantidade INTEGER, status_operacional TEXT, vida_util_estimada INTEGER,
            necessidade_substituicao TEXT, observacoes TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE vazios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, regiao TEXT, item TEXT, gravidade TEXT,
            nota INTEGER, justificativa TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE linhas_cuidado (
            id INTEGER PRIMARY KEY AUTOINCREMENT, linha TEXT, situacao_atual TEXT, servicos_existentes TEXT,
            principais_vazios TEXT, gargalos TEXT, indicadores_sugeridos TEXT,
            investimentos_necessarios TEXT, prioridade TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE investimentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, projeto TEXT, regiao TEXT, justificativa TEXT,
            vazio_relacionado TEXT, populacao_beneficiada INTEGER, prioridade TEXT,
            custo_estimado REAL, prazo_sugerido TEXT, impacto_esperado TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE fluxos_referencia (
            id INTEGER PRIMARY KEY AUTOINCREMENT, origem TEXT, destino TEXT, servico TEXT,
            dependencia TEXT, deslocamento_km INTEGER, justificativa TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE premissas_planejamento (
            id INTEGER PRIMARY KEY AUTOINCREMENT, eixo TEXT, premissa TEXT, fonte_futura TEXT, status TEXT
        )
    """)
    conn.commit()


def seed(conn):
    cur = conn.cursor()
    cur.executemany("INSERT INTO regioes VALUES (?, ?, ?, ?)", REGIOES)
    cur.executemany(
        """INSERT INTO hospitais (
            nome, municipio, regiao, tipo_hospital, natureza_gestao, perfil_assistencial,
            vocacao_atual, vocacao_proposta, populacao_referencia, leitos_clinicos,
            leitos_cirurgicos, uti_adulto, uti_pediatrica, uti_neonatal, porta_urgencia,
            maternidade, centro_cirurgico, capacidade_expansao, situacao, papel_rede
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        HOSPITAIS,
    )

    polos_fortes = {"Baixada Cuiabana", "Norte Mato-Grossense", "Sul Mato-Grossense", "Teles Pires"}
    for regiao, polo, pop, macro in REGIOES:
        for esp in ESPECIALIDADES:
            base = 4 if regiao == "Baixada Cuiabana" else (3 if regiao in polos_fortes else 1)
            if esp in ["oncologia", "neurologia", "reabilitação"] and regiao not in polos_fortes:
                oferta = 0
            elif esp in ["cardiologia", "ortopedia", "ginecologia/obstetrícia"]:
                oferta = base + 1
            else:
                oferta = base
            demanda = max(1, int(pop / 85000))
            dependencia = "alta" if oferta == 0 else ("moderada" if oferta < demanda else "baixa")
            cur.execute("INSERT INTO especialidades (regiao, especialidade, oferta, demanda_estimativa, dependencia_externa, polo_referencia) VALUES (?, ?, ?, ?, ?, ?)",
                        (regiao, esp, oferta, demanda, dependencia, "Cuiabá" if dependencia == "alta" else polo))

    servicos_presentes = {
        "Baixada Cuiabana": {"oncologia", "radioterapia", "quimioterapia", "hemodinâmica", "cardiologia intervencionista", "neurologia/AVC", "neurocirurgia", "trauma", "nefrologia/hemodiálise", "UTI", "reabilitação", "cuidados paliativos"},
        "Norte Mato-Grossense": {"quimioterapia", "hemodinâmica", "neurologia/AVC", "trauma", "nefrologia/hemodiálise", "UTI", "reabilitação"},
        "Sul Mato-Grossense": {"quimioterapia", "hemodinâmica", "neurologia/AVC", "trauma", "nefrologia/hemodiálise", "UTI", "reabilitação"},
        "Teles Pires": {"hemodinâmica", "trauma", "UTI", "nefrologia/hemodiálise"},
        "Oeste Mato-Grossense": {"trauma", "UTI", "nefrologia/hemodiálise"},
        "Médio Norte": {"trauma", "UTI", "reabilitação"},
    }
    alta_prioridade = {"oncologia", "radioterapia", "hemodinâmica", "neurocirurgia", "neurologia/AVC", "UTI", "nefrologia/hemodiálise"}
    for regiao, polo, pop, macro in REGIOES:
        presentes = servicos_presentes.get(regiao, set())
        for servico in SERVICOS_AC:
            possui = 1 if servico in presentes else 0
            descoberta = 0 if possui else int(pop * (0.75 if servico in alta_prioridade else 0.45))
            prioridade = "alta" if (not possui and servico in alta_prioridade) else ("média" if not possui else "manutenção")
            obs = "Serviço presente no polo regional" if possui else "Dependência de referência externa ou Cuiabá"
            cur.execute("INSERT INTO alta_complexidade (servico, regiao, possui, populacao_descoberta, prioridade, observacao) VALUES (?, ?, ?, ?, ?, ?)",
                        (servico, regiao, possui, descoberta, prioridade, obs))

    hospital_by_region = {h[2]: h for h in HOSPITAIS}
    for regiao, polo, pop, macro in REGIOES:
        hosp = hospital_by_region.get(regiao, HOSPITAIS[0])
        for eq in EQUIPAMENTOS_TIPOS:
            possui = regiao == "Baixada Cuiabana" or eq in ["tomógrafo", "ultrassom", "raio-X digital"]
            if eq in ["ressonância magnética", "hemodinâmica"] and regiao in ["Norte Mato-Grossense", "Sul Mato-Grossense", "Teles Pires"]:
                possui = True
            if eq in ["acelerador linear", "PET-CT"] and regiao != "Baixada Cuiabana":
                possui = False
            if not possui:
                continue
            qtd = 3 if regiao == "Baixada Cuiabana" and eq in ["tomógrafo", "ultrassom", "raio-X digital"] else 1
            vida = 2 if regiao in ["Alto Tapajós", "Vale do Peixoto"] and eq == "tomógrafo" else (4 if eq in ["hemodinâmica", "ressonância magnética"] else 7)
            status = "crítico" if vida <= 2 else ("atenção" if vida <= 4 else "operacional")
            subst = "sim" if status == "crítico" else "não"
            cur.execute("INSERT INTO equipamentos (equipamento, unidade, municipio, regiao, quantidade, status_operacional, vida_util_estimada, necessidade_substituicao, observacoes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (eq, hosp[0], hosp[1], regiao, qtd, status, vida, subst, "Dado simulado para demonstração e validação visual"))

    severity_score = {"baixo": 1, "moderado": 2, "alto": 3, "crítico": 4}
    for regiao, polo, pop, macro in REGIOES:
        for item in VAZIOS:
            if regiao == "Baixada Cuiabana":
                grav = "baixo"
            elif regiao in polos_fortes and item not in ["radioterapia", "neurocirurgia"]:
                grav = "moderado"
            elif item in ["oncologia", "hemodinâmica", "neurocirurgia", "radioterapia"]:
                grav = "crítico"
            elif item in ["UTI", "AVC", "trauma", "saúde mental"]:
                grav = "alto"
            else:
                grav = "moderado"
            cur.execute("INSERT INTO vazios (regiao, item, gravidade, nota, justificativa) VALUES (?, ?, ?, ?, ?)",
                        (regiao, item, grav, severity_score[grav], f"Vazio {grav} para {item} na região {regiao}"))

    linhas_data = []
    for linha in LINHAS:
        prio = "alta" if linha in ["cardiovascular", "AVC", "trauma", "oncologia", "nefrologia", "saúde mental"] else "média"
        linhas_data.append((
            linha,
            "Rede parcialmente estruturada, com concentração em polos regionais e dependência de Cuiabá para maior complexidade.",
            "Hospitais regionais, ambulatórios especializados, serviços contratualizados e regulação estadual.",
            "Oferta insuficiente em regiões periféricas, baixa densidade tecnológica e fragilidade de retaguarda hospitalar.",
            "Fila, deslocamento do paciente, insuficiência de leitos e baixa integração entre níveis de atenção.",
            "Tempo de espera, produção por região, taxa de ocupação, evasão regional, proporção regulada fora da região.",
            "Expansão de serviços regionais, equipamentos estratégicos, protocolos, pactuação e qualificação da regulação.",
            prio,
        ))
    cur.executemany("INSERT INTO linhas_cuidado (linha, situacao_atual, servicos_existentes, principais_vazios, gargalos, indicadores_sugeridos, investimentos_necessarios, prioridade) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", linhas_data)

    projetos = [
        ("Implantar hemodinâmica regional", "Oeste Mato-Grossense", "Reduzir dependência de Cuiabá para urgências cardiovasculares", "hemodinâmica", 310000, "alta", 8500000, "12 a 24 meses", "Redução do deslocamento e melhoria do tempo-resposta"),
        ("Ampliar UTI adulto", "Alto Tapajós", "Baixa oferta de terapia intensiva em região distante", "UTI", 180000, "alta", 6200000, "6 a 18 meses", "Aumento da resolutividade regional"),
        ("Implantar centro de diagnóstico regional", "Araguaia Xingu", "Ausência de ressonância e baixa oferta de exames complexos", "exames de imagem", 290000, "alta", 12000000, "12 a 24 meses", "Redução de filas e deslocamentos"),
        ("Fortalecer oncologia regional", "Norte Mato-Grossense", "Demanda crescente e necessidade de interiorização parcial", "oncologia", 610000, "alta", 18000000, "24 a 36 meses", "Acesso regional a cuidado oncológico"),
        ("Ampliar maternidade de alto risco", "Oeste Mato-Grossense", "Risco materno-infantil e referência distante", "materno-infantil", 310000, "média", 7500000, "12 a 24 meses", "Melhoria da segurança materno-infantil"),
        ("Implantar serviço regional de reabilitação", "Noroeste Mato-Grossense", "Rede insuficiente para reabilitação física e neurológica", "reabilitação", 170000, "média", 4200000, "12 meses", "Descentralização da reabilitação"),
        ("Substituir tomógrafo crítico", "Alto Tapajós", "Equipamento com vida útil crítica", "exames de imagem", 180000, "alta", 3200000, "6 a 12 meses", "Continuidade diagnóstica regional"),
        ("Estruturar linha de cuidado do AVC", "Sul Mato-Grossense", "Necessidade de integrar urgência, imagem, neurologia e UTI", "AVC", 520000, "alta", 9500000, "12 a 24 meses", "Redução de sequelas e transferências"),
        ("Criar retaguarda de saúde mental regional", "Vale do Peixoto", "Baixa capacidade de cuidado especializado", "saúde mental", 185000, "média", 3800000, "12 meses", "Qualificação do cuidado regional"),
        ("Implantar neurocirurgia de referência regional", "Norte Mato-Grossense", "Reduzir transferência de trauma e AVC grave para Cuiabá", "neurocirurgia", 610000, "alta", 14500000, "24 a 36 meses", "Maior resolutividade macrorregional"),
        ("Fortalecer saúde mental de retaguarda", "Araguaia Xingu", "Baixa oferta de cuidado especializado e retaguarda regional", "saúde mental", 290000, "média", 4600000, "12 a 18 meses", "Redução de deslocamentos e internações evitáveis"),
    ]
    cur.executemany("INSERT INTO investimentos (projeto, regiao, justificativa, vazio_relacionado, populacao_beneficiada, prioridade, custo_estimado, prazo_sugerido, impacto_esperado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", projetos)

    for regiao, polo, pop, macro in REGIOES:
        if regiao == "Baixada Cuiabana":
            continue
        for servico in ["oncologia", "radioterapia", "neurocirurgia", "hemodinâmica", "AVC"]:
            destino = "Cuiabá"
            dependencia = "alta"
            if regiao in ["Norte Mato-Grossense", "Sul Mato-Grossense", "Teles Pires"] and servico in ["hemodinâmica", "AVC"]:
                destino = polo
                dependencia = "moderada"
            km_base = {"Sinop": 500, "Rondonópolis": 220, "Tangará da Serra": 245, "Cáceres": 220, "Barra do Garças": 520, "Peixoto de Azevedo": 670, "Sorriso": 400, "Água Boa": 740, "Juína": 735, "Diamantino": 180, "Alta Floresta": 790}.get(polo, 300)
            cur.execute("INSERT INTO fluxos_referencia (origem, destino, servico, dependencia, deslocamento_km, justificativa) VALUES (?, ?, ?, ?, ?, ?)",
                        (regiao, destino, servico, dependencia, km_base, f"Fluxo simulado para {servico}; validar com regulação e produção real"))

    premissas = [
        ("CNES", "Substituir cadastro simulado por estabelecimentos, leitos e equipamentos oficiais", "CNES/DATASUS", "pendente"),
        ("SIH/SUS", "Medir internações, perfil de causa, origem-destino e taxa de resolutividade", "SIH/SUS", "pendente"),
        ("SIA/SUS", "Medir produção ambulatorial especializada e exames por região", "SIA/SUS", "pendente"),
        ("Regulação", "Incorporar filas, tempo de espera, absenteísmo e evasão regional", "Sistema estadual de regulação", "pendente"),
        ("Custos", "Validar custo estimado por projeto com engenharia, contratos e referências oficiais", "SES/MT + estudos técnicos", "pendente"),
    ]
    cur.executemany("INSERT INTO premissas_planejamento (eixo, premissa, fonte_futura, status) VALUES (?, ?, ?, ?)", premissas)
    conn.commit()


def load_table(table: str) -> pd.DataFrame:
    init_db()
    with get_conn() as conn:
        return pd.read_sql_query(f"SELECT * FROM {table}", conn)
