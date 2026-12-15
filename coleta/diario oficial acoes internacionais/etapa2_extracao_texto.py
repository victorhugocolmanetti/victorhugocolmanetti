#!/usr/bin/env python3
"""Etapa 2: transforma os PDFs do Diário Oficial do Maranhão em texto.

Autor: Victor Hugo de Oliveira Colmanetti
Parte da dissertação "A prática das relações internacionais por atores subnacionais:
um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central
e Consórcio Nordeste" (PPG-RI San Tiago Dantas: Unesp, Unicamp, PUC-SP; bolsa FAPESP 2025/05982-3).

Uso:
    python3 etapa2_extracao_texto.py

Lê       Downloads/diario_oficial_ma/ANO/MES/*.pdf   (não altera os PDFs)
Cria     Downloads/diario_oficial_ma_texto/ANO/MES/*.txt
         Downloads/amostra_para_analise.zip          (é este que se envia)

Pode interromper (Ctrl+C) e rodar de novo: o que já foi extraído é aproveitado.
"""
import argparse
import csv
import io
import os
import random
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

NOME = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_(.+)_([A-Za-z0-9-]+)$")
MARCA = "=== PÁGINA {} ==="
SEPARA = re.compile(r"^=== PÁGINA (\d+) ===\n", re.M)

# Prévia: só mede quanto cada termo aparece. Ainda não é o filtro definitivo.
TERMOS = {
    "missao oficial/internacional": r"miss(?:ao|oes) (?:oficia(?:l|is)|internaciona(?:l|is)|empresaria(?:l|is)|tecnicas? internaciona(?:l|is)|comercia(?:l|is))",
    "ausentar-se/afastamento do pais": r"(?:ausentar|afastar|afastamento|ausencia|viagem|viajar)[^.;]{0,80}(?:do pais|exterior|internaciona)",
    "no exterior": r"\b(?:no|ao|para o|do) exterior\b",
    "cooperacao internacional": r"cooperacao (?:tecnica )?(?:e [a-z]+ )?internaciona",
    "memorando de entendimento": r"memorandos? de entendimentos?",
    "protocolo de intencoes": r"protocolos? de intenc(?:ao|oes)",
    "carta de intencoes": r"cartas? de intenc(?:ao|oes)",
    "relacoes internacionais": r"relacoes internacionais",
    "assuntos internacionais": r"(?:assuntos|negocios|articulacao|cooperacao|projetos) internaciona(?:l|is)",
    "paradiplomacia": r"paradiplomac|internacionalizacao",
    "embaixada/consulado": r"\b(?:embaixad[ao]r?e?s?|embaixatriz|consulados?|consul(?:es)?)\b",
    "delegacao/comitiva": r"(?:delegac(?:ao|oes)|comitivas?) (?:estrangeira|internaciona|chinesa|governamental|oficial|do governo)",
    "cidades/estados irmaos": r"(?:cidades?|estados?|provincias?)[ -]irma(?:s|os|o)?\b",
    "operacao de credito externo": r"(?:credito|emprestimo|financiamento|divida) extern[ao]",
    "banco mundial/bird": r"\bbanco mundial\b|\bbird\b|banco internacional (?:para|de) reconstrucao",
    "bid": r"banco interamericano|\bbid\b",
    "fida": r"\bfida\b|fundo internacional de desenvolvimento agricola",
    "outros bancos externos": r"\bkfw\b|\bcaf\b|\bfonplata\b|agencia francesa|\bjica\b|\bnovo banco de desenvolvimento\b|credit suisse|bank of america",
    "onu e agencias": r"nacoes unidas|\bonu\b|\bpnud\b|\bunesco\b|\bunicef\b|\bunfpa\b|\bopas\b|\boit\b|\bacnur\b|\bpnuma\b",
    "outros organismos": r"\bocde\b|\bmercosul\b|\bbrics\b|uniao europeia|\boei\b|\bgiz\b|\busaid\b|\boim\b",
    "investimento estrangeiro": r"(?:investi(?:mentos?|dor(?:es)?)|capital|empresas?) (?:estrangeir|internaciona)",
    "feira/evento internacional": r"(?:feiras?|congressos?|seminarios?|conferencias?|foruns?|forum|encontros?|bolsa) (?:de turismo )?internaciona(?:l|is)",
    "promocao comercial/turistica": r"promocao (?:comercial|turistica|do turismo|internacional)|comercio exterior",
    "intercambio/bolsa exterior": r"intercambios?|cidadao do mundo|bolsas? (?:de estudos? )?(?:no exterior|internaciona)",
    "clima/florestas": r"\bcop[ -]?(?:2[0-9]|3[01])\b|creditos? de carbono|\bredd\b",
    "china": r"\bchin(?:a|es|esa|eses|esas)\b",
}
TERMOS = {k: re.compile(v) for k, v in TERMOS.items()}
SEM_ACENTO = str.maketrans("áàâãäéèêëíìîïóòôõöúùûüçñ", "aaaaaeeeeiiiiooooouuuucn")


