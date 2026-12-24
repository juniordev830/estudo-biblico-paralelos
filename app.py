'Monte uma matriz para comparar detalhes que o leitor identificou em relatos paralelos.'


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("O texto contém um caractere Unicode incompleto.") from None
    if any((ord(c) < 32 and c not in "\t\r\n") or 127 <= ord(c) <= 159 for c in value):
        raise ValueError("O texto contém caracteres de controle inválidos.")
    return value.strip()


def textos(items):
    if not isinstance(items, list):
        raise ValueError("Use uma lista de textos.")
    return [texto(item) for item in items]


def normalizar_busca(valor):
    normalizado = normalize("NFKD", valor.casefold())
    return " ".join("".join(c for c in normalizado if not combining(c)).split())


def chave_relato(nome):
    chave = normalizar_busca(texto(nome))
    if not chave:
        raise ValueError("O nome do relato deve manter texto após normalização.")
    return chave


MAX_CELULAS = 50_000
MAX_VOLUME_ESTIMADO = 16_000_000


TIPOS_DETALHE = ("comuns", "parciais", "exclusivos")


def classificar_detalhe(quantidade, total):
    if quantidade == total:
        return "comuns"
    if quantidade == 1:
        return "exclusivos"
    return "parciais"


def run(data, *, incluir_estatisticas=False, deduplicar=False, tipo_detalhe=None, busca_detalhe=None, em_relatos=()):
    termo = None
    if busca_detalhe is not None:
        if not isinstance(busca_detalhe, str):
            raise ValueError("A busca de detalhes deve conter texto.")
        termo = normalizar_busca(busca_detalhe)
        if not termo:
            raise ValueError("A busca de detalhes deve conter texto.")
    if tipo_detalhe is not None and tipo_detalhe not in TIPOS_DETALHE:
        raise ValueError("Tipo de detalhe inválido.")
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    if not isinstance(data["detalhes"], list) or any(not isinstance(item, dict) for item in data["detalhes"]):
        raise ValueError("O campo detalhes deve ser uma lista de objetos.")
    if not isinstance(data["relatos"], dict):
        raise ValueError("O campo relatos deve ser um objeto JSON.")
    relatos = {}
    nomes_por_chave = {}
    for nome, referencia in data["relatos"].items():
        exibicao = texto(nome)
        chave = chave_relato(exibicao)
        if chave in nomes_por_chave:
            raise ValueError("Nomes de relatos duplicados após normalização.")
        nomes_por_chave[chave] = exibicao
        relatos[exibicao] = texto(referencia)
    if len(relatos) < 2:
        raise ValueError("Inclua pelo menos dois relatos.")
    relatos_exigidos = {chave_relato(nome) for nome in em_relatos}
    if relatos_exigidos - nomes_por_chave.keys():
        raise ValueError("O filtro --em-relato deve indicar um relato cadastrado.")
    diagnostico = data.get("diagnostico", False)
    if not isinstance(diagnostico, bool):
        raise ValueError("O campo diagnostico deve ser booleano.")
    contagens = dict.fromkeys(relatos, 0) if diagnostico or incluir_estatisticas else None
    # Limite conservador para qualquer formato: JSON indentado ou CSV
    # (incluindo repetição de referências e texto em cada célula).
    custo_relatos = sum(128 + 6 * len(nome.encode("utf-8")) +
                        6 * len(ref.encode("utf-8")) for nome, ref in relatos.items())
    volume = custo_relatos
    matriz, comuns, exclusivos = [], [], {}
    vistos = set() if deduplicar else None
    for detalhe in data["detalhes"]:
        item = texto(detalhe["item"])
        chaves = {chave_relato(nome) for nome in textos(detalhe["em"])}
        if not chaves or chaves - nomes_por_chave.keys():
            raise ValueError("Cada detalhe deve apontar para relatos registrados.")
        if not relatos_exigidos.issubset(chaves):
            continue
        tipo = classificar_detalhe(len(chaves), len(relatos))
        if tipo_detalhe is not None and tipo != tipo_detalhe:
            continue
        if termo is not None and termo not in normalizar_busca(item):
            continue
        if vistos is not None:
            identidade = (item, frozenset(chaves))
            if identidade in vistos:
                continue
            vistos.add(identidade)
        if (len(matriz) + 1) * len(relatos) > MAX_CELULAS:
            raise ValueError("A matriz ultrapassa 50.000 células; reduza a seleção.")
        volume += custo_relatos + 6 * len(item.encode("utf-8")) * len(relatos)
        if volume > MAX_VOLUME_ESTIMADO:
            raise ValueError("O volume estimado da exportação excede o limite; reduza a seleção.")
        em = {nomes_por_chave[chave] for chave in chaves}
        if contagens is not None:
            for nome in em:
                contagens[nome] += 1
        matriz.append({"item": item, "presenca": {nome: nome in em for nome in relatos}})
        if tipo == "comuns":
            comuns.append(item)
        elif tipo == "exclusivos":
            exclusivos.setdefault(next(iter(em)), []).append(item)
    resultado = {"relatos": relatos, "matriz": matriz, "comuns": comuns, "exclusivos": exclusivos}
    if contagens is not None:
        total = len(matriz)
        resultado["estatisticas"] = {
            nome: {
                "observados": quantidade,
                "nao_registrados": total - quantidade,
                "exclusivos": len(exclusivos.get(nome, [])),
                "percentual_registrado": round(100 * quantidade / total, 1) if total else 0.0,
            }
            for nome, quantidade in contagens.items()
        }
    return resultado


