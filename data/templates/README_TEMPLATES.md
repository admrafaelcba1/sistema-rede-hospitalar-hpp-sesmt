# Templates CSV — Bases Oficiais

Esta pasta contém modelos mínimos para iniciar a substituição dos dados simulados por bases oficiais ou bases validadas pela SES/MT.

## Regras gerais

1. Manter cabeçalhos exatamente como estão nos templates.
2. Remover ou substituir a linha de exemplo antes de uma carga real.
3. Usar `competencia` no formato `AAAA-MM`.
4. Padronizar grafia dos municípios conforme IBGE.
5. Padronizar Região de Saúde e Macrorregião conforme regionalização vigente da SES/MT.
6. Sempre preencher a coluna `fonte`.
7. Quando o dado vier do CNES, validar se a informação corresponde ao funcionamento real da unidade.

## Templates disponíveis

- `template_cnes_hospitais.csv`: cadastro de hospitais e HPP.
- `template_cnes_leitos.csv`: leitos existentes, SUS e operacionais.
- `template_cnes_equipamentos.csv`: equipamentos estratégicos.
- `template_cnes_profissionais.csv`: força de trabalho e especialidades.
- `template_sih_internacoes.csv`: produção hospitalar e internações.
- `template_sia_producao.csv`: produção ambulatorial especializada.
- `template_regulacao_filas.csv`: fila, demanda reprimida e tempo de espera.
- `template_validacao_hpp.csv`: validação própria dos HPP.

## Prioridade sugerida

1. CNES hospitais/leitos/equipamentos/profissionais.
2. SIH/SUS e SIA/SUS.
3. Regulação/fila.
4. Validação dos HPP.
5. Custos, contratos e financiamento.
