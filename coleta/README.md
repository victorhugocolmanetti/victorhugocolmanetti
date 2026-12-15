# 🗞️ Coleta automatizada de notícias e do Diário Oficial

Esta pasta reúne os scripts em Python usados para coletar as notícias oficiais do **Governo do Maranhão** e dos três consórcios públicos interestaduais regionais de que o estado participa: o **Consórcio Amazônia Legal (CAL)**, o **Consórcio Brasil Central (BrC)** e o **Consórcio Nordeste (CNE)**, além dos scripts de coleta, raspagem e filtragem de ações internacionais no **Diário Oficial do Estado do Maranhão** (cadernos Executivo, Suplemento Executivo e Extra Executivo). Também reúne as bases de notícias formadas por essas coletas, que compõem o acervo documental da dissertação.

> [!IMPORTANT]
> 📌 **Por que coletar e guardar essas notícias?**
>
> As centrais de notícias oficiais não são arquivos permanentes. Em abril de 2026, a Central de Notícias do Governo do Maranhão mudou de formato e de hospedagem, o que alterou os endereços e a forma de acesso às notícias já publicadas. Além disso, o art. 73, VI, "b", da Lei nº 9.504/1997 (Lei das Eleições) proíbe a publicidade institucional nos três meses que antecedem as eleições, e a jurisprudência do TSE considera ilícita até a simples permanência, em sites oficiais, de conteúdos publicados antes desse período. Por isso, os portais de governos estaduais costumam retirar suas notícias do ar em anos eleitorais.
>
> A coleta automatizada, portanto, vai além da sistematização das informações: ela forma o acervo documental da pesquisa, que preserva os documentos e facilita sua busca e recuperação por palavras-chave e expressões ao longo da análise.

## 📁 Organização

```
coleta/
├── scripts das coletas/
│   ├── coleta_maranhao_v1_portal_antigo.py
│   ├── coleta_maranhao_v2_portal_novo.py
│   ├── coleta_consorcio_amazonia_legal.py
│   ├── coleta_consorcio_brasil_central.py
│   └── coleta_consorcio_nordeste.py
├── diario oficial acoes internacionais/
│   ├── etapa1_coleta_diario_oficial.py
│   ├── etapa2_extracao_texto.py
│   └── etapa3_filtragem_acoes_internacionais.py
└── dados coletados/
    ├── noticias_maranhao_2022_2026.xlsx
    ├── noticias_CAL.xlsx
    ├── noticias_BrC.xlsx
    └── noticias_CNE.xlsx
```

## 🐍 Scripts das coletas

| Script | Fonte | O que faz | Download |
|---|---|---|---|
| `coleta_maranhao_v1_portal_antigo.py` | Central de Notícias do Governo do Maranhão (portal antigo, até abril de 2026) | Percorre as páginas de listagem do portal e coleta título, data, horário, categorias, link e parágrafos de cada notícia | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/scripts%20das%20coletas/coleta_maranhao_v1_portal_antigo.py) |
| `coleta_maranhao_v2_portal_novo.py` | Central de Notícias do Governo do Maranhão (portal novo, desde abril de 2026) | Lê a API pública do portal novo e acrescenta à base apenas as notícias que ainda não estão nela | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/scripts%20das%20coletas/coleta_maranhao_v2_portal_novo.py) |
| `coleta_consorcio_amazonia_legal.py` | Notícias do Consórcio Amazônia Legal | Carrega as páginas com Selenium (o site monta a listagem dinamicamente) e coleta título, datas de publicação e de modificação, link e parágrafos | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/scripts%20das%20coletas/coleta_consorcio_amazonia_legal.py) |
| `coleta_consorcio_brasil_central.py` | Notícias do Consórcio Brasil Central | Coleta título, data, horário, link e parágrafos de cada notícia | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/scripts%20das%20coletas/coleta_consorcio_brasil_central.py) |
| `coleta_consorcio_nordeste.py` | Notícias do Consórcio Nordeste | Coleta título, data, link e parágrafos de cada notícia | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/scripts%20das%20coletas/coleta_consorcio_nordeste.py) |

O botão **⬇️ Baixar** abre o código do script como texto puro no navegador; para salvá-lo, use Ctrl+S (ou Cmd+S no Mac) e mantenha a extensão `.py`.

**Como as duas versões do Maranhão se somam.** A versão 1 formou a base com as notícias do portal antigo. Quando a Central de Notícias mudou de formato e de hospedagem, em abril de 2026, a versão 2 passou a cobrir o portal novo: ela lê a base já formada e acrescenta somente as notícias ausentes, comparando o endereço e o título de cada uma, sem repetir o que a versão 1 coletou.

