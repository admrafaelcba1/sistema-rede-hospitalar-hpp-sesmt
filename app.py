import importlib

import streamlit as st

from ui.layout import setup_page, sidebar_navigation
from ui.styles import inject_css

try:
    from services.storage import init_db
except Exception:
    def init_db():
        return None


PAGINAS = {
    "Visão Geral Executiva": "modules.visao_geral",
    "Painel do Secretário": "modules.painel_secretario",
    "Inventário da Rede Hospitalar": "modules.inventario_rede_hospitalar",
    "Território e Acessibilidade": "modules.territorio_acessibilidade",
    "Capacidade, Demanda e Cenários": "modules.capacidade_cenarios",
    "HPP — Hospitais de Pequeno Porte": "modules.hpp_hospitais",
    "Lacunas de Especialidades e Procedimentos": "modules.lacunas_especialidades",
    "Linhas de Cuidado e Resolutividade": "modules.linhas_cuidado_resolutividade",
    "Planejamento Territorial da Rede": "modules.planejamento_territorial",
    "Recomendações Estratégicas": "modules.recomendacoes_estrategicas",
    "Indicadores, Fontes e Metodologia": "modules.indicadores_fontes",
    "Relatório Executivo": "modules.relatorio_executivo",
}


def _renderizar_pagina(page_key: str):
    caminho_modulo = PAGINAS.get(page_key)
    if caminho_modulo is None:
        st.error("Página não encontrada no roteamento do sistema.")
        st.write("Página selecionada:", repr(page_key))
        st.write("Páginas disponíveis:", list(PAGINAS.keys()))
        return

    try:
        modulo = importlib.import_module(caminho_modulo)
    except ModuleNotFoundError as exc:
        st.error("Módulo não encontrado.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        with st.expander("Orientação"):
            st.write(
                "Confira se todos os arquivos dos patches anteriores foram mantidos na pasta modules/. "
                "Esta versão usa carregamento protegido para evitar que o sistema inteiro pare por causa de uma única tela."
            )
        return

    renderizar = getattr(modulo, "render", None)
    if renderizar is None:
        st.error("O módulo selecionado não possui função render().")
        st.write("Módulo:", caminho_modulo)
        return

    try:
        renderizar()
    except Exception as exc:
        st.error("Erro ao carregar esta tela.")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        with st.expander("Ver orientação de correção"):
            st.write(
                "Confira se todos os arquivos do pacote incremental foram substituídos e reinicie o Streamlit. "
                "Esta proteção evita tela em branco e permite identificar a tela com falha."
            )


def main():
    setup_page()
    inject_css(st)
    init_db()

    page = sidebar_navigation()
    page_key = str(page).replace("\n", " ").strip()
    _renderizar_pagina(page_key)

    st.sidebar.divider()
    st.sidebar.caption("Plano Diretor de Atenção à Saúde — SES/MT")


if __name__ == "__main__":
    main()
