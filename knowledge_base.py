from __future__ import annotations


AWARD_SEARCH_GUIDE = {
    "seats_aero": {
        "name": "Seats.aero",
        "use_for": [
            "Pesquisar disponibilidade award por programa, regiao, cabine e faixa de datas.",
            "Maximizar origem e destino usando multiplos IATAs ou codigos multi-cidade.",
            "Criar alertas quando a rota, cabine ou numero de assentos ainda nao apareceu.",
            "Cruzar o achado com o programa emissor antes de transferir pontos.",
        ],
        "multi_city_codes": {
            "AAH": "major hubs da American Airlines",
            "UAH": "major hubs da United",
            "ASA": "grandes aeroportos da Asia",
            "CAR": "grandes aeroportos do Caribe",
            "EUR": "grandes aeroportos da Europa",
            "SAM": "grandes aeroportos da America do Sul",
        },
        "search_filters": [
            "voo direto",
            "companhia especifica",
            "numero minimo de assentos",
            "cabine",
            "faixa de datas",
            "multiplas origens e destinos",
        ],
        "companion_tools": [
            "Fare Class Viewer para conferir classe tarifaria por voo.",
            "Seat Map Viewer para verificar disponibilidade de assentos por voo.",
            "Great Circle Map para medir distancia entre aeroportos.",
            "Rooms.aero para pesquisa paralela de hoteis award.",
        ],
    },
    "fare_classes": {
        "oneworld": {"first": ["Z"], "business": ["U"], "economy": ["X"]},
        "star_alliance": {"first": ["O"], "business": ["I"], "economy": ["X"]},
        "skyteam": {"business": ["O"], "economy": ["X"]},
        "jal": {"first": ["A"]},
        "etihad": {"first": ["O"], "business": ["I"], "economy": ["N"]},
        "emirates": {"first": ["Z"], "business": ["D"], "economy": ["S"]},
        "azul": {"business": ["R"], "economy": ["V"]},
        "delta": {"business": ["O"], "economy": ["N"]},
        "aer_lingus": {"business": ["U"], "economy": ["G"]},
    },
    "wildcard_programs": [
        {
            "program": "aadvantage",
            "name": "AAdvantage",
            "watch_for": "Oneworld, tabela fixa da LATAM para parceiras elegiveis e cabines premium.",
        },
        {
            "program": "mileageplus",
            "name": "MileagePlus",
            "watch_for": "Star Alliance, Azul e rastreamento amplo de rotas parceiras.",
        },
        {
            "program": "virgin_flying_club",
            "name": "Virgin Flying Club",
            "watch_for": "SkyTeam, LATAM, Delta e oportunidades AF/KLM para Alemanha.",
        },
        {
            "program": "aeroplan",
            "name": "Aeroplan",
            "watch_for": "Star Alliance, Azul, GOL, Emirates, Etihad e primeira classe quando disponivel.",
        },
        {
            "program": "atmos_rewards",
            "name": "Atmos Rewards",
            "watch_for": "Oneworld e parceiras como Aer Lingus em rotas elegiveis.",
        },
        {
            "program": "qatar_privilege_club",
            "name": "Privilege Club",
            "watch_for": "LATAM em alta temporada, Qatar e disponibilidade via Avios.",
        },
        {
            "program": "connectmiles",
            "name": "ConnectMiles",
            "watch_for": "GOL, Azul e Star Alliance quando a rota aparece com custo competitivo.",
        },
    ],
    "guardrails": [
        "Nao transfira por impulso: primeiro encontre disponibilidade real e confirme taxas.",
        "Use o Seats.aero para descobrir disponibilidade, mas valide a emissao no programa final.",
        "Valores fixos citados em materiais de aula envelhecem; use como pista de pesquisa, nao como verdade automatica.",
    ],
}


