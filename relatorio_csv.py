import csv


def celula(valor):
    """Mantém texto com aparência de fórmula como texto em planilhas."""
    if not isinstance(valor, str):
        return valor
    prefixos = ("=", "+", "-", "@", "＝", "＋", "－", "＠")
    if valor.lstrip().startswith(prefixos) or valor.startswith(("\t", "\r", "\n")):
        return "'" + valor
    return valor


def linhas(relatorio):
    for detalhe in relatorio["matriz"]:
        for relato, presente in detalhe["presenca"].items():
            yield detalhe["item"], relato, relatorio["relatos"][relato], "sim" if presente else "não"


def escrever_linhas(cabecalho, registros, destino):
    escritor = csv.writer(destino, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\n")
    escritor.writerow(cabecalho)
    for registro in registros:
        escritor.writerow([celula(valor) for valor in registro])


def escrever_csv(relatorio, destino):
    escrever_linhas(("detalhe", "relato", "referencia", "presente"), linhas(relatorio), destino)


def escrever_estatisticas_csv(relatorio, destino):
    metricas = ("observados", "nao_registrados", "exclusivos", "percentual_registrado")
    registros = (
        (nome, relatorio["relatos"][nome], *(valores[metrica] for metrica in metricas))
        for nome, valores in relatorio["estatisticas"].items()
    )
    escrever_linhas(("relato", "referencia", *metricas), registros, destino)
