# Victor Hugo de Oliveira Colmanetti

Mestrando no Programa de Pós-Graduação em Relações Internacionais San Tiago Dantas (Unesp, Unicamp, PUC-SP), com bolsa FAPESP (processo 25/05982-3). Pesquiso paradiplomacia, atores subnacionais e consórcios públicos interestaduais, e uso Python para coletar notícias de forma automatizada e visualizar dados.

[E-mail](mailto:victor-hugo.oliveira@unesp.br) · [Currículo Lattes](http://lattes.cnpq.br/1467805452193397) · [ORCID](https://orcid.org/0009-0003-3215-838X) · [LinkedIn](https://www.linkedin.com/in/victor-hugo-colmanetti-639469340/) · [Instagram](https://instagram.com/huggolliveira)

## Pesquisa

**A prática das relações internacionais por atores subnacionais: um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central e Consórcio Nordeste**

A dissertação analisa a atuação internacional do Maranhão, estado de recursos financeiros e capacidades técnicas limitados, a partir de sua participação simultânea em três consórcios públicos interestaduais regionais: o Consórcio Nordeste (CNE), o Consórcio Brasil Central (BrC) e o Consórcio Amazônia Legal (CAL). A pesquisa indaga se esses arranjos constituem instrumentos que ampliam a capacidade de ação de um ente assimétrico como o Maranhão e quais são os alcances e os limites desse papel. Sustenta-se a hipótese de que os consórcios, ao viabilizarem a cooperação entre entes subnacionais, contribuem para superar limitações de recursos e de capacidades técnicas e promovem a atuação internacional por meio de estratégias compartilhadas e da repartição de custos, sustentadas por interesses comuns e pela percepção, entre os membros, de sua posição subordinada na federação.

O referencial teórico mobiliza perspectivas do Sul Global, como a Teoria da Dependência, a Teoria da Autonomia, a geografia de Milton Santos e a Perspectiva Decolonial, além da categoria de Unidade Subestatal de Dupla Periferia (Juste, 2017; 2018), que situa o Maranhão simultaneamente na periferia da federação brasileira e na do sistema internacional. Metodologicamente, trata-se de um estudo de caso instrumental (Stake, 2000), que combina revisão bibliográfica e documental e entrevistas semiestruturadas realizadas em Buenos Aires, Jujuy e São Luís, submetidas à análise de conteúdo qualitativa (Schreier, 2014). O acervo documental reúne notícias oficiais do governo do Maranhão e dos consórcios, coletadas de forma automatizada em Python e indexadas no Recoll.

[Página da bolsa na Biblioteca Virtual da FAPESP](https://bv.fapesp.br/pt/bolsas/231258/a-pratica-das-relacoes-internacionais-por-atores-subnacionais-um-estudo-da-atuacao-do-maranhao-no-co/)

## Sobre este repositório

Este repositório público reúne o material computacional da dissertação, para que qualquer pessoa possa conferir, reproduzir e reaproveitar o trabalho.

- **[`coleta/`](coleta)**: os scripts em Python que coletam as notícias das centrais de notícias do Governo do Maranhão e dos três consórcios, desenvolvidos e executados no VS Code do Hub Acadêmico Virtual do LabRI/UNESP, e as bases de notícias formadas por essas coletas.
- **`graficos/`**: os scripts em Python que geram os gráficos da dissertação, desenvolvidos e executados no Google Colaboratory (Google Colab), e as imagens dos gráficos e figuras. A dissertação está em andamento, e esta pasta será publicada conforme os gráficos forem produzidos.

```
coleta/
├── scripts das coletas/   scripts da coleta das notícias (Governo do Maranhão e consórcios)
└── dados coletados/       bases de notícias formadas pelas coletas
graficos/
├── scripts/               um script .py por gráfico
└── figuras/               imagens dos gráficos e figuras
```

> [!IMPORTANT]
> **Por que coletar e guardar essas notícias?**
>
> As centrais de notícias oficiais não são arquivos permanentes. Em abril de 2026, a Central de Notícias do Governo do Maranhão mudou de formato e de hospedagem, o que alterou os endereços e a forma de acesso às notícias já publicadas. Além disso, o art. 73, VI, "b", da Lei nº 9.504/1997 (Lei das Eleições) proíbe a publicidade institucional nos três meses que antecedem as eleições, e a jurisprudência do TSE considera ilícita até a simples permanência, em sites oficiais, de conteúdos publicados antes desse período. Por isso, os portais de governos estaduais costumam retirar suas notícias do ar em anos eleitorais.
>
> A coleta automatizada, portanto, vai além da sistematização das informações: ela forma o acervo documental da pesquisa, que preserva os documentos e facilita sua busca e recuperação por palavras-chave e expressões ao longo da análise.

### Base de dados da dissertação

A base com os dados sistematizados pela dissertação e utilizados na construção dos gráficos e figuras será disponibilizada no Repositório Institucional da Unesp, em acesso aberto: *[link em breve]*.

### Como reproduzir um gráfico

Quando os scripts dos gráficos forem publicados:

```bash
git clone https://github.com/victorhugocolmanetti/victorhugocolmanetti.git
cd victorhugocolmanetti
pip install -r requirements.txt
python graficos/scripts/nome_do_grafico.py
```

### Como citar este repositório

> COLMANETTI, Victor Hugo de Oliveira. **Códigos de coleta de notícias e gráficos da pesquisa sobre a atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central e Consórcio Nordeste**. GitHub, 2027. Disponível em: https://github.com/victorhugocolmanetti/victorhugocolmanetti. Acesso em: [dia mês ano].

Os scripts estão sob a licença [MIT](LICENSE).