TERMS_GLOSSARY = {
    "core_terms": [
        {"term": "Milha", "meaning": "Moeda de programa de fidelidade usada para emitir passagens, produtos ou servicos.", "example": "25.000 milhas para um voo GRU-REC."},
        {"term": "Ponto", "meaning": "Moeda de banco, cartao ou programa flexivel que pode virar milha ou desconto.", "example": "10.000 pontos Livelo transferidos para uma companhia."},
        {"term": "Milheiro", "meaning": "Lote de 1.000 milhas ou pontos usado para comparar custo e valor.", "example": "R$ 20 por milheiro equivale a 2 centavos por milha."},
        {"term": "CPM", "meaning": "Centavos por milha. Mede quanto valor uma milha entrega ou quanto ela custou.", "example": "Uma passagem de R$ 1.000 por 50.000 milhas gera 2 cpm antes das taxas."},
        {"term": "Award", "meaning": "Disponibilidade de passagem ou hospedagem emitida com pontos/milhas.", "example": "Award em executiva achado no Seats.aero."},
        {"term": "YQ", "meaning": "Taxa de combustivel ou sobretaxa cobrada por alguns programas em emissoes parceiras.", "example": "Um voo barato em milhas pode ficar ruim se tiver YQ alta."},
        {"term": "Stopover", "meaning": "Parada longa permitida em uma cidade intermediaria dentro da mesma emissao.", "example": "Ficar alguns dias em Lisboa antes de seguir para Paris."},
        {"term": "Open jaw", "meaning": "Viagem em que a cidade de chegada e diferente da cidade de retorno.", "example": "Ida para Madri e volta saindo de Barcelona."},
    ],
    "acronyms": [
        {"code": "IATA", "meaning": "Codigo de tres letras de aeroporto ou companhia.", "example": "GRU, REC, GIG."},
        {"code": "ICAO", "meaning": "Codigo tecnico de quatro letras usado em aviacao.", "example": "SBGR para Guarulhos."},
        {"code": "YQ", "meaning": "Taxa de combustivel ou sobretaxa cobrada por alguns programas.", "example": "YQ alta pode tornar uma emissao ruim mesmo com poucas milhas."},
        {"code": "J", "meaning": "Classe executiva em linguagem comum de milhas.", "example": "Procurar award em J para voar executiva."},
        {"code": "F", "meaning": "Primeira classe.", "example": "Award em F e raro e geralmente exige validacao rapida."},
        {"code": "Y", "meaning": "Economica.", "example": "Y pode aparecer em mapas de classe tarifaria."},
        {"code": "OW", "meaning": "Oneworld, alianca da American, British, Iberia, Qatar e outras.", "example": "Pesquisar parceiro OW antes de transferir pontos."},
        {"code": "SA", "meaning": "Star Alliance, alianca da United, TAP, Copa, Turkish e outras.", "example": "Disponibilidade SA pode aparecer via Aeroplan ou LifeMiles."},
        {"code": "ST", "meaning": "SkyTeam, alianca da Air France/KLM, Delta e outras.", "example": "Flying Blue e Virgin podem ajudar em rotas ST."},
    ],
    "seats_aero_codes": [
        {"code": "AAH", "meaning": "Hubs principais da American Airlines.", "use": "Abrir busca para multiplas origens/destinos Oneworld."},
        {"code": "UAH", "meaning": "Hubs principais da United.", "use": "Investigar rotas Star Alliance e conexoes nos EUA."},
        {"code": "EUR", "meaning": "Grandes aeroportos da Europa.", "use": "Ampliar destino quando qualquer cidade europeia serve."},
        {"code": "SAM", "meaning": "Grandes aeroportos da America do Sul.", "use": "Ampliar pesquisa regional."},
        {"code": "ASA", "meaning": "Grandes aeroportos da Asia.", "use": "Buscar disponibilidade para Asia sem travar em uma cidade."},
        {"code": "CAR", "meaning": "Grandes aeroportos do Caribe.", "use": "Pesquisar rotas de lazer com datas flexiveis."},
    ],
}


