# Regras do motor de decisao

O programa nao tenta prever disponibilidade. Ele compara uma oferta encontrada pelo usuario com criterios objetivos e mostra todas as contas usadas.

## Formula principal

```text
valor por milha = (preco em dinheiro - taxas) * 100 / milhas exigidas
```

O resultado e expresso em centavos por milha. Quanto maior, mais valor o resgate entrega.

## Custo real

Milhas nao sao necessariamente gratuitas. Quando o custo medio de aquisicao e informado:

```text
custo das milhas = milhas exigidas * custo por milha / 100
custo efetivo do resgate = custo das milhas + taxas
economia estimada = preco em dinheiro - custo efetivo do resgate
```

O custo medio pode incluir clube, compra de pontos e transferencias anteriores. Milhas geradas por gastos que seriam feitos de qualquer forma podem receber custo zero, mas isso deve ser uma escolha consciente.

## Referencias iniciais

As referencias ficam em `BENCHMARKS`, no arquivo `decision_engine.py`:

| Categoria | Referencia inicial |
| --- | ---: |
| Voo nacional | 2,00 centavos/milha |
| Internacional economica | 2,50 centavos/milha |
| Executiva ou primeira classe | 4,00 centavos/milha |
| Hospedagem | 1,80 centavos/milha |

Esses valores nao sao cotacoes de mercado. Sao limites configuraveis para comparar alternativas de forma consistente.

## Vencimento

- Ate 30 dias: a referencia cai 25%, pois deixar vencer gera perda total.
- Ate 90 dias: a referencia cai 15%.
- Acima de 90 dias: a referencia normal e mantida.

## Transferencias

O programa calcula quantos pontos precisam ser transferidos depois do bonus. Ele recomenda transferir somente quando:

- a emissao apresenta valor suficiente;
- o saldo atual nao basta;
- os pontos com bonus cobrem o saldo restante.

Transferir sem uma emissao planejada aumenta o risco de desvalorizacao e vencimento. Por isso, bonus isolado nao e tratado como lucro.

### Milhas bonificadas

Um bonus aumenta as milhas recebidas, mas nao torna automaticamente um programa mais barato:

```text
milhas recebidas = pontos transferidos * (1 + bonus / 100)
pontos necessarios = arredondar para cima(milhas que faltam / (1 + bonus / 100))
```

Exemplo: para completar 30.000 milhas com bonus de 100%, sao necessarios 15.000 pontos bancarios. Com bonus de 50%, sao necessarios 20.000 pontos.

O ranking compara `pontos necessarios`, nao apenas o percentual anunciado. Uma cotacao de 60.000 milhas com 100% de bonus pode ser pior que outra de 25.000 milhas sem bonus.

## Programa por rota e objetivo

O modulo `program_advisor.py` combina quatro fatores:

1. Afinidade geral do programa com a regiao da viagem.
2. Afinidade com o objetivo: menos pontos, cabine premium, flexibilidade ou familia.
3. Quantidade de milhas encontrada na cotacao real.
4. Saldo atual, bonus vigente e pontos bancarios necessarios para concluir a emissao.

As afinidades sao criterios iniciais, nao prova de disponibilidade. Parceiros, acordos e regras mudam; por isso o usuario informa as cotacoes encontradas diretamente nos programas. O menor consumo real de pontos recebe mais peso que a marca ou o maior bonus.

### Regra de seguranca

Quando existe bonus mas nenhuma emissao foi localizada, o programa marca a transferencia como especulativa. A recomendacao e confirmar antes:

- disponibilidade para todos os passageiros;
- preco final em milhas e taxas;
- cadastro e elegibilidade na promocao;
- prazo para credito do bonus;
- validade das milhas bonificadas;
- limite minimo e maximo da campanha.

## Fatores que ainda exigem julgamento humano

