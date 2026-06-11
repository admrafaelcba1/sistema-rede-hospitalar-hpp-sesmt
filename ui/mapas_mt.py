from __future__ import annotations

import json
import math
import urllib.request
from typing import Iterable

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# A malha oficial é buscada em tempo de execução na API de Malhas Geográficas do IBGE.
# O fallback abaixo só é usado quando o computador estiver sem internet ou a API estiver indisponível.
IBGE_MT_UF_GEOJSON = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/estados/51"
    "?formato=application/vnd.geo+json&qualidade=3"
)
IBGE_MT_MUNICIPIOS_GEOJSON = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/estados/51"
    "?formato=application/vnd.geo+json&qualidade=2&resolucao=5"
)

# Fallback visual: usado apenas se a API do IBGE não responder.
MT_FALLBACK_POLYGON = [
    (-61.0, -17.2), (-60.4, -16.1), (-59.6, -15.2), (-59.2, -13.7), (-59.7, -12.3),
    (-58.9, -10.5), (-57.4, -9.3), (-55.6, -8.4), (-53.6, -9.0), (-52.0, -9.7),
    (-50.8, -11.3), (-50.5, -13.4), (-51.0, -15.0), (-52.2, -16.7), (-54.2, -17.8),
    (-56.9, -18.2), (-58.9, -18.0), (-60.4, -17.5), (-61.0, -17.2),
]

CORES_PADRAO = {
    "crítica": "#C62828",
    "critica": "#C62828",
    "alta": "#EF6C00",
    "moderada": "#F9A825",
    "baixa": "#2E7D32",
    "adequada": "#2E7D32",
    "atenção": "#F9A825",
    "atencao": "#F9A825",
    "difícil": "#EF6C00",
    "dificil": "#EF6C00",
    "hospital": "#0F4C81",
    "hospital regional": "#0F4C81",
    "estadual": "#2563EB",
    "municipal": "#1D4ED8",
    "filantrópico": "#3B82F6",
    "filantropico": "#3B82F6",
    "hpp": "#7C3AED",
    "polo": "#0EA5E9",
    "investir": "#C62828",
    "fortalecer": "#0F4C81",
    "reorganizar": "#7C3AED",
    "monitorar": "#2E7D32",
}


def _cor(valor: str | None) -> str:
    if valor is None:
        return "#2563EB"
    chave = str(valor).strip().lower()
    for k, v in CORES_PADRAO.items():
        if k in chave:
            return v
    return "#2563EB"


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def _baixar_geojson_ibge(url: str) -> dict | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SES-MT-Plano-Diretor/0.23.2"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        if isinstance(data, dict) and data.get("type") in {"FeatureCollection", "Feature"}:
            return data
    except Exception:
        return None
    return None


def _features_from_geojson(geojson: dict | None) -> list[dict]:
    if not geojson:
        return []
    if geojson.get("type") == "FeatureCollection":
        return list(geojson.get("features", []))
    if geojson.get("type") == "Feature":
        return [geojson]
    return []


def _preparar_geojson_para_choropleth(geojson: dict | None) -> tuple[dict | None, list[str]]:
    if not geojson:
        return None, []
    data = json.loads(json.dumps(geojson))
    feats = _features_from_geojson(data)
    ids = []
    for i, feat in enumerate(feats):
        props = feat.setdefault("properties", {})
        ident = (
            feat.get("id")
            or props.get("codarea")
            or props.get("CD_GEOCUF")
            or props.get("CD_MUN")
            or props.get("id")
            or f"mt_{i}"
        )
        ident = str(ident)
        feat["id"] = ident
        props["__id_mapa"] = ident
        ids.append(ident)
    return data, ids


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def carregar_malha_mt(incluir_municipios: bool = False) -> tuple[dict | None, list[str], str]:
    """Retorna GeoJSON real de Mato Grosso.

    Padrão: malha estadual oficial do IBGE. Quando `incluir_municipios=True`, tenta usar
    resolução 5 para exibir subdivisões municipais. Caso falhe, volta à malha estadual.
    """
    if incluir_municipios:
        geo = _baixar_geojson_ibge(IBGE_MT_MUNICIPIOS_GEOJSON)
        prepared, ids = _preparar_geojson_para_choropleth(geo)
        if prepared and ids:
            return prepared, ids, "IBGE — Malhas Geográficas, UF MT, resolução municipal"

    geo = _baixar_geojson_ibge(IBGE_MT_UF_GEOJSON)
    prepared, ids = _preparar_geojson_para_choropleth(geo)
    if prepared and ids:
        return prepared, ids, "IBGE — Malhas Geográficas, UF MT"

    return None, [], "Fallback esquemático — API do IBGE indisponível neste momento"