PUBLIC_RULE_VALIDATION = {
    "checked_on": "2026-06-23",
    "shopping_and_buying_miles": [
        {
            "program": "LATAM Pass",
            "finding": "Milhas LATAM Pass têm validade geral de 36 meses, renovável conforme regras do programa; o Shopping LATAM Pass permite acumular e resgatar milhas em produtos/vouchers, com preços dinâmicos por oferta.",
            "source_url": "https://latampass.latam.com/pt_br/descubra-latam-pass/termos-e-condicoes",
            "use_in_app": "Tratar compra com milhas como cotacao individual, nunca como tabela fixa.",
        },
        {
            "program": "Smiles",
            "finding": "Milhas de Compra de Milhas têm validade própria de 12 meses; milhas do Shopping Smiles e bônus de shopping têm prazos diferentes por categoria/produto.",
            "source_url": "https://www.smiles.com.br/validade-de-milhas",
            "use_in_app": "Exigir validade e custo informados pelo usuario quando houver compra ou bonus de milhas.",
        },
        {
            "program": "Azul Fidelidade",
            "finding": "A página oficial de compra de pontos informa aquisição entre 1.000 e 100.000 pontos em um período de 12 meses; compras em pontos e pontos + dinheiro devem ocorrer nos canais oficiais.",
            "source_url": "https://www.voeazul.com.br/br/pt/programa-fidelidade/comprar-pontos",
            "use_in_app": "Evitar regras fixas de preço e reforçar validação no canal oficial antes de emitir.",
        },
        {
            "program": "Livelo",
            "finding": "O regulamento geral indica validade padrão de 24 meses para pontos de atividades/campanhas administradas pela Livelo, salvo exceção da ação.",
            "source_url": "https://www.livelo.com.br/regulamentos/programa-pontos-livelo",
            "use_in_app": "Registrar campanhas como dados manuais com prazo e regulamento próprios.",
        },
    ],
    "hotel_rules": [
        {
            "program": "Marriott Bonvoy",
            "finding": "Stay for 5, Pay for 4: a menor noite em pontos fica gratuita a cada cinco noites consecutivas elegíveis com pontos.",
            "source_url": "https://help.marriott.com/s/article/stay-for-5-pay-for-4-benefit",
            "use_in_app": "Manter quinta noite grátis como benefício condicional e elegível por reserva.",
        },
        {
            "program": "Hilton Honors",
            "finding": "Quinta noite grátis exige standard room reward de cinco ou mais noites usando 100% pontos; benefício é de membros elite.",
            "source_url": "https://www.hilton.com/en/help-center/hilton-honors-benefits/redeem-a-fifth-night-free/",
            "use_in_app": "Mostrar como benefício condicionado a status e standard reward.",
        },
        {
            "program": "IHG Ambassador",
            "finding": "A noite de fim de semana gratuita do Ambassador vale na segunda noite de uma estadia paga mínima de duas noites na tarifa específica Ambassador Complimentary Weekend Night.",
            "source_url": "https://www.ihg.com/intercontinental/content/us/en/ambassador/terms-conditions",
            "use_in_app": "Não tratar como noite grátis geral do IHG One Rewards.",
        },
        {
            "program": "ALL Accor",
            "finding": "1.000 pontos Reward equivalem a 20 euros em estadias elegíveis; pontos podem pagar parte ou todo o valor quando permitido.",
            "source_url": "https://all.accor.com/loyalty-program/use/booking-with-points/index.en.shtml",
            "use_in_app": "Tratar ALL como desconto de valor relativamente previsível, condicionado a tarifa e propriedade.",
        },
    ],
}


