"""
Coleta automatizada da Central de Notícias do Governo do Maranhão (versão 2, portal novo)

Autor: Victor Hugo de Oliveira Colmanetti
Parte da dissertação "A prática das relações internacionais por atores subnacionais:
um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central
e Consórcio Nordeste" (PPG-RI San Tiago Dantas: Unesp, Unicamp, PUC-SP; bolsa FAPESP 2025/05982-3).

Em abril de 2026, a Central de Notícias do Governo do Maranhão mudou de formato e de
hospedagem. A versão 1 da coleta (coleta_maranhao_v1_portal_antigo.py) cobre o portal
antigo; esta versão 2 cobre o portal novo (https://www.ma.gov.br), lendo a API pública
que o próprio site usa: https://www.ma.gov.br/api/admin/news

Os dois scripts se somam: esta versão lê a planilha já formada com a coleta anterior
e acrescenta apenas as notícias que ainda não estão nela (comparando o endereço e o
título de cada notícia), mantendo o mesmo formato de colunas:
ID, Data, Título, Categoria, Texto, Link original.

Gera, na mesma pasta:
  - noticias_maranhao_atualizacao.xlsx -> só as notícias novas (IDs continuando)
  - noticias_maranhao_completo.xlsx    -> a planilha original + as notícias novas

Requisitos:
    pip install requests pandas beautifulsoup4 openpyxl

Uso:
    python coleta_maranhao_v2_portal_novo.py                       # usa noticias_maranhao.xlsx
    python coleta_maranhao_v2_portal_novo.py minha_planilha.xlsx
"""

import re
import sys
import time
import unicodedata
from datetime import datetime

import openpyxl
import pandas as pd
import requests
from bs4 import BeautifulSoup
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font

ENTRADA = sys.argv[1] if len(sys.argv) > 1 else "noticias_maranhao.xlsx"
SAIDA_NOVAS = "noticias_maranhao_atualizacao.xlsx"
SAIDA_COMPLETA = "noticias_maranhao_completo.xlsx"

API = "https://www.ma.gov.br/api/admin/news"
LINK_NOTICIA = "https://www.ma.gov.br/todas-as-noticias/"
LIMITE_EXCEL = 32000  # limite de caracteres de uma célula do Excel

sessao = requests.Session()
sessao.headers.update({"User-Agent": "Mozilla/5.0 (coleta academica de noticias - UNESP)"})


# ------------------------------------------------------------------ utilidades

def baixar(url, params=None, tentativas=5):
    """Faz a requisição e tenta de novo, com espera crescente, se ela falhar."""
    for t in range(1, tentativas + 1):
        try:
            r = sessao.get(url, params=params, timeout=120)
            r.raise_for_status()
            r.encoding = "utf-8"
            return r
        except requests.RequestException:
            if t == tentativas:
                raise
            time.sleep(10 * t)


def slug_de(link):
    """Último trecho do endereço da notícia, usado para identificá-la."""
    return str(link).rstrip("/").rsplit("/", 1)[-1].lower()


