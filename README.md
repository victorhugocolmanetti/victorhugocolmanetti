<h1 align="center">Olá, eu sou o Victor Hugo 👋</h1>
<p align="center">
  Mestrando em Relações Internacionais · Bolsista FAPESP · Paradiplomacia & dados
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FAPESP-25%2F05982--3-0B5394?style=for-the-badge" />
</p>

---

### 🧑‍🎓 Sobre mim

| | |
|---|---|
| 🎓 **Formação** | Mestrando em Relações Internacionais |
| 🏛️ **Programa** | Programa de Pós-Graduação em Relações Internacionais San Tiago Dantas (Unesp, Unicamp, PUC-SP) |
| 💰 **Financiamento** | FAPESP — Mestrado (processo 25/05982-3) |
| 🌎 **Interesses** | Paradiplomacia · Atores subnacionais · Consórcios públicos interestaduais |
| 🛠️ **Ferramentas** | Python · Coleta automatizada de notícias · Visualização de dados |

### 🔬 Pesquisa

**A prática das relações internacionais por atores subnacionais: um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central e Consórcio Nordeste**

A dissertação analisa a atuação internacional do Maranhão, estado de recursos financeiros e capacidades técnicas limitados, a partir de sua participação simultânea em três consórcios públicos interestaduais regionais: o Consórcio Nordeste (CNE), o Consórcio Brasil Central (BrC) e o Consórcio Amazônia Legal (CAL). A pesquisa indaga se esses arranjos constituem instrumentos que ampliam a capacidade de ação de um ente assimétrico como o Maranhão e quais são os alcances e os limites desse papel. Sustenta-se a hipótese de que os consórcios, ao viabilizarem a cooperação entre entes subnacionais, contribuem para superar limitações de recursos e de capacidades técnicas e promovem a atuação internacional por meio de estratégias compartilhadas e da repartição de custos, sustentadas por interesses comuns e pela percepção, entre os membros, de sua posição subordinada na federação.

O referencial teórico mobiliza perspectivas do Sul Global, como a Teoria da Dependência, a Teoria da Autonomia, a geografia de Milton Santos e a Perspectiva Decolonial, além da categoria de Unidade Subestatal de Dupla Periferia (Juste, 2017; 2018), que situa o Maranhão simultaneamente na periferia da federação brasileira e na do sistema internacional. Metodologicamente, trata-se de um estudo de caso instrumental (Stake, 2000), que combina revisão bibliográfica e documental e entrevistas semiestruturadas realizadas em Buenos Aires, Jujuy e São Luís, submetidas à análise de conteúdo qualitativa (Schreier, 2014). O acervo documental reúne notícias oficiais do governo do Maranhão e dos consórcios, coletadas de forma automatizada em Python e indexadas no Recoll.

🔗 [Página da bolsa na Biblioteca Virtual da FAPESP](https://bv.fapesp.br/pt/bolsas/231258/a-pratica-das-relacoes-internacionais-por-atores-subnacionais-um-estudo-da-atuacao-do-maranhao-no-co/)

### 📊 Sobre este repositório

Este repositório público reúne o material computacional da dissertação, para que qualquer pessoa possa conferir, reproduzir e reaproveitar o trabalho:

- 🗞️ **Coleta automatizada:** scripts em Python, desenvolvidos e executados no VS Code do Hub Acadêmico Virtual do LabRI/UNESP, que coletam as notícias das centrais de notícias do Governo do Maranhão e dos três consórcios (Nordeste, Brasil Central e Amazônia Legal) e as edições do Diário Oficial do Estado do Maranhão, além das bases de notícias formadas por essas coletas ([`coleta/`](coleta));
- 📊 **Gráficos:** os scripts em Python, desenvolvidos e executados na plataforma Google Colaboratory (Google Colab), que geram cada gráfico da dissertação, e as imagens dos gráficos e figuras, prontas para consulta.

> [!IMPORTANT]
> 📌 **Por que coletar e guardar essas notícias?**
>
> As centrais de notícias oficiais não são arquivos permanentes. Em abril de 2026, a Central de Notícias do Governo do Maranhão mudou de formato e de hospedagem, o que alterou os endereços e a forma de acesso às notícias já publicadas. Além disso, o art. 73, VI, "b", da Lei nº 9.504/1997 (Lei das Eleições) proíbe a publicidade institucional nos três meses que antecedem as eleições, e a jurisprudência do TSE considera ilícita até a simples permanência, em sites oficiais, de conteúdos publicados antes desse período. Por isso, os portais de governos estaduais costumam retirar suas notícias do ar em anos eleitorais.
>
> A coleta automatizada, portanto, vai além da sistematização das informações: ela forma o acervo documental da pesquisa, que preserva os documentos e facilita sua busca e recuperação por palavras-chave e expressões ao longo da análise.

> 🚧 A dissertação ainda está em andamento. Os scripts dos gráficos e as figuras serão publicados aqui conforme forem produzidos.

```
📁 coleta/                → coletas das centrais de notícias e do Diário Oficial
   ├── 📁 scripts das coletas/   → scripts em Python da coleta das notícias (Governo do Maranhão e consórcios)
   ├── 📁 diario oficial acoes internacionais/ → coleta, raspagem e filtragem de ações internacionais no Diário Oficial do Maranhão
   └── 📁 dados coletados/       → bases de notícias formadas pelas coletas
📁 graficos/              → scripts e gráficos da dissertação
   ├── 📁 scripts/               → um script .py por gráfico
   └── 📁 figuras/               → imagens dos gráficos e figuras gerados pelos scripts
```

**Base de dados da dissertação**

📚 A base com os dados sistematizados pela dissertação e utilizados na construção dos gráficos e figuras será disponibilizada no Repositório Institucional da Unesp, em acesso aberto: *[link em breve]*.

**Como reproduzir um gráfico**

```bash
git clone https://github.com/victorhugocolmanetti/victorhugocolmanetti.git
cd victorhugocolmanetti
pip install -r requirements.txt
python graficos/scripts/nome_do_grafico.py
```

**Como citar este repositório**

Se você usar os códigos ou os gráficos deste repositório, cite:

> COLMANETTI, Victor Hugo de Oliveira. **Códigos de coleta de notícias e gráficos da pesquisa sobre a atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central e Consórcio Nordeste**. GitHub, 2027. Disponível em: https://github.com/victorhugocolmanetti/victorhugocolmanetti. Acesso em: [dia mês ano].

Os scripts estão sob a licença [MIT](LICENSE).

### 📫 Contato

<p align="left">
  <a href="mailto:victor-hugo.oliveira@unesp.br"><img src="https://img.shields.io/badge/E--mail-333333?style=for-the-badge&logo=gmail&logoColor=white" /></a>
  <a href="https://instagram.com/huggolliveira" target="_blank"><img src="https://img.shields.io/badge/Instagram-E4405F?style=for-the-badge&logo=instagram&logoColor=white" /></a>
  <a href="https://www.linkedin.com/in/victor-hugo-colmanetti-639469340/" target="_blank"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" /></a>
  <a href="http://lattes.cnpq.br/1467805452193397" target="_blank"><img src="https://img.shields.io/badge/Curr%C3%ADculo_Lattes-1B5E20?style=for-the-badge" /></a>
  <a href="https://orcid.org/0009-0003-3215-838X" target="_blank"><img src="https://img.shields.io/badge/ORCID-A6CE39?style=for-the-badge&logo=orcid&logoColor=white" /></a>
</p>