PROGRAM_RESEARCH_BASE = {
    "region_playbooks": {
        "south_america": {
            "primary_programs": ["LATAM Pass", "Smiles", "Azul Fidelidade"],
            "research_programs": ["Executive Club", "Privilege Club", "Iberia Plus", "Mileage Plan", "LifeMiles", "Aeroplan", "ConnectMiles"],
            "notes": [
                "Compare programas nacionais com alternativas internacionais antes de transferir.",
                "Para trechos curtos ou regionais, investigue tambem programas Avios e parceiros Oneworld.",
            ],
        },
        "north_america": {
            "primary_programs": ["LATAM Pass", "Smiles", "Azul Fidelidade"],
            "research_programs": ["AAdvantage", "Aeroplan", "Privilege Club", "Iberia Plus", "ConnectMiles"],
            "notes": [
                "Brasil-EUA pode aparecer em tabelas fixas ou dinamicas; compare sempre com dinheiro.",
                "Cabine premium costuma exigir validacao em mais de uma ferramenta award.",
            ],
        },
        "europe": {
            "primary_programs": ["LATAM Pass", "Smiles", "Azul Pelo Mundo"],
            "research_programs": ["TAP Miles&Go", "Flying Blue", "Executive Club", "Aeroplan", "LifeMiles", "Miles&More"],
            "notes": [
                "Europa exige comparar taxa, combustivel, conexoes e disponibilidade por parceira.",
                "Avios, TAP, Flying Blue e Aeroplan podem funcionar como planos alternativos dependendo da rota.",
            ],
        },
    },
    "program_notes": {
        "azul_fidelidade": [
            "Pesquisar Azul Pelo Mundo e parceiros internacionais como Emirates, Turkish, Air Canada, United, TAP e Copa.",
            "Usar Seats.aero e site da United para localizar disponibilidade em parceiras.",
            "Usar letras V e R apenas como pistas herdadas dos materiais; confirme classe e regra no canal oficial.",
        ],
        "latam_pass": [
            "Comparar tabela dinamica com oportunidades em parceiras antes de emitir; tabelas fixas citadas nos materiais sao referencia de pesquisa.",
            "Pesquisar parceiras como Qatar, Delta, Iberia, British, Lufthansa, Swiss e JAL conforme rota.",
            "Anotar dados completos do voo antes de acionar atendimento ou tentar emissao em parceira.",
        ],
        "smiles": [
            "Tratar beneficios extras como Uber, combustivel, ingressos e cruzeiros como geracao de valor separada da emissao.",
            "Confirmar taxas e disponibilidade em parceiras antes de comprar ou transferir pontos.",
        ],
        "connectmiles": [
            "Pesquisar GOL, Azul, Copa e Star Alliance como plano B quando programas nacionais nao mostram boa opcao.",
            "Comparar transferencia Livelo/Esfera e eventual desagio antes de concluir que a tabela e vantajosa.",
        ],
        "aeroplan": [
            "Pesquisar Star Alliance, Azul, GOL, Emirates e Etihad.",
            "Verificar stopover, taxas e restricoes por regiao antes de precificar como vantagem real.",
        ],
        "avios_programs": [
            "Usar Iberia, British Airways, Qatar e Finnair como alternativas de pesquisa, especialmente em Oneworld.",
            "Confirmar conversao, desagio e possibilidade de combinar Avios antes de mover pontos.",
        ],
    },
    "guardrails": [
        "Pesquisar disponibilidade antes de transferir pontos.",
        "Comparar pontos bancarios consumidos, nao apenas milhas recebidas apos bonus.",
        "Tratar tabela fixa, valores de rota e vouchers como referencias que exigem confirmacao atual.",
        "Confirmar se ha taxa de combustivel YQ repassada pelo programa emissor.",
        "Sempre comparar trecho so ida e ida e volta quando o programa precifica de forma diferente.",
    ],
}


