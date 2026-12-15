#!/usr/bin/env python3
"""Etapa 3: separa os atos do Diário Oficial e filtra os de dimensão internacional.

Autor: Victor Hugo de Oliveira Colmanetti
Parte da dissertação "A prática das relações internacionais por atores subnacionais:
um estudo da atuação do Maranhão no Consórcio Amazônia Legal, Consórcio Brasil Central
e Consórcio Nordeste" (PPG-RI San Tiago Dantas: Unesp, Unicamp, PUC-SP; bolsa FAPESP 2025/05982-3).

Uso:
    python3 etapa3_filtragem_acoes_internacionais.py --teste      # só 2017, 2020 e 2025
    python3 etapa3_filtragem_acoes_internacionais.py              # 2014 a 2026

Lê     Downloads/diario_oficial_ma/            (não altera os PDFs)
Cria   Downloads/diario_oficial_ma_texto_v2/   texto na ordem de leitura correta
       Downloads/paradiplomacia_etapa2/        planilhas e candidatos.zip

Pode interromper (Ctrl+C) e rodar de novo: o texto já extraído é aproveitado.
"""
import argparse
import bisect
import csv
import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

NOME = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_(.+)_([A-Za-z0-9-]+)$")
SEPARA = re.compile(r"^=== PÁGINA (\d+) ===\n", re.M)
SEM_ACENTO = str.maketrans("áàâãäéèêëíìîïóòôõöúùûüçñÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇÑ",
                           "aaaaaeeeeiiiiooooouuuucnAAAAAEEEEIIIIOOOOOUUUUCN")

# ---------------------------------------------------------------- lugares
# Só com inicial maiúscula: em CAIXA ALTA costumam ser sobrenomes (LISBOA, FRANÇA).
LUGARES = """Alemanha|África do Sul|Angola|Arábia Saudita|Argentina|Austrália|Áustria|Azerbaijão
Bélgica|Bolívia|Bulgária|Cabo Verde|Canadá|Catar|Qatar|Chile|China|Cingapura|Singapura|Colômbia
Coreia do Sul|Coréia do Sul|Costa Rica|Cuba|Dinamarca|Egito|El Salvador|Emirados Árabes|Equador|Escócia
Espanha|Estados Unidos|EUA|Etiópia|Finlândia|França|Gana|Grécia|Guatemala|Guiana Francesa|Guiné[- ]Bissau
Holanda|Países Baixos|Hungria|Índia|Indonésia|Inglaterra|Irã|Irlanda|Israel|Itália|Jamaica|Japão|Líbano
Luxemburgo|Malásia|Marrocos|México|Moçambique|Nigéria|Noruega|Nova Zelândia|Panamá|Paraguai|Peru|Polônia
Portugal|Quênia|Reino Unido|República Dominicana|República Tcheca|Romênia|Rússia|São Tomé e Príncipe
Senegal|Suécia|Suíça|Suriname|Tailândia|Tunísia|Turquia|Ucrânia|Uruguai|Venezuela|Vietnã
Abu Dhabi|Amsterd[ãa]|Assunção/|Baku|Barcelona|Beijing|Pequim|Berlim|Bogotá|Boston|Bruxelas|Buenos Aires
Cannes|Cidade do México|Coimbra|Copenhague|Dubai|Estocolmo|Florença|Frankfurt|Fujian|Genebra|Glasgow
Guangzhou|Hamburgo|Hannover|Havana|Harvard|Houston|Hubei|Lisboa|Londres|Macau|Madri|Madrid|Maputo|Miami
Milão|Montevid[ée]u|Montreal|Munique|Nova York|New York|New Haven|Orlando|Paris|Pequim|Praga|Rot?terdã|Roterdam
Santo Domingo|Sevilha|Shanghai|Xangai|Sharm El|Shenzhen|Tóquio|Toronto|Turim|Valência|Viena|Washington|Wuhan|Zurique"""
LUGAR = re.compile(
    r"(?<!Rua )(?<!Rua da )(?<!Av\. )(?<!Avenida )(?<![A-Za-zÀ-ÿ])(?:"
    + "|".join(re.sub(r"\n", "|", LUGARES).split("|")) + r"|CHINA|ALEMANHA|ESTADOS UNIDOS|ITÁLIA|ESPANHA|ARGENTINA|JAPÃO"
    + r")(?![a-zà-ÿ])")
LUGAR_COLADO = re.compile(LUGAR.pattern.replace("(?<![A-Za-zÀ-ÿ])", "(?<![A-ZÀ-Þ])").replace("(?![a-zà-ÿ])", ""))
# estes também são nomes de gente: exigem preposição antes e nenhum nome depois
DUBIOS = {"França", "Lisboa", "Washington", "Israel", "Holanda", "Cuba", "Valência", "Florença", "Coimbra", "Paris",
          "Viena", "Orlando", "Egito", "Houston", "Havana", "Portugal", "Guatemala", "Irlanda", "Macau", "Paraguai",
          "Uruguai", "Romênia", "Milão", "Boston", "Alemanha", "Itália", "Argentina", "Jamaica"}
