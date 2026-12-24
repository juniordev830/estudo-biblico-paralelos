# Comparação de relatos bíblicos

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Fontes e exemplos](#fontes-e-exemplos) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Monte uma matriz para comparar detalhes que o leitor identificou em relatos paralelos.

## Mapa de arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

A CLI lê um JSON local ou a entrada padrão e não altera o original. O relatório compara os dados fornecidos; não verifica o texto bíblico nem substitui a consulta às fontes.

```mermaid
flowchart TD
  subgraph APP["Comparação local"]
    I("Entrada JSON de exemplo<br/>exemplo.json")
    C("CLI e leitura limitada<br/>app.py · abrir_regular / main")
    D("Comparação, filtros e limites<br/>app.py · run")
    E("Exportação tabular<br/>relatorio_csv.py")
    J("Saída JSON no terminal<br/>app.py · main")
    I -->|"fornece relatos e observações"| C
    C -->|"valida e seleciona opções"| D
    D -->|"devolve resultado para exportar"| C
    C -->|"formata detalhes ou estatísticas"| E
    C -->|"imprime a saída padrão"| J
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440;
  class I,C,D,E,J card;
  style APP fill:#e4e8fb,stroke:#9b8cba,color:#232642;
```

Código e dados: [`exemplo.json`](exemplo.json) · [`app.py`](app.py) · [`relatorio_csv.py`](relatorio_csv.py).

## Rodar

Na raiz do repositório, use Python 3.10 ou mais recente. Não é preciso
instalar pacotes: a ferramenta e os testes usam a biblioteca padrão.

```bash
python app.py exemplo.json
python -m unittest discover -v
```

Se seu sistema expõe o Python 3 como `python3`, use esse nome nos comandos.
Os testes rodam no GitHub Actions com Python 3.10 e 3.12.

### Primeiro estudo

O [arquivo de exemplo](exemplo.json) compara três passagens sobre a
multiplicação dos pães. A execução acima retorna duas linhas em `matriz`:

| Observação anotada | Mateus | Marcos | João |
| --- | --- | --- | --- |
| Cinco pães e dois peixes | Sim | Sim | Sim |
| Menção ao rapaz | Não registrada | Não registrada | Sim |

No JSON, a primeira observação entra em `comuns`, e a segunda aparece
em `exclusivos.joao`. Um `false` em `presenca` indica que a observação
não foi marcada naquele relato no arquivo de entrada. Não é uma conclusão
automática sobre o texto bíblico.

Para iniciar outro estudo, copie o exemplo para um novo arquivo, altere
`relatos` (chave curta → referência) e `detalhes` (texto em `item`,
lista de chaves em `em`), salve em UTF-8 e passe o novo arquivo no lugar
de `exemplo.json`. O programa lê as anotações sem modificar o arquivo.

## Uso

Dê uma chave curta a cada passagem e registre os detalhes observados com a lista de chaves onde aparecem. O relatório mostra os detalhes comuns e os registrados em um só relato.

Use nomes de relatos que mantenham texto após ignorar os acentos.
Um nome composto apenas por um acento solto é inválido tanto na lista
de relatos quanto nas referências de cada detalhe.

Nomes, referências e anotações precisam ser representáveis em UTF-8.
Um caractere incompleto no arquivo importado interrompe a validação antes
de produzir qualquer relatório; acentos e caracteres completos são preservados.
Veja os [critérios](docs/specs/texto-utf8-completo.md).

## Fontes e exemplos

Os exemplos incluem referências bíblicas, perguntas e anotações de demonstração. Consulte o texto e o contexto em uma [tradução publicada pela Sociedade Bíblica do Brasil](https://www.sbb.org.br/traducoes-da-biblia). Para aprofundar, o catálogo da [Nova Bíblia de Estudo Almeida](https://www.sbb.org.br/nova-almeida/biblias-de-estudo/biblia-de-estudo-almeida) e o do [Comentário Bíblico Pentecostal do Novo Testamento, CPAD](https://www.cpad.com.br/comentario-biblico-pentecostal-novo-testamento-/p) ajudam a identificar edições. Registre as páginas verificadas na sua própria consulta.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar a presença de cada detalhe nos relatos. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

## Diagnóstico das anotações

Adicione `"diagnostico": true` ao objeto de entrada para incluir em
`estatisticas` os totais observados, não registrados e exclusivos de cada
relato, além da porcentagem de anotações em que ele foi marcado. O
denominador é o número de anotações fornecidas; sem anotações, o percentual
é zero. Uma anotação conta no máximo uma vez para cada relato, mesmo se
o nome aparecer com grafias diferentes na mesma lista.

Esses dados descrevem apenas o que o leitor registrou. Não afirmam que um
detalhe está ausente do texto bíblico nem medem a completude dos relatos.
Sem a opção, o JSON continua igual. Para incluir o diagnóstico sem editar
o arquivo, use `python app.py exemplo.json --diagnostico`. O argumento vale
apenas para a saída JSON; consulte o [contrato](docs/specs/diagnostico-na-cli.md). A opção `--csv` continua exportando apenas a matriz.

Para levar o diagnóstico a uma planilha, use
`python app.py exemplo.json --csv-estatisticas > estatisticas.csv`. Esse
modo calcula o diagnóstico mesmo sem a opção no JSON e grava uma linha por
relato, inclusive relatos sem registros. As colunas são relato, referência,
quantidades observadas, não registradas e exclusivas, e percentual registrado
(com ponto decimal). Não combine `--csv-estatisticas` com `--csv`.

## Compartilhar só os totais

`python app.py exemplo.json --totais` gera JSON com as quantidades de relatos
e de observações comuns, parciais e exclusivas, sem nomes, referências ou
texto das anotações. As contagens de observações respeitam os filtros e
`--sem-duplicatas`; o número de relatos é o total cadastrado. O resultado
descreve apenas as anotações selecionadas, não o conteúdo completo dos
textos bíblicos. Não combine com `--csv`, `--csv-estatisticas` ou
`--diagnostico`.

## Código e roteiro de estudo

Como diferenciar na saída uma observação ausente de uma divergência explícita entre relatos? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).


## Descontar observações repetidas

Use `python app.py exemplo.json --sem-duplicatas` para contar uma única vez
linhas com o mesmo texto (após tirar espaços das pontas) e os mesmos relatos,
independentemente da ordem dos relatos em cada linha. Se o texto ou o conjunto
de relatos for diferente, as duas observações continuam no relatório. A opção
funciona com JSON, `--csv` e `--csv-estatisticas` e não modifica o arquivo.

## Filtrar observações por presença

`python app.py exemplo.json --tipo-detalhe exclusivos` mostra só as
observações registradas em um único relato. Use `comuns` para as registradas
em todos, ou `parciais` para as registradas em pelo menos dois, mas não em
todos. Com apenas dois relatos, não há observações parciais.

O filtro mantém todos os relatos e sua ordem. Funciona com `--csv`,
`--csv-estatisticas`, `--diagnostico` e `--sem-duplicatas`. As estatísticas
consideram apenas as observações selecionadas. Sem filtro, o relatório
continua incluindo todas as observações.

Para ver apenas detalhes registrados em relatos específicos, use
`python app.py exemplo.json --em-relato Mateus --em-relato João`. Repetir a
opção exige presença em todos os relatos indicados, sem distinguir acentos
ou maiúsculas. O filtro funciona com JSON, CSV e diagnóstico; as colunas dos
demais relatos são preservadas para comparação. Pode ser combinado com
`--tipo-detalhe`, `--busca-detalhe` e `--sem-duplicatas`.


Para localizar um trecho nas anotações, use
`python app.py exemplo.json --busca-detalhe "paes"`. A busca ignora
diferenças de maiúsculas, acentos e quantidade de espaços, sem reescrever
o texto exibido. Pode ser combinada com o filtro de presença e com as
exportações. O diagnóstico considera só os resultados selecionados.


## Segurança e limites

O programa local não usa rede, banco de dados ou telemetria. A entrada tem
limite de 1.000.000 bytes, decodificação UTF-8 (BOM aceito), rejeição de
chaves JSON repetidas e controles C0/C1/DEL, exceto tabulação e quebras de
linha permitidas no texto. Para nomes de arquivo, exige arquivo regular
sem link simbólico final; confirma o descritor após abrir no Linux.
A entrada padrão também permanece disponível e limitada em bytes.

A matriz selecionada tem até 50.000 células (relatos × observações), e
o volume de exportação estimado conservadoramente, considerando repetições
e escapes, não ultrapassa 16.000.000 bytes. Use filtros ou divida estudos
grandes; entradas inválidas falham sem emitir relatório parcial, com código
2. Erros de leitura e chaves JSON duplicadas não expõem caminhos ou nomes.
A CLI é somente leitura; faça backup dos seus arquivos. O redirecionamento
do shell é responsabilidade do operador: não redirecione para o original.
CSV neutraliza prefixos de fórmulas comuns; JSON e CSV detalhados ainda
contêm as anotações fornecidas. Use --totais para compartilhar contagens.

## Versão 1.0.0 e distribuição

Escopo: ferramenta de comparação local, Linux com Python 3.10/3.12, sem
download de corpus, autenticação, banco, servidor ou análise automática
da Bíblia. A licença [MIT](LICENSE) acompanha código e documentação.
O exemplo inclui referências e observações breves sobre as narrativas,
não uma tradução bíblica ou comentário distribuído. Links externos são
referências de consulta, não dependências ou obras incluídas.

Em uma cópia limpa, gere um ZIP de código-fonte com lista explícita de
arquivos (sem estudo pessoal, dependências instaladas ou histórico Git):

```sh
python tools/pacote.py estudo-biblico-paralelos-1.0.0.zip
python tools/verificar_pacote.py
python tools/benchmark.py
```

A verificação gera dois ZIPs em diretório temporário, compara SHA-256,
extrai e executa todos os testes e comandos principais, conferindo a
integridade da entrada. O pacote não inclui o interpretador. Para retornar
à versão anterior, mantenha o ZIP anterior separado, extraia-o em outro
diretório e execute-o com uma cópia das anotações; não há migração de dados.
Mudanças em [CHANGELOG.md](CHANGELOG.md). O benchmark reporta medianas de
cinco execuções com dados fictícios; não é garantia de latência.
