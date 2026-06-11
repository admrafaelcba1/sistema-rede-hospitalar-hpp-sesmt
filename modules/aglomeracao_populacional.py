import math
from typing import List

import pandas as pd
import streamlit as st

from ui.layout import hero, data_notice
from ui.cards import metric_card, alert


def _base_municipios_fallback() -> pd.DataFrame:
    """Base mínima de segurança para a tela nunca ficar em branco.

    A tela tenta usar a base simulada principal do sistema. Se algum arquivo anterior
    não tiver sido substituído corretamente, esta base interna mantém o módulo funcional.
    """
    dados = [
        ("Cuiabá", "Baixada Cuiabana", "Centro-Norte", -15.6010, -56.0974, 682932, "alto"),
        ("Várzea Grande", "Baixada Cuiabana", "Centro-Norte", -15.6467, -56.1323, 300078, "alto"),
        ("Rondonópolis", "Sul Mato-Grossense", "Sul", -16.4673, -54.6372, 259167, "alto"),
        ("Sinop", "Teles Pires", "Norte", -11.8604, -55.5091, 216029, "muito alto"),
        ("Sorriso", "Teles Pires", "Norte", -12.5425, -55.7211, 120985, "muito alto"),
        ("Lucas do Rio Verde", "Teles Pires", "Norte", -13.0588, -55.9042, 89227, "muito alto"),
        ("Nova Mutum", "Médio Norte", "Centro-Norte", -13.8374, -56.0743, 64386, "muito alto"),
        ("Primavera do Leste", "Sul Mato-Grossense", "Sul", -15.5606, -54.2973, 92221, "alto"),
        ("Tangará da Serra", "Médio Norte", "Oeste", -14.6229, -57.4933, 113783, "alto"),
        ("Cáceres", "Oeste Mato-Grossense", "Oeste", -16.0764, -57.6818, 95871, "médio"),
        ("Barra do Garças", "Araguaia Xingu", "Leste", -15.8804, -52.2640, 71565, "médio"),
        ("Alta Floresta", "Norte Araguaia Karajá", "Norte", -9.8756, -56.0861, 59082, "médio"),
        ("Confresa", "Norte Araguaia Karajá", "Leste", -10.6442, -51.5699, 36548, "alto"),
        ("Querência", "Araguaia Xingu", "Leste", -12.6093, -52.1821, 32671, "alto"),
        ("Juína", "Noroeste", "Oeste", -11.3728, -58.7483, 43783, "médio"),
        ("Pontes e Lacerda", "Oeste Mato-Grossense", "Oeste", -15.2261, -59.3353, 47713, "médio"),
        ("Água Boa", "Araguaia Xingu", "Leste", -14.0491, -52.1601, 33200, "alto"),
        ("Peixoto de Azevedo", "Norte", "Norte", -10.2262, -54.9794, 35665, "médio"),
        ("Campo Novo do Parecis", "Médio Norte", "Oeste", -13.6587, -57.8907, 42355, "alto"),
        ("Campo Verde", "Sul Mato-Grossense", "Sul", -15.5450, -55.1626, 51365, "alto"),
    ]
    return pd.DataFrame(
        dados,
        columns=["municipio", "regiao", "macrorregiao", "lat", "lon", "populacao", "crescimento"],
    )


def _base_hospitais_fallback() -> pd.DataFrame:
    dados = [
        ("Hospital Estadual Metropolitano", "Várzea Grande", "estadual", -15.6467, -56.1323, 240, 40, "estratégico"),
        ("Hospital Regional de Rondonópolis", "Rondonópolis", "hospital regional", -16.4673, -54.6372, 180, 24, "sobrecarregado"),
        ("Hospital Regional de Sinop", "Sinop", "hospital regional", -11.8604, -55.5091, 160, 22, "sobrecarregado"),
        ("Hospital Regional de Cáceres", "Cáceres", "hospital regional", -16.0764, -57.6818, 120, 12, "adequado"),
        ("Hospital Regional de Alta Floresta", "Alta Floresta", "hospital regional", -9.8756, -56.0861, 80, 8, "adequado"),
        ("Hospital Regional de Barra do Garças", "Barra do Garças", "hospital regional", -15.8804, -52.2640, 110, 10, "adequado"),
        ("HPP de Querência", "Querência", "HPP", -12.6093, -52.1821, 24, 0, "ocioso"),
        ("HPP de Confresa", "Confresa", "HPP", -10.6442, -51.5699, 30, 0, "crítico"),
        ("HPP de Juína", "Juína", "HPP", -11.3728, -58.7483, 36, 0, "em atenção"),
    ]
    return pd.DataFrame(
        dados,
        columns=["nome", "municipio", "tipo", "lat", "lon", "leitos_totais", "uti_total", "situacao"],
    )