- possibilidade de cancelar ou remarcar;
- bagagem, assento e outros servicos incluidos;
- conexoes, aeroportos e horarios;
- necessidade de preservar caixa;
- risco de alteracao das regras do programa;
- disponibilidade para todos os passageiros;
- pontos e beneficios gerados pela passagem paga;
- diferenca entre tarifa promocional e tarifa flexivel.

O motor e uma ferramenta de decisao, nao uma garantia financeira.

## Glossario e mapa de siglas

O bloco `TERMS_GLOSSARY`, em `knowledge_base.py`, alimenta a explicacao de termos que aparecem no aplicativo. O objetivo e reduzir dependencia de conhecimento previo antes de usar as calculadoras.

Termos centrais:

- milheiro: lote de 1.000 milhas ou pontos;
- CPM: centavos por milha;
- award: disponibilidade emitida com pontos ou milhas;
- YQ: taxa de combustivel ou sobretaxa;
- stopover: parada longa em cidade intermediaria;
- open jaw: chegada por uma cidade e retorno por outra.

Siglas de pesquisa:

- IATA e ICAO identificam aeroportos e companhias;
- J, F e Y indicam executiva, primeira e economica em linguagem de milhas;
- OW, SA e ST indicam Oneworld, Star Alliance e SkyTeam.

O mapa de Seats.aero mostra codigos multi-cidade como AAH, UAH, EUR, SAM, ASA e CAR para ampliar a pesquisa sem travar em um unico aeroporto.

## Compras com milhas

A calculadora de compras trata produto, voucher, shopping e servicos como uma cotacao separada de viagem:

```text
valor liquido = valor em dinheiro - dinheiro junto - frete ou taxa
valor por milha = valor liquido * 100 / milhas exigidas
custo efetivo = dinheiro junto + frete ou taxa + milhas exigidas * custo por milha / 100
economia estimada = valor em dinheiro - custo efetivo
```

Ela so recomenda usar milhas quando o valor por milha supera o minimo definido e a economia estimada e positiva. Frete, coparticipacao, cupom, gift card e prazo de entrega devem ser conferidos no checkout.

Compra de milhas, compra de pontos e shopping de programas nao entram como tabela fixa. A regra usada no v5 e exigir dados atuais do usuario: preco final, quantidade de pontos, validade, limite e regulamento da campanha.

## Metabuscadores

O modulo `metasearch.py` organiza a pesquisa do preco em dinheiro. Para voos, apresenta Google Voos, Skyscanner, KAYAK e momondo. Para hospedagens, apresenta Google Hoteis, trivago e KAYAK Hoteis.

O sistema nao raspa os resultados automaticamente porque paginas, regras de uso, cookies e formatos mudam com frequencia. Em vez disso:

1. Monta o roteiro com origem, destino, datas e viajantes.
2. Abre cada fonte oficial em uma nova aba.
3. Recebe os precos finais encontrados pelo usuario.
4. Identifica o menor preco comparavel.
5. Envia esse valor para o motor de decisao de milhas.

Os precos so devem ser comparados quando incluem condicoes equivalentes. Em voos: bagagem, assento, conexoes e aeroportos. Em hoteis: impostos, cafe da manha, tipo de quarto e cancelamento.

## Pesquisa award com Seats.aero

O Seats.aero entra como ferramenta de descoberta, nao como confirmacao final de emissao. O fluxo recomendado e:

1. Pesquisar por programa, regiao, cabine e faixa de datas.
2. Ampliar origem e destino com multiplos IATAs ou codigos multi-cidade, como AAH, UAH, ASA, CAR, EUR e SAM.
3. Filtrar voo direto, companhia especifica, numero minimo de assentos, cabine e Date Range.
4. Criar alerta quando a rota ainda nao aparece.
5. Confirmar assentos, taxas e regras no programa que emitira o bilhete antes de transferir pontos.

As classes tarifarias do mapa mental sao pistas para validar disponibilidade:

| Grupo ou parceira | Primeira | Executiva | Economica |
| --- | --- | --- | --- |
| Oneworld | Z | U | X |
| Star Alliance | O | I | X |
| SkyTeam | - | O | X |
| JAL | A | - | - |
| Etihad | O | I | N |
| Emirates | Z | D | S |
| Azul | - | R | V |
| Delta | - | O | N |
| Aer Lingus | - | U | G |

Essas letras nao garantem emissao. Elas ajudam a conferir se o assento encontrado na ferramenta combina com uma classe award conhecida. A decisao final continua dependendo do programa emissor, taxas, regras de parceiro e disponibilidade para todos os passageiros.

Programas coringa como AAdvantage, MileagePlus, Virgin Flying Club, Aeroplan, Atmos Rewards, Privilege Club e ConnectMiles devem ser tratados como caminhos de investigacao. Eles entram no radar quando a regiao, alianca, parceira ou cabine faz sentido, mas nao substituem a cotacao real informada pelo usuario.

## Base de programas por regiao

Os materiais adicionais em ODT reforcam uma separacao entre programa principal e programa de pesquisa. O MilhaCerta usa isso como orientacao, nao como verdade automatica:

- America do Sul: pesquisar LATAM Pass, Smiles e Azul, mas tambem Executive Club, Privilege Club, Iberia Plus, Mileage Plan, LifeMiles, Aeroplan e ConnectMiles.
- America do Norte: comparar programas nacionais com AAdvantage, Aeroplan, Privilege Club, Iberia Plus e ConnectMiles.
- Europa: comparar LATAM Pass, Smiles e Azul Pelo Mundo com TAP Miles&Go, Flying Blue, Executive Club, Aeroplan, LifeMiles e Miles&More.

O objetivo e abrir caminhos de busca. A recomendacao final continua dependendo do preco real em milhas, taxa, saldo, pontos transferiveis, bonus, disponibilidade e risco de deixar pontos presos.

## Geracao de valor

A base de conhecimento separa geracao de valor em tres blocos:

1. Transferencias bancarias: Livelo, Esfera, bancos e cartoes podem ser bons caminhos, mas a proporcao, o bonus e o prazo precisam ser informados no momento da decisao.
2. Hospedagem: Hoteis.com, Booking.com, Airbnb, Rocketmiles, Rooms.aero e reservas diretas podem gerar pontos ou desconto, mas devem ser comparados com status, cashback, noites qualificaveis e beneficios reais.
3. Canais acessorios: aluguel de carros, combustivel, restaurantes, compras bonificadas, ingressos, cruzeiros e apps de mobilidade so entram no valor quando o usuario realmente usaria o servico.

Reservas por terceiros recebem cautela especial: podem gerar milhas em outro programa, mas tambem podem eliminar beneficios da rede hoteleira, pontos de status e reconhecimento de elite.

## Custo efetivo de hospedagem

A calculadora de hoteis usa duas comparacoes:

```text
custo efetivo em dinheiro = preco - cashback - valor dos pontos gerados - beneficios utilizados
custo efetivo com pontos = pontos exigidos * custo por ponto + taxas - beneficios utilizados
```

Quando a quinta noite e gratuita, cada bloco completo de cinco noites retira uma noite do total cobrado em pontos. Reservas por terceiros recebem alerta porque podem nao gerar noites qualificaveis, status ou beneficios da rede.

## Redes hoteleiras e outros beneficios

O arquivo `hotel_networks.py` separa beneficios em duas classes:

- **beneficios de estadia:** tarifa de membro, cafe da manha, upgrade, late checkout, lounge, bonus de pontos e experiencias;
- **beneficios de resgate:** noite gratuita, pontos + dinheiro, desconto com pontos e tarifas award.

O recomendador considera regiao, objetivo, numero de noites e canal da reserva. Uma rede pode ter boa nota por presenca ou luxo, mas isso nao significa que seus pontos oferecam o melhor custo naquela estadia.