def pasta_downloads():
    try:
        r = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True)
        p = Path(r.stdout.strip())
        if r.returncode == 0 and p.is_absolute() and p != Path.home():
            return p
    except OSError:
        pass
    return Path.home() / "Downloads"


def extrair(pdf, opcoes=()):
    r = subprocess.run(["pdftotext", "-enc", "UTF-8", *opcoes, str(pdf), "-"],
                       capture_output=True, timeout=900)
    paginas = r.stdout.decode("utf-8", "replace").split("\f")[:-1]
    if r.returncode != 0 or not paginas:
        erro = r.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(erro[-1][:200] if erro else "sem páginas")
    return "".join(f"{MARCA.format(n)}\n{p.rstrip()}\n\n" for n, p in enumerate(paginas, 1))


def texto_corrido(t):
    """Junta palavras partidas no fim da linha e tira as quebras."""
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"(?<=[a-zà-ÿ])[-­]\s*\n\s*(?=[a-zà-ÿ])", "", t)
    return re.sub(r"\s+", " ", t)


def processar(pdf, txt):
    """Extrai o PDF (se ainda não foi) e mede os termos da prévia."""
    pdf, txt = Path(pdf), Path(txt)
    if not txt.exists() or txt.stat().st_mtime < pdf.stat().st_mtime:
        conteudo = extrair(pdf)
        txt.parent.mkdir(parents=True, exist_ok=True)
        tmp = txt.with_suffix(".tmp")
        tmp.write_text(conteudo, encoding="utf-8")
        tmp.replace(txt)
    else:
        conteudo = txt.read_text(encoding="utf-8")

    partes = SEPARA.split(conteudo)[1:]
    contagem, trechos, letras = Counter(), [], 0
    for n, pagina in zip(partes[::2], partes[1::2]):
        corrido = texto_corrido(pagina)
        letras += len(corrido)
        busca = corrido.lower().translate(SEM_ACENTO)
        for termo, rx in TERMOS.items():
            for m in rx.finditer(busca):
                contagem[termo] += 1
                if contagem[termo] <= 2:
                    trechos.append((termo, n, corrido[max(0, m.start() - 350):m.end() + 350]))
    return {"paginas": len(partes) // 2, "letras": letras,
            "contagem": contagem, "trechos": trechos}


def csv_texto(cabecalho, linhas):
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(cabecalho)
    w.writerows(linhas)
    return "﻿" + s.getvalue()