def _haversine_km(lat1, lon1, lat2, lon2) -> float:
    raio = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * raio * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _carregar_municipios() -> pd.DataFrame:
    try:
        from services.rede_hospitalar_dados import municipios_df
        df = municipios_df()
        obrigatorias = {"municipio", "regiao", "macrorregiao", "lat", "lon", "populacao", "crescimento"}
        if not df.empty and obrigatorias.issubset(df.columns):
            return df.copy()
    except Exception:
        pass
    return _base_municipios_fallback()


def _carregar_hospitais() -> pd.DataFrame:
    try:
        from services.rede_hospitalar_dados import hospitais_df
        df = hospitais_df()
        obrigatorias = {"nome", "municipio", "tipo", "lat", "lon", "leitos_totais", "uti_total", "situacao"}
        if not df.empty and obrigatorias.issubset(df.columns):
            return df.copy()
    except Exception:
        pass
    return _base_hospitais_fallback()


def _calcular_aglomeracoes(raio_km: int = 120) -> pd.DataFrame:
    municipios = _carregar_municipios()
    hospitais = _carregar_hospitais()
    resolutivos = hospitais[~hospitais["tipo"].astype(str).str.upper().eq("HPP")].copy()
    if resolutivos.empty:
        resolutivos = hospitais.copy()

    hospitais_por_municipio = hospitais.groupby("municipio", as_index=False).agg(
        hospitais_existentes=("nome", "count"),
        leitos_existentes=("leitos_totais", "sum"),
        uti_existente=("uti_total", "sum"),
        situacoes=("situacao", lambda s: "; ".join(sorted(set(map(str, s))))),
        tipos=("tipo", lambda s: "; ".join(sorted(set(map(str, s))))),
    )

    linhas: List[dict] = []
    for _, polo in municipios.iterrows():
        membros = []
        for _, mun in municipios.iterrows():
            km = _haversine_km(float(polo["lat"]), float(polo["lon"]), float(mun["lat"]), float(mun["lon"]))
            if km <= raio_km:
                item = mun.to_dict()
                item["distancia_ao_polo_km"] = round(km, 1)
                membros.append(item)
        membros_df = pd.DataFrame(membros)
        pop_aglomerada = int(membros_df["populacao"].sum()) if not membros_df.empty else int(polo["populacao"])
        qtd_municipios = int(membros_df["municipio"].nunique()) if not membros_df.empty else 1

        melhor = {"hospital": "não identificado", "municipio_hospital": "-", "km": 999.0, "tempo": 999.0}
        for _, hosp in resolutivos.iterrows():
            km = _haversine_km(float(polo["lat"]), float(polo["lon"]), float(hosp["lat"]), float(hosp["lon"]))
            tempo = km / 62 * 60
            if tempo < melhor["tempo"]:
                melhor = {"hospital": hosp["nome"], "municipio_hospital": hosp["municipio"], "km": km, "tempo": tempo}

        hosp_local = hospitais_por_municipio[hospitais_por_municipio["municipio"] == polo["municipio"]]
        crescimento_peso = {"baixo": 0, "médio": 8, "medio": 8, "alto": 15, "muito alto": 22}.get(str(polo["crescimento"]).lower(), 8)
        pop_score = min(35, pop_aglomerada / 15000)
        municipios_score = min(12, qtd_municipios * 2.2)
        distancia_score = min(25, max(0, melhor["tempo"] - 45) / 5)
        sem_uti_bonus = 10 if hosp_local.empty else (0 if int(hosp_local.iloc[0]["uti_existente"]) > 0 else 5)
        score = round(min(100, pop_score + municipios_score + distancia_score + crescimento_peso + sem_uti_bonus), 1)

        if score >= 78:
            classe = "crítica"
        elif score >= 64:
            classe = "alta"
        elif score >= 48:
            classe = "moderada"
        else:
            classe = "baixa"

        if hosp_local.empty and pop_aglomerada >= 90000 and melhor["tempo"] >= 90:
            recomendacao = "estudar implantação de hospital regional ou novo arranjo resolutivo"
        elif hosp_local.empty and pop_aglomerada >= 70000:
            recomendacao = "estudar unidade de estabilização robusta e referência pactuada"
        elif not hosp_local.empty and "HPP" in str(hosp_local.iloc[0]["tipos"]) and score >= 55:
            recomendacao = "avaliar conversão/qualificação do HPP como hospital local qualificado"
        elif not hosp_local.empty and ("sobrecarregado" in str(hosp_local.iloc[0]["situacoes"]) or "crítico" in str(hosp_local.iloc[0]["situacoes"])):
            recomendacao = "fortalecer hospital existente e ampliar papel regional"
        else:
            recomendacao = "manter monitoramento, transporte sanitário e pactuação regional"

        linhas.append({
            "polo_candidato": polo["municipio"],
            "regiao": polo["regiao"],
            "macrorregiao": polo["macrorregiao"],
            "lat": float(polo["lat"]),
            "lon": float(polo["lon"]),
            "pop_municipio_polo": int(polo["populacao"]),
            "pop_aglomerada_120km": pop_aglomerada,
            "municipios_no_raio_120km": qtd_municipios,
            "crescimento_predominante": polo["crescimento"],
            "hospital_resolutivo_mais_proximo": melhor["hospital"],
            "municipio_hospital_resolutivo": melhor["municipio_hospital"],
            "distancia_ate_hospital_resolutivo_km": round(melhor["km"], 1),
            "tempo_ate_hospital_resolutivo_min": round(melhor["tempo"], 0),
            "hospitais_existentes_no_polo": int(hosp_local.iloc[0]["hospitais_existentes"]) if not hosp_local.empty else 0,
            "leitos_existentes_no_polo": int(hosp_local.iloc[0]["leitos_existentes"]) if not hosp_local.empty else 0,
            "uti_existente_no_polo": int(hosp_local.iloc[0]["uti_existente"]) if not hosp_local.empty else 0,
            "score_potencial": score,
            "classe_prioridade": classe,
            "recomendacao_preliminar": recomendacao,
            "justificativa": f"Aglomeração de {pop_aglomerada:,} habitantes em {qtd_municipios} municípios no raio simulado de {raio_km} km; crescimento {polo['crescimento']}; resolutivo mais próximo a {int(melhor['tempo'])} min.".replace(",", "."),
        })

    return pd.DataFrame(linhas).sort_values(["score_potencial", "pop_aglomerada_120km"], ascending=[False, False]).reset_index(drop=True)