def filtros_territoriais(df: pd.DataFrame, prefixo: str, incluir_municipio: bool = False):
    f = df.copy()
    cols = st.columns(3 if incluir_municipio else 2)
    macro = []
    regiao = []
    municipio = []
    with cols[0]:
        if "macrorregiao" in f.columns:
            macro = st.multiselect(
                "Macrorregião",
                sorted(pd.Series(f["macrorregiao"]).dropna().astype(str).unique()),
                placeholder="Selecione uma ou mais macrorregiões",
                key=f"{prefixo}_macro",
            )
    with cols[1]:
        if "regiao" in f.columns:
            regiao = st.multiselect(
                "Região de saúde",
                sorted(pd.Series(f["regiao"]).dropna().astype(str).unique()),
                placeholder="Selecione uma ou mais regiões",
                key=f"{prefixo}_regiao",
            )
    if incluir_municipio:
        with cols[2]:
            if "municipio" in f.columns:
                municipio = st.multiselect(
                    "Município",
                    sorted(pd.Series(f["municipio"]).dropna().astype(str).unique()),
                    placeholder="Selecione municípios",
                    key=f"{prefixo}_municipio",
                )

    if macro and "macrorregiao" in f.columns:
        f = f[f["macrorregiao"].astype(str).isin(macro)]
    if regiao and "regiao" in f.columns:
        f = f[f["regiao"].astype(str).isin(regiao)]
    if municipio and "municipio" in f.columns:
        f = f[f["municipio"].astype(str).isin(municipio)]
    return f


def _normalizar_size(s: pd.Series, minimo: float = 10, maximo: float = 38) -> list[float]:
    if s.empty:
        return []
    vals = pd.to_numeric(s, errors="coerce").fillna(0)
    if vals.max() <= 0 or math.isclose(float(vals.max()), float(vals.min())):
        return [minimo + (maximo - minimo) / 2] * len(vals)
    base = (vals - vals.min()) / (vals.max() - vals.min())
    return list(minimo + base * (maximo - minimo))


def _adicionar_fallback_polygon(fig: go.Figure):
    pol = pd.DataFrame(MT_FALLBACK_POLYGON, columns=["lon", "lat"])
    fig.add_trace(
        go.Scatter(
            x=pol["lon"],
            y=pol["lat"],
            mode="lines",
            fill="toself",
            fillcolor="rgba(14,165,233,0.07)",
            line=dict(color="#94A3B8", width=2),
            hoverinfo="skip",
            name="Mato Grosso",
            showlegend=False,
        )
    )
    fig.update_layout(
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-61.5, -50.0], scaleanchor="y"),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-18.8, -8.0]),
    )


