# Descontar linhas repetidas do relatório de paralelos

- `--sem-duplicatas` elimina somente linhas com o mesmo `item` aparado e o
  mesmo conjunto de relatos resolvidos, preservando a ordem da primeira
  ocorrência. Ordem, apelidos normalizados e repetições em `em` não criam
  outra combinação, mas caixa/acentos em `item` e conjuntos diferentes
  distinguem linhas. Não tenta reunir observações de conteúdo parecido.
- JSON, CSV de presença e CSV de estatísticas usam as linhas resultantes.
  Comuns, exclusivos e percentuais refletem a matriz efetivamente exibida.
- Todas as linhas continuam validadas. Não se modifica o arquivo. Sem a
  opção, preservam-se as repetições e as saídas existentes.