import argparse
from contextlib import nullcontext
import sys
from relatorio_csv import escrever_csv, escrever_estatisticas_csv
import json
import os
import stat
from pathlib import Path
from unicodedata import combining, normalize


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


MAX_JSON_BYTES = 1_000_000


def abrir_regular(caminho):
    """Rejeita links finais e arquivos especiais antes de ler; confirma o descritor."""
    antes = Path(caminho).lstat()
    if not stat.S_ISREG(antes.st_mode):
        raise ValueError("A entrada deve ser um arquivo regular, sem link simbólico.")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(caminho, flags)
    try:
        depois = os.fstat(fd)
        if not stat.S_ISREG(depois.st_mode) or (antes.st_dev, antes.st_ino) != (depois.st_dev, depois.st_ino):
            raise ValueError("A entrada mudou durante a abertura.")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    saida = parser.add_mutually_exclusive_group()
    saida.add_argument("--csv", action="store_true", help="Exportar a presença de cada detalhe nos relatos em CSV")
    saida.add_argument("--csv-estatisticas", action="store_true", help="Exportar uma linha de diagnóstico por relato")
    saida.add_argument("--diagnostico", action="store_true", help="Incluir o diagnóstico na saída JSON")
    saida.add_argument("--totais", action="store_true", help="Exibir só contagens, sem referências ou anotações")
    parser.add_argument("--sem-duplicatas", dest="deduplicar", action="store_true", help="Contar só uma vez linhas idênticas de observação")
    parser.add_argument(
        "--tipo-detalhe", choices=TIPOS_DETALHE,
        help="Filtrar observações registradas em todos, em alguns (dois ou mais, mas não todos) ou em um único relato",
    )
    parser.add_argument("--busca-detalhe", help="Buscar trecho em observações sem distinguir maiúsculas ou acentos")
    parser.add_argument("--em-relato", action="append", default=[], metavar="NOME",
                        help="Manter detalhes presentes no relato (repetível; exige todos os indicados)")
    args = parser.parse_args()

    try:
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else abrir_regular(args.entrada)
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
                object_pairs_hook=objeto_sem_campos_repetidos,
                parse_constant=rejeitar_constante_json,
            )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        result = run(data, incluir_estatisticas=args.csv_estatisticas or args.diagnostico,
                     deduplicar=args.deduplicar, tipo_detalhe=args.tipo_detalhe,
                     busca_detalhe=args.busca_detalhe, em_relatos=args.em_relato)
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Não foi possível ler a entrada.\n")
    except UnicodeError:
        parser.exit(2, "A entrada deve estar em UTF-8 válido.\n")
    except (KeyError, TypeError):
        parser.exit(2, "Campos obrigatórios ausentes ou formato inválido.\n")
    except ValueError as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.totais:
        observacoes = len(result["matriz"])
        comuns = len(result["comuns"])
        exclusivas = sum(map(len, result["exclusivos"].values()))
        print(json.dumps({
            "relatos": len(result["relatos"]), "observacoes": observacoes,
            "comuns": comuns, "parciais": observacoes - comuns - exclusivas,
            "exclusivas": exclusivas,
        }, indent=2))
    elif args.csv:
        escrever_csv(result, sys.stdout)
    elif args.csv_estatisticas:
        escrever_estatisticas_csv(result, sys.stdout)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