def montar_amostra(destino, pasta_pdf, pasta_txt, docs, falhas, sorteio):
    """Uma edição inteira por ano e caderno, mais a prévia dos termos."""
    anos = sorted({d["ano"] for d in docs})
    escolhidos = []
    for caderno in sorted({d["caderno"] for d in docs}):
        for k, ano in enumerate(anos):
            grupo = [d for d in docs if d["caderno"] == caderno and d["ano"] == ano
                     and d["letras"] < 600_000]
            # um ano sim, outro não, fora do caderno principal, para ficar leve
            if grupo and (caderno == "executivo" or k % 2 == 0):
                escolhidos.append(sorteio.choice(grupo))

    total, por_termo = defaultdict(Counter), defaultdict(list)
    docs_com = Counter()
    for d in docs:
        for termo, n in d["contagem"].items():
            total[termo][d["ano"]] += n
            docs_com[termo] += 1
        for termo, pag, trecho in d["trechos"]:
            por_termo[termo, d["ano"]].append((termo, d["nome"], pag, trecho))
    previa = []
    for chave in sorted(por_termo):
        previa += sorteio.sample(por_termo[chave], min(3, len(por_termo[chave])))

    tmp = destino.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for d in escolhidos:
            z.write(d["txt"], f"edicoes/{d['nome']}.txt")
            # segunda ordem de leitura, para comparar qual separa melhor as colunas
            try:
                z.writestr(f"edicoes_ordem_bruta/{d['nome']}.txt", extrair(d["pdf"], ["-raw"]))
            except (RuntimeError, subprocess.TimeoutExpired):
                pass
        z.writestr("termos_por_ano.csv", csv_texto(
            ["termo", "edicoes_com_o_termo", *anos],
            [[t, docs_com[t], *[total[t][a] for a in anos]] for t in TERMOS]))
        z.writestr("trechos_previa.csv", csv_texto(["termo", "edicao", "pagina", "trecho"], previa))
        z.writestr("lista_de_edicoes.csv", csv_texto(
            ["edicao", "caderno", "ano", "paginas", "letras"],
            [[d["nome"], d["caderno"], d["ano"], d["paginas"], d["letras"]] for d in docs]))
        z.writestr("falhas.csv", csv_texto(["arquivo", "erro"], falhas))
    tmp.replace(destino)
    return len(escolhidos), len(previa)


def main():
    baixados = pasta_downloads()
    p = argparse.ArgumentParser(description="Extrai o texto dos PDFs do DOEMA")
    p.add_argument("--pasta", default=str(baixados / "diario_oficial_ma"), help="pasta dos PDFs")
    p.add_argument("--saida", default=str(baixados / "diario_oficial_ma_texto"))
    p.add_argument("--amostra", default=str(baixados / "amostra_para_analise.zip"))
    p.add_argument("--paralelos", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = p.parse_args()
    pasta, saida, amostra = (Path(x).expanduser() for x in (a.pasta, a.saida, a.amostra))

    if not shutil.which("pdftotext"):
        sys.exit("Falta o programa pdftotext. Instale com:\n    sudo apt install poppler-utils")
    if not pasta.is_dir():
        sys.exit(f"Pasta não encontrada: {pasta}\nIndique o caminho certo com --pasta")
    pdfs = sorted(pasta.rglob("*.pdf"))
    if not pdfs:
        sys.exit(f"Nenhum PDF em {pasta}")
    saida.mkdir(parents=True, exist_ok=True)

    print(f"Extraindo o texto de {len(pdfs)} PDFs para {saida}")
    docs, falhas = [], []
    ex = ProcessPoolExecutor(max(1, a.paralelos))
    try:
        futuros = {}
        for pdf in pdfs:
            txt = saida / pdf.relative_to(pasta).with_suffix(".txt")
            futuros[ex.submit(processar, str(pdf), str(txt))] = (pdf, txt)
        for n, fut in enumerate(as_completed(futuros), 1):
            pdf, txt = futuros[fut]
            try:
                d = fut.result()
                m = NOME.match(pdf.stem)
                d.update(nome=pdf.stem, pdf=pdf, txt=txt, ano=m[1] if m else "?",
                         caderno=m[4] if m else "?")
                docs.append(d)
            except Exception as e:
                falhas.append((str(pdf.relative_to(pasta)), str(e)[:200]))
            print(f"\r   {n}/{len(pdfs)} | falhas {len(falhas)}", end="", flush=True)
    except KeyboardInterrupt:
        ex.shutdown(wait=False, cancel_futures=True)
        print("\nInterrompido. Rode de novo para continuar de onde parou.")
        return 130
    ex.shutdown()
    print()
    if not docs:
        sys.exit("Nenhum texto foi extraído: " + falhas[0][1])

    docs.sort(key=lambda d: d["nome"])
    print("Montando a amostra")
    n_ed, n_tr = montar_amostra(amostra, pasta, saida, docs, falhas, random.Random(2014))
    print(f"\nEdições com texto: {len(docs)} | falhas: {len(falhas)}")
    print(f"Páginas: {sum(d['paginas'] for d in docs):,} | "
          f"caracteres: {sum(d['letras'] for d in docs) / 1e6:,.0f} milhões")
    print(f"Amostra: {n_ed} edições inteiras e {n_tr} trechos, "
          f"{amostra.stat().st_size / 1e6:.1f} MB")
    print(f"\nEnvie este arquivo na conversa:\n   {amostra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())