# "Solange Maria de França" é gente; "Bolsa de Turismo de Lisboa" é lugar
PESSOA = re.compile(r"(?:[A-ZÀ-Þ][a-zà-ÿ]+\s+(?:d[aeo]s?\s+)?){2}d[aeo]\s*$")
INSTITUICAO = re.compile(r"Universidade|Embaixada|Consulado|Rep[úu]blica|Governo|Turismo|Cidade|Prov[íi]ncia|Museu|Instituto|Feira|Banco|Academia|Porto|Reino|Estado|Conselho|Minist[ée]rio|Centro|Escola|Tribunal|Congresso|F[óo]rum|Direito|Faculdade")
COLADO = re.compile(r"[a-zà-ÿ,]{24,}|[a-z]{3}(?:de|em|para|da|na)[A-Z][a-z]{3}")
ANTES = re.compile(r"(?:\b(?:em|na|no|à|para|da|de|do|e|entre)\s*|[/(–-]\s*|,\s)$")
VIA = re.compile(r"\b(?:Rua|Av\.?|Avenida|Travessa|Praça|Edifício|Ed\.|Residencial|Loteamento|Bairros?|Colégio|Escola|Hospital)\b[^,;]{0,25}$", re.I)


def lugares_em(texto):
    # em 2017 parte do texto vem sem espaços ("nascidadesdeGuangzhou")
    rx = LUGAR_COLADO if COLADO.search(texto) else LUGAR
    for m in rx.finditer(texto):
        antes, nome, depois = texto[max(0, m.start() - 60):m.start()], m.group().strip("/"), texto[m.end():m.end() + 9]
        if VIA.search(antes):
            continue
        if nome in DUBIOS and re.match(r"[a-zà-ÿ]", depois):
            continue
        if nome in DUBIOS and (not ANTES.search(antes) or re.match(r"\s*(?:d[aeo]s?\s+)?[A-ZÀ-Þ]", depois)
                               or (PESSOA.search(antes) and not INSTITUICAO.search(antes))):
            continue
        if re.search(r"[A-ZÀ-Þ][a-zà-ÿ]+ $", antes) and re.match(r" [A-ZÀ-Þ][a-zà-ÿ]+ [A-ZÀ-Þ]", texto[m.end():m.end() + 30]):
            continue  # "Clícia Romênia Galvão Teixeira"
        yield m


# nomes que também são de pessoas, ruas ou escolas: só valem perto de viagem ou acordo
VIAGEM = (r"afast(?:amento|ar)|viage(?:m|ns)|viajar|missao|comitiva|diarias|deslocamento|"
          r"participa(?:r|cao)|representar|visita|realizad[ao] em|agenda de")
ACORDO = (r"memorando|(?<!de )(?<!em )acordos?(?! com\b)|convenio|protocolo de intenc|termo de (?:cooperacao|adesao|parceria|compromisso)|"
          r"cooperacao|parceria|intercambio|carta de intenc")
NEGOCIO = r"investi(?:dor|mento)|empresari|negociac|exporta|promocao|comercia(?:l|is)|feira"

ORG = (r"(?<!avenida das )(?<!av\. das )nacoes unidas|\bonu\b|\bpnud\b|\bunesco\b|\bunicef\b|\bunfpa\b|\bopas\b|\bacnur\b|\bpnuma\b|\bunops\b|"
       r"\bonu mulheres\b|\bocde\b|cooperacao alema|\busaid\b|organizacao (?:pan-?americana|mundial d[eo] (?:comercio|turismo|sanidade|propriedade))|uniao europeia|\bbrics\b|"
       r"\boei\b(?!-)|corte interamericana")
BANCO = (r"banco (?:mundial|inter-?americano|internacional)|corporacao andina|banco de desenvolvimento da america latina|"
         r"agencia francesa|\bkfw\b|\bjica\b|\bjbic\b|new development bank|novo banco de desenvolvimento|\bfonplata\b|"
         r"fundo internacional de desenvolvimento|\bfida\b|bank of america|credit suisse|\bbird\b")

# ---------------------------------------------------------------- sinais
def espaco_opcional(regra):
    """Aceita as palavras coladas que alguns PDFs produzem (fora dos colchetes)."""
    partes = re.split(r"(\[[^\]]*\]|\(\?<!?[^)]*\))", regra)
    return "".join(p if p.startswith(("[", "(?<")) else p.replace(" ", " ?") for p in partes).replace("??", "?")


