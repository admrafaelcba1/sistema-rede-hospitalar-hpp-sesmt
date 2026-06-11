# Sistema de Inteligência da Rede Hospitalar, HPP e Acessibilidade Assistencial — SES/MT

Protótipo funcional em Streamlit para apoiar o Plano Diretor da Rede de Atenção à Saúde de Mato Grosso, com foco em rede hospitalar, HPP, acessibilidade territorial, capacidade x demanda, lacunas assistenciais, linhas de cuidado, planejamento territorial, painel executivo e monitoramento das recomendações.

## Versão incremental v0.21

Este patch fortalece a tela **Recomendações Estratégicas**, transformando-a em um módulo de **Recomendações Estratégicas e Plano de Ação**.

O objetivo é organizar as recomendações já geradas pelo sistema em ações monitoráveis, com:

- eixo de decisão;
- prioridade;
- horizonte de curto, médio e longo prazo;
- região/unidade/território;
- instância decisória sugerida;
- responsável sugerido;
- indicador de monitoramento;
- fonte de validação;
- marco de validação;
- risco de não agir;
- pauta executiva em Markdown.

## Horizontes do Plano Diretor

A lógica do sistema considera:

- **Curto prazo:** 1 a 2 anos;
- **Médio prazo:** 3 a 5 anos;
- **Longo prazo:** 6 a 15 anos.

## Arquivos do patch v0.21

### Arquivo novo

- `services/plano_acao_monitoramento.py`

### Arquivos alterados

- `modules/recomendacoes_estrategicas.py`
- `ui/layout.py`
- `README.md`

## Como rodar

```bash
streamlit run app.py
```

## Aviso sobre dados

Os dados atuais são simulados/fictícios e servem apenas para demonstração da lógica do sistema. Antes de qualquer decisão administrativa, devem ser substituídos e validados com fontes oficiais, incluindo CNES, SIH/SUS, SIA/SUS/APAC, regulação, IBGE/projeções, SIM, SINASC, SINAN/SIVEP, SIGTAP, custos/contratos e validação SES/MT.

## Próximo passo sugerido

Após este patch, o sistema já possui síntese executiva, relatório, metodologia e plano de ação. O próximo avanço recomendado é a **revisão geral final**, com saneamento visual, padronização de textos, limpeza de arquivos obsoletos e teste completo dos fluxos.


## Patch v0.23.3 — rollback seguro dos mapas

Este patch reverte os módulos de mapas para a última versão estável funcional anterior ao experimento visual premium. Mantém a correção do HPP incluída no patch v0.23.2.

Arquivos principais substituídos:
- `modules/mapa_acessibilidade.py`
- `modules/aglomeracao_populacional.py`
- `modules/matriz_localizacao_hospitalar.py`
- `modules/planejamento_territorial.py`
- `modules/painel_secretario.py`
- `modules/hpp_hospitais.py`
- `services/rede_hospitalar_dados.py`
- `ui/layout.py`
- `ui/styles.py`

Observação: os mapas voltam ao comportamento funcional anterior. A substituição por malha real oficial de MT deve ser feita em patch separado e controlado, sem afetar os módulos já estáveis.
