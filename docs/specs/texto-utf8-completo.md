# Validar textos antes de exportar a comparação

Um JSON importado pode conter uma metade isolada de um caractere Unicode.
Sem validação, a exportação pode produzir um relatório incompleto.

## Aceitação

- Nomes, referências e anotações precisam ser representáveis em UTF-8.
  Caracteres incompletos são recusados antes de montar qualquer saída.
- Falha retorna código 2, com mensagem curta e saída padrão vazia, tanto
  em JSON quanto nas duas exportações CSV.
- Acentos e caracteres completos, inclusive emoji, são preservados.
  O contrato das estatísticas e a associação por nome não mudam.

Verificação: `python -m unittest -v test_validation`.
