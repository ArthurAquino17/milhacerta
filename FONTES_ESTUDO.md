# Fontes incorporadas ao projeto

## Materiais analisados

- `APostila--#ESE.pdf`: 56 paginas. A estrutura e os fluxos de texto foram inspecionados, mas grande parte usa fontes com codificacao proprietaria. O conteudo recuperavel e o titulo indicam a mesma apostila de emissoes consolidada no ODT.
- `Apostila_Completa_Hoteis_Milhas.docx`: texto extraido do XML interno. Fonte principal das regras de hospedagem.
- `Estudo_milhas_organizado.odt`: texto extraido do XML interno. Fonte principal do fluxo de emissao, ferramentas, programas, rotas e checklists.
- `Seats.Aero - MindMeister Mapa mental.pdf`: 1 pagina. Texto extraido com sucesso suficiente para incorporar uso do Seats.aero, codigos multi-cidade, filtros, classes tarifarias, ferramentas auxiliares e programas coringa de pesquisa.
- `Slides--Modulo--1.pdf`: 24 paginas. O PDF parece ser majoritariamente imagem; o texto recuperavel foi limitado ao tema "HUB DE MILHAS" e ao alerta operacional contra a "sindrome do dedinho nervoso".
- `Azul.odt`: notas sobre Azul Fidelidade, Azul Pelo Mundo, parceiros internacionais, Seats.aero, United e classes V/R como pistas de disponibilidade.
- `Estudo milhas 1.odt`: base ampla de geracao de valor, programas por regiao, hoteis, transferencias, canais de acumulo, pesquisa award e alertas de decisao.
- `FInal modulo1.odt`: principios de planejamento, comparacao entre programas e validacao antes da emissao.
- `latampass.odt`: notas sobre LATAM Pass, tabela dinamica, tabela fixa, parceiras, rastreamento e dados necessarios para emissao.
- `metabuscadores.odt`: notas sobre ferramentas como Google Flights, Seats.aero, ITA Matrix, SeatSpy, FlightConnections, point.me, Roame e AwardTool.
- `modulo2.odt`: reforco de uso de metabuscadores e Seats.aero como apoio de pesquisa.

Os arquivos originais nao foram alterados.

## Conhecimento transformado em codigo

### Hospedagens

O modulo `hotel_engine.py` incorpora:

- custo efetivo, em vez de comparar apenas a diaria;
- cashback;
- valor dos pontos gerados no pagamento;
- custo de aquisicao dos pontos usados;
- beneficios de status com valor informado pelo usuario;
- quinta noite gratis em blocos de cinco noites;
- alerta para reservas por terceiros que podem nao qualificar para status;
- alerta de incompatibilidade entre cashback e cupons externos.

O modulo `hotel_networks.py` acrescenta redes globais, regionais, resorts e hospedagem prolongada. Os beneficios foram registrados como possibilidades condicionais, nunca como garantias da reserva.

### Pesquisa de disponibilidade

O modulo `metasearch.py` passou a distinguir:

- tarifa paga: Google Voos, Skyscanner, KAYAK e momondo;
- hospedagem: Google Hoteis, trivago e KAYAK Hoteis;
- disponibilidade award: Seats.aero, AwardFares, SeatSpy e FlightConnections.

O material do Seats.aero acrescentou ao fluxo de pesquisa award:

- uso de multiplos aeroportos e codigos multi-cidade, como AAH, UAH, ASA, CAR, EUR e SAM;
- filtros de voo direto, companhia especifica, numero de assentos, cabine e faixa de datas;
- alertas quando a disponibilidade desejada ainda nao apareceu;
- verificacao auxiliar com Fare Class Viewer, Seat Map Viewer, Great Circle Map e Rooms.aero;
- classes tarifarias como pista de validacao, nao como garantia de emissao.

### Programas internacionais

O modulo `program_advisor.py` sugere programas internacionais como alternativas de pesquisa para determinada regiao e objetivo. Eles nao entram no ranking principal sem cotacao real, pois disponibilidade, parceiros e tabelas mudam.

