"""
Coleta automatizada da Central de Notícias do Consórcio Amazônia Legal (CAL)

Autor: Victor Hugo de Oliveira Colmanetti
Parte da dissertação "A prática das relações internacionais por atores subnacionais:
um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central
e Consórcio Nordeste" (PPG-RI San Tiago Dantas: Unesp, Unicamp, PUC-SP; bolsa FAPESP 2025/05982-3).

Executado na infraestrutura do Hub Acadêmico Virtual do LabRI/UNESP, que fornece o
pacote interno `templates` (gravação no banco de dados, paginação e metadados).
"""

import httpx
from bs4 import BeautifulSoup
import os
import sys
from datetime import datetime
from dateutil import parser
import urllib3
import time
import re


DIR_PWD = os.environ["PWD"]
lista_dir_atual = DIR_PWD.split("/")
NOME_PROJETO = lista_dir_atual[lista_dir_atual.index("codigo")+1]
lista_dir_atual_02 = DIR_PWD.split(NOME_PROJETO)
DIR_PROJETO = lista_dir_atual_02[0]+NOME_PROJETO
sys.path.append(DIR_PROJETO)
if NOME_PROJETO == "templates":
    from diretorios.diretorio import diretorios, diretorios_template
else:
    from templates.diretorios.diretorio import diretorios, diretorios_template
print(f'DIR PROJETO: {DIR_PROJETO}')
from templates.acesso_bd.inserir_bd import inserir_bd, inserir_bd_pdf
from templates.acesso_bd.metadados import obter_infos, dict_a_partir_chave
from templates.template_html.html_template import html_consultar_json
from templates.coleta.paginas import acessar_pagina, montar_links_paginacao_01
from templates.obter_locale import data_extenso
from templates.log_txt import log_txt


# --- Importações do Selenium ---
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options


# Suprime o aviso de segurança
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


#--------FUNÇÕES---------------------------------------------------------------------


def acessar_pagina_com_selenium(link):
    """
    Usa o Selenium para carregar uma página, rolar até o final para carregar
    todo o conteúdo dinâmico e então retorna o HTML completo para o BeautifulSoup.
    """
    print(f"Acessando com Selenium: {link}")
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")


    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)

    try:
        driver.get(link)
        time.sleep(5)


        last_height = driver.execute_script("return document.body.scrollHeight")
        while True:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(5)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height


        pagina_html = driver.page_source
        bs = BeautifulSoup(pagina_html, "html.parser")
        return bs
    except Exception as e:
        print(f"Ocorreu um erro com o Selenium ao acessar {link}: {e}")
        return None
    finally:
        driver.quit()


def extrair_infos(links_pagina, dados):
    """
    Extrai informações das notícias com o seletor de parágrafo corrigido.
    """

    pagina = acessar_pagina_com_selenium(links_pagina)

    lista_de_noticias = pagina.find_all("div", attrs={"data-id": True, "data-hook": "item-link-wrapper"})
    print(f"Encontradas {len(lista_de_noticias)} notícias nesta página. Iniciando a coleta...")

#--------COLETA DAS INFORMAÇÕES------------------------------------------------------


    for noticia in lista_de_noticias:
        titulo_tag = noticia.find('h2', class_=re.compile(r"bD0vt9"))
        link_tag = noticia.find('a', class_=re.compile(r"O16KGI"))


        if not link_tag or not link_tag.get('href') or not titulo_tag:
            continue


        titulo = titulo_tag.text.strip()
        link = link_tag.get('href')

        data = "NA"
        horario = "NA"
        data_atualizado = "NA"
        horario_atualizado = "NA"


        paragrafos = []
        sopa_artigo = acessar_pagina(link)[0]


        try:
            tag_paragrafos_container = sopa_artigo.find("div", attrs={"data-id": "content-viewer"})

            if tag_paragrafos_container:
                paragrafos = [p.text.strip() for p in tag_paragrafos_container.find_all("p") if p.text.strip()]


            tag_data_horario = sopa_artigo.find("meta", attrs={"property": "article:published_time"})["content"].strip()
            data_tmp = tag_data_horario.split("T")[0].strip()
            data = f"{data_tmp[-2:]}/{data_tmp[5:7]}/{data_tmp[:4]}"
            horario = tag_data_horario.split("T")[1].strip()


            tag_data_horario_atualizado = sopa_artigo.find("meta", attrs={"property": "article:modified_time"})["content"].strip()
            data_atualizado_tmp = tag_data_horario_atualizado.split("T")[0].strip()
            data_atualizado = f"{data_atualizado_tmp[-2:]}/{data_atualizado_tmp[5:7]}/{data_atualizado_tmp[:4]}"
            horario_atualizado = tag_data_horario_atualizado.split("T")[1].strip()


        except Exception as e:
            print(f"Erro ao buscar detalhes do link {link}: {e}")


        print(f"titulo: {titulo}")
        print(f"Data de Publicação: {data}")
        print(f"Horário de Publicação: {horario}")
        print(f"Data de Modificação: {data_atualizado}")
        print(f"Horário de Modificação: {horario_atualizado}")
        print(f'Link: {link}')
        print("Parágrafos:", paragrafos)

        dados["env_dir_bd"] = dados["sigla"]
        data_arq = f"{data[-4:]}-{data[-7:-5]}" if data else "NA"
        nome_arq_bd = f"{dados['sigla']}-{data_arq}"


        dados["titulo"] = titulo
        dados["link"] = link
        dados["data"] = data
        dados["horario"] = horario
        dados["data_atualizado"] = [data_atualizado]
        dados["horario_atualizado"] = [horario_atualizado]
        dados["paragrafos"] = paragrafos
        dados["nome_arq_bd"] = nome_arq_bd


        inserir_bd(dados)
        print("#" * 80)

def main():


    env_dir_bd = "BD_DE_LATAM_BRA_CONSORCIO_AMAZONIA_LEGAL"
    caminho_arquivo_json = "/home/nepps_victoroliveira/codigo/govlatinamerica/geral/metadados/INFOS_BD_VICTOR.json"
    chaves_desejadas = [
        "page_final",
        "page_inicial",
        "intervalo",
        "url",
        "codigo_bd",
        "sigla",
        "origem",
        "tipo_dado",
        "pais",
        "classificado",
        "dir_bd",
        "dir_base",
    ]
    dados = obter_infos(caminho_arquivo_json, env_dir_bd, chaves_desejadas)
    url = dados["url"]
    page_final = dados["page_final"]
    page_inicio = dados["page_inicial"]
    intervalo = dados["intervalo"]
    dados = dict_a_partir_chave(dados)
    lista_url_paginacao = montar_links_paginacao_01(url, page_final, page_inicio, intervalo)


    for link in lista_url_paginacao:
        extrair_infos(link, dados)
        print(link)


if __name__ == "__main__":
    main()
