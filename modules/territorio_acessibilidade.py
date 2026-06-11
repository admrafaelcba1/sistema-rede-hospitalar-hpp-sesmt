import streamlit as st

from ui.layout import hero, data_notice
from modules import mapa_acessibilidade, area_influencia_hospitalar


OPCOES = {
    "Mapa hospitalar e acessibilidade": mapa_acessibilidade.render,
    "Área de influência hospitalar": area_influencia_hospitalar.render,
}


def _render_modulo(nome: str, func):
    try:
        func()
    except Exception as exc:
        st.error(f"Erro ao carregar a análise: {nome}")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        with st.expander("Orientação"):
            st.write(
                "Esta página consolida módulos que antes estavam separados no menu. "
                "Confira se os arquivos originais do mapa e da área de influência permanecem na pasta modules/."
            )


def render():
    hero(
        "Território e Acessibilidade Hospitalar",
        "Leitura integrada da localização dos hospitais, municípios com acesso difícil e áreas de influência da rede.",
    )
    data_notice()

    st.info(
        "Esta tela consolidou duas páginas que estavam separadas: **Mapa Hospitalar e Acessibilidade** "
        "e **Área de Influência Hospitalar**. O objetivo é reduzir repetição no menu e manter a leitura territorial em um único lugar."
    )

    escolha = st.radio(
        "Escolha a análise territorial",
        list(OPCOES.keys()),
        horizontal=True,
        key="territorio_acessibilidade_selector",
    )

    st.divider()
    _render_modulo(escolha, OPCOES[escolha])
