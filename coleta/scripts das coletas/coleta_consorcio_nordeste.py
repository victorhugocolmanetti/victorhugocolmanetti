"""
Coleta automatizada da Central de Notícias do Consórcio Nordeste (CNE)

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
#from templates.template_html.html_template import html_consultar_json
from templates.coleta.paginas import acessar_pagina, montar_links_paginacao_01
from templates.obter_locale import data_extenso
from templates.log_txt import log_txt


#------FUNÇÕES-----------------------------------------------------------------------


def extrair_infos(link, dados):
    """
    Extrai informações relevantes, como título, data, categoria e parágrafos, de uma lista de páginas web.
    """
    pagina = acessar_pagina(link)[0]
    if not pagina:
        mensagem="pagina inexistente"
        return mensagem


    container_noticias = pagina.find("div", class_="box-interna")
    if not container_noticias:
        mensagem=f"Container de notícias ('div.elementor-posts-container') não encontrado em {link}"
        return mensagem

    lista_de_noticias = container_noticias.find_all("div", attrs={"class": "col-md-3 mb-5"})
    print(f"Encontradas {len(lista_de_noticias)} notícias nesta página. Iniciando a coleta...")


#-----COLETA DAS INFORMAÇÕES---------------------------------------------------------


    for noticia in lista_de_noticias:
        item_noticia = noticia.find('a', class_='item')
        if not item_noticia:
            continue


        h4_tags = item_noticia.find_all('h4')
        titulo = h4_tags[1].text.strip() if len(h4_tags) > 1 else "NA"
        print(f"titulo: {titulo}")


        data_tag = item_noticia.find('h4', class_='mb-1')
        data = data_tag.text.strip() if data_tag else "NA"
        print(f"data: {data}")

        link = item_noticia.get('href')
        if not link:
            print("Link não encontrado, pulando para próxima notícia.")
            continue
        print(f'Link: {link}')


        paragrafos = []
        pagina_paragrafos = acessar_pagina(link)[0]
        if pagina_paragrafos:
            # Busca o container de conteúdo principal da notícia
            tag_paragrafos_container = pagina_paragrafos.find("div", class_="conteudo")

            if tag_paragrafos_container:
                # Pega todos os parágrafos dentro do container
                paragrafos_brutos = [p.text.strip() for p in tag_paragrafos_container.find_all("p") if p.text.strip()]

                # Filtra para remover a linha que contém apenas a data
                date_pattern = re.compile(r'^\d{2}/\d{2}/\d{4}$')
                paragrafos = [p for p in paragrafos_brutos if not date_pattern.match(p)]


                print(f'paragrafos: {paragrafos}')
            else:
                print("Container de parágrafos ('div.conteudo') não encontrado na página do link.")
        else:
            print("ERRO NA COLETA DOS PARAGRAFOS")


        print("#" * 80)


        # Insere as informações no banco de dados usando a função 'inserir_bd()'


        dados["env_dir_bd"] = dados["sigla"]
        data_arq = f"-{data[-4:]}-{data[-7:-5]}" if data else "NA"
        nome_arq_bd = f"{dados['sigla']}-{data_arq}"


        dados["titulo"] = titulo
        dados["link"] = link
        dados["data"] = data
        dados["paragrafos"] = paragrafos
        dados["nome_arq_bd"] = nome_arq_bd


        inserir_bd(dados)


# Função principal que inicia a execução do script
def main():
    env_dir_bd = "BD_DE_LATAM_BRA_CONSORCIO_NORDESTE"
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