def mapa_mt_premium(
    df: pd.DataFrame,
    *,
    title: str,
    category_col: str,
    name_col: str,
    lat_col: str = "lat",
    lon_col: str = "lon",
    size_col: str | None = None,
    hover_cols: Iterable[str] | None = None,
    show_labels: bool = False,
    height: int = 640,
    legend_title: str = "Categoria",
    mostrar_municipios_malha: bool = False,
):
    base = df.copy()
    if base.empty:
        st.info("Não há dados para exibir no mapa deste recorte.")
        return
    base = base.dropna(subset=[lat_col, lon_col])
    if base.empty:
        st.info("Não há coordenadas válidas para exibir no mapa.")
        return

    if hover_cols is None:
        hover_cols = []

    geojson, geo_ids, fonte_malha = carregar_malha_mt(incluir_municipios=mostrar_municipios_malha)
    fig = go.Figure()

    if geojson and geo_ids:
        fig.add_trace(
            go.Choropleth(
                geojson=geojson,
                locations=geo_ids,
                z=[1] * len(geo_ids),
                featureidkey="id",
                colorscale=[[0, "#EAF6FF"], [1, "#EAF6FF"]],
                marker_line_color="#8AA4BF",
                marker_line_width=0.6 if len(geo_ids) > 1 else 1.6,
                showscale=False,
                hoverinfo="skip",
                name="Mato Grosso",
            )
        )
    else:
        _adicionar_fallback_polygon(fig)

    categorias = list(pd.Series(base[category_col]).fillna("Sem classificação").astype(str).unique())
    for categoria in categorias:
        rec = base[base[category_col].fillna("Sem classificação").astype(str) == categoria].copy()
        textos = rec[name_col].astype(str) if show_labels else None
        hover_text = []
        for _, row in rec.iterrows():
            linhas = [f"<b>{row.get(name_col, '')}</b>"]
            for c in hover_cols:
                if c in rec.columns:
                    valor = row.get(c, "")
                    linhas.append(f"{c.replace('_', ' ').title()}: {valor}")
            hover_text.append("<br>".join(linhas))

        marker = dict(
            size=_normalizar_size(rec[size_col]) if size_col and size_col in rec.columns else 16,
            color=_cor(categoria),
            line=dict(color="#FFFFFF", width=1.5),
            opacity=0.92,
        )

        if geojson and geo_ids:
            fig.add_trace(
                go.Scattergeo(
                    lon=rec[lon_col],
                    lat=rec[lat_col],
                    mode="markers+text" if show_labels else "markers",
                    text=textos,
                    textposition="top center",
                    textfont=dict(size=10, color="#1E293B"),
                    marker=marker,
                    name=categoria,
                    hovertemplate="%{customdata}<extra></extra>",
                    customdata=hover_text,
                )
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=rec[lon_col],
                    y=rec[lat_col],
                    mode="markers+text" if show_labels else "markers",
                    text=textos,
                    textposition="top center",
                    textfont=dict(size=10, color="#1E293B"),
                    marker=marker,
                    name=categoria,
                    hovertemplate="%{customdata}<extra></extra>",
                    customdata=hover_text,
                )
            )

    fig.update_layout(
        title=dict(text=title, x=0.01, xanchor="left", font=dict(size=20, color="#0F172A")),
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        margin=dict(l=4, r=4, t=55, b=4),
        legend=dict(
            title=legend_title,
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0.88)",
        ),
        hoverlabel=dict(bgcolor="#FFFFFF", font_size=12),
    )

    if geojson and geo_ids:
        fig.update_geos(
            fitbounds="locations",
            visible=False,
            projection_type="mercator",
            showcountries=False,
            showcoastlines=False,
            showland=False,
            showframe=False,
            bgcolor="#F8FAFC",
        )
    else:
        fig.update_layout(
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-61.5, -50.0], scaleanchor="y"),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-18.8, -8.0]),
        )

    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Malha do mapa: {fonte_malha}. Pontos e indicadores: dados simulados do protótipo SES/MT.")


def grafico_composicao(df: pd.DataFrame, categoria: str, titulo: str, cor_coluna: str | None = None):
    if df.empty or categoria not in df.columns:
        st.info("Sem dados para composição gráfica.")
        return
    base = (
        df.groupby(categoria, as_index=False)
        .size()
        .rename(columns={"size": "quantidade"})
        .sort_values("quantidade", ascending=False)
    )
    fig = go.Figure(
        go.Bar(
            x=base[categoria],
            y=base["quantidade"],
            marker_color=[_cor(x if cor_coluna is None else c) for x, c in zip(base[categoria], base[categoria])],
            text=base["quantidade"],
            textposition="outside",
        )
    )
    fig.update_layout(
        title=titulo,
        height=330,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=10, r=10, t=45, b=10),
        xaxis_title="",
        yaxis_title="Quantidade",
    )
    st.plotly_chart(fig, use_container_width=True)


def tabela_premium(df: pd.DataFrame, *, height: int = 420):
    st.dataframe(df, use_container_width=True, hide_index=True, height=height)