def chave_titulo(titulo):
    """Título sem acentos, pontuação e maiúsculas, para comparar notícias repetidas."""
    t = unicodedata.normalize("NFKD", str(titulo)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def limpar(texto):
    """Remove caracteres que o Excel não aceita."""
    return ILLEGAL_CHARACTERS_RE.sub("", str(texto or ""))


RE_DATA_SOLTA = re.compile(r"^\d{2}/\d{2}/\d{4}$")
RE_CREDITO = re.compile(r"^(Fonte|Texto|Fotos?|Edição|Com informações)\s*:", re.I)


def paragrafos_de(corpo):
    """Parágrafos do corpo da notícia, sem a linha de créditos e sem a data solta do
    início (no mesmo padrão da planilha formada pela versão 1)."""
    pars = []
    for p in corpo.find_all(["p", "li", "h2", "h3", "blockquote"]):
        if p.find_parent(["p", "li", "blockquote"]):  # evita duplicar blocos aninhados
            continue
        txt = p.get_text().replace("\xa0", " ").strip()
        if not txt:
            continue
        if not pars and (RE_CREDITO.match(txt) or RE_DATA_SOLTA.match(txt)):
            continue
        pars.append(txt)
    return pars


def montar_texto(pars):
    texto = "\n\n".join(pars)
    if len(texto) > LIMITE_EXCEL:
        texto = texto[:LIMITE_EXCEL] + " [...] (texto cortado: limite de célula do Excel)"
    return texto


# ------------------------------------------------------------------ coleta

def coletar_portal_novo():
    """Lê todas as notícias publicadas na API do portal novo, página por página."""
    noticias, pagina = [], 1
    while pagina:
        dados = baixar(API, params={"page": pagina, "page_size": 200}).json()
        noticias.extend(dados.get("results", []))
        pagina = dados.get("next")
        print(f"  {len(noticias)} notícias lidas")

    linhas = []
    for n in noticias:
        if n.get("published") is False or not n.get("date_published"):
            continue
        corpo = BeautifulSoup(n.get("content") or "", "html.parser")
        categoria = (n.get("category_news") or {}).get("title") or "Sem categoria"
        linhas.append({
            "dt": datetime.fromisoformat(n["date_published"]).replace(tzinfo=None),
            "titulo": n.get("title", ""),
            "categoria": categoria,
            "texto": montar_texto(paragrafos_de(corpo)),
            "link": LINK_NOTICIA + n["slug"],
            "slug": n["slug"].lower(),
        })
    return linhas


# ------------------------------------------------------------------ planilhas

FONTE = Font(name="Calibri", size=10)
FONTE_LINK = Font(name="Roboto", size=10, color="FF0000FF")
ALINHA = Alignment(horizontal="center", vertical="center", wrap_text=True)


def escrever_linha(ws, r, valores):
    for c, v in enumerate(valores, 1):
        cel = ws.cell(row=r, column=c, value=v)
        cel.font, cel.alignment = FONTE, ALINHA
    ws.cell(row=r, column=2).number_format = "DD/MM/YYYY"
    link = ws.cell(row=r, column=6)
    link.hyperlink, link.font = valores[5], FONTE_LINK


def planilha_nova(linhas, caminho):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Notícias"
    for c, v in enumerate(["ID", "Data", "Título", "Categoria", "Texto", "Link original"], 1):
        cel = ws.cell(row=1, column=c, value=v)
        cel.font, cel.alignment = FONTE, ALINHA
    for r, v in enumerate(linhas, 2):
        escrever_linha(ws, r, v)
    for col, w in zip("ABCDEF", [7, 11, 60, 24, 92.86, 55.43]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:F{ws.max_row}"
    wb.save(caminho)


def planilha_completa(linhas, caminho):
    wb = openpyxl.load_workbook(ENTRADA)  # mantém a planilha original como está
    ws = wb.active
    inicio = ws.max_row
    while inicio > 1 and ws.cell(row=inicio, column=1).value in (None, ""):
        inicio -= 1  # ignora linhas vazias formatadas no fim
    inicio += 1
    for r, v in enumerate(linhas, inicio):
        escrever_linha(ws, r, v)
    ws.auto_filter.ref = f"A1:F{inicio + len(linhas) - 1}"
    wb.save(caminho)


# ------------------------------------------------------------------ principal

def main():
    original = pd.read_excel(ENTRADA)
    ultimo_id = int(original["ID"].max())
    slugs_existentes = set(original["Link original"].map(slug_de))
    titulos_existentes = set(original["Título"].map(chave_titulo))
    print(f"Planilha de entrada: {len(original)} notícias (último ID {ultimo_id}).")
    print("Coletando o portal novo (o que já está na planilha é ignorado).")

    novas = [l for l in coletar_portal_novo()
             if l["slug"] not in slugs_existentes
             and chave_titulo(l["titulo"]) not in titulos_existentes]
    if not novas:
        print("\nNenhuma notícia nova encontrada.")
        return

    novas.sort(key=lambda l: l["dt"])
    valores = [[ultimo_id + i, l["dt"].replace(hour=0, minute=0, second=0, microsecond=0),
                limpar(l["titulo"]), limpar(l["categoria"]), limpar(l["texto"]), l["link"]]
               for i, l in enumerate(novas, 1)]

    planilha_nova(valores, SAIDA_NOVAS)
    planilha_completa(valores, SAIDA_COMPLETA)
    print(f"\nPronto: {len(valores)} notícias novas "
          f"({valores[0][1]:%d/%m/%Y} a {valores[-1][1]:%d/%m/%Y})")
    print(f"  {SAIDA_NOVAS}: só as novas | {SAIDA_COMPLETA}: tudo junto")


if __name__ == "__main__":
    main()