VALUE_GENERATION_BASE = {
    "bank_transfer_notes": [
        "Programas brasileiros como TAP Miles&Go, Smiles, LATAM Pass e Azul costumam ser caminhos naturais para pontos bancarios, mas bonus e proporcao precisam ser informados no momento da simulacao.",
        "Programas Avios podem ampliar flexibilidade internacional, mas podem ter desagio maior conforme a origem dos pontos.",
        "Aeroplan, LifeMiles, ConnectMiles e AAdvantage devem ser avaliados pelo custo total, taxa e disponibilidade, nao so pela tabela.",
        "Compra de pontos ou milhas deve entrar com custo, validade e limite atuais do regulamento da oferta.",
    ],
    "shopping_redemption_notes": [
        "Resgates em shopping, vouchers e produtos devem ser calculados pelo valor final em dinheiro dividido pelas milhas exigidas.",
        "Coparticipacao, frete, cupom, gift card e prazo de entrega reduzem o valor real do resgate.",
        "Ofertas de shopping mudam rapidamente; use dados do checkout no dia da compra.",
    ],
    "hotel_channels": [
        "Hoteis.com, Booking.com, Airbnb, Rocketmiles e Rooms.aero podem gerar valor, mas devem ser comparados com reserva direta e beneficios de status.",
        "Reservas por terceiros podem perder noites qualificaveis, pontos de rede, reconhecimento de status e beneficios de elite.",
        "ALL, Hilton, IHG, Marriott e Melia exigem conferir se a tarifa permite pontos, status, upgrades, noites gratis ou pagamento com pontos.",
    ],
    "car_and_extra_channels": [
        "Aluguel de carros, compras bonificadas, restaurantes, combustivel, ingressos e cruzeiros podem gerar milhas, mas entram como ganho acessorio.",
        "O valor acessorio so deve ser contabilizado se o usuario realmente usaria o servico e conseguiria resgatar os pontos depois.",
    ],
    "hotel_guardrails": [
        "Calcular valor do milheiro antes de comprar pontos de hotel.",
        "Comparar dinheiro, pontos, cashback, pontos gerados e beneficios usados na estadia.",
        "Beneficios como upgrade, cafe e late checkout so entram no valor se forem provaveis e uteis para aquela viagem.",
        "Quinta noite gratis e transferencia entre contas podem mudar a conta, mas exigem regra atual do programa.",
    ],
    "program_value_paths": [
        {"program": "Smiles", "paths": ["Shopping Smiles, transferencia bonificada, bancos e cartao Smiles.", "Voar GOL e parceiras.", "Uber, PaGol, parques, cruzeiros, Premmia, Shell Box, Estapar, cambio, carros, hoteis, Mobifacil e Clube Smiles."]},
        {"program": "LATAM Pass", "paths": ["Compras bonificadas e transferencia bonificada.", "Voar LATAM, usar bancos parceiros, cartao LATAM Pass e compra direta de pontos.", "ALL, Hoteis.com, Booking.com, Marriott Bonvoy, Movida, Rentalcars e Km de Vantagens."]},
        {"program": "Azul Fidelidade", "paths": ["Compras bonificadas, transferencias de bancos e cartao Azul.", "Compra direta de pontos e Clube Tudo Azul.", "Azul Viagens, hoteis, pacotes, cruzeiros, ingressos, aluguel de carro e ALL."]},
        {"program": "Livelo", "paths": ["Acumular por cartoes, clube, shopping e campanhas bonificadas.", "Transferir para programas aereos somente depois de encontrar disponibilidade.", "Comparar desagio, bonus, validade e custo por milheiro antes de converter."]},
        {"program": "Esfera", "paths": ["Acumular por cartoes Santander, shopping e clube.", "Transferir para Smiles, LATAM Pass, Azul, TAP Miles&Go, Iberia e British conforme campanha.", "Medir o desagio real quando a proporcao nao for 1:1."]},
        {"program": "Membership Rewards", "paths": ["Acumular por cartoes American Express elegiveis.", "Transferir para parceiros aereos e hoteleiros quando a proporcao for competitiva.", "Usar como moeda flexivel para Avios, LifeMiles, Aeroplan e programas internacionais."]},
        {"program": "AAdvantage", "paths": ["Cartao AAdvantage, compra de milhas e voo American Airlines/parceiras.", "Transferencia sazonal Esfera quando disponivel.", "AAdvantage Shopping, Dining, hoteis, locadoras e cruzeiros."]},
        {"program": "Aeroplan", "paths": ["Voar GOL, Azul e Air Canada.", "Comprar pontos e transferir Membership Rewards, ALL, IHG e Marriott.", "Aeroplan eStore, Rocketmiles, Hotel & Car Search, Viator e GetYourGuide."]},
        {"program": "MileagePlus", "paths": ["Voar United e Star Alliance.", "Usar parceiros de hotel, carro e shopping United quando houver bonus.", "Pesquisar disponibilidade saver antes de transferir ou comprar pontos."]},
        {"program": "Delta SkyMiles", "paths": ["Voar Delta, LATAM e parceiras SkyTeam.", "Acumular por cartoes, shopping, hoteis e locadoras elegiveis.", "Comparar com Flying Blue e Virgin antes de assumir que SkyMiles e o melhor caminho."]},
        {"program": "Mileage Plan", "paths": ["Voar LATAM e parceiras Oneworld.", "Transferir pontos de IHG Rewards e Marriott Bonvoy.", "Usar Kaligo, Rocketmiles, Mileage Plan Shopping e Viator."]},
        {"program": "LifeMiles", "paths": ["Voar GOL, Avianca e Star Alliance.", "Transferir Membership Rewards, ALL, Wyndham, IHG, Marriott, Hyatt e Best Western.", "Usar Club LifeMiles, hoteis, locadoras e compra de milhas."]},
        {"program": "ConnectMiles", "paths": ["Transferir Livelo, Esfera e American Express elegivel.", "Voar GOL, Azul, Copa e Star Alliance.", "Comprar milhas, transferir Marriott/Melia, alugar carro e reservar hoteis parceiros."]},
        {"program": "Aeromexico Rewards", "paths": ["Voar Aeromexico e parceiras SkyTeam.", "Usar hoteis, locadoras e campanhas de parceiros quando houver bonus.", "Comparar emissao SkyTeam com Flying Blue, Delta e Virgin."]},
        {"program": "Aerolineas Plus", "paths": ["Voar Aerolineas Argentinas e SkyTeam.", "Usar parceiros de hotel, carro e compras quando o bonus compensar.", "Pesquisar rotas regionais na America do Sul antes de transferir."]},
        {"program": "TAP Miles&Go", "paths": ["Voar GOL, TAP e Star Alliance.", "Transferir C6 Atomos, Caixa, Porto, Itau, PAN, Esfera, BTG TAP e American Express elegivel.", "Comprar pontos e assinar Club TAP Miles&Go."]},
        {"program": "Flying Blue", "paths": ["Voar Air France, KLM, GOL e SkyTeam.", "Aproveitar Promo Rewards quando a rota e cabine fizerem sentido.", "Acumular por cartoes, hoteis, locadoras e parceiros de viagem elegiveis."]},
        {"program": "Miles & More", "paths": ["Voar Lufthansa Group, LOT, SWISS, Austrian e Star Alliance.", "Acumular por hoteis, carros, shopping e cartoes elegiveis.", "Conferir sobretaxas antes de valorizar cabines premium."]},
        {"program": "Iberia Plus", "paths": ["Transferir Esfera, Livelo e Membership Rewards quando a proporcao fizer sentido.", "Voar LATAM, Vueling, Aer Lingus, British Airways, Qatar e Finnair.", "Combinar Avios, comprar pontos, usar hoteis, Iberia eStore e parceiros na Espanha."]},
        {"program": "Executive Club", "paths": ["Combinar Avios de Iberia, Qatar e ALL.", "Voar LATAM e Oneworld.", "Usar shopping BA, Avios Subscription, hoteis, Avis, Budget, Heathrow Express, Cabify e Red by Dufry."]},
        {"program": "Privilege Club", "paths": ["Combinar Avios de ALL e Executive Club.", "Voar LATAM, Virgin, JetBlue, Bangkok Airways, Oneworld e Oman Air.", "Membership Rewards, ALL, Hilton, Marriott, Booking, Kaligo, Rocketmiles, locadoras e Qatar Duty Free."]},
        {"program": "Finnair Plus", "paths": ["Combinar e usar Avios em rotas Oneworld.", "Voar Finnair, British, Iberia, Qatar e parceiras.", "Avaliar trechos Europa/Asia e conexoes via Helsinki."]},
        {"program": "EuroBonus", "paths": ["Voar SAS e parceiras SkyTeam/regionais conforme regra vigente.", "Acumular por cartoes, hoteis e locadoras disponiveis.", "Comparar disponibilidade com Flying Blue e Delta em rotas SkyTeam."]},
        {"program": "Virgin Flying Club", "paths": ["Voar Virgin Atlantic, Delta, Air France, KLM e parceiras.", "Usar sweet spots de parceiras somente com disponibilidade confirmada.", "Acumular por cartoes, hoteis, shopping e compra de pontos."]},
        {"program": "Miles&Smiles", "paths": ["Voar Turkish Airlines e Star Alliance.", "Acumular por hoteis, locadoras e parceiros do programa.", "Pesquisar cabines premium Star Alliance com atencao a taxas e regras."]},
        {"program": "Volare", "paths": ["Voar ITA Airways e parceiras SkyTeam conforme elegibilidade.", "Acumular por cartoes, hoteis, locadoras e parceiros italianos.", "Comparar rotas via Roma/Milao com Flying Blue e Delta."]},
        {"program": "Emirates Skywards", "paths": ["Voar Emirates e parceiras como Qantas e algumas companhias regionais.", "Acumular por cartoes, hoteis, locadoras e shopping Skywards.", "Conferir taxas, disponibilidade e custo total antes de transferir."]},
        {"program": "Etihad Guest", "paths": ["Voar Etihad e parceiras pontuais como American, Air Canada e Virgin Australia.", "Acumular por cartoes, hoteis, locadoras e compra de milhas.", "Validar tabela da companhia operadora antes de emitir."]},
        {"program": "AlFursan", "paths": ["Voar Saudia e SkyTeam.", "Acumular por hoteis, locadoras e parceiros regionais.", "Comparar com Flying Blue e Virgin em rotas SkyTeam."]},
        {"program": "Royal Club", "paths": ["Voar Royal Jordanian e Oneworld.", "Acumular por hoteis, carros e parceiros elegiveis.", "Usar como alternativa de pesquisa para Oriente Medio e conexoes Oneworld."]},
        {"program": "Safar Flyer", "paths": ["Voar Royal Air Maroc e Oneworld.", "Acumular por hoteis, locadoras e parceiros locais.", "Pesquisar Brasil/Europa/Africa quando rotas via Casablanca fizerem sentido."]},
        {"program": "KrisFlyer", "paths": ["Voar Singapore Airlines e Star Alliance.", "Transferir pontos flexiveis internacionais e hoteis elegiveis.", "Pesquisar cabines premium e rotas Asia/Pacifico com disponibilidade confirmada."]},
        {"program": "Cathay", "paths": ["Voar Cathay Pacific e Oneworld.", "Acumular por hoteis, shopping, restaurantes e parceiros Asia Miles.", "Comparar com Avios, AAdvantage e Qantas em rotas Oneworld."]},
        {"program": "ANA Mileage Club", "paths": ["Voar ANA e Star Alliance.", "Acumular por cartoes, hoteis, locadoras e parceiros japoneses.", "Pesquisar ida e volta e regras de stopover antes de transferir."]},
        {"program": "JAL Mileage Bank", "paths": ["Voar Japan Airlines e Oneworld.", "Acumular por hoteis, locadoras e parceiros JAL.", "Comparar com AAdvantage, Cathay e Avios em rotas Asia/Oneworld."]},
        {"program": "SKYPASS", "paths": ["Voar Korean Air e SkyTeam.", "Acumular por hoteis, locadoras e parceiros coreanos.", "Comparar com Flying Blue, Delta e Virgin antes de emitir."]},
        {"program": "Infinity MileageLands", "paths": ["Voar EVA Air e Star Alliance.", "Acumular por hoteis, locadoras e parceiros asiaticos.", "Pesquisar Asia e conexoes Star Alliance com Aeroplan e LifeMiles como comparacao."]},
        {"program": "Qantas Frequent Flyer", "paths": ["Voar Qantas, Emirates e Oneworld.", "Acumular por hoteis, shopping, locadoras e parceiros australianos.", "Comparar com Avios e AAdvantage em rotas Oneworld."]},
        {"program": "Velocity Frequent Flyer", "paths": ["Voar Virgin Australia e parceiras.", "Acumular por hoteis, carros, shopping e parceiros australianos.", "Comparar Etihad, Singapore e Qatar quando houver parceria elegivel."]},
        {"program": "Airpoints", "paths": ["Voar Air New Zealand e Star Alliance.", "Acumular por hoteis, locadoras e parceiros locais.", "Usar como referencia para Pacifico, sempre comparando dinheiro e Star Alliance."]},
        {"program": "ALL - Accor Live Limitless", "paths": ["Acumular em estadias Accor e parceiros.", "Converter pontos para programas aereos quando a proporcao e o objetivo compensarem.", "Usar pontos como desconto em hospedagem antes de transferir sem emissao."]},
        {"program": "Marriott Bonvoy", "paths": ["Acumular em estadias, cartoes e parceiros Marriott.", "Transferir para companhias aereas quando o bonus por lote fizer sentido.", "Comparar uso em hotel versus milhas antes de converter."]},
        {"program": "Hilton Honors", "paths": ["Acumular em estadias, cartoes, promos e parceiros.", "Usar quinta noite gratis quando houver status e award padrao.", "Comparar compra de pontos com diaria em dinheiro antes de emitir."]},
        {"program": "World of Hyatt", "paths": ["Acumular em estadias Hyatt, cartoes e parceiros.", "Usar pontos em hoteis com boa relacao cash/pontos.", "Evitar transferir para milhas salvo caso especifico de alto valor."]},
    ],
}