# (nome, categoria, nível, peso, regra sobre o texto sem acento e em minúsculas)
N, A = "nucleo", "ampliado"
SINAIS = [
    ("missao internacional", "missao/viagem oficial", N, 5,
     r"\bmiss(?:ao|oes) (?:oficia(?:l|is) )?(?:tecnicas? )?(?:empresaria(?:l|is) )?(?:internaciona(?:l|is)|empresaria(?:l|is)|institucional n[ao]|a europa|europa)"),
    ("viagem internacional", "missao/viagem oficial", N, 4,
     r"\b(?:viage(?:m|ns)|diarias?|agenda|passage(?:m|ns) aereas?) internaciona(?:l|is)|viagem ao exterior|(?:afastamento|viagem|missao)[^.;]{0,60}(?:do pais|ao exterior)"),
    ("missao oficial", "missao/viagem oficial", N, 1, r"\bmissao (?:oficial|de carater oficial)"),
    ("licenca anual governador/vice", "licenca para sair do pais", N, 3, r"afastar-?se do estado ou do pais"),
    ("comitiva", "missao/viagem oficial", N, 2, r"\bcomitiva (?:d[eo] |oficial|governamental|representativa|brasileira|maranhense)"),
    ("memorando de entendimento", "acordo/memorando", N, 4, r"memorandos? de ent(?:en)?dimentos?"),
    ("instrumento internacional", "acordo/memorando", N, 5,
     r"(?:(?<!de )acordos?(?! com)|convenio|protocolo de intenc(?:ao|oes)|termos? de (?:cooperacao|adesao|parceria|protocolo)) (?:[a-z]+[ -]){0,4}internaciona(?:l|is)\b"),
    ("cooperacao internacional", "cooperacao tecnica", N, 4, r"cooperac(?:ao|oes) (?:tecnica |academica |cientifica )?(?:e [a-z]+ )?internaciona(?:l|is)"),
    ("projeto PNUD/ABC", "cooperacao tecnica", N, 5, r"\bbra ?/ ?\d{2} ?/ ?\d{3}\b"),
    ("embaixada/consulado", "relacao com representacao estrangeira", N, 4,
     r"\bembaixada (?:d[aeo]s? |american|brit|frances)|\bconsulado[- ]?(?:geral|d[aeo]s? (?!brasil)|american|honorario)|\bconsul(?:esa)?[- ]geral|\bembaixador(?:a)? d[aeo]s? (?!brasil)"),
    ("delegacao estrangeira", "recepcao de missao estrangeira", N, 5,
     r"(?:delegac(?:ao|oes)|comitivas?|autoridades|missoes) (?:estrangeir|internaciona|chines|japones|alem|frances|american|italian|portugues|coreana)"),
    ("escritorio no exterior", "escritorio/representacao no exterior", N, 5,
     r"escritorios? (?:de representacao |comercia(?:l|is) |permanentes? |de negocios )?(?:do (?:estado|governo|maranhao)[^.;]{0,30})?(?:no exterior|internaciona(?:l|is))|representacao (?:comercial |permanente )?(?:do (?:estado|maranhao) )?no exterior"),
    ("recepcao de missao estrangeira", "recepcao de missao estrangeira", N, 5,
     r"(?:visita|recepcao|receber|recepcionar|recebimento|acolhimento|hospedagem)[^.;]{0,90}(?:delegac(?:ao|oes)|comitivas?|missao|autoridades|embaixador|consul|representantes|empresarios|investidores)[^.;]{0,50}(?:estrangeir|internaciona|chines|japones|alem[ae]|frances|american|italian|portugues|corean|da embaixada|do consulado)"),
    ("ZPE/zona de livre comercio", "zona de livre comercio", A, 4,
     r"zonas? de processamento de exportac|\bzpe\b|zonas? de livre[ -]comercio|zonas? de comercio livre|area de livre comercio"),
    ("infraestrutura internacional", "infraestrutura de apoio", A, 3,
     r"voos? internaciona(?:l|is)|salvaguardas tecnologicas|canal do panama|cabo submarino|(?:porto do itaqui|\bemap\b)[^.;]{0,120}(?:internaciona|exterior|estrangeir)"),
    ("rede/forum internacional", "rede internacional", N, 4,
     r"forca[- ]tarefa dos governadores|governors.{0,3} climate|\bgcf\b|under ?2|\biclei\b|cupula de governadores|pan-?amazoni|global bioeconomy|regions4|cidades? irmas?|estados irmaos"),
    ("COP/clima ONU", "clima e meio ambiente", N, 4,
     r"\bcop[ -]?(?:2[0-9]|3[01])\b(?! -? ?cop)|conferencia das partes|conferencia das nacoes unidas sobre (?:as )?mudanca|race to zero"),
    ("REDD+/carbono", "clima e meio ambiente", A, 3, r"\bredd ?\+?|creditos? de carbono"),
    ("organismo internacional", "organismo internacional", N, 2, ORG),
    ("banco/fundo externo", "financiamento externo", A, 2, BANCO),
    ("operacao de credito externo", "financiamento externo", A, 5,
     r"(?:contratar|autoriza|celebrar|contratacao|contrato de)[^.;]{0,120}(?:credito|emprestimo|financiamento) extern|"
     r"(?:contratar|autoriza)[^.;]{0,60}(?:emprestimo|credito|financiamento)[^.;]{0,80}(?:" + BANCO + r"|us\$)"),
    ("contrato com banco/fundo externo", "financiamento externo", A, 3,
     r"(?:contrato de emprestimo|acordo de (?:emprestimo|financiamento)|recebeu (?:um )?financiamento)[^.;]{0,160}(?:" + BANCO + r")|"
     r"(?:" + BANCO + r")[^.;]{0,120}(?:contrato de emprestimo|\bprofisco\b|\bpages\b)|\b\d{4}/o[cb]-br\b"),
    ("investimento estrangeiro", "atracao de investimento", A, 4,
     r"investimentos? (?:estrangeir|internaciona)|(?:investidores|empresarios|capital) (?:estrangeir|internaciona|chines)|atracao de investimentos?[^.;]{0,60}(?:extern|internaciona)"),
    ("feira internacional", "promocao comercial/turistica", A, 3,
     r"feiras? internaciona(?:l|is)|canton ?fair|\bitb\b[^.;]{0,40}(?:berli|feira|turis)|berlin[^.;]{0,20}\bitb\b|fit argentina|visit brasil|\bwtm\b|\bfitur\b|anuga|expo dubai|bolsa de turismo de lisboa|\bapex[- ]?brasil\b|world travel"),
    ("promocao no exterior", "promocao comercial/turistica", A, 3,
     r"(?:promocao|divulgacao|promover)[^.;]{0,80}(?:no exterior|mercado internaciona|mercados internaciona|internacional do (?:estado|maranhao))"),
    ("intercambio/Cidadao do Mundo", "intercambio e bolsas no exterior", A, 4,
     r"cidadao do mundo|intercambio (?:educacional|estudantil|academico)?[^.;]{0,40}(?:internaciona|exterior)|instituto confucio|mobility confap|ciencia sem fronteiras|anatel? connect"),
    ("bolsa no exterior", "intercambio e bolsas no exterior", A, 3,
     r"bolsas? (?:de [a-z-]+ ){0,3}(?:no pais e )?no exterior|mobilidade academica internaciona|estagio[^.;]{0,30}no exterior"),
    ("estrutura de RI do Estado", "estrutura institucional de RI", N, 3,
     r"(?:assessor[a]?|assessoria|superintenden(?:te|cia)|coordena(?:dor|dora|cao|doria)|secretari[ao][a-z -]{0,20}|diretor(?:a|ia)?|comite|nucleo|departamento|comissao)[^.;,]{0,45}(?:relacoes|assuntos|negocios|articulacao|cooperac(?:ao|oes)) internaciona(?:l|is)|politica de internacionalizacao|plano institucional de (?:internacionalizacao|relacoes internacionais)|internacionalizacao de (?:empresas|produtos)"),
    ("agencia/programa estrangeiro", "cooperacao tecnica", N, 3, r"\bukri\b|british council|fundo newton|newton fund|fulbright|\bfapema\b.{0,60}(?:erc|european)|guyamazon"),
    ("afastamento para evento internacional", "evento internacional", N, 3,
     r"autorizar? o? ?(?:ato de )?afastamento.{0,600}?(?:internaciona(?:l|is)|latino-?americano|interamericano|mundial)"),
    ("congresso/evento internacional", "evento internacional", A, 1,
     r"(?:congresso|seminario|conferencia|forum|encontro|summit|cupula) (?:[a-z]+ )?(?:internaciona(?:l|is)|mundial|global)|world [a-z]+ (?:conference|congress|forum)"),
]
SINAIS = [(n, c, nv, p, re.compile(espaco_opcional(r))) for n, c, nv, p, r in SINAIS]
RX_VIAGEM, RX_ACORDO, RX_NEGOCIO = (re.compile(espaco_opcional(x)) for x in (VIAGEM, ACORDO, NEGOCIO))
RX_RECEBE = re.compile(r"(?:recepcao|receber|recepcionar|hospedagem|acolhimento)[^.;]{0,90}(?:delegacao|comitiva|missao|embaixador|consul)|(?:delegacao|comitiva) d[aeo]s? $")
RX_ORG = re.compile(ORG + "|" + BANCO)

