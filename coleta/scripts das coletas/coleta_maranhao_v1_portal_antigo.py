"""
Coleta automatizada da Central de Notícias do Governo do Maranhão (versão 1, portal antigo)

Autor: Victor Hugo de Oliveira Colmanetti
Parte da dissertação "A prática das relações internacionais por atores subnacionais:
um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central
e Consórcio Nordeste" (PPG-RI San Tiago Dantas: Unesp, Unicamp, PUC-SP; bolsa FAPESP 2025/05982-3).

Executado na infraestrutura do Hub Acadêmico Virtual do LabRI/UNESP, que fornece o
pacote interno `templates` (gravação no banco de dados, paginação e metadados).
"""

import os
import sys
import re


"""
Define os diretórios do projeto e importa os módulos necessários. Dependendo do nome do projeto, ele importa o módulo `diretorios.diretorio` de diferentes locais.
"""


DIR_PWD = os.environ["PWD"]
lista_dir_atual = DIR_PWD.split("/")
NOME_PROJETO = lista_dir_atual[lista_dir_atual.index("codigo") + 1]
lista_dir_atual_02 = DIR_PWD.split(NOME_PROJETO)
DIR_PROJETO = lista_dir_atual_02[0] + NOME_PROJETO
sys.path.append(DIR_PROJETO)
if NOME_PROJETO == "templates":
    from diretorios.diretorio import diretorios, diretorios_template
else:
    from templates.diretorios.diretorio import diretorios, diretorios_template
print(f'DIR PROJETO: {DIR_PROJETO}')
from templates.acesso_bd.inserir_bd import inserir_bd
from templates.template_html.html_template import html_consultar_json
from templates.obter_locale import data_extenso


import requests
from bs4 import BeautifulSoup


#------------FUNÇÕES-----------------------------------------------------------------


# Função para acessar as páginas da internet
def acessar_pagina(link):
    """
    Acessa uma página da web usando a biblioteca 'requests' e retorna um objeto BeautifulSoup.
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
    }
    try:
        pagina = requests.get(link, headers=headers, timeout=5000)  # Define um tempo limite para a requisição
        bs = BeautifulSoup(pagina.text, "html.parser")
        return bs
    except:
        print(f"Erro ao acessar {link}. Tentando novamente...")
        return acessar_pagina(link)


# Função para extrair as informações das páginas
def extrair_infos(lista_links):
    """
    Extrai informações relevantes, como título, data, categoria e parágrafos, de uma lista de páginas web.
    """
    for links_pagina in lista_links:
        print(links_pagina)
        pagina = acessar_pagina(links_pagina)
        lista_de_noticias = pagina.find("section", attrs={"class": "h-feed__list h-feed__list--news"}).find_all("article",
                                                                                                               attrs={
                                                                                                                   "class": "h-feed__h-entry h-entry"})
        for noticia in lista_de_noticias:

# COLETA DAS INFORMAÇÕES DO JORNAL --------------------------------------------------


            titulo = noticia.h3.text.strip()
            print(f"titulo: {titulo}")


            tag_data = noticia.time["datetime"]
            lista_data = tag_data.split("T")[0].split("-")
            data = f'{lista_data[-1]}/{lista_data[1]}/{lista_data[0]}'
            print(f"data: {data}")


            horario = tag_data.split("T")[1]
            print(f"horario: {horario}")

            categorias = []
            categoria_list = noticia.find("ul", attrs={"class": "h-entry__p-category-list"})
            if categoria_list:
                categorias = [li.text.strip() for li in
                              categoria_list.find_all("li", attrs={"class": "h-entry__p-category-item"})]
            print(f"categorias: {categorias}")

            link_relativo = noticia.a["href"][7:]
            print(f'Link relativo: {link_relativo}')
            link = "https://www.ma.gov.br/" + link_relativo
            print(f'Link: {link}')


            pagina_paragrafos = acessar_pagina(link)
            if pagina_paragrafos is not None:
                tag_paragrafos = pagina_paragrafos.find("section", attrs={"class": "h-entry__e-content e-content"})
                if tag_paragrafos is not None:
                    tags_sem_ref = pagina_paragrafos.find_all(
                        lambda tag: tag.name != 'p' or 'ref' not in tag.get('class', []))
                    paragrafos = [paragrafo.text.strip() for paragrafo in tag_paragrafos.find_all("p")]
                    print(f'paragrafos: {paragrafos}')
            else:
                print("ERRO NA COLETA DOS PARAGRAFOS")


            # Define informações adicionais para o banco de dados
            tipo_dado = "Aberto"
            pais = "Brasil"
            origem = "Governo Estadual do Maranhão"
            sigla = "GOVMA"
            classificado = ["noticia"]
            codigo_bd = "bd/003/001/001/002/001"
            env_dir_bd = "BD_GOV_BR_MARANHAO_NOTICIAS"
            ano_mes = f"-{data[-4:]}-{data[-7:-5]}"
            nome_bd_json = env_dir_bd + ano_mes


            # Insere as informações no banco de dados usando a função 'inserir_bd()'
            inserir_bd(
                titulo=titulo,
                data=data,
                horario=horario,
                link=link,
                categoria=categorias,
                tipo_dado=tipo_dado,
                pais=pais,
                origem=origem,
                paragrafos=paragrafos,
                sigla=sigla,
                classificado=classificado,
                codigo_bd=codigo_bd,
                env_dir_bd=env_dir_bd,
                nome_bd_json=nome_bd_json,
            )


            print("#" * 80)
            print(f"Número de página: {links_pagina}")


# Função para percorrer as páginas de notícias
def percorrer_paginas(url_base):
    """
    Gera uma lista de URLs completas para as páginas a serem raspadas,
    incrementando o número da página na URL base.
    """
    # são 921 paginas, sendo 10 notícias por pagina
    lista_de_links = []
    # começa em 9470
    contador = 900
    while contador >= 0:
        link = url_base + str(contador)
        contador = contador - 10
        lista_de_links.append(link)
    return lista_de_links


# Função principal que inicia a execução do script
def main():
    """
    Função principal que inicia a execução do script. Define a URL base, chama a função `percorrer_paginas()` para gerar a lista de links e, em seguida, chama a função `extrair_infos()` para extrair informações de cada página.
    """
    url_base = "https://www.ma.gov.br/noticias/P"
    lista_links = percorrer_paginas(url_base)
    extrair_infos(lista_links)


# Ponto de entrada do script
"""
Verifica se o script está sendo executado como principal (`__name__ == "__main__"`)
e, em caso afirmativo, chama a função `main()`.
"""
if __name__ == "__main__":
    main()