def _municipios_do_polo(polo: str, raio_km: int = 120) -> pd.DataFrame:
    municipios = _carregar_municipios()
    base = municipios[municipios["municipio"].astype(str) == str(polo)]
    if base.empty:
        return pd.DataFrame()
    p = base.iloc[0]
    linhas = []
    for _, mun in municipios.iterrows():
        km = _haversine_km(float(p["lat"]), float(p["lon"]), float(mun["lat"]), float(mun["lon"]))
        if km <= raio_km:
            linhas.append({
                "municipio": mun["municipio"],
                "regiao": mun["regiao"],
                "macrorregiao": mun["macrorregiao"],
                "populacao": int(mun["populacao"]),
                "crescimento": mun["crescimento"],
                "distancia_ao_polo_km": round(km, 1),
            })
    return pd.DataFrame(linhas).sort_values("distancia_ao_polo_km").reset_index(drop=True)


def _desenhar_mapa_seguro(df: pd.DataFrame) -> None:
    st.markdown("#### Mapa simplificado dos polos candidatos")
    st.caption("Camada demonstrativa: pontos aproximados dos municípios-polo. O tamanho/peso territorial deve ser validado depois com malha, rodovias e tempos reais.")
    mapa = df[["lat", "lon", "polo_candidato", "classe_prioridade", "pop_aglomerada_120km"]].dropna().copy()
    if mapa.empty:
        st.info("Sem coordenadas disponíveis para mapear os polos filtrados.")
        return
    try:
        st.map(mapa.rename(columns={"lat": "latitude", "lon": "longitude"}), latitude="latitude", longitude="longitude", size=12000, use_container_width=True)
    except Exception as exc:
        st.warning("O mapa nativo do Streamlit não renderizou neste navegador, mas a análise permanece disponível nas tabelas.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")