# ---------------------------------------------------------------- ruído conhecido
ATO_RUIDO = re.compile(r"tradutora? public[oa].{0,60}ad ?hoc|ad ?hoc.{0,80}traduc|junta medica oficial|suspensas: i -")
RUIDO = re.compile(
    r"demais subfuncoes|relacoes diplomaticas|contrapartida de emprestimos?|transferencias (?:do|ao) exterior|"
    r"nomenclatura comum|\bselic\b|copom|renda fixa|bolsa de valores|"
    r"conteudo programatico|bibliografia|geopolitica|guerra fria|revolucao (?:chinesa|cubana)|megablocos|"
    r"suspensas as autorizacoes|suspensao imediata|vernaculo nacional|cenario economico|economias (?:emergentes|avancadas)|pib global|"
    r"crescimento global|em materia penal|bm&f|genial investimentos|desaceleracao|variacao anual|linha da pobreza|politica externa|"
    r"codigo internacional de doencas|numero internacional|inscricao de missoes|reparticoes consulares|polinizadores|"
    r"reserva de contingencia|viagem para fora do|lei das estatais|conferencia mundial contra o racismo|"
    r"determinacoes dos orgaos internaciona|capital estrangeiro|tambor de crioula|camboa|prefixo da aeronave|"
    r"(?:startups|apub|app|arec|apec)-\d|eventos cientificos-|processo civil|consulado ou embaixada do brasil|"
    r"suspensas.{0,40}viagens|auto de infracao|comissao examinadora|diploma (?:obtido|expedido)|permissao internacional|"
    r"embaixador araujo|banco de dados|venda de (?:energia|mercadoria)|"
    r"regras minimas|direitos das pessoas? com deficiencia (?:da|d[ao]s)|convencao n|pratica juridica|limites da jurisdicao")