O mapa mental do Seats.aero reforcou programas coringa para investigacao, incluindo AAdvantage, MileagePlus, Virgin Flying Club, Aeroplan, Atmos Rewards, Privilege Club e ConnectMiles. Eles continuam fora do ranking principal ate que o usuario informe cotacao real.

Os ODTs adicionais ampliaram essa lista com Executive Club, Iberia Plus, Mileage Plan, LifeMiles, Miles&More, SUMA e TAP Miles&Go. O aplicativo usa esses programas como sugestoes de pesquisa por regiao e objetivo, nao como recomendacao automatica de transferencia.

### Geracao de valor

O novo bloco `VALUE_GENERATION_BASE`, em `knowledge_base.py`, consolida:

- transferencias bancarias como uma decisao dependente de proporcao, bonus e disponibilidade;
- compras com milhas, vouchers e shopping como cotacao de checkout, com frete e coparticipacao;
- canais de hospedagem como Hoteis.com, Booking.com, Airbnb, Rocketmiles e Rooms.aero;
- diferenca entre reserva direta e terceiros para pontos, noites qualificaveis e status;
- uso de carros, compras, restaurantes, combustivel, ingressos e cruzeiros como geracao acessoria;
- necessidade de calcular valor do milheiro antes de comprar pontos de hotel ou companhia.

### Playbooks por regiao

O novo bloco `PROGRAM_RESEARCH_BASE`, em `knowledge_base.py`, separa caminhos de pesquisa para America do Sul, America do Norte e Europa. A ideia e orientar a investigacao inicial, mantendo a decisao final presa a cotacao real, taxas, regras e disponibilidade atual.

## Conteudo mantido apenas como referencia

Os seguintes itens aparecem nos materiais, mas nao foram transformados em verdade automatica:

- telefones e canais de atendimento;
- valores fixos de tabelas award;
- parceiros e aliancas de cada programa;
- percentuais de bonus e compra de pontos;
- regras de vouchers;
- requisitos de status hoteleiro;
- rotas de quinta liberdade;
- prazos, limites e valores promocionais.
- valores fixos de exemplos do mapa mental do Seats.aero.
- telefones, canais de atendimento e procedimentos operacionais especificos citados nos ODTs.
- valores fixos de tabelas, vouchers, rotas e limites de compra/transferencia citados nos ODTs.

Essas informacoes envelhecem rapidamente. O aplicativo exige que o usuario informe a cotacao e o bonus atuais e apresenta alertas para confirmar regulamentos antes de transferir.

## Validacao publica v5

Em 23/06/2026, regras publicas foram consultadas e registradas em `PUBLIC_RULE_VALIDATION`, no arquivo `knowledge_base.py`.

Fontes usadas:

- LATAM Pass: termos e condicoes do programa e shopping LATAM Pass.
- Smiles: validade de milhas e regulamento do programa.
- Azul Fidelidade: compra de pontos e canais oficiais de pontos/pontos + dinheiro.
- Livelo: regulamento geral de pontos.
- Marriott Bonvoy: Stay for 5, Pay for 4.
- Hilton Honors: quinta noite gratis em standard room reward para membros elite.
- IHG Ambassador: complimentary weekend night como beneficio condicionado a tarifa especifica.
- ALL Accor: uso de pontos Reward em estadias elegiveis.

Essa revisao removeu do comportamento automatico qualquer regra de compra, voucher, tarifa award, validade ou beneficio de hotel que dependa de campanha, status, canal, propriedade ou checkout atual.

## Principios aproveitados

1. Nunca transferir pontos apenas por causa de um bonus.
2. Encontrar disponibilidade antes da transferencia.
3. Comparar preco final em dinheiro com custo efetivo dos pontos.
4. Pesquisar programas alternativos e hubs, sem assumir que o programa nacional e o melhor.
5. Padronizar cabine, bagagem, conexoes, cancelamento e beneficios.
6. Tratar status, cashback e pontos futuros como valor somente quando forem realmente utilizaveis.
7. Evitar decisao impulsiva: encontrar, validar e comparar antes de emitir ou transferir.