def render():
    hero(
        "Aglomeração Populacional e Polos Hospitalares",
        "Analisa grupos de municípios próximos, população agregada, crescimento e distância até hospital resolutivo para indicar onde estudar implantação, fortalecimento ou reorganização hospitalar.",
    )
    data_notice()

    st.success("Tela carregada. Esta versão usa renderização segura para evitar tela em branco.")
    st.warning(
        "A análise é preliminar e simulada. Ela não autoriza construção de hospital; indica territórios que merecem estudo técnico, validação de dados, pactuação regional e simulação de cenários."
    )

    df = _calcular_aglomeracoes()
    if df.empty:
        st.error("Não foi possível montar a análise de aglomeração populacional.")
        return

    colf1, colf2, colf3 = st.columns(3)
    with colf1:
        macro = st.multiselect("Macrorregião", sorted(df["macrorregiao"].dropna().unique()))
    with colf2:
        prioridade = st.multiselect("Prioridade", sorted(df["classe_prioridade"].dropna().unique()))
    with colf3:
        apenas_sem_hospital = st.checkbox("Mostrar apenas polos sem hospital existente")

    f = df.copy()
    if macro:
        f = f[f["macrorregiao"].isin(macro)]
    if prioridade:
        f = f[f["classe_prioridade"].isin(prioridade)]
    if apenas_sem_hospital:
        f = f[f["hospitais_existentes_no_polo"] == 0]

    if f.empty:
        st.info("Nenhum polo encontrado com os filtros selecionados.")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Aglomerados analisados", len(f))
    with c2:
        metric_card("População agregada", f"{int(f['pop_aglomerada_120km'].sum()):,}".replace(",", "."))
    with c3:
        metric_card("Alta/crítica", int(f["classe_prioridade"].isin(["alta", "crítica"]).sum()))
    with c4:
        metric_card("Sem hospital no polo", int((f["hospitais_existentes_no_polo"] == 0).sum()))

    _desenhar_mapa_seguro(f)

    st.subheader("Ranking de polos potenciais")
    colunas = [
        "polo_candidato", "regiao", "macrorregiao", "pop_aglomerada_120km",
        "municipios_no_raio_120km", "hospital_resolutivo_mais_proximo",
        "tempo_ate_hospital_resolutivo_min", "hospitais_existentes_no_polo",
        "uti_existente_no_polo", "score_potencial", "classe_prioridade",
        "recomendacao_preliminar", "justificativa",
    ]
    st.dataframe(f[colunas], use_container_width=True, hide_index=True)

    st.subheader("Detalhamento do polo")
    polo = st.selectbox("Selecionar município-polo", f["polo_candidato"].tolist())
    linha = f[f["polo_candidato"] == polo].iloc[0]

    d1, d2, d3, d4 = st.columns(4)
    with d1:
        metric_card("População no raio", f"{int(linha['pop_aglomerada_120km']):,}".replace(",", "."))
    with d2:
        metric_card("Municípios no raio", int(linha["municipios_no_raio_120km"]))
    with d3:
        metric_card("Tempo até resolutivo", f"{int(linha['tempo_ate_hospital_resolutivo_min'])} min")
    with d4:
        metric_card("Score potencial", linha["score_potencial"])

    alert(f"{linha['polo_candidato']}: {linha['recomendacao_preliminar']}. {linha['justificativa']}")

    st.markdown("**Municípios no raio simulado de 120 km**")
    st.dataframe(_municipios_do_polo(polo), use_container_width=True, hide_index=True)

    st.markdown("**Hospitais existentes no município-polo ou no entorno simulado**")
    hosp = _carregar_hospitais()
    municipios_entorno = _municipios_do_polo(polo)["municipio"].tolist()
    hosp_entorno = hosp[hosp["municipio"].isin(municipios_entorno)]
    if hosp_entorno.empty:
        st.info("Não há hospital simulado no polo ou no entorno imediato.")
    else:
        cols_h = ["nome", "municipio", "tipo", "leitos_totais", "uti_total", "situacao"]
        st.dataframe(hosp_entorno[cols_h], use_container_width=True, hide_index=True)

    st.subheader("Leitura para decisão")
    for _, r in f[f["classe_prioridade"].isin(["alta", "crítica"])].head(6).iterrows():
        alert(
            f"{r['polo_candidato']} concentra {int(r['pop_aglomerada_120km']):,} habitantes no entorno simulado, "
            f"com prioridade {r['classe_prioridade']}. Encaminhamento: {r['recomendacao_preliminar']}.".replace(",", ".")
        )