# ---------------------------------------------------------------- quem viaja e qual instrumento
VIAJAR = {"missao/viagem oficial", "evento internacional"}
SINAL_VIAGEM = {"viagem + lugar no exterior", "viagem internacional", "missao oficial", "missao internacional",
                "congresso/evento internacional", "bolsa no exterior", "organismo internacional", "COP/clima ONU",
                "feira internacional", "negocios + lugar no exterior", "banco/fundo externo",
                "afastamento para evento internacional", "acordo + parte estrangeira", "instrumento internacional",
                "cooperacao internacional", "agencia/programa estrangeiro", "acordo + organismo internacional"}
PROFESSOR = re.compile(r"\bprofessor(?:a|es|as)?\b|\bprof(?:a|\.ª)?\.|\bdocentes?\b|\bpesquisador|\bdiscentes?\b|\bestudantes?\b|"
                       r"apresent(?:acao|ar|ara|ando) (?:de |do |o |um |seu )?(?:trabalho|artigo|comunicacao|pesquisa)|doutorado|pos-?doutora|mestrado")
AUTORIDADE_MAIOR = re.compile(r"representante institucional|governador(?!ia)|secretari[oa]s?(?:-| )(?:de estado|adjunt|executiv|chefe|extraordinari)|comitiva")
CARGO_GOVERNO = re.compile(r"assessor|superintendente|presidente|diretor|chefe d|coordenador|gerente|comandante|bombeiro|policia|"
                           r"cargo em comissao|simbolo d|\bgestor\b|supervisor|(?<!pro-)(?<!pro )\breitor\b|pro-?reitor\b")


def miolo_original(texto):
    m = re.search(r"R ?E ?S ?O ?L ?V ?E ?M?", texto)
    return (texto[m.end():] if m else texto)[:500]


def miolo(busca):
    """Só a parte que decide: sem a autoridade que abre o ato nem as assinaturas."""
    m = re.search(r"r ?e ?s ?o ?l ?v ?e ?m?\b\s*:?", busca)
    t = busca[m.end():] if m else busca
    f = re.search(r"palacio do governo|de-se ciencia|publique-se|registre-se|art\. 2", t)
    return t[:f.start()] if f and f.start() > 60 else t


def quem_viaja(categoria, sinais, busca, contexto):
    """governo, professor (fora da lista) ou verificar. Vazio se o ato não trata de viagem."""
    t = miolo(busca) if len(busca) < 8000 else contexto
    if categoria not in VIAJAR and not re.search(r"afastamento, ?(?:em ?prorrogacao|sem ?prejuizo)|autorizar? ?(?:semprejuizo.{0,30})?o? ?afastamento|bolsa de estudo em nivel", t[:400]):
        return ""
    if not PROFESSOR.search(t):
        return "governo"
    if AUTORIDADE_MAIOR.search(t) or CARGO_GOVERNO.search(t) or not set(sinais) <= SINAL_VIAGEM:
        return "verificar"
    return "professor"


# ---------------------------------------------------------------- divisão em atos
TITULO = re.compile(
    r"^(?:PORTARIA|DECRETO|LEI(?: COMPLEMENTAR| DELEGADA)? N|MEDIDA PROVISORIA|RESOLUCAO|EDITAL|EXTRATO|RESENHA|ERRATA|AVISO|"
    r"TERMO (?:DE|ADITIVO)|MEMORANDO DE|ACORDO DE|PROTOCOLO DE|CONVENIO|INSTRUCAO NORMATIVA|DELIBERACAO|RESULTADO|"
    r"CHAMADA|CHAMAMENTO|ORDEM DE SERVICO|RETIFICACAO|COMUNICADO|DESPACHO|ATO N|ATO DE|PRIMEIRO TERMO|SEGUNDO TERMO)\b")
AUTORIDADE = re.compile(
    r"^(?:O|A|OS|AS) (?:SENHORA? )?(?:EXCELENTISSIM[OA] )?(?:VICE-?\s?)?(?:GOVERNADOR|SECRETARI|PRESIDENT|REITOR|VICE-REITOR|DIRETOR|CHEFE|"
    r"COMANDANTE|PROCURADOR|DEFENSOR|CONTROLADOR|SUPERINTENDENTE|DELEGAD|PRO-REITOR|CORREGEDOR|COORDENADOR|GESTOR|SUBSECRETARI)")
