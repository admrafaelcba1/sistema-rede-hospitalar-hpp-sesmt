from datetime import datetime
import streamlit as st

from services.rede_hospitalar_dados import hpp_df, salvar_validacao_hpp, validacoes_hpp_df
from ui.layout import hero, data_notice


def render():
    hero("Formulário de Validação dos HPP", "Coleta simulada para validar capacidade instalada, funcionamento real, equipe, produção, custo e necessidade de visita técnica.")
    data_notice()
    hp = hpp_df()

    with st.form("form_validacao_hpp"):
        unidade = st.selectbox("Identificação da unidade", sorted(hp["nome"].unique()))
        responsavel = st.text_input("Responsável pelas informações")
        estrutura = st.text_area("Estrutura física")
        leitos_existentes = st.number_input("Leitos existentes", min_value=0, value=20)
        leitos_operacionais = st.number_input("Leitos operacionais", min_value=0, value=14)
        profissionais = st.text_area("Profissionais disponíveis")
        escala_medica = st.selectbox("Escala médica", ["completa", "parcial", "insuficiente", "não informada"])
        equipe_enfermagem = st.selectbox("Equipe de enfermagem", ["completa", "parcial", "insuficiente", "não informada"])
        funciona_24h = st.selectbox("Funcionamento 24h", ["sim", "não", "parcial"])
        servicos = st.text_area("Serviços realmente ofertados")
        equipamentos = st.text_area("Equipamentos disponíveis")
        centro_cirurgico = st.selectbox("Centro cirúrgico", ["ativo", "inativo", "não possui"])
        maternidade = st.selectbox("Maternidade/parto", ["realiza parto", "eventual", "não realiza"])
        estabilizacao = st.selectbox("Sala de estabilização", ["sim", "não", "parcial"])
        ambulancia = st.selectbox("Ambulância", ["sim", "não", "compartilhada"])
        producao_mensal = st.number_input("Produção média mensal", min_value=0, value=250)
        atendimentos = st.text_area("Principais atendimentos")
        municipios = st.text_area("Municípios atendidos")
        dificuldades = st.text_area("Dificuldades operacionais")
        custo = st.number_input("Custo mensal estimado (R$)", min_value=0, value=500000, step=10000)
        observacoes = st.text_area("Observações")
        visita = st.checkbox("Necessidade de visita técnica")
        enviado = st.form_submit_button("Salvar validação")

    if enviado:
        salvar_validacao_hpp({
            "data_registro": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "unidade": unidade, "responsavel": responsavel, "estrutura_fisica": estrutura,
            "leitos_existentes": leitos_existentes, "leitos_operacionais": leitos_operacionais,
            "profissionais": profissionais, "escala_medica": escala_medica, "equipe_enfermagem": equipe_enfermagem,
            "funcionamento_24h": funciona_24h, "servicos_ofertados": servicos, "equipamentos": equipamentos,
            "centro_cirurgico": centro_cirurgico, "maternidade_parto": maternidade, "sala_estabilizacao": estabilizacao,
            "ambulancia": ambulancia, "producao_mensal": producao_mensal, "principais_atendimentos": atendimentos,
            "municipios_atendidos": municipios, "dificuldades": dificuldades, "custo_mensal": custo,
            "observacoes": observacoes, "visita_tecnica": "sim" if visita else "não",
        })
        st.success("Registro salvo em data/validacao_hpp.csv")

    st.subheader("Registros salvos")
    regs = validacoes_hpp_df()
    if regs.empty:
        st.info("Ainda não há registros salvos.")
    else:
        st.dataframe(regs, use_container_width=True, hide_index=True)
