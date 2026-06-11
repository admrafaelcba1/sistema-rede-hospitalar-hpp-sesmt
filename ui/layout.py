import streamlit as st

PAGES = [
    "Visão Geral Executiva",
    "Painel do Secretário",
    "Inventário da Rede Hospitalar",
    "Território e Acessibilidade",
    "Capacidade, Demanda e Cenários",
    "HPP — Hospitais de Pequeno Porte",
    "Lacunas de Especialidades e Procedimentos",
    "Linhas de Cuidado e Resolutividade",
    "Planejamento Territorial da Rede",
    "Recomendações Estratégicas",
    "Indicadores, Fontes e Metodologia",
    "Relatório Executivo",
]


PAGE_HELP = {
    "Visão Geral Executiva": "Resumo inicial da rede hospitalar, vazios, alertas e sinais críticos.",
    "Painel do Secretário": "Síntese decisória: onde investir, fortalecer, reorganizar, evitar duplicidade e validar HPP.",
    "Inventário da Rede Hospitalar": "Cadastro-mãe dos hospitais, perfil assistencial, vocação, leitos, produção e situação.",
    "Território e Acessibilidade": "Mapa hospitalar, acesso dos municípios e área de influência dos hospitais.",
    "Capacidade, Demanda e Cenários": "Pressão assistencial, eficiência, qualidade e horizontes de curto, médio e longo prazo.",
    "HPP — Hospitais de Pequeno Porte": "Análise consolidada dos HPP, validação, estrutura mínima e matriz de decisão.",
    "Lacunas de Especialidades e Procedimentos": "Especialidades, procedimentos e serviços descobertos mesmo em polos com hospitais.",
    "Linhas de Cuidado e Resolutividade": "Rede resolutiva por linha prioritária: materno-infantil, cardiovascular, AVC, trauma, oncologia, nefrologia, saúde mental, reabilitação e crônicas.",
    "Planejamento Territorial da Rede": "Síntese integrada para construir, fortalecer, qualificar HPP, pactuar referência, evitar duplicidade e avaliar solicitações municipais.",
    "Recomendações Estratégicas": "Recomendações consolidadas, plano de ação, governança, pactuação e monitoramento.",
    "Indicadores, Fontes e Metodologia": "Catálogo de indicadores, fórmulas, fontes oficiais esperadas, templates CSV e roteiro de implantação das bases reais.",
    "Relatório Executivo": "Relatórios integrados por região, hospital e HPP, com fontes, roteiro de validação e downloads em Markdown.",
}


def setup_page():
    st.set_page_config(
        page_title="Rede Hospitalar, HPP e Acessibilidade | SES/MT",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def sidebar_navigation():
    st.sidebar.markdown("### 🏥 SES/MT")
    st.sidebar.markdown("**Sistema de Inteligência da Rede Hospitalar, HPP e Acessibilidade Assistencial**")
    st.sidebar.caption("Protótipo funcional v0.23.3 — rollback seguro dos mapas funcionais")
    st.sidebar.divider()

    page = st.sidebar.radio("Navegação", PAGES, label_visibility="collapsed")

    st.sidebar.caption(PAGE_HELP.get(page, ""))
    st.sidebar.divider()
    st.sidebar.markdown("**Organização da versão**")
    st.sidebar.markdown("1. **Diagnóstico**: visão geral, inventário e território")
    st.sidebar.markdown("2. **Pressão da rede**: capacidade, demanda, horizontes de curto/médio/longo prazo, lacunas e linhas de cuidado")
    st.sidebar.markdown("3. **Decisão territorial**: HPP, polos, localização, simulador e solicitações municipais")
    st.sidebar.markdown("4. **Síntese e gestão**: painel do secretário, plano de ação, monitoramento, metodologia, templates e relatório executivo")
    st.sidebar.markdown("⚠️ Dados fictícios: substituir por CNES, SIH/SUS, SIA/SUS, regulação, IBGE e validação SES/MT")
    return page


def hero(title: str, subtitle: str):
    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def data_notice():
    st.info(
        "Dados simulados/fictícios e coordenadas aproximadas, criados apenas para demonstrar a lógica do sistema. "
        "Substituir por fontes oficiais e validação SES/MT antes de qualquer decisão."
    )