ORGAO = re.compile(
    r"^(?:PODER EXECUTIVO|CASA CIVIL|(?:SECRETARIA|VICE-GOVERNADORIA|PROCURADORIA|DEFENSORIA|CONTROLADORIA|UNIVERSIDADE ESTADUAL|"
    r"FUNDACAO|AGENCIA ESTADUAL|AGENCIA EXECUTIVA|EMPRESA MARANHENSE|INSTITUTO ESTADUAL|INSTITUTO DE|DEPARTAMENTO ESTADUAL|"
    r"JUNTA COMERCIAL|CORPO DE BOMBEIROS|POLICIA|CONSORCIO|COMPANHIA)\b[A-Z ,\-–/]*)$")
CONTINUA = re.compile(r"(?:[,\-–(]|\b(?:a|o|as|os|da|do|das|dos|na|no|de|e|em|pela|pelo|ao|com|conforme|presente|referid[ao]|art|n|nº|n°|desta|deste|segundo|por|sob))$", re.I)
CABECALHO = re.compile(r"(?:FEIRA|SABADO|DOMINGO) ?, ?\d{1,2} ?- ?[A-Z]+ ?- ?\d{4}|^D\. ?O\. ?PODER EXECUTIVO|^SUPLEMENTO$|^\d{1,4}$")


def sem_acento(t):
    return t.translate(SEM_ACENTO)


def pasta_downloads():
    try:
        r = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True)
        p = Path(r.stdout.strip())
        if r.returncode == 0 and p.is_absolute() and p != Path.home():
            return p
    except OSError:
        pass
    return Path.home() / "Downloads"


def extrair(pdf):
    # -raw: lê cada coluna até o fim, sem separar o ato da sua assinatura e tabela
    r = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(pdf), "-"],
                       capture_output=True, timeout=900)
    paginas = r.stdout.decode("utf-8", "replace").split("\f")[:-1]
    if r.returncode != 0 or not paginas:
        erro = r.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(erro[-1][:200] if erro else "sem páginas")
    return "".join(f"=== PÁGINA {n} ===\n{p.rstrip()}\n\n" for n, p in enumerate(paginas, 1))


def juntar(linhas):
    """Linhas do ato em texto corrido, sem a hifenização do fim de linha."""
    t = "\n".join(linhas)
    t = re.sub(r"(?<=[a-zà-ÿ])[-­‑]\s*\n\s*(?=[a-zà-ÿ])", "", t)
    t = re.sub(r"(?<=[A-ZÀ-Þ])[-­‑]\s*\n\s*(?=[A-ZÀ-Þ])", "", t)
    return re.sub(r"\s+", " ", t).strip()


def dividir(conteudo):
    """Devolve os atos: (página inicial, página final, órgão, linhas)."""
    partes = SEPARA.split(unicodedata.normalize("NFC", conteudo))[1:]
    atos, atual, orgao, anterior = [], None, "", ""
    ruins = []

    def novo(pag):
        return {"p1": pag, "p2": pag, "orgao": orgao, "linhas": [], "aut": False, "tit": False}

    for num, pagina in zip(partes[::2], partes[1::2]):
        pag = int(num)
        limpas = re.sub(r"\s", "", pagina)
        soltas = re.findall(r"(?<!\S)\S{1,2}(?!\S)", pagina)
        if len(limpas) < 100:
            ruins.append((pag, "sem texto"))
        elif len(soltas) > 0.6 * max(1, len(pagina.split())) and len(re.findall(r"[A-Za-z]", limpas)) > 0.6 * len(limpas):
            ruins.append((pag, "letras espacadas"))
        for k, bruta in enumerate(pagina.split("\n")):
            linha = bruta.strip()
            if not linha:
                continue
            s = sem_acento(linha)
            if k < 5 and CABECALHO.search(s):
                continue
            corta = not CONTINUA.search(anterior)
            m = ORGAO.match(s)
            if m and corta and len(s) < 110:
                orgao = linha.title()
                atual = None
            tit = bool(TITULO.match(s)) and corta
            aut = bool(AUTORIDADE.match(s)) and corta
            if atual is None or tit or aut:
                # "PORTARIA Nº..." seguida de "O SECRETÁRIO..." é um ato só
                emenda = (atual is not None and aut and atual["tit"] and not atual["aut"]
                          and sum(map(len, atual["linhas"])) < 900)
                if emenda:
                    atual["aut"] = True
                else:
                    atual = novo(pag)
                    atual["tit"], atual["aut"] = tit, aut
                    atos.append(atual)
            atual["linhas"].append(linha)
            atual["p2"] = pag
            anterior = linha
    return atos, ruins


