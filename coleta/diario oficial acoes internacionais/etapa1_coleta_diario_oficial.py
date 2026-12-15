#!/usr/bin/env python3
"""Etapa 1: baixa os PDFs completos do Diário Oficial do Maranhão (DOEMA).

Autor: Victor Hugo de Oliveira Colmanetti
Parte da dissertação "A prática das relações internacionais por atores subnacionais:
um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central
e Consórcio Nordeste" (PPG-RI San Tiago Dantas: Unesp, Unicamp, PUC-SP; bolsa FAPESP 2025/05982-3).

Cadernos: EXECUTIVO, SUPLEMENTO EXECUTIVO e EXTRA EXECUTIVO.
Período padrão: de janeiro de 2014 até hoje.
Saída: Downloads/diario_oficial_ma/ANO/MES/

Uso:
    python3 etapa1_coleta_diario_oficial.py --teste          # lista 1 mês e baixa 3 PDFs
    python3 etapa1_coleta_diario_oficial.py --so-listar      # só monta o índice (indice.csv)
    python3 etapa1_coleta_diario_oficial.py                  # baixa tudo desde 2014
    python3 etapa1_coleta_diario_oficial.py --de 2020 --ate 2021 --caderno extra

Pode interromper (Ctrl+C) e rodar de novo: o que já foi baixado é pulado.
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import requests

BASE = os.environ.get("DOEMA_BASE", "https://diariooficial.ma.gov.br")
CADERNOS = {
    "executivo": "EXECUTIVO",
    "suplemento": "SUPLEMENTO EXECUTIVO",
    "extra": "EXTRA EXECUTIVO",
}
CABECALHOS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) coleta-doema/1.0",
    "Referer": "https://diariooficial.ma.gov.br/acervo/",
}
CODIGO_OK = re.compile(r"^[A-Za-z0-9_-]+$")
TENTATIVAS = 5
_local = threading.local()


class Indisponivel(Exception):
    """O servidor respondeu, mas não entregou um PDF."""


def sessao():
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
        _local.s.headers.update(CABECALHOS)
    return _local.s


def com_tentativas(funcao):
    """Executa a função, esperando cada vez mais entre as falhas."""
    for n in range(1, TENTATIVAS + 1):
        try:
            return funcao()
        except (requests.RequestException, ValueError, OSError) as e:
            # disco cheio ou sem permissão não se resolve tentando de novo
            if isinstance(e, OSError) and not isinstance(e, requests.RequestException):
                raise
            if n == TENTATIVAS:
                raise
            time.sleep(min(60, 2 ** n))


def listar_mes(caderno, ano, mes):
    def consulta():
        r = sessao().get(
            f"{BASE}/ajax.acervo.php",
            params={"caderno": caderno, "mes": mes, "ano": ano},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()

    dados = com_tentativas(consulta)
    grupos = dados.get("cadernos") or {}
    grupos = grupos.values() if isinstance(grupos, dict) else grupos
    itens = []
    for g in grupos:
        for e in g.get("listCadernos") or []:
            codigo = str(e.get("arquivo", ""))
            if not CODIGO_OK.match(codigo):
                print(f"  código inesperado ignorado: {codigo!r}", file=sys.stderr)
                continue
            d, m, a = e["dataPublicacao"].split("/")
            itens.append({
                "caderno": caderno,
                "codigo": codigo,
                "data": f"{a}-{m}-{d}",
                "volume": e.get("volume", "").strip(" ,"),
                "numero": e.get("numero", "").strip(" ,"),
            })
    return itens


def montar_indice(cadernos, de, ate, pasta, pausa, so_mes=None):
    """Consulta mês a mês. Meses já encerrados ficam em cache."""
    cache_arq = pasta / "cache_meses.json"
    cache = json.loads(cache_arq.read_text()) if cache_arq.exists() else {}
    hoje = date.today()
    indice, falhas = {}, []
    for caderno in cadernos:
        total = 0
        for ano in range(de, ate + 1):
            for mes in [so_mes] if so_mes else range(1, 13):
                if (ano, mes) > (hoje.year, hoje.month):
                    continue
                chave = f"{caderno}|{ano}|{mes}"
                # os 3 últimos meses são sempre reconsultados
                idade = (hoje.year - ano) * 12 + hoje.month - mes
                if chave in cache and idade > 3:
                    itens = cache[chave]
                else:
                    try:
                        itens = listar_mes(caderno, ano, mes)
                    except Exception as e:
                        falhas.append((chave, str(e)))
                        print(f"  FALHA ao listar {chave}: {e}", file=sys.stderr)
                        continue
                    if itens:  # mês vazio não é guardado: pode ser preenchido depois
                        cache[chave] = itens
                    time.sleep(pausa)
                for i in itens:
                    indice[i["codigo"]] = i
                total += len(itens)
            gravar(cache_arq, json.dumps(cache, ensure_ascii=False))
            print(f"\r  {caderno}: {ano}, {total} edições", end="", flush=True)
        print()
    return sorted(indice.values(), key=lambda i: (i["caderno"], i["data"], i["codigo"])), falhas


def gravar(caminho, texto):
    tmp = caminho.with_name(caminho.name + ".tmp")
    tmp.write_text(texto, encoding="utf-8")
    tmp.replace(caminho)


def destino(pasta, i):
    ano, mes, _ = i["data"].split("-")
    sub = i["caderno"].lower().replace(" ", "_")
    return pasta / ano / mes / f"{i['data']}_{sub}_{i['codigo']}.pdf"


def pasta_downloads():
    """Pasta de downloads do sistema (o nome pode mudar com o idioma)."""
    try:
        r = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True)
        p = Path(r.stdout.strip())
        if r.returncode == 0 and p.is_absolute() and p != Path.home():
            return p
    except OSError:
        pass
    return Path.home() / "Downloads"


def baixar(i, pasta, pausa):
    arq = destino(pasta, i)
    if arq.exists():
        return "ja_existia", arq.stat().st_size
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_suffix(".part")

    def transferencia():
        with sessao().get(
            f"{BASE}/download.php", params={"arq": i["codigo"]},
            stream=True, timeout=(30, 180),
        ) as r:
            r.raise_for_status()
            fim, inicio, tam = b"", b"", 0
            with open(tmp, "wb") as f:
                for bloco in r.iter_content(256 * 1024):
                    f.write(bloco)
                    tam += len(bloco)
                    if len(inicio) < 1024:
                        inicio += bloco[:1024]
                    fim = (fim + bloco)[-4096:]
        if b"%PDF-" not in inicio[:1024]:
            # o site responde 200 com um texto curto quando o arquivo não existe
            raise Indisponivel(inicio[:80].decode("utf-8", "replace").strip())
        # o servidor não informa o tamanho: o marcador final indica que veio inteiro
        if b"%%EOF" not in fim:
            raise ValueError("PDF veio incompleto (sem marcador de fim)")
        tmp.replace(arq)
        return tam

    try:
        return "baixado", com_tentativas(transferencia)
    finally:
        tmp.unlink(missing_ok=True)
        time.sleep(pausa)


def main():
    p = argparse.ArgumentParser(description="Baixa o acervo do DOEMA")
    p.add_argument("--pasta", default=str(pasta_downloads() / "diario_oficial_ma"), help="pasta de saída")
    p.add_argument("--caderno", nargs="+", choices=CADERNOS, default=list(CADERNOS))
    p.add_argument("--de", type=int, default=2014, help="ano inicial")
    p.add_argument("--ate", type=int, default=date.today().year, help="ano final")
    p.add_argument("--paralelos", type=int, default=3, help="downloads simultâneos")
    p.add_argument("--pausa", type=float, default=0.3, help="segundos entre pedidos")
    p.add_argument("--so-listar", action="store_true")
    p.add_argument("--teste", action="store_true")
    a = p.parse_args()

    pasta = Path(a.pasta).expanduser()
    pasta.mkdir(parents=True, exist_ok=True)

    print(f"Pasta de saída: {pasta}")
    print("1) Montando o índice")
    if a.teste:
        indice, falhas_lista = montar_indice(["EXECUTIVO"], 2020, 2020, pasta, a.pausa, 3)
        indice = indice[:3]
    else:
        indice, falhas_lista = montar_indice(
            [CADERNOS[c] for c in a.caderno], a.de, a.ate, pasta, a.pausa)

    nome_indice = "indice_teste.csv" if a.teste else "indice.csv"
    with open(pasta / nome_indice, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["caderno", "codigo", "data", "volume", "numero", "arquivo"])
        w.writeheader()
        for i in indice:
            w.writerow({**i, "arquivo": destino(pasta, i).relative_to(pasta)})
    print(f"   {len(indice)} edições em {pasta / nome_indice}")

    falhas = [("listagem", c, e) for c, e in falhas_lista]
    if not a.so_listar:
        print("2) Baixando os PDFs")
        cont, total_bytes = {"baixado": 0, "ja_existia": 0}, 0
        ex = ThreadPoolExecutor(max(1, a.paralelos))
        futuros = {ex.submit(baixar, i, pasta, a.pausa): i for i in indice}
        try:
            for n, fut in enumerate(as_completed(futuros), 1):
                i = futuros[fut]
                try:
                    estado, tam = fut.result()
                    cont[estado] += 1
                    total_bytes += tam
                except Exception as e:
                    falhas.append(("download", i["codigo"], str(e)))
                print(f"\r   {n}/{len(indice)} | baixados {cont['baixado']} | já existiam "
                      f"{cont['ja_existia']} | falhas {len(falhas)} | "
                      f"{total_bytes / 1e9:.2f} GB ", end="", flush=True)
        except KeyboardInterrupt:
            print("\nInterrompido. Rode de novo para continuar de onde parou.")
            ex.shutdown(wait=True, cancel_futures=True)
            return 130
        ex.shutdown()
        print()

    with open(pasta / "falhas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["etapa", "item", "erro"])
        w.writerows(falhas)
    if falhas:
        print(f"{len(falhas)} falha(s) em {pasta / 'falhas.csv'}. Rode de novo para tentar só o que falta.")
        return 1
    print("Concluído sem falhas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())