**Ambiente de execução.** As coletas de notícias foram desenvolvidas e executadas no VS Code, na infraestrutura computacional do Hub Acadêmico Virtual do Laboratório de Relações Internacionais da Unesp (LabRI/UNESP). Os scripts da versão 1 do Maranhão e dos três consórcios usam o pacote interno `templates` do laboratório, responsável pela gravação no banco de dados, pela paginação e pelos metadados de cada fonte, que não está incluído neste repositório. O script da versão 2 do Maranhão é independente e roda em qualquer computador:

```bash
pip install requests pandas beautifulsoup4 openpyxl
python coleta_maranhao_v2_portal_novo.py noticias_maranhao_2022_2026.xlsx
```

Sobre o acervo coletado, aplicou-se o [Recoll](https://www.recoll.org/), software livre de busca em texto integral (*full-text search*), que indexa os documentos e permite recuperá-los por palavras-chave e expressões ao longo da análise.

## 📜 Diário Oficial: ações internacionais

A subpasta `diario oficial acoes internacionais/` reúne os scripts de coleta, raspagem e filtragem de ações internacionais no Diário Oficial do Estado do Maranhão (DOEMA), nos cadernos Executivo, Suplemento Executivo e Extra Executivo. O trabalho foi feito em três etapas, cada uma com seu script:

| Etapa | Script | O que faz | Download |
|---|---|---|---|
| 1. Coleta | `etapa1_coleta_diario_oficial.py` | Consulta o acervo do Diário Oficial mês a mês, monta um índice das edições (`indice.csv`) e baixa o PDF completo de cada uma, conferindo se o arquivo veio inteiro | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/diario%20oficial%20acoes%20internacionais/etapa1_coleta_diario_oficial.py) |
| 2. Extração do texto | `etapa2_extracao_texto.py` | Transforma cada PDF em um arquivo de texto (.txt), com a marcação das páginas, e mede quantas vezes termos ligados à atuação internacional aparecem em cada edição, como prévia para a filtragem | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/diario%20oficial%20acoes%20internacionais/etapa2_extracao_texto.py) |
| 3. Filtragem | `etapa3_filtragem_acoes_internacionais.py` | Extrai o texto na ordem de leitura das colunas, separa cada edição em atos (portarias, decretos, extratos etc.) e pontua os atos de dimensão internacional (missões e viagens oficiais, acordos e memorandos, cooperação, financiamento externo, organismos internacionais, entre outros), gerando planilhas de candidatos por prioridade | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/diario%20oficial%20acoes%20internacionais/etapa3_filtragem_acoes_internacionais.py) |

Os três scripts rodam em qualquer computador. As etapas 2 e 3 usam o programa `pdftotext`, do pacote Poppler:

```bash
pip install requests
sudo apt install poppler-utils          # no Linux; instala o pdftotext

python etapa1_coleta_diario_oficial.py --teste           # lista um mês e baixa 3 PDFs
python etapa1_coleta_diario_oficial.py                   # baixa todas as edições desde 2014
python etapa2_extracao_texto.py                          # extrai o texto dos PDFs
python etapa3_filtragem_acoes_internacionais.py --teste  # filtra só 2017, 2020 e 2025
python etapa3_filtragem_acoes_internacionais.py          # filtra todas as edições
```

Os scripts podem ser interrompidos (Ctrl+C) e executados de novo: o que já foi baixado ou extraído é aproveitado.

## 📊 Dados coletados

| Arquivo | Fonte | Download |
|---|---|---|
| `noticias_maranhao_2022_2026.xlsx` | Central de Notícias do Governo do Maranhão (2022 a 2026) | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/dados%20coletados/noticias_maranhao_2022_2026.xlsx) |
| `noticias_CAL.xlsx` | Notícias do Consórcio Amazônia Legal | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/dados%20coletados/noticias_CAL.xlsx) |
| `noticias_BrC.xlsx` | Notícias do Consórcio Brasil Central | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/dados%20coletados/noticias_BrC.xlsx) |
| `noticias_CNE.xlsx` | Notícias do Consórcio Nordeste | [⬇️ Baixar](https://github.com/victorhugocolmanetti/victorhugocolmanetti/raw/main/coleta/dados%20coletados/noticias_CNE.xlsx) |

Para baixar, clique em **⬇️ Baixar** na tabela acima. Também é possível abrir a pasta [`dados coletados`](dados%20coletados), clicar no arquivo e usar o botão de download (ícone ⬇️, "Download raw file") no canto superior direito. Os arquivos estão no formato Excel (.xlsx).

As notícias são conteúdo público, publicado pelos próprios governos e consórcios em seus portais oficiais. O link original de cada notícia está registrado nas planilhas.

As edições do Diário Oficial do Estado do Maranhão não estão disponibilizadas aqui, pois somam mais de 4.000 arquivos em PDF. Elas podem ser obtidas com o script `etapa1_coleta_diario_oficial.py`, na subpasta `diario oficial acoes internacionais/`, que reproduz a coleta e organiza os arquivos em pastas por ano e mês.