def avaliar(texto):
    """Pontua um ato. Devolve None quando não há nada internacional nele."""
    busca = sem_acento(texto).lower()
    if len(busca) < 6000 and ATO_RUIDO.search(busca):
        return None
    achados = []  # (posição, sinal, categoria, nível, peso)
    for nome, cat, nivel, peso, rx in SINAIS:
        for m in rx.finditer(busca):
            achados.append((m.start(), nome, cat, nivel, peso))
    for m in lugares_em(texto):
        perto = busca[max(0, m.start() - 260):m.end() + 120]
        if RX_VIAGEM.search(perto):
            achados.append((m.start(), "viagem + lugar no exterior", "missao/viagem oficial", N, 5))
        elif RX_RECEBE.search(perto):
            achados.append((m.start(), "recepcao de missao estrangeira", "recepcao de missao estrangeira", N, 5))
        elif RX_ACORDO.search(perto):
            achados.append((m.start(), "acordo + parte estrangeira", "acordo/memorando", N, 4))
        elif RX_NEGOCIO.search(perto):
            achados.append((m.start(), "negocios + lugar no exterior", "atracao de investimento", A, 3))
    for m in RX_ORG.finditer(busca):
        if RX_ACORDO.search(busca[max(0, m.start() - 200):m.end() + 200]):
            achados.append((m.start(), "acordo + organismo internacional", "cooperacao tecnica", N, 2))
    if not achados:
        return None
    achados.sort()
    posicoes = [a[0] for a in achados]
    melhor = None
    for pos in sorted(set(posicoes)):
        contexto = busca[max(0, pos - 300):pos + 400]
        if RUIDO.search(contexto):
            continue
        ini, fim = bisect.bisect_left(posicoes, pos - 350), bisect.bisect_right(posicoes, pos + 350)
        sinais = {a[1]: a for a in achados[ini:fim]}
        nota = sum(a[4] for a in sinais.values())
        if melhor is None or nota > melhor[0]:
            melhor = (nota, pos, sinais)
    if melhor is None:
        return None
    nota, pos, sinais = melhor
    orcamento = False
    # linha de orçamento: registra, mas não ocupa a lista principal
    if re.search(r"\b\d{2} ?\.? ?\d{3} ?\.? ?\d{4} ?\.? ?\d{4}|fonte valor|\b\d{4}\.0000\b", busca[max(0, pos - 250):pos + 250]):
        nota, orcamento = min(nota, 2), True
    principal = max(sinais.values(), key=lambda a: a[4])
    lugares = Counter(m.group().strip("/") for m in lugares_em(texto[max(0, pos - 600):pos + 900]))
    orgs = Counter(m.group().strip() for m in RX_ORG.finditer(busca[max(0, pos - 600):pos + 900]))
    contexto = busca[max(0, pos - 500):pos + 500]
    return {
        "quem_viaja": quem_viaja(principal[2], sinais, busca, contexto),
        "nota": nota, "orcamento": orcamento,
        "prioridade": "alta" if nota >= 5 else "media" if nota >= 3 else "baixa",
        "lugares": "; ".join(x for x, _ in lugares.most_common(6)),
        "organismos": "; ".join(x for x, _ in orgs.most_common(5)),
        "motivo": "; ".join(sinais),
        "trecho": texto[max(0, pos - 450):pos + 650],
    }


def processar(pdf, txt):
    pdf, txt = Path(pdf), Path(txt)
    if not txt.exists() or txt.stat().st_mtime < pdf.stat().st_mtime:
        conteudo = extrair(pdf)
        txt.parent.mkdir(parents=True, exist_ok=True)
        tmp = txt.with_suffix(".tmp")
        tmp.write_text(conteudo, encoding="utf-8")
        tmp.replace(txt)
    else:
        conteudo = txt.read_text(encoding="utf-8")
    m = NOME.match(pdf.stem)
    data, caderno, codigo = (f"{m[1]}-{m[2]}-{m[3]}", m[4], m[5]) if m else ("", "", pdf.stem)
    atos, ruins = dividir(conteudo)
    saida, afast = [], []
    for n, ato in enumerate(atos, 1):
        texto = juntar(ato["linhas"])
        r = avaliar(texto)
        if (r is None or r["prioridade"] == "baixa") and len(texto) < 4000:
            b = sem_acento(texto).lower()
            if "governador" in b and "afastamento" in b and re.search(r"viagem|missao|visita|evento|feira|congresso|reuniao|curso", b) \
                    and not re.search(r"interesse particular|mandato|licenca|curso de formacao", b):
                afast.append({"data": data, "pagina": ato["p1"], "texto": miolo_original(texto)})
        if r is None:
            continue
        r.update(id=f"{codigo}-{n:04d}", data=data, ano=data[:4], caderno=caderno,
                 pagina=ato["p1"] if ato["p1"] == ato["p2"] else f"{ato['p1']}-{ato['p2']}",
                 orgao=ato["orgao"], inicio_do_ato=texto[:160], tamanho=len(texto),
                 texto=texto if len(texto) <= 5000 else "",
                 chave=hashlib.md5(re.sub(r"\W", "", sem_acento(texto).lower())[:3000].encode()).hexdigest())
        saida.append(r)
    return len(atos), saida, afast, [(codigo, data, p, q) for p, q in ruins]


CAMPOS = ["id", "prioridade", "nota", "data", "ano", "caderno", "pagina", "orgao", "lugares", "organismos",
          "quem_viaja", "motivo", "inicio_do_ato", "trecho", "texto", "tamanho", "republicado_em"]


def gravar(caminho, campos, linhas):
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(linhas)