Beneficios condicionais nao entram automaticamente no valor financeiro. O usuario deve informar na calculadora apenas o valor do que realmente usara. Exemplos:

- cafe da manha so tem valor quando seria comprado;
- upgrade nao deve ser contabilizado como garantido quando depende de disponibilidade;
- lounge vale apenas quando a propriedade possui lounge e o hospede tem acesso;
- quarta ou quinta noite gratis depende de programa, status, cartao e reserva elegivel;
- reservas por terceiros podem perder pontos, noites elite e reconhecimento de status.

## Validacao publica v5

Em 23/06/2026, o aplicativo passou por uma revisao de regras publicas. O resultado esta em `PUBLIC_RULE_VALIDATION`, no arquivo `knowledge_base.py`, e e exposto por `/api/knowledge`.

O que foi mantido como regra operacional:

- LATAM Pass, Smiles, Azul Fidelidade e Livelo exigem validacao atual de validade, limite, preco e canal oficial quando o usuario compra pontos, milhas ou usa shopping.
- Marriott e Hilton continuam com beneficios de quinta noite apenas quando a reserva e elegivel.
- IHG Ambassador nao e tratado como noite gratis geral do IHG One Rewards.
- ALL Accor entra como desconto com pontos Reward em estadias elegiveis, condicionado a tarifa e propriedade.

O que foi removido como verdade automatica:

- percentuais promocionais antigos;
- valores fixos de vouchers e rotas;
- letras de classe como garantia de emissao;
- regras de shopping sem confirmacao no checkout;
- beneficios de hotel sem status, tarifa ou elegibilidade comprovados.

## Aeroportos e cidades

O arquivo `airport_data.py` consulta uma copia local comprimida do OurAirports. A busca normaliza maiusculas e acentos e aceita:

- codigo IATA, como `GRU`;
- identificador ICAO, como `SBGR`;
- cidade, como `Sao Paulo`;
- nome do aeroporto;
- filtro de pais ISO, como `BR`.

Sem pesquisa, o mapa limita a resposta aos grandes aeroportos. Com pesquisa, consulta toda a base e retorna no maximo 1.000 resultados para proteger o navegador.

## Companhias aereas

O arquivo `airline_data.py` usa uma copia comprimida da base OpenFlights. Cada registro pode conter:

- nome e alias;
- codigo IATA e ICAO;
- callsign;
- pais;
- indicador ativo ou historico;
- programas de fidelidade associados pelo catalogo local.

Codigos podem ser reutilizados e a base inclui nomes historicos, como LAN antes de LATAM. Por isso a busca pode retornar mais de uma companhia para o mesmo codigo. O indicador de atividade e informativo e deve ser confirmado antes de planejar uma emissao.

O vinculo com programas e conservador: o sistema mostra apenas associacoes mapeadas. Uma companhia sem programa exibido pode ter programa proprio, usar o programa de um grupo ou participar de parceiros.

## Milhas + dinheiro

A opcao mista e comparada com a tarifa integral e com o resgate somente em milhas:

```text
custo misto = parcela em dinheiro + milhas usadas * custo por milha
valor por milha misto = (tarifa integral - parcela em dinheiro) / milhas usadas
```

Ela so e recomendada quando cabe no saldo ou transferencia disponivel, gera economia, preserva um valor minimo por milha e supera as alternativas viaveis.

## Avisos de transferencias bonificadas

As campanhas cadastradas ficam em `~/.local/share/milhacerta/promotions.json` no Linux (ou no diretorio definido por `MILHACERTA_DATA_DIR`). O aplicativo classifica cada uma como futura, ativa ou encerrada e avisa quando faltam ate tres dias.

Os alertas sao locais: aparecem quando o MilhaCerta esta aberto. Eles nao consultam campanhas automaticamente e nao enviam notificacoes com o programa fechado. Sempre confirme cadastro previo, limite, validade das milhas bonificadas e prazo de credito.
