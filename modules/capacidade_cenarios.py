import streamlit as st

from ui.layout import hero, data_notice
from modules import capacidade_demanda, cenarios_rede_hospitalar


OPCOES = {
    "Capacidade x demanda": capacidade_demanda.render,
    "Cenários de curto, médio e longo prazo": cenarios_rede_hospitalar.render,
}


def _render_modulo(nome: str, func):
    try:
        func()
    except Exception as exc:
        st.error(f"Erro ao carregar a análise: {nome}")
        st.caption(f"Detalhe técnico: {type(exc).__name__}: {exc}")
        with st.expander("Orientação"):
            st.write(
                "Esta página consolida capacidade, demanda e cenários temporais de curto, médio e longo prazo. "
                "Confira se os módulos capacidade_demanda.py e cenarios_rede_hospitalar.py permanecem na pasta modules/."
            )


def render():
    hero(
        "Capacidade, Demanda e Cenários da Rede",
        "Análise integrada de pressão assistencial, eficiência, risco regional e evolução esperada da rede hospitalar.",
    )
    data_notice()

    st.info(
        "Esta tela consolidou **Capacidade x Demanda** e **Cenários da Rede Hospitalar**. "
        "A leitura fica mais natural: primeiro avalia-se a pressão atual; depois, os efeitos nos horizontes de curto, médio e longo prazo."
    )

    escolha = st.radio(
        "Escolha a análise",
        list(OPCOES.keys()),
        horizontal=True,
        key="capacidade_cenarios_selector",
    )

    st.divider()
    _render_modulo(escolha, OPCOES[escolha])