def main():
    baixados = pasta_downloads()
    p = argparse.ArgumentParser(description="Filtra atos de dimensão internacional no DOEMA")
    p.add_argument("--pasta", default=str(baixados / "diario_oficial_ma"))
    p.add_argument("--texto", default=str(baixados / "diario_oficial_ma_texto_v2"))
    p.add_argument("--saida", default=str(baixados / "paradiplomacia_etapa2"))
    p.add_argument("--anos", nargs="+", help="ex.: --anos 2017 2020")
    p.add_argument("--teste", action="store_true", help="só 2017, 2020 e 2025")
    p.add_argument("--paralelos", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = p.parse_args()
    pasta, pasta_txt, saida = (Path(x).expanduser() for x in (a.pasta, a.texto, a.saida))
    anos = set(a.anos or (["2017", "2020", "2025"] if a.teste else []))

    if not shutil.which("pdftotext"):
        sys.exit("Falta o programa pdftotext. Instale com:\n    sudo apt install poppler-utils")
    if not pasta.is_dir():
        sys.exit(f"Pasta não encontrada: {pasta}\nIndique o caminho certo com --pasta")
    pdfs = [x for x in sorted(pasta.rglob("*.pdf")) if not anos or x.name[:4] in anos]
    if not pdfs:
        sys.exit(f"Nenhum PDF em {pasta}")
    saida.mkdir(parents=True, exist_ok=True)

    print(f"Lendo e filtrando {len(pdfs)} edições")
    linhas, ruins, falhas, afastados, total = [], [], [], [], 0
    ex = ProcessPoolExecutor(max(1, a.paralelos))
    try:
        futuros = {ex.submit(processar, str(x), str(pasta_txt / x.relative_to(pasta).with_suffix(".txt"))): x
                   for x in pdfs}
        for n, fut in enumerate(as_completed(futuros), 1):
            try:
                qtd, novas, af, rs = fut.result()
                afastados += af
                total += qtd
                linhas += novas
                ruins += rs
            except Exception as e:
                falhas.append({"arquivo": futuros[fut].name, "erro": str(e)[:200]})
            print(f"\r   {n}/{len(pdfs)} | atos {total:,} | candidatos {len(linhas):,} | falhas {len(falhas)}",
                  end="", flush=True)
    except KeyboardInterrupt:
        ex.shutdown(wait=False, cancel_futures=True)
        print("\nInterrompido. Rode de novo para continuar de onde parou.")
        return 130
    ex.shutdown()
    print()

    # o mesmo ato republicado vira uma linha só
    linhas.sort(key=lambda r: (r["data"], r["id"]))
    unicos = {}
    for r in linhas:
        if r["chave"] in unicos:
            unicos[r["chave"]].setdefault("rep", []).append(r["data"])
        else:
            unicos[r["chave"]] = r
    for r in unicos.values():
        r["republicado_em"] = "; ".join(r.get("rep", []))
    todos = list(unicos.values())
    professores = [r for r in todos if r["quem_viaja"] == "professor"]
    todos = [r for r in todos if r["quem_viaja"] != "professor"]
    bons = [r for r in todos if r["prioridade"] != "baixa"]
    orcamento = [r for r in todos if r["orcamento"]]
    baixos = [r for r in todos if r["prioridade"] == "baixa" and not r["orcamento"]]
    amostra = random.Random(2014).sample(baixos, min(300, len(baixos)))

    arquivos = {
        "candidatos.csv": (CAMPOS, bons),
        "linhas_de_orcamento.csv": (CAMPOS, orcamento),
        "baixa_prioridade.csv": (CAMPOS, baixos),
        "amostra_baixa_prioridade.csv": (CAMPOS, amostra),
        "viagens_de_professores_excluidas.csv": (CAMPOS, professores),
        "afastamentos_sem_sinal.csv": (["data", "pagina", "texto"], sorted(afastados, key=lambda x: x["data"])),
        "paginas_com_problema.csv": (["edicao", "data", "pagina", "problema"],
                                     [dict(zip(["edicao", "data", "pagina", "problema"], r)) for r in sorted(ruins)]),
        "falhas.csv": (["arquivo", "erro"], falhas),
    }
    for nome, (campos, dados) in arquivos.items():
        gravar(saida / nome, campos, dados)
    zip_final = saida / "candidatos.zip"
    with zipfile.ZipFile(zip_final, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in arquivos:
            if nome != "baixa_prioridade.csv":
                z.write(saida / nome, nome)

    print(f"\nAtos lidos: {total:,}")
    for pr in ("alta", "media"):
        print(f"   prioridade {pr:<6}{sum(r['prioridade'] == pr for r in todos):>7,}")
    print(f"   baixa prioridade {len(baixos):,} | linhas de orçamento {len(orcamento):,}")
    print(f"   viagens de professores, fora da lista: {len(professores):,}")
    print("\nAlta e média, por ano:")
    print("   " + " | ".join(f"{x} {n}" for x, n in sorted(Counter(r["ano"] for r in bons).items())))
    print(f"\nPáginas com problema de texto: {len(ruins):,}")
    print(f"\nEnvie este arquivo na conversa ({zip_final.stat().st_size / 1e6:.1f} MB):\n   {zip_final}")
    return 0


if __name__ == "__main__":
    sys.exit(main())