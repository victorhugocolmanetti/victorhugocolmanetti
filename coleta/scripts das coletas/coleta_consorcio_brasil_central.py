"""
Coleta automatizada da Central de Notícias do Consórcio Brasil Central (BrC)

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


#---------FUNÇÕES--------------------------------------------------------------------


def extrair_infos(link, dados):
    """
    Extrai informações relevantes, como título, data, link e parágrafos, de uma lista de páginas web.
    """
    pagina = acessar_pagina(link)[0]
    if not pagina:
        mensagem="pagina inexistente"
        return mensagem

    container_noticias = pagina.find("div", class_="elementor-posts-container")
    if not container_noticias:
        mensagem=f"Container de notícias ('div.elementor-posts-container') não encontrado em {link}"
        return mensagem

    lista_de_noticias = container_noticias.find_all("article", class_="elementor-post")
    print(f"Encontradas {len(lista_de_noticias)} notícias nesta página. Iniciando a coleta...")


#--------COLETA DAS INFORMAÇÕES------------------------------------------------------


    for noticia in lista_de_noticias:
        h3_title = noticia.find('h3', class_='elementor-post__title')
        if not h3_title:
            continue


        link_tag = h3_title.find('a')
        if not link_tag or not link_tag.get('href'):
            print("Link ou tag do título não encontrado, pulando para próxima notícia.")
            continue


        titulo = link_tag.text.strip()
        link = link_tag.get('href')


        # Coleta a data da página de listagem
        data_tag_lista = noticia.find('span', class_='elementor-post-date')
        data_original = data_tag_lista.text.strip() if data_tag_lista else "NA"


        # Inicializa variáveis
        paragrafos = []
        horario = "NA"


        # Acessa a página do artigo para coletar o horário e os parágrafos
        pagina_paragrafos = acessar_pagina(link)[0]
        if pagina_paragrafos:

            horario_tag = pagina_paragrafos.find('span', class_='elementor-post-info__item--type-time')
            if horario_tag:
                horario_bruto = horario_tag.text.strip()
                try:
                    # Converte o formato "h:mm am/pm" para "HH:MM" (24 horas)
                    in_time = time.strptime(horario_bruto, "%I:%M %p")
                    horario = time.strftime("%H:%M", in_time)
                except ValueError:
                    print(f"Formato de horário inesperado: '{horario_bruto}'. Mantendo original.")
                    horario = horario_bruto

            # Coleta dos parágrafos
            tag_paragrafos_container = pagina_paragrafos.find("div", class_=re.compile(r"elementor-post__content|elementor-widget-theme-post-content|conteudo"))
            if tag_paragrafos_container:
                paragrafos_brutos = [p.text.strip() for p in tag_paragrafos_container.find_all("p") if p.text.strip()]
                date_pattern = re.compile(r'^\d{1,2} de [a-zA-Z]+ de \d{4}$')
                paragrafos = [p for p in paragrafos_brutos if not date_pattern.match(p)]
            else:
                print(f"Container de parágrafos não encontrado na página do link: {link}")
        else:
            print(f"ERRO AO ACESSAR A PÁGINA DO ARTIGO: {link}")


        # Formatação da data para dd/mm/aaaa
        data = "Data não encontrada"
        ano_mes = ""
        if data_original != "NA":
            meses = {'janeiro': '01', 'fevereiro': '02', 'março': '03', 'abril': '04', 'maio': '05', 'junho': '06',
                        'julho': '07', 'agosto': '08', 'setembro': '09', 'outubro': '10', 'novembro': '11', 'dezembro': '12'}
            partes_data = data_original.split()
            if len(partes_data) == 5:
                try:
                    dia, _, mes_nome, _, ano = partes_data
                    mes_num = meses.get(mes_nome.lower())
                    if mes_num:
                        data = f"{dia.zfill(2)}/{mes_num}/{ano}"
                        ano_mes = f"-{ano}-{mes_num}"
                    else: data = data_original
                except ValueError: data = data_original
            else: data = data_original


        print(f"titulo: {titulo}")
        print(f"data: {data}")
        print(f"horario: {horario}")
        print(f'Link: {link}')
        print(f'paragrafos: {paragrafos}')
        print("#" * 80)


        # Insere as informações no banco de dados usando a função 'inserir_bd()'


        dados["env_dir_bd"] = dados["sigla"]
        data_arq = f"-{data[-4:]}-{data[-7:-5]}" if data else "NA"
        nome_arq_bd = f"{dados['sigla']}-{data_arq}"


        dados["titulo"] = titulo
        dados["link"] = link
        dados["data"] = data
        dados["horario"] = horario
        dados["paragrafos"] = paragrafos
        dados["nome_arq_bd"] = nome_arq_bd


        inserir_bd(dados)


# Função principal que inicia a execução do script
def main():
    env_dir_bd = "BD_DE_LATAM_BRA_CONSORCIO_BRASIL_CENTRAL"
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