KNOWLEDGE_SOURCES = [
    {
        "file": "Seats.Aero - MindMeister Mapa mental.pdf",
        "origin": r"C:\Users\wowem\Downloads\Seats.Aero - MindMeister Mapa mental.pdf",
        "pages": 1,
        "status": "incorporated",
        "used_for": [
            "guia de pesquisa award no Seats.aero",
            "codigos multi-cidade",
            "classes tarifarias por alianca/parceira",
            "programas coringa para investigacao",
        ],
    },
    {
        "file": "Slides--Modulo--1.pdf",
        "origin": r"C:\Users\wowem\Downloads\Slides--Modulo--1.pdf",
        "pages": 24,
        "status": "limited_text_extracted",
        "used_for": [
            "principio operacional de evitar transferencia ou emissao impulsiva",
            "confirmacao do tema HUB DE MILHAS: viajar mais, melhor e mais barato",
        ],
        "note": "O PDF parece ser majoritariamente imagem; o texto recuperavel foi limitado.",
    },
    {
        "file": "Azul.odt",
        "origin": r"C:\Users\wowem\OneDrive\Documentos\Azul.odt",
        "status": "incorporated",
        "used_for": [
            "Azul Pelo Mundo",
            "parceiros internacionais",
            "pesquisa em Seats.aero e United",
            "classes V e R como pistas de disponibilidade",
        ],
    },
    {
        "file": "Estudo milhas 1.odt",
        "origin": r"C:\Users\wowem\OneDrive\Documentos\Estudo milhas 1.odt",
        "status": "incorporated",
        "used_for": [
            "geracao de valor",
            "programas por regiao",
            "hoteis e canais de acumulacao",
            "programas internacionais de pesquisa",
            "alertas sobre transferencias e tabelas",
        ],
    },
    {
        "file": "FInal modulo1.odt",
        "origin": r"C:\Users\wowem\OneDrive\Documentos\FInal modulo1.odt",
        "status": "incorporated",
        "used_for": [
            "principios de planejamento de emissao",
            "comparacao entre programas nacionais e internacionais",
        ],
    },
    {
        "file": "latampass.odt",
        "origin": r"C:\Users\wowem\OneDrive\Documentos\latampass.odt",
        "status": "incorporated",
        "used_for": [
            "tabela dinamica versus tabela fixa LATAM Pass",
            "parceiros de pesquisa",
            "validacao de voo antes da emissao",
        ],
    },
    {
        "file": "metabuscadores.odt",
        "origin": r"C:\Users\wowem\OneDrive\Documentos\metabuscadores.odt",
        "status": "incorporated",
        "used_for": [
            "fluxo de pesquisa com Seats.aero, ITA Matrix e ferramentas award",
            "comparacao de dinheiro versus milhas",
        ],
    },
    {
        "file": "modulo2.odt",
        "origin": r"C:\Users\wowem\OneDrive\Documentos\modulo2.odt",
        "status": "incorporated",
        "used_for": [
            "reforco de metabuscadores",
            "uso de Seats.aero como ferramenta de apoio",
        ],
    },
    {
        "file": "geraçao de valor em todos os programas.odt",
        "origin": r"C:\Users\wowem\OneDrive\Desktop\milhas\geraçao de valor em todos os programas.odt",
        "status": "incorporated",
        "used_for": [
            "aba de geracao de valor por programa",
            "fontes de acumulo por voo, transferencia, hoteis, shopping, locadoras e canais extras",
            "TAP Miles&Go, LifeMiles, Mileage Plan, Avios, LATAM Pass, Smiles, Azul, AAdvantage, ConnectMiles, Privilege Club e Aeroplan",
        ],
    },
]
