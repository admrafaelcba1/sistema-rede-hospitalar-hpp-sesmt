import pandas as pd
from services.storage import load_table


def fmt_int(v):
    try:
        return f"{int(v):,}".replace(",", ".")
    except Exception:
        return str(v)


def fmt_money(v):
    try:
        return "R$ " + f"{float(v):,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return str(v)


def _leitos_totais(df):
    cols = ["leitos_clinicos", "leitos_cirurgicos", "uti_adulto", "uti_pediatrica", "uti_neonatal"]
    return df[cols].sum(axis=1)


def indicadores_gerais():
    h = load_table("hospitais")
    e = load_table("equipamentos")
    v = load_table("vazios")
    ac = load_table("alta_complexidade")
    inv = load_table("investimentos")
    total_leitos = h[["leitos_clinicos", "leitos_cirurgicos", "uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum().sum()
    vazios_criticos = v[v["gravidade"] == "crítico"]["regiao"].nunique()
    esp_criticas = ac[(ac["possui"] == 0) & (ac["prioridade"] == "alta")]["servico"].nunique()
    return {
        "hospitais": len(h),
        "total_leitos": int(total_leitos),
        "uti_adulto": int(h["uti_adulto"].sum()),
        "uti_pediatrica": int(h["uti_pediatrica"].sum()),
        "uti_neonatal": int(h["uti_neonatal"].sum()),
        "regioes_vazios_criticos": int(vazios_criticos),
        "especialidades_criticas": int(esp_criticas),
        "equipamentos_estrategicos": int(e["quantidade"].sum()),
        "iniciativas_prioritarias": int((inv["prioridade"] == "alta").sum()),
    }


def alertas_executivos():
    ac = load_table("alta_complexidade")
    h = load_table("hospitais")
    e = load_table("equipamentos")
    alerts = []
    for servico in ["hemodinâmica", "oncologia", "radioterapia", "neurocirurgia"]:
        regs = ac[(ac["servico"] == servico) & (ac["possui"] == 0)]["regiao"].tolist()
        if regs:
            alerts.append(f"⚠️ {len(regs)} regiões sem {servico}: {', '.join(regs[:4])}{'...' if len(regs) > 4 else ''}.")
    baixa_uti = h.groupby("regiao")["uti_adulto"].sum().reset_index()
    baixa_uti = baixa_uti[baixa_uti["uti_adulto"] <= 8]
    for _, row in baixa_uti.head(4).iterrows():
        alerts.append(f"🔴 {row['regiao']} possui baixa oferta de UTI adulto ({int(row['uti_adulto'])} leitos simulados).")
    criticos = e[e["necessidade_substituicao"] == "sim"]
    if not criticos.empty:
        alerts.append(f"🟠 {len(criticos)} equipamento(s) com necessidade simulada de substituição por vida útil crítica.")
    expansao = h[h["capacidade_expansao"].isin(["alta", "média"])][["nome", "regiao", "capacidade_expansao"]].head(3)
    for _, row in expansao.iterrows():
        alerts.append(f"🟢 {row['nome']} tem potencial de expansão {row['capacidade_expansao']} para fortalecer {row['regiao']}.")
    return alerts[:10]


def ranking_hospitais():
    h = load_table("hospitais")
    h["leitos_totais"] = _leitos_totais(h)
    h["uti_total"] = h[["uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum(axis=1)
    h["score_capacidade"] = h["leitos_totais"] + (h["uti_total"] * 2) + h["centro_cirurgico"].map({"sim": 10, "não": 0}).fillna(0)
    return h.sort_values("score_capacidade", ascending=False)


def ranking_regioes_criticas():
    v = load_table("vazios")
    r = load_table("regioes")
    df = v.groupby("regiao").agg(
        nota_media=("nota", "mean"),
        vazios_criticos=("gravidade", lambda s: (s == "crítico").sum()),
        vazios_altos=("gravidade", lambda s: (s == "alto").sum()),
    ).reset_index()
    df = df.merge(r, on="regiao", how="left")
    df["score_risco"] = (df["nota_media"] * 25 + df["vazios_criticos"] * 8 + df["vazios_altos"] * 4).round(1)
    return df.sort_values("score_risco", ascending=False)


def matriz_priorizacao(peso_risco=40, peso_pop=20, peso_baixa_capacidade=20, peso_dependencia=20):
    rank = ranking_regioes_criticas()
    h = ranking_hospitais()
    ac = load_table("alta_complexidade")
    esp = load_table("especialidades")
    leitos = h.groupby("regiao", as_index=False).agg(leitos=("leitos_totais", "sum"), uti=("uti_total", "sum"))
    dep = ac.groupby("regiao", as_index=False).agg(servicos_ausentes=("possui", lambda s: int((s == 0).sum())), pop_descoberta=("populacao_descoberta", "sum"))
    baixa_esp = esp.groupby("regiao", as_index=False).agg(especialidades_ausentes=("oferta", lambda s: int((s == 0).sum())))
    df = rank.merge(leitos, on="regiao", how="left").merge(dep, on="regiao", how="left").merge(baixa_esp, on="regiao", how="left")
    for col in ["leitos", "uti", "servicos_ausentes", "pop_descoberta", "especialidades_ausentes"]:
        df[col] = df[col].fillna(0)
    df["leitos_por_100k"] = (df["leitos"] / df["populacao"] * 100000).round(1)
    df["uti_por_100k"] = (df["uti"] / df["populacao"] * 100000).round(1)

    def norm(s, invert=False):
        s = s.astype(float)
        if s.max() == s.min():
            val = pd.Series([50] * len(s), index=s.index)
        else:
            val = (s - s.min()) / (s.max() - s.min()) * 100
        return 100 - val if invert else val

    df["p_risco"] = norm(df["score_risco"])
    df["p_pop"] = norm(df["populacao"])
    df["p_capacidade"] = norm(df["leitos_por_100k"], invert=True)
    df["p_dependencia"] = norm(df["servicos_ausentes"] + df["especialidades_ausentes"])
    total_peso = max(1, peso_risco + peso_pop + peso_baixa_capacidade + peso_dependencia)
    df["score_prioridade"] = (
        df["p_risco"] * peso_risco +
        df["p_pop"] * peso_pop +
        df["p_capacidade"] * peso_baixa_capacidade +
        df["p_dependencia"] * peso_dependencia
    ) / total_peso
    df["score_prioridade"] = df["score_prioridade"].round(1)
    df["classe_prioridade"] = pd.cut(
        df["score_prioridade"],
        bins=[-1, 35, 55, 75, 101],
        labels=["monitorar", "média", "alta", "crítica"],
    ).astype(str)
    return df.sort_values("score_prioridade", ascending=False)


def projetos_com_indice():
    inv = load_table("investimentos")
    prio_map = {"alta": 3, "média": 2, "baixa": 1}
    inv = inv.copy()
    inv["prioridade_peso"] = inv["prioridade"].map(prio_map).fillna(1)
    inv["custo_por_habitante"] = inv["custo_estimado"] / inv["populacao_beneficiada"].replace(0, 1)
    inv["indice_eficiencia"] = ((inv["populacao_beneficiada"] / inv["custo_estimado"].replace(0, 1)) * 1000000 * inv["prioridade_peso"]).round(1)
    return inv.sort_values(["prioridade_peso", "indice_eficiencia"], ascending=False)


def resumo_regional(regiao: str):
    h = load_table("hospitais")
    v = load_table("vazios")
    ac = load_table("alta_complexidade")
    inv = load_table("investimentos")
    flux = load_table("fluxos_referencia")
    rh = h[h["regiao"] == regiao]
    rv = v[v["regiao"] == regiao]
    rac = ac[(ac["regiao"] == regiao) & (ac["possui"] == 0)]
    rinv = inv[inv["regiao"] == regiao]
    rflux = flux[flux["origem"] == regiao]
    leitos = int(rh[["leitos_clinicos", "leitos_cirurgicos", "uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum().sum()) if not rh.empty else 0
    uti = int(rh[["uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum().sum()) if not rh.empty else 0
    crit = rv[rv["gravidade"].isin(["alto", "crítico"])].sort_values("nota", ascending=False)["item"].head(5).tolist()
    serv = rac.sort_values("prioridade", ascending=True)["servico"].head(5).tolist()
    projetos = rinv["projeto"].head(4).tolist()
    fluxos = rflux["servico"].head(4).tolist()
    texto = f"""
    **Capacidade instalada:** a região {regiao} possui {len(rh)} hospital(is) mapeado(s), com {leitos} leitos totais simulados, sendo {uti} leitos de UTI. A capacidade deve ser interpretada como referência preliminar para demonstração, aguardando validação por CNES e bases estaduais.

    **Principais vazios:** os vazios mais relevantes identificados são: {', '.join(crit) if crit else 'não há vazio crítico simulado relevante'}. Serviços estratégicos ausentes ou dependentes de referência externa incluem: {', '.join(serv) if serv else 'principais serviços estratégicos presentes'}.

    **Dependência regional:** fluxos simulados de referência externa foram identificados para {', '.join(fluxos) if fluxos else 'baixa dependência externa nos serviços estratégicos simulados'}. Essa leitura deverá ser validada depois com dados de regulação, origem-destino e produção real.

    **Riscos assistenciais:** a região apresenta risco de deslocamento excessivo, sobrecarga de polos de referência e demora para acesso a serviços especializados quando há vazio de UTI, hemodinâmica, oncologia, neurocirurgia ou diagnóstico por imagem.

    **Recomendações:** fortalecer a vocação do hospital regional, organizar fluxos pactuados, implantar ou ampliar serviços estratégicos de maior impacto regional e monitorar fila, tempo de espera, produção e evasão assistencial.

    **Investimentos prioritários:** {', '.join(projetos) if projetos else 'não há projeto estruturante cadastrado para esta versão simulada'}.
    """
    return texto


def painel_macrorregional():
    """Consolida indicadores por macrorregião sem exigir novas tabelas."""
    regioes = load_table("regioes")
    hospitais = ranking_hospitais()
    vazios = load_table("vazios")
    ac = load_table("alta_complexidade")
    inv = load_table("investimentos")
    prioridade = matriz_priorizacao()

    hosp_macro = hospitais.merge(regioes[["regiao", "macrorregiao"]], on="regiao", how="left")
    h = hosp_macro.groupby("macrorregiao", as_index=False).agg(
        hospitais=("nome", "count"),
        leitos_totais=("leitos_totais", "sum"),
        uti_total=("uti_total", "sum"),
    )

    r = regioes.groupby("macrorregiao", as_index=False).agg(
        populacao=("populacao", "sum"),
        regioes=("regiao", lambda s: ", ".join(sorted(s))),
    )

    v = vazios.merge(regioes[["regiao", "macrorregiao"]], on="regiao", how="left").groupby("macrorregiao", as_index=False).agg(
        vazios_criticos=("gravidade", lambda s: int((s == "crítico").sum())),
        vazios_altos=("gravidade", lambda s: int((s == "alto").sum())),
        nota_media_vazios=("nota", "mean"),
    )

    a = ac.merge(regioes[["regiao", "macrorregiao"]], on="regiao", how="left").groupby("macrorregiao", as_index=False).agg(
        servicos_ausentes=("possui", lambda s: int((s == 0).sum())),
        populacao_descoberta=("populacao_descoberta", "sum"),
    )

    i = inv.merge(regioes[["regiao", "macrorregiao"]], on="regiao", how="left").groupby("macrorregiao", as_index=False).agg(
        projetos=("projeto", "count"),
        investimento_total=("custo_estimado", "sum"),
    )

    p = prioridade.merge(regioes[["regiao", "macrorregiao"]], on=["regiao", "macrorregiao"], how="left").groupby("macrorregiao", as_index=False).agg(
        score_prioridade_medio=("score_prioridade", "mean"),
    )

    df = r.merge(h, on="macrorregiao", how="left").merge(v, on="macrorregiao", how="left").merge(a, on="macrorregiao", how="left").merge(i, on="macrorregiao", how="left").merge(p, on="macrorregiao", how="left")
    for col in ["hospitais", "leitos_totais", "uti_total", "vazios_criticos", "vazios_altos", "servicos_ausentes", "populacao_descoberta", "projetos", "investimento_total", "score_prioridade_medio"]:
        df[col] = df[col].fillna(0)
    df["leitos_por_100k"] = (df["leitos_totais"] / df["populacao"].replace(0, 1) * 100000).round(1)
    df["uti_por_100k"] = (df["uti_total"] / df["populacao"].replace(0, 1) * 100000).round(1)
    df["score_prioridade_medio"] = df["score_prioridade_medio"].round(1)
    df["classe_macrorregional"] = pd.cut(
        df["score_prioridade_medio"],
        bins=[-1, 35, 55, 75, 101],
        labels=["monitorar", "média", "alta", "crítica"],
    ).astype(str)
    return df.sort_values("score_prioridade_medio", ascending=False)


def agenda_pactuacao_regional():
    regioes = load_table("regioes")
    vazios = load_table("vazios")
    ac = load_table("alta_complexidade")
    flux = load_table("fluxos_referencia")
    inv = load_table("investimentos")
    prioridade = matriz_priorizacao()[["regiao", "score_prioridade", "classe_prioridade"]]

    v = vazios.groupby("regiao", as_index=False).agg(
        vazios_criticos=("gravidade", lambda s: int((s == "crítico").sum())),
        vazios_altos=("gravidade", lambda s: int((s == "alto").sum())),
        principais_vazios=("item", lambda s: ", ".join(list(s.head(5)))),
    )
    a = ac.groupby("regiao", as_index=False).agg(
        servicos_ausentes=("possui", lambda s: int((s == 0).sum())),
        pop_descoberta=("populacao_descoberta", "sum"),
        servicos_prioritarios=("servico", lambda s: ", ".join(list(s.head(5)))),
    )
    f = flux.groupby("origem", as_index=False).agg(
        dependencias_altas=("dependencia", lambda s: int((s == "alta").sum())),
        deslocamento_medio_km=("deslocamento_km", "mean"),
        fluxos_principais=("servico", lambda s: ", ".join(list(s.head(5)))),
    ).rename(columns={"origem": "regiao"})
    i = inv.groupby("regiao", as_index=False).agg(
        qtd_projetos=("projeto", "count"),
        investimento_total=("custo_estimado", "sum"),
        projetos_prioritarios=("projeto", lambda s: "; ".join(list(s.head(3)))),
    )

    df = regioes.merge(v, on="regiao", how="left").merge(a, on="regiao", how="left").merge(f, on="regiao", how="left").merge(i, on="regiao", how="left").merge(prioridade, on="regiao", how="left")
    for col in ["vazios_criticos", "vazios_altos", "servicos_ausentes", "pop_descoberta", "dependencias_altas", "deslocamento_medio_km", "qtd_projetos", "investimento_total", "score_prioridade"]:
        df[col] = df[col].fillna(0)
    for col in ["principais_vazios", "servicos_prioritarios", "fluxos_principais", "projetos_prioritarios", "classe_prioridade"]:
        df[col] = df[col].fillna("sem registro")

    df["score_pauta"] = (
        df["score_prioridade"] * 0.45
        + df["vazios_criticos"] * 4
        + df["vazios_altos"] * 2
        + df["dependencias_altas"] * 3
        + (df["pop_descoberta"] / df["populacao"].replace(0, 1) * 10)
    ).round(1)
    df["classe_pauta"] = pd.cut(
        df["score_pauta"],
        bins=[-1, 35, 55, 75, 200],
        labels=["monitoramento", "pauta técnica", "pauta prioritária", "pauta crítica"],
    ).astype(str)

    def itens(row):
        lista = []
        if row["vazios_criticos"] > 0:
            lista.append("Deliberar plano de enfrentamento dos vazios críticos regionais.")
        if row["dependencias_altas"] > 0:
            lista.append("Revisar fluxos de referência e contrarreferência com a região polo.")
        if row["servicos_ausentes"] >= 6:
            lista.append("Avaliar implantação ou fortalecimento de serviços estratégicos de média e alta complexidade.")
        if row["qtd_projetos"] > 0:
            lista.append("Priorizar carteira de investimentos com cronograma, custo e responsável técnico.")
        if not lista:
            lista.append("Manter monitoramento e qualificar dados de produção, filas e capacidade instalada.")
        return lista

    def encaminhamento(row):
        if row["classe_pauta"] == "pauta crítica":
            return "incluir como pauta prioritária de CIB e montar grupo técnico regional"
        if row["classe_pauta"] == "pauta prioritária":
            return "submeter à CIR e preparar estudo de viabilidade para deliberação estadual"
        if row["classe_pauta"] == "pauta técnica":
            return "encaminhar para análise técnica regional e validação de dados"
        return "acompanhar em painel de monitoramento"

    df["itens_pactuacao"] = df.apply(itens, axis=1)
    df["encaminhamento_sugerido"] = df.apply(encaminhamento, axis=1)
    return df.sort_values("score_pauta", ascending=False)


def gerar_minuta_agenda_regional(regiao: str) -> str:
    agenda = agenda_pactuacao_regional()
    row = agenda[agenda["regiao"] == regiao]
    if row.empty:
        return "Região não encontrada."
    row = row.iloc[0]
    itens = "\n".join([f"- {x}" for x in row["itens_pactuacao"]])
    texto = f"""# Pauta preliminar de pactuação regional — {row['regiao']}

**Macrorregião:** {row['macrorregiao']}  
**Polo regional:** {row['polo']}  
**População estimada:** {fmt_int(row['populacao'])}  
**Classe da pauta:** {row['classe_pauta']}  
**Score da pauta:** {row['score_pauta']}

## 1. Síntese do problema
A região apresenta {int(row['vazios_criticos'])} vazio(s) crítico(s), {int(row['vazios_altos'])} vazio(s) alto(s), {int(row['servicos_ausentes'])} serviço(s) estratégico(s) ausente(s) e {int(row['dependencias_altas'])} dependência(s) alta(s) de referência externa, conforme dados simulados desta versão do sistema.

## 2. Itens sugeridos para pactuação
{itens}

## 3. Investimentos relacionados
Projetos preliminares cadastrados: {row['projetos_prioritarios']}.

Investimento total estimado na carteira simulada da região: {fmt_money(row['investimento_total'])}.

## 4. Encaminhamento sugerido
{row['encaminhamento_sugerido']}.

## 5. Observação metodológica
Esta minuta é preliminar e demonstrativa. A versão futura deverá validar os achados com CNES, SIH/SUS, SIA/SUS, regulação estadual, filas, produção hospitalar/ambulatorial, equipamentos e leitos oficiais.
"""
    return texto
