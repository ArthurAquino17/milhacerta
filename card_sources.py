from __future__ import annotations

from copy import deepcopy
from typing import Any


SOURCE_CHECKED_AT = "2026-07-07"
GENERIC_BENEFIT_IDS = {
    "airport_lounge",
    "travel_insurance",
    "co_branded_travel",
    "flexible_transfer",
    "no_annual_fee",
}


def official_profile_for_card(card: dict[str, Any]) -> dict[str, Any]:
    profile = OFFICIAL_CARD_PROFILES.get(str(card.get("id", "")))
    if profile:
        return deepcopy(profile)
    if str(card.get("source_url", "")).strip() or str(card.get("source_program", "")).strip():
        return {}
    return deepcopy(PROGRAM_FALLBACK_PROFILES.get(str(card.get("linked_program_id", "")), {}))


def is_generic_benefit_list(benefits: Any) -> bool:
    if not isinstance(benefits, list) or not benefits:
        return True
    ids = {str(item.get("id", "")).strip() for item in benefits if isinstance(item, dict)}
    return bool(ids) and ids <= GENERIC_BENEFIT_IDS


def _benefit(
    benefit_id: str,
    label: str,
    category: str,
    estimated_value: float = 0,
    quantity: int = 1,
    notes: str = "",
    *,
    minimum_spend: float = 0,
    period_months: int = 12,
    discount_percent: float = 0,
    feeds_decision: bool = True,
) -> dict[str, Any]:
    return {
        "id": benefit_id,
        "label": label,
        "category": category,
        "estimated_value": estimated_value,
        "quantity": quantity,
        "discount_percent": discount_percent,
        "minimum_spend": minimum_spend,
        "period_months": period_months,
        "feeds_decision": feeds_decision,
        "notes": notes,
    }


def _profile(
    source_program: str,
    source_url: str,
    benefits: list[dict[str, Any]],
    *,
    earning_rate: float | None = None,
    annual_fee: float | None = None,
    fee_policy: dict[str, Any] | None = None,
    source_confidence: str = "official",
) -> dict[str, Any]:
    profile: dict[str, Any] = {
        "source_program": source_program,
        "source_url": source_url,
        "source_checked_at": SOURCE_CHECKED_AT,
        "source_confidence": source_confidence,
        "benefits": benefits,
    }
    if earning_rate is not None:
        profile["earning_rate"] = earning_rate
    if annual_fee is not None:
        profile["annual_fee"] = annual_fee
    if fee_policy:
        profile["fee_policy"] = fee_policy
    return profile


def _fee(
    *,
    annual_fee: float | None = None,
    monthly_fee: float | None = None,
    minimum_spend: float = 0,
    partial_discount_minimum_spend: float = 0,
    waiver_discount_percent: float = 0,
    partial_discount_percent: float = 0,
    discount_quantity: int = 12,
    notes: str = "",
) -> dict[str, Any]:
    policy: dict[str, Any] = {
        "minimum_spend": minimum_spend,
        "partial_discount_minimum_spend": partial_discount_minimum_spend,
        "waiver_discount_percent": waiver_discount_percent,
        "partial_discount_percent": partial_discount_percent,
        "discount_quantity": discount_quantity,
        "minimum_spend_period": "monthly",
        "notes": notes,
    }
    if annual_fee is not None:
        policy["annual_fee"] = annual_fee
    if monthly_fee is not None:
        policy["monthly_fee"] = monthly_fee
    return policy


AZUL_URL = "https://www.voeazul.com.br/br/pt/programa-fidelidade/azul-itau"
LATAM_URL = "https://latampass.latam.com/pt_br/latampass-itau/beneficios-visa"
LATAM_BLACK_URL = "https://latampass.latam.com/pt_br/latampass-itau/cartao-black"
SMILES_URL = "https://www.smiles.com.br/cartao-de-credito"
SMILES_SANTANDER_URL = "https://www.santander.com.br/hotsite/cartaosmiles/"
AADVANTAGE_BLACK_URL = "https://www.santander.com.br/cartao-credito-santander/aadvantage-black"
AADVANTAGE_PLATINUM_URL = "https://www.santander.com.br/cartao-credito-santander/aadvantage-platinum"
AADVANTAGE_QUARTZ_URL = "https://www.santander.com.br/cartao-credito-santander/aadvantage-gold"
BRADESCO_AETERNUM_URL = "https://banco.bradesco/cartoes/aeternum/"
BRADESCO_LIVELO_URL = "https://banco.bradesco/cartoes/hotsitefidelidade/"
BB_ALTUS_URL = "https://www.bb.com.br/site/private/cartoes/altus/"
AMEX_PLATINUM_URL = "https://banco.bradesco/html/principal/cartoes/theplatinumcard.html"
AMEX_PLATINUM_METAL_URL = "https://banco.bradesco/cartoes/theplatinumcardmetal/"
ELO_DINERS_URL = "https://www.elo.com.br/cartoes/elo-diners-club/"
SANTANDER_UNLIMITED_URL = "https://www.santander.com.br/cartao-credito-santander/unlimited"
SANTANDER_UNIQUE_URL = "https://www.santander.com.br/banco/unique-black"
SANTANDER_ESFERA_URL = "https://www.santander.com.br/cartoes-santander/esfera"
C6_CARBON_URL = "https://ajuda.c6bank.com.br/s/article/Quais-os-benef%C3%ADcios-do-cart%C3%A3o-C6-Carbon"
BTG_BLACK_URL = "https://banking.btgpactual.com/cartao-de-credito/cartao-black"
INTER_PRIME_URL = "https://inter.co/pra-voce/relacionamento/inter-prime/"
XP_CARD_URL = "https://www.xpi.com.br/produtos/cartao-de-credito/"
VISA_INFINITE_URL = "https://www.visa.com.br/pague-com-visa/cartoes/cartoes-de-credito/detalhes-visa-infinite.html"
VISA_BENEFITS_URL = "https://www.visa.com.br/pague-com-visa/cartoes/beneficios.html"
VISA_CREDIT_URL = "https://www.visa.com.br/pague-com-visa/cartoes/cartoes-de-credito.html"
NUBANK_UV_URL = "https://blog.nubank.com.br/beneficios-cartao-nubank-ultravioleta/"
REVOLUT_CREDIT_CARD_URL = "https://www.revolut.com/pt-BR/credit-cards/"


AZUL_CORE = [
    _benefit("azul_10_discount", "10% de desconto Azul", "program", 180, 1, "Passagens, Azul Viagens, Clube Azul ou compra de pontos conforme regras da Azul.", discount_percent=10),
    _benefit("azul_installments", "Parcelamento Azul em ate 6x", "program", 60, 1, "Valor apenas consultivo; vantagem depende do preco final e da forma de pagamento."),
]
AZUL_PREMIUM = AZUL_CORE + [
    _benefit("azul_checked_bag", "Bagagem despachada Azul", "airline", 140, 2, "Cortesia de bagagem depende da variante e do trecho."),
    _benefit("azul_priority", "Check-in e embarque preferenciais Azul", "airline", 90, 1, "Use apenas quando viajar Azul com elegibilidade confirmada."),
    _benefit("azul_lounge_expired", "Lounge Azul encerrado em 01/04/2026", "notice", 0, 1, "Acesso gratuito informado como encerrado; nao entra no CPM.", feeds_decision=False),
]
AZUL_PLATINUM = AZUL_CORE + [
    _benefit("azul_checked_bag", "Bagagem despachada Azul", "airline", 140, 1, "Cortesia de bagagem depende da variante e do trecho."),
    _benefit("azul_priority", "Check-in e embarque preferenciais Azul", "airline", 60, 1, "Use apenas quando viajar Azul com elegibilidade confirmada."),
    _benefit("azul_lounge_expired", "Lounge Azul encerrado em 01/04/2026", "notice", 0, 1, "Acesso gratuito informado como encerrado; nao entra no CPM.", feeds_decision=False),
]

LATAM_CORE = [
    _benefit("latam_installments", "Passagens LATAM em ate 10x", "program", 80, 1, "Beneficio financeiro depende do preco final e das parcelas disponiveis."),
    _benefit("latam_welcome_bonus", "Bonus de boas-vindas por meta", "program", 0, 1, "Bonus condicional ao gasto por fatura nos primeiros meses; nao abatido automaticamente.", feeds_decision=False),
    _benefit("latam_itau_discounts", "Descontos e promocoes Itau/LATAM", "program", 120, 1, "Use como estimativa conservadora para descontos que voce realmente aproveitaria."),
]
LATAM_PREMIUM = LATAM_CORE + [
    _benefit("latam_priority", "Check-in e embarque preferenciais", "airline", 120, 1, "Benefício oficial do cartão LATAM Pass Itaú."),
    _benefit("latam_upgrade_coupons", "Trechos de upgrade de cabine", "airline", 180, 4, "Platinum: 3 trechos na América do Sul e 1 fora da América do Sul."),
    _benefit("latam_points_discounts", "30% de desconto na compra de pontos", "program", 90, 1, "Benefício oficial LATAM Pass Itaú."),
    _benefit("latam_reserve_installments", "Passagens LATAM em até 10x sem juros", "program", 90, 1, "Benefício oficial do cartão LATAM Pass Itaú."),
]
LATAM_BLACK = LATAM_PREMIUM + [
    _benefit("latam_bonus", "Milhas bônus por meta de gasto", "program", 0, 1, "Bônus condicionado ao gasto por fatura nas primeiras faturas.", feeds_decision=False),
    _benefit("latam_qualifying_points", "Até 9.000 pontos qualificáveis por ano", "status", 80, 1, "Benefício oficial do LATAM Pass Itaú Black."),
    _benefit("latam_shopping_discount", "10% de desconto no Shopping LATAM Pass", "program", 90, 1, "Benefício oficial do cartão Black."),
]

SMILES_CORE = [
    _benefit("smiles_auto_credit", "Milhas creditadas direto na Smiles", "program", 0, 1, "Nao exige transferencia bancaria para a conta Smiles.", feeds_decision=False),
    _benefit("smiles_bonus_acquisition", "Milhas de aquisicao/renovacao", "program", 0, 1, "Bonus condicionado ao emissor, variante, Clube Smiles e pagamento da anuidade.", feeds_decision=False),
]
SMILES_PREMIUM = SMILES_CORE + [
    _benefit("smiles_checked_bag", "1a bagagem gratuita GOL", "airline", 140, 1, "Beneficio para variantes Platinum/Infinite conforme regras GOL Smiles."),
    _benefit("smiles_priority", "Check-in e embarque preferenciais GOL", "airline", 70, 1, "Elegibilidade depende da variante ativa."),
    _benefit("smiles_gol_lounge", "GOL Premium Lounge", "airline", 220, 1, "Acesso pode exigir titular/acompanhante e voo elegivel."),
]

AADVANTAGE_CORE = [
    _benefit("aa_foreign_extra", "1 milha extra em compras internacionais", "program", 0, 1, "Acelerador operacional; ja deve ser refletido na pontuacao se voce ajustar a taxa.", feeds_decision=False),
    _benefit("aa_double_aa", "Milhas em dobro na American Airlines", "program", 0, 1, "Use apenas para compras elegiveis na American Airlines.", feeds_decision=False),
    _benefit("aa_no_expiration", "Milhas AAdvantage nao expiram com cartao ativo", "program", 120, 1, "Valor consultivo pela reducao de risco de expirar saldo."),
    _benefit("aa_loyalty_points", "Acumula Loyalty Points", "status", 80, 1, "Ajuda a buscar status AAdvantage se houver estrategia de AA/oneworld."),
]

LIVELO_CORE = [
    _benefit("livelo_flexibility", "Transferencia flexivel via Livelo", "transfer", 140, 1, "Permite esperar bonus e escolher parceiro aereo antes da emissao."),
    _benefit("livelo_cashback_billpay", "Uso em cashback, contas e produtos", "program", 80, 1, "Opcao de resgate alternativa quando milhas nao compensam."),
]

ESFERA_CORE = [
    _benefit("esfera_flexibility", "Transferencia flexivel via Esfera", "transfer", 120, 1, "Permite escolher entre parceiros aereos conforme campanha vigente."),
    _benefit("esfera_partner_discounts", "Descontos e parceiros Esfera", "program", 80, 1, "Valor estimado para beneficios usados em compras ou viagens."),
]

REVOLUT_ULTRA_CREDIT = [
    _benefit("revolut_revpoints_earn", "Ate 3 RevPoints por US$1 no Ultra Credit Card", "program", 0, 1, "A pagina brasileira informa que a maior taxa de ganho de referencia e a do cartao de credito Ultra.", feeds_decision=False),
    _benefit("revolut_airline_miles", "RevPoints para milhas Qatar, Iberia e Etihad", "transfer", 140, 1, "A fonte brasileira informa troca de pontos por milhas aereas de Qatar Airways, Iberia e Etihad."),
    _benefit("revolut_lounge_unlimited", "Acesso ilimitado a salas VIP no Ultra", "airline", 260, 4, "Beneficio informado para o cartao/plano Ultra; confirme termos do plano, salas VIP e elegibilidade."),
    _benefit("revolut_security", "Seguranca avancada do cartao", "security", 60, 1, "A fonte destaca recursos de protecao, como cartao virtual e congelar/descongelar no app."),
]

INTER_GOLD = [
    _benefit("inter_loop_gold", "Inter Loop com pontos no Gold", "program", 0, 1, "A pontuacao do Gold depende do débito automático da fatura.", feeds_decision=False),
    _benefit("inter_gold_mastercard", "Benefícios Mastercard Gold", "travel", 120, 1, "Inclui proteção de preço, compra protegida e garantia estendida."),
    _benefit("inter_gold_global_service", "Mastercard Global Service", "security", 60, 1, "Assistência global de emergência da bandeira."),
]

INTER_PLATINUM = [
    _benefit("inter_loop_platinum", "Inter Loop com 1 ponto a cada R$5", "program", 0, 1, "Pontuação para clientes One/Platinum com débito automático ativo.", feeds_decision=False),
    _benefit("inter_platinum_concierge", "Concierge e assistência de viagem", "travel", 120, 1, "Benefícios Mastercard Platinum para viagem e compras."),
    _benefit("inter_platinum_travel", "Seguro médico e automóvel em viagens", "travel", 140, 1, "Benefícios de viagem destacados na página do Platinum."),
]

INTER_BLACK = [
    _benefit("inter_loop_black", "1 ponto a cada R$2,50 no Inter Loop", "program", 0, 1, "Pontuação do Black conforme o programa oficial Inter Loop.", feeds_decision=False),
    _benefit("inter_black_lounge", "Sala VIP Inter e acesso Black", "airline", 220, 3, "Acesso a sala VIP em Guarulhos e benefícios de viagem do segmento Black."),
    _benefit("inter_black_duo_gourmet", "Duo Gourmet", "lifestyle", 160, 1, "Benefício de gastronomia do Inter Black."),
    _benefit("inter_black_security", "Proteção de bagagem e ATM", "security", 90, 1, "Vantagens citadas no conteúdo oficial do cartão Black."),
]

INTER_PRIME = [
    _benefit("inter_loop_prime", "1 ponto a cada R$2,50 no Prime", "program", 0, 1, "Pontuação do Prime conforme a página oficial.", feeds_decision=False),
    _benefit("inter_prime_lounge", "Salas VIP Inter e Priority Pass", "airline", 220, 3, "Acesso às salas VIP do Inter e 6 acessos Priority Pass."),
    _benefit("inter_prime_duo_gourmet", "Duo Gourmet", "lifestyle", 160, 1, "Benefício de restaurantes para clientes Prime."),
    _benefit("inter_prime_chip", "Chip internacional e cartão virtual", "security", 70, 1, "Vantagens de uso internacional destacadas pelo Inter."),
]

INTER_WIN = [
    _benefit("inter_loop_win", "1 ponto a cada R$2,00 no Win", "program", 0, 1, "Pontuação do Win conforme a página oficial.", feeds_decision=False),
    _benefit("inter_win_lounge", "Salas VIP Inter", "airline", 240, 3, "Acesso ilimitado às salas VIP do Inter para o segmento Win."),
    _benefit("inter_win_global", "Troca por milhas, dólares e investimentos", "transfer", 140, 1, "Inter Loop permite trocar por milhas, dólares e investimentos."),
]

PORTO_GOLD = [
    _benefit("porto_points_gold", "Até 1 ponto por dólar gasto", "program", 0, 1, "Pontuação oficial do Porto Bank Gold.", feeds_decision=False),
    _benefit("porto_tag_free", "Tag de pedágio grátis e sem mensalidade", "fee", 80, 1, "Benefício oficial do Gold."),
    _benefit("porto_shell", "Desconto no abastecimento Shell", "travel", 40, 1, "Benefício oficial do Porto Bank para combustíveis."),
]

PORTO_PLATINUM = [
    _benefit("porto_points_platinum", "Até 1,5 ponto por dólar gasto", "program", 0, 1, "Pontuação oficial do Porto Bank Platinum.", feeds_decision=False),
    _benefit("porto_platinum_iof", "IOF ZERO em compras internacionais", "travel", 120, 1, "Benefício oficial do Porto Bank Platinum."),
    _benefit("porto_platinum_lounge", "Sala VIP com desconto", "airline", 80, 1, "Desconto de 50% para titular e acompanhante."),
    _benefit("porto_platinum_portoplus", "Resgate por descontos em serviços Porto", "program", 80, 1, "Pontos podem virar descontos em produtos e serviços Porto."),
]

PORTO_PREMIUM = [
    _benefit("porto_points_premium", "Até 3,5 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do Porto Bank Black/Infinite.", feeds_decision=False),
    _benefit("porto_vip", "6 acessos gratuitos a salas VIP", "airline", 260, 6, "Benefício oficial da linha Black/Infinite."),
    _benefit("porto_iof_zero", "IOF ZERO em compras internacionais", "travel", 120, 1, "Benefício oficial da linha Black/Infinite."),
    _benefit("porto_resgate", "R$ 150 OFF em serviços Porto", "program", 80, 1, "Resgate oficial com pontos em seguros, financiamento ou serviços Porto."),
    _benefit("porto_tag_free", "Tag de pedágio grátis e sem mensalidade", "fee", 80, 1, "Benefício oficial da linha Porto Bank."),
]

C6_BLACK = [
    _benefit("c6_black_points", "Até 2,5 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do C6 Black.", feeds_decision=False),
    _benefit("c6_black_cashback", "Cashback de até 1,2%", "cashback", 120, 1, "Alternativa oficial de cashback do C6 Black."),
    _benefit("c6_black_lounge", "Sala VIP Mastercard Black em Guarulhos", "airline", 180, 1, "Acesso ao lounge Mastercard Black."),
    _benefit("c6_black_tag", "C6 Tag gratuita", "fee", 60, 1, "Tag grátis com gasto no crédito."),
]

C6_PLATINUM = [
    _benefit("c6_platinum_points", "Pontos que não expiram", "program", 120, 1, "Pontuação oficial do C6 Platinum.", feeds_decision=False),
    _benefit("c6_platinum_benefits", "Benefícios Mastercard Platinum", "travel", 120, 1, "Concierge, assistente de viagem e seguros Mastercard Platinum."),
    _benefit("c6_platinum_tag", "C6 Tag gratuita", "fee", 60, 1, "Tag grátis com gasto no crédito."),
]

BTG_ULTRABLUE = [
    _benefit("btg_ultra_points", "Até 3,5 pontos por dólar ou cashback de até 1,7%", "program", 0, 1, "Benefício oficial do Ultrablue.", feeds_decision=False),
    _benefit("btg_ultra_loungekey", "Acesso ilimitado à LoungeKey", "airline", 240, 1, "Acesso ilimitado às salas credenciadas LoungeKey."),
    _benefit("btg_ultra_terminal", "Terminal BTG Pactual com prioridade", "travel", 140, 1, "Entrada dedicada e desconto no terminal BTG."),
]

BANESTES_ABSOLUTO = [
    _benefit("banestes_points_no_expiration", "Pontuação sem expiração", "program", 140, 1, "Benefício de alta renda informado no RI Banestes."),
    _benefit("banestes_lounge_unlimited", "Salas VIP ilimitadas", "airline", 260, 1, "Benefício oficial do Cartão Absoluto."),
    _benefit("banestes_iof_zero", "Isenção de IOF", "travel", 100, 1, "Benefício citado no release oficial do banco."),
]

BRB_DUX = [
    _benefit("brb_dux_points", "2 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do BRB DUX.", feeds_decision=False),
    _benefit("brb_dux_vip", "Sala BRB VIP Club e LoungeKey", "airline", 240, 1, "Acesso às salas BRB VIP Club e parceiros Visa Airport Companion."),
    _benefit("brb_dux_wallets", "Carteiras digitais e click to pay", "security", 40, 1, "Benefício operacional do BRB DUX Visa."),
]

CAIXA_ICONE = [
    _benefit("caixa_icone_points", "Até 6 pontos por US$1 no exterior", "program", 0, 1, "Pontuação oficial do Ícone.", feeds_decision=False),
    _benefit("caixa_icone_fastpass", "Visa Infinite Fast Pass", "travel", 80, 1, "Fila dedicada de segurança em aeroportos elegíveis."),
    _benefit("caixa_icone_lounge", "Acesso ilimitado a salas VIP", "airline", 220, 1, "Benefício oficial da CAIXA Ícone Visa."),
    _benefit("caixa_icone_visa", "Benefícios Vai de Visa", "program", 60, 1, "Plataforma oficial de ofertas e promoções da bandeira."),
]

CAIXA_INFINITE = [
    _benefit("caixa_infinite_points", "2,3 pontos nacionais / 3,2 internacionais", "program", 0, 1, "Pontuação oficial do CAIXA Visa Infinite.", feeds_decision=False),
    _benefit("caixa_infinite_fastpass", "Visa Infinite Fast Pass", "travel", 80, 1, "Fila dedicada de segurança em aeroportos elegíveis."),
    _benefit("caixa_infinite_lounge", "Acesso ilimitado a salas VIP", "airline", 220, 1, "Benefício oficial via Visa Airport Companion e LoungeKey."),
    _benefit("caixa_infinite_protection", "Seguro Proteção de Compra e Garantia Estendida", "security", 100, 1, "Benefícios oficiais da bandeira Visa."),
]

NOMAD_EXPLORE = [
    _benefit("nomad_points", "Até 3 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do Nomad Explorer.", feeds_decision=False),
    _benefit("nomad_lounge", "Nomad Lounge ilimitado", "airline", 240, 1, "Acesso ilimitado ao Nomad Lounge e acompanhantes elegíveis."),
    _benefit("nomad_vac", "4 acessos Visa Airport Companion", "airline", 120, 4, "Benefício oficial com cartão físico cadastrado."),
    _benefit("nomad_transfers", "Transferência para Azul, Smiles e Livelo", "transfer", 120, 1, "Conversão oficial de pontos do programa."),
]

SANTANDER_BUSINESS = [
    _benefit("santander_emp_points", "1,3 ponto por dólar gasto", "program", 0, 1, "Pontuação oficial dos cartões empresariais Santander.", feeds_decision=False),
    _benefit("santander_emp_pay40", "Até 40 dias para pagar", "fee", 100, 1, "Benefício oficial para empresas."),
    _benefit("santander_emp_wallets", "Carteiras digitais e parcelamento", "security", 40, 1, "Benefícios operacionais para PJ."),
]

SANTANDER_SMILES_PLATINUM = [
    _benefit("smiles_platinum_miles", "Até 2,3 milhas por dólar", "program", 0, 1, "Pontuação oficial do Smiles Platinum.", feeds_decision=False),
    _benefit("smiles_platinum_bag", "1ª bagagem gratuita na GOL", "airline", 140, 1, "Benefício oficial para Platinum."),
    _benefit("smiles_platinum_priority", "Check-in e embarque preferenciais", "airline", 70, 1, "Benefício oficial para Platinum."),
]

SANTANDER_UNLIMITED = [
    _benefit("unlimited_points", "2,2 pontos nacionais e 3 por dólar internacional", "program", 0, 1, "Pontuação oficial do Santander Unlimited.", feeds_decision=False),
    _benefit("unlimited_lounge", "Acesso gratuito e ilimitado a salas VIP", "airline", 260, 1, "Benefício oficial do Unlimited."),
    _benefit("unlimited_guests", "8 acessos de convidado por ano", "airline", 120, 8, "Acesso oficial para convidados do cartão titular."),
    _benefit("unlimited_rewards", "Esfera e Seguro Cartão Protegido", "program", 80, 1, "Benefícios do programa Esfera e proteção oficial do cartão."),
]

SANTANDER_UNIQUE = [
    _benefit("unique_cashback", "1,2% de cashback", "cashback", 120, 1, "Versão oficial Unique Cashback."),
    _benefit("unique_lounge", "Sala Mastercard Black, LoungeKey e Visa Airport Companion", "airline", 220, 1, "Família Unique com benefícios oficiais por bandeira."),
    _benefit("unique_gol", "Acesso GOL Premium Lounge", "airline", 180, 1, "Benefício oficial informado para o cartão Unique."),
    _benefit("unique_rewards", "Esfera e benefícios premium", "program", 80, 1, "Benefícios do relacionamento Santander e da bandeira."),
]

SICOOB_BLACK = [
    _benefit("sicoob_black_lounge", "Salas VIP e experiências exclusivas", "airline", 200, 1, "Benefícios oficiais do Sicoob Mastercard Black."),
    _benefit("sicoob_black_travel", "Benefícios de viagem Mastercard Black", "travel", 120, 1, "Benefícios da bandeira Mastercard Black."),
    _benefit("sicoob_black_road", "Acesso a experiências no Brasil e exterior", "lifestyle", 80, 1, "Página oficial do cartão."),
]

SICOOB_ZENITH = [
    _benefit("sicoob_zenith_points", "4 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do Sicoob Zenith.", feeds_decision=False),
    _benefit("sicoob_zenith_fastpass", "Fast Pass", "travel", 80, 1, "Embarque mais rápido para titular e acompanhantes."),
    _benefit("sicoob_zenith_luxury", "Visa Luxury Hotel Collection", "hotel", 120, 1, "Seleção de hotéis de luxo com condições especiais."),
]

SICREDI_BLACK = [
    _benefit("sicredi_black_points", "Até 2,5 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do Mastercard Black Sicredi.", feeds_decision=False),
    _benefit("sicredi_black_lounge", "12 acessos a salas VIP", "airline", 180, 12, "Benefício oficial do Mastercard Black Sicredi."),
    _benefit("sicredi_black_rewards", "Mastercard Surpreenda", "program", 40, 1, "Benefício da bandeira Mastercard."),
]

SICREDI_VISA = [
    _benefit("sicredi_visa_points", "3 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do Sicredi Visa Infinite.", feeds_decision=False),
    _benefit("sicredi_visa_lounge", "Acesso ilimitado a salas VIP", "airline", 240, 1, "Benefício oficial do Visa Infinite Sicredi."),
    _benefit("sicredi_visa_concierge", "Concierge 24h", "travel", 90, 1, "Benefício oficial da bandeira Visa Infinite."),
]

UNICRED_IMPAR = [
    _benefit("unicred_impar_points", "Até 4,5 pontos por dólar", "program", 0, 1, "Pontuação oficial do Ímpar Unicred.", feeds_decision=False),
    _benefit("unicred_impar_lounge", "Salas VIP ilimitadas", "airline", 240, 1, "Acesso ilimitado para titular, adicionais e convidado."),
    _benefit("unicred_impar_zero_spread", "Spread zero nas compras internacionais", "travel", 80, 1, "Benefício oficial da linha Visa Unicred."),
]

UNICRED_VISA = [
    _benefit("unicred_visa_points", "Até 2,2 pontos por dólar", "program", 0, 1, "Pontuação oficial da linha Unicred Visa.", feeds_decision=False),
    _benefit("unicred_visa_concierge", "Visa Concierge e Fast Pass", "travel", 120, 1, "Benefícios oficiais da bandeira Visa."),
    _benefit("unicred_visa_cashback", "Cashback em conta", "cashback", 120, 1, "Troca de pontos por dinheiro na conta corrente."),
]

ITAU_PERSONNALITE_BLACK = [
    _benefit("itau_black_points", "Até 3 pontos por dólar", "program", 0, 1, "Versão pontos do Personnalité Black.", feeds_decision=False),
    _benefit("itau_black_cashback", "1,1% de cashback", "cashback", 120, 1, "Versão cashback do Personnalité Black."),
    _benefit("itau_black_lounge", "2 acessos LoungeKey e 6 adicionais", "airline", 180, 2, "Benefícios oficiais do Personnalité Black."),
]

ITAU_THE_ONE = [
    _benefit("itau_the_one_points", "3 pontos nacionais e 3,5 internacionais", "program", 0, 1, "Pontuação oficial do The One.", feeds_decision=False),
    _benefit("itau_the_one_assistant", "The Assistant 24h", "travel", 120, 1, "Assistente pessoal 24h oficial."),
    _benefit("itau_the_one_lounge", "Salas VIP ilimitadas", "airline", 260, 1, "Acesso ilimitado às salas VIP pelo mundo."),
]

ITAU_UNICLASS_BLACK = [
    _benefit("itau_uniclass_black_points", "Até 2 pontos por dólar", "program", 0, 1, "Pontuação oficial do Uniclass Black.", feeds_decision=False),
    _benefit("itau_uniclass_black_lounge", "2 acessos a salas VIP no nível 5", "airline", 180, 2, "Acesso oficial do Uniclass Mastercard Black."),
    _benefit("itau_uniclass_black_cashback", "Até 1% de cashback", "cashback", 120, 1, "Versão cashback oficial do cartão."),
]

ITAU_UNICLASS_VISA = [
    _benefit("itau_uniclass_visa_points", "Até 2 pontos por dólar", "program", 0, 1, "Pontuação oficial do Uniclass Visa Infinite.", feeds_decision=False),
    _benefit("itau_uniclass_visa_fastpass", "Fast Pass em Guarulhos e Galeão", "travel", 90, 1, "Benefício oficial do Visa Infinite Uniclass."),
    _benefit("itau_uniclass_visa_lounge", "2 acessos DragonPass", "airline", 140, 2, "Acesso oficial às salas VIP pelo programa DragonPass."),
]

LATAM_BASIC = [
    _benefit("latam_points", "Até 2,5 milhas por dólar nacional", "program", 0, 1, "Pontuação oficial da linha LATAM Pass Itaú.", feeds_decision=False),
    _benefit("latam_installments", "Passagens LATAM em até 10x", "program", 80, 1, "Parcelamento oficial das passagens."),
    _benefit("latam_priority", "Embarque e check-in preferenciais", "airline", 80, 1, "Benefício oficial da família LATAM."),
]

BTG_BLACK = [
    _benefit("btg_black_points", "2,2 pontos por dólar ou 1% cashback", "program", 0, 1, "Benefício oficial do BTG Black.", feeds_decision=False),
    _benefit("btg_black_lounge", "4 acessos LoungeKey", "airline", 180, 4, "Benefício oficial do cartão Black."),
]

CHASE_SAPPHIRE = [
    _benefit("chase_travel", "5x pontos no Chase Travel", "program", 0, 1, "Benefício oficial da linha Sapphire.", feeds_decision=False),
    _benefit("chase_dining", "3x pontos em restaurantes", "program", 0, 1, "Benefício oficial da linha Sapphire.", feeds_decision=False),
    _benefit("chase_door_dash", "DashPass e créditos de delivery", "program", 80, 1, "Benefício oficial do Sapphire Preferred."),
]

JPM_RESERVE = [
    _benefit("jpm_travel_credit", "Crédito anual de viagem de US$300", "travel", 300, 1, "Crédito oficial do Chase Sapphire Reserve."),
    _benefit("jpm_lounges", "Chase Sapphire Lounges e Priority Pass", "airline", 260, 1, "Acesso a Chase Sapphire Lounges e mais de 1.300 salas Priority Pass com até dois convidados."),
    _benefit("jpm_transfer", "Transferência para parceiros aéreos e hotéis", "transfer", 160, 1, "Transferência oficial do Ultimate Rewards para programas parceiros."),
    _benefit("jpm_protection", "Proteções de viagem e compra", "security", 140, 1, "Seguro de viagem, proteção de compra e assistência de emergência."),
]

CAPITAL_ONE = [
    _benefit("capital_one_card_choice", "Oferta de cartões sem impacto no score", "program", 40, 1, "Página oficial de cartões da Capital One."),
    _benefit("capital_one_rewards", "Rewards, milhas e cash back", "program", 80, 1, "Portfólio oficial de cartões da Capital One."),
    _benefit("capital_one_protection", "Proteção de compras e responsabilidade zero", "security", 80, 1, "Página oficial de benefícios da Capital One."),
    _benefit("capital_one_global_entry", "Crédito Global Entry / TSA PreCheck", "travel", 120, 1, "Crédito oficial disponível em cartões elegíveis."),
]


OFFICIAL_CARD_PROFILES: dict[str, dict[str, Any]] = {
    "itau_azul_infinite": _profile("Azul Fidelidade", AZUL_URL, AZUL_PREMIUM, earning_rate=3.0, fee_policy=_fee(minimum_spend=20000, partial_discount_minimum_spend=10000, waiver_discount_percent=100, partial_discount_percent=50, notes="Politica de isencao do Azul Itau depende da variante e da fatura; confirme no Itau/Azul.")),
    "itau_azul_platinum": _profile("Azul Fidelidade", AZUL_URL, AZUL_PLATINUM, earning_rate=2.2, fee_policy=_fee(minimum_spend=10000, partial_discount_minimum_spend=5000, waiver_discount_percent=100, partial_discount_percent=50, notes="Politica de isencao do Azul Itau depende da variante e da fatura; confirme no Itau/Azul.")),
    "itau_azul_gold": _profile("Azul Fidelidade", AZUL_URL, AZUL_CORE + [_benefit("azul_checked_bag", "Bagagem despachada Azul", "airline", 140, 1, "Confirme se a cortesia esta ativa para sua variante.")], earning_rate=1.7, fee_policy=_fee(minimum_spend=4000, partial_discount_minimum_spend=2000, waiver_discount_percent=100, partial_discount_percent=50, notes="Estimativa de isencao para simulacao; confirme no contrato vigente.")),
    "itau_azul_internacional": _profile("Azul Itaú Internacional", AZUL_URL, AZUL_CORE + [_benefit("azul_qualifying_points", "Pontos qualificáveis Azul", "status", 80, 1, "A cada 10 pontos Azul do cartão, 1 conta como qualificável no programa."), _benefit("azul_cortesia", "Passagem cortesia", "airline", 120, 1, "Benefício oficial do Azul Itaú e do Azul Fidelidade para acompanhante."), _benefit("azul_priority_bag", "Check-in, embarque e bagagem prioritários", "airline", 120, 1, "Prioridade de viagem conforme o regulamento oficial Azul.")], earning_rate=1.4, fee_policy=_fee(minimum_spend=2000, partial_discount_minimum_spend=1000, waiver_discount_percent=100, partial_discount_percent=50, notes="Estimativa de isencao para simulacao; confirme no contrato vigente."), source_confidence="official"),
    "itau_latam_pass_black": _profile("LATAM Pass", LATAM_BLACK_URL, LATAM_BLACK, earning_rate=3.5, fee_policy=_fee(minimum_spend=20000, partial_discount_minimum_spend=10000, waiver_discount_percent=100, partial_discount_percent=50, notes="Anuidade gratis por gasto informada pela LATAM para Black; confirme a fatura elegivel.")),
    "itau_latam_pass_infinite": _profile("LATAM Pass", LATAM_URL, LATAM_PREMIUM, earning_rate=3.5, fee_policy=_fee(minimum_spend=20000, partial_discount_minimum_spend=10000, waiver_discount_percent=100, partial_discount_percent=50, notes="Anuidade gratis/reduzida depende da meta por fatura informada pelo Itau/LATAM.")),
    "itau_latam_pass_platinum": _profile("LATAM Pass", LATAM_URL, LATAM_CORE + [_benefit("latam_lounge_club", "Sala VIP LATAM com Clube 10.000", "airline", 0, 1, "Condicional a Clube LATAM 10.000; nao entra no CPM por padrao.", feeds_decision=False), _benefit("latam_priority_platinum", "Check-in e embarque preferenciais", "airline", 60, 1, "Beneficio conforme elegibilidade LATAM Pass Itau.")], earning_rate=2.0, fee_policy=_fee(minimum_spend=10000, partial_discount_minimum_spend=5000, waiver_discount_percent=100, partial_discount_percent=50, notes="Anuidade gratis/reduzida depende da meta por fatura informada pelo Itau/LATAM.")),
    "itau_latam_pass_gold": _profile("LATAM Pass", LATAM_URL, LATAM_CORE, earning_rate=1.6, fee_policy=_fee(minimum_spend=4000, partial_discount_minimum_spend=2000, waiver_discount_percent=100, partial_discount_percent=50, notes="Estimativa de isencao para simulacao; confirme no contrato vigente.")),
    "itau_latam_pass_internacional": _profile("LATAM Pass", LATAM_URL, LATAM_CORE, earning_rate=1.3, fee_policy=_fee(minimum_spend=2000, partial_discount_minimum_spend=1000, waiver_discount_percent=100, partial_discount_percent=50, notes="Estimativa de isencao para simulacao; confirme no contrato vigente.")),
    "bb_smiles_infinite": _profile("Smiles", SMILES_URL, SMILES_PREMIUM + [_benefit("smiles_no_expiration_infinite", "Milhas Infinite sem prazo de validade", "program", 100, 1, "Beneficio informado para variante Infinite.")], earning_rate=3.0),
    "bb_smiles_platinum": _profile("Smiles", SMILES_URL, SMILES_PREMIUM, earning_rate=2.0),
    "bb_smiles_gold": _profile("Smiles", SMILES_URL, SMILES_CORE + [_benefit("smiles_priority_gold", "Embarque preferencial GOL", "airline", 50, 1, "Confirme elegibilidade da variante Gold.")], earning_rate=1.8),
    "bb_smiles_internacional": _profile("Smiles Internacional", SMILES_URL, SMILES_CORE + [_benefit("smiles_aquisition_bonus", "Até 3.000 milhas na aquisição", "program", 0, 1, "Benefício oficial do Cartão GOL Smiles Internacional."), _benefit("smiles_purchase_extra", "1 milha extra por dólar gasto", "program", 0, 1, "Ganha milha extra nas compras elegíveis do cartão."), _benefit("smiles_assistance", "Assistência 24h em viagens", "travel", 90, 1, "Assistência de viagem e saque/substituição emergencial."), _benefit("smiles_miles_back", "Milhas de volta em passagens Smiles", "program", 80, 1, "Milhas de volta ao emitir passagens com o cartão.")], earning_rate=1.3, source_confidence="official"),
    "santander_smiles_infinite": _profile("Smiles Santander", SMILES_SANTANDER_URL, SMILES_PREMIUM + [_benefit("smiles_no_expiration_infinite", "Milhas Infinite sem prazo de validade", "program", 100, 1, "Beneficio informado para variante Infinite.")], earning_rate=3.0, annual_fee=1495.92, fee_policy=_fee(annual_fee=1495.92, monthly_fee=124.66, notes="Anuidade Santander Smiles Infinite conforme pagina oficial; beneficios variam por Clube/Diamante.")),
    "santander_aadvantage_black": _profile("AAdvantage", AADVANTAGE_BLACK_URL, AADVANTAGE_CORE + [_benefit("aa_loungekey_black", "4 acessos LoungeKey por ano", "airline", 180, 4, "Beneficio informado para AAdvantage Black.")], earning_rate=2.0, annual_fee=1632, fee_policy=_fee(annual_fee=1632, monthly_fee=136, notes="Black: 12x de R$136 na fonte Santander.")),
    "santander_aadvantage_platinum": _profile("AAdvantage", AADVANTAGE_PLATINUM_URL, AADVANTAGE_CORE, earning_rate=1.5, annual_fee=660, fee_policy=_fee(annual_fee=660, monthly_fee=55, discount_quantity=3, waiver_discount_percent=100, partial_discount_percent=50, notes="Platinum: 3 primeiros meses gratis; correntista pode ter 50% de reducao.")),
    "santander_aadvantage_quartz": _profile("AAdvantage", AADVANTAGE_QUARTZ_URL, AADVANTAGE_CORE, earning_rate=1.0, annual_fee=564, fee_policy=_fee(annual_fee=564, monthly_fee=47, discount_quantity=3, waiver_discount_percent=100, partial_discount_percent=50, notes="Quartz/Gold: 3 primeiros meses gratis; correntista pode ter 50% de reducao.")),
    "bradesco_aeternum": _profile("Livelo Bradesco", BRADESCO_AETERNUM_URL, LIVELO_CORE + [_benefit("aeternum_points", "4 pontos Livelo por US$1", "program", 0, 1, "Pontuacao informada na pagina oficial; ja refletida na taxa do cartao.", feeds_decision=False), _benefit("aeternum_concierge", "Assessoria exclusiva / concierge", "travel", 220, 1, "Valor conservador se voce realmente usa servico premium.")], earning_rate=4.0),
    "bradesco_elo_diners": _profile("Livelo / Elo Diners", ELO_DINERS_URL, LIVELO_CORE + [_benefit("elo_diners_transfer", "Flex transfer aeroporto internacional", "travel", 180, 1, "Beneficio Elo Diners sujeito ao regulamento."), _benefit("elo_diners_education", "Flex EduK e parcerias Elo", "lifestyle", 60, 1, "Beneficio nao aereo; entra como abatimento conservador.")], earning_rate=3.3, source_confidence="official_benefit_with_issuer_estimate"),
    "bb_altus_infinite": _profile("Beneficios BB / Livelo", BB_ALTUS_URL, LIVELO_CORE + [_benefit("altus_points_no_expiration", "Pontos Altus sem validade", "program", 160, 1, "Reduz risco de expiracao para acumulo longo."), _benefit("altus_lounge_unlimited", "Salas VIP ilimitadas", "airline", 260, 4, "Valor anual conservador para acessos usados."), _benefit("altus_concierge", "Concierge Visa e assistencia viagem", "travel", 220, 1, "Assistencia e concierge informados pelo BB.")], earning_rate=4.0),
    "amex_platinum_card": _profile("American Express / Livelo", AMEX_PLATINUM_URL, [_benefit("amex_points_br", "2,2 pontos por US$1 no Brasil", "program", 0, 1, "Ja refletido na taxa base do cartao.", feeds_decision=False), _benefit("amex_points_foreign", "3 pontos por US$1 no exterior", "program", 0, 1, "Ajuste manualmente a taxa quando simular gasto internacional.", feeds_decision=False), _benefit("amex_bradesco_lounge", "Bradesco Lounge ilimitado", "airline", 260, 3, "Valor conservador para titular/acompanhante quando usado."), _benefit("amex_concierge", "Viagens e concierge Bradesco", "travel", 220, 1, "Beneficio de viagem e assistencia pessoal.")], earning_rate=2.2),
    "amex_platinum_metal": _profile("American Express / Livelo", AMEX_PLATINUM_METAL_URL, [_benefit("amex_points_no_expiration", "Pontos Livelo que nunca expiram", "program", 160, 1, "Beneficio informado para The Platinum Card metal."), _benefit("amex_fhr", "Fine Hotels & Resorts", "hotel", 220, 1, "Valor conservador se usar estadias elegiveis."), _benefit("amex_concierge_metal", "Concierge American Express", "travel", 220, 1, "Beneficio de viagem e experiencias.")], earning_rate=2.2),
    "santander_unlimited_black": _profile("Esfera Santander", SANTANDER_UNLIMITED_URL, ESFERA_CORE + [_benefit("unlimited_points_no_expiration", "Pontos Esfera nao expiram", "program", 140, 1, "Beneficio informado para Unlimited."), _benefit("unlimited_additional_cards", "Ate 7 adicionais sem anuidade", "fee", 120, 1, "Valor conservador se usar adicionais."), _benefit("unlimited_lounge", "Salas VIP elegiveis", "airline", 220, 2, "Confirme regras por bandeira e elegibilidade.")], earning_rate=3.6, annual_fee=2199.96, fee_policy=_fee(annual_fee=2199.96, monthly_fee=183.33, minimum_spend=30000, partial_discount_minimum_spend=15000, waiver_discount_percent=100, partial_discount_percent=50, notes="Unlimited: isencao pode depender de gasto mensal ou investimentos.")),
    "santander_unique_black": _profile("Esfera Santander", SANTANDER_UNIQUE_URL, ESFERA_CORE + [_benefit("unique_lounge", "2 acessos Visa Airport Companion", "airline", 180, 2, "Beneficio informado para Unique."), _benefit("unique_cashback_option", "Opcao pontos ou cashback", "program", 80, 1, "Opcao de escolher recompensa conforme estrategia.")], earning_rate=2.2, annual_fee=1155, fee_policy=_fee(annual_fee=1155, monthly_fee=96.25, minimum_spend=15000, partial_discount_minimum_spend=7000, waiver_discount_percent=100, partial_discount_percent=50, notes="Unique: desconto de anuidade depende de criterios Santander.")),
    "c6_carbon": _profile("C6 Atomos", C6_CARBON_URL, [_benefit("c6_points_no_expiration", "Ate 3,5 pontos que nao expiram por US$1", "program", 120, 1, "Pontuacao pode variar por relacionamento; ajuste a taxa real."), _benefit("c6_lounge", "Salas VIP C6 Carbon", "airline", 220, 4, "Acessos em salas VIP conforme regras C6/Dragon Pass/W Premium."), _benefit("c6_additional_cards", "Ate 6 adicionais gratuitos", "fee", 100, 1, "Valor conservador se usar adicionais.")], earning_rate=3.5, annual_fee=1176, fee_policy=_fee(annual_fee=1176, monthly_fee=98, discount_quantity=3, waiver_discount_percent=100, notes="C6 Carbon: 12x de R$98 com isencao nos 3 primeiros meses para novas contratacoes/upgrades.")),
    "btg_black": _profile("BTG Pactual", BTG_BLACK_URL, [_benefit("btg_points_or_cashback", "2,2 pontos por US$1 ou 1% cashback", "program", 120, 1, "Escolha pontos ou cashback conforme estrategia.", feeds_decision=False), _benefit("btg_loungekey", "LoungeKey e IOF ZERO", "airline", 200, 4, "Benefício oficial do BTG Black inclui acessos LoungeKey e IOF zero em compras internacionais."), _benefit("btg_concierge", "Concierge BTG Pactual", "travel", 100, 1, "Assistência pessoal e de viagem informada pelo BTG.")], earning_rate=2.2),
    "inter_black": _profile("Inter Loop / Inter Prime", INTER_PRIME_URL, [_benefit("inter_loop", "1 ponto Loop a cada R$2,50", "program", 0, 1, "Ja refletido na taxa por real do cartao.", feeds_decision=False), _benefit("inter_lounge", "Salas VIP Inter/Priority Pass", "airline", 220, 3, "Acessos variam por relacionamento Prime/Win."), _benefit("inter_duo_gourmet", "Duo Gourmet", "lifestyle", 160, 1, "Valor conservador se usar restaurantes parceiros.")], earning_rate=0.4, annual_fee=0, fee_policy=_fee(annual_fee=0, monthly_fee=0, notes="Inter Prime/Black pode ser sem anuidade conforme elegibilidade.")),
    "xp_infinite": _profile("XP Visa Infinite", XP_CARD_URL, [
        _benefit("xp_investback", "1% Investback ou 2,2 pts./US$", "cashback", 120, 1, "Beneficio oficial da XP para o cartao Visa Infinite; escolha entre retorno em Investback ou pontuacao."),
        _benefit("xp_no_annual_fee", "Anuidade zero", "fee", 0, 1, "A pagina oficial da XP informa o cartao sem anuidade."),
        _benefit("xp_lounge", "Sala VIP Infinite: 4 acessos/ano", "airline", 180, 4, "A XP informa 4 acessos gratuitos por ano mediante gasto."),
        _benefit("visa_airport_companion", "Visa Airport Companion", "airline", 140, 1, "Beneficio Visa Infinite para salas VIP e servicos de aeroporto."),
        _benefit("visa_infinite_lounge", "Visa Infinite Lounge em Guarulhos", "airline", 180, 1, "Lounge Visa Infinite no Terminal 3 de Guarulhos."),
        _benefit("visa_fast_pass", "Visa Infinite Fast Pass", "travel", 100, 1, "Fila dedicada em aeroportos elegiveis."),
        _benefit("visa_concierge", "Visa Concierge", "travel", 90, 1, "Assistencia Visa para viagens, reservas e presentes."),
        _benefit("visa_purchase_protection", "Protecao de compra e garantia estendida", "security", 110, 1, "Coberturas e protecoes Visa para compras elegiveis."),
        _benefit("visa_travel_insurance", "Seguro emergencia medica e locacao de veiculos", "travel", 140, 1, "Beneficios de viagem Visa associados a credenciais Infinite."),
    ], earning_rate=2.2, annual_fee=0, fee_policy=_fee(annual_fee=0, monthly_fee=0, notes="Cartao XP Visa Infinite sem anuidade; beneficios dependem da modalidade e elegibilidade.")),
    "nubank_ultravioleta": _profile("Nubank Ultravioleta", NUBANK_UV_URL, [_benefit("nu_points_cashback", "2,2 pontos por US$1 ou 1,25% cashback", "cashback", 150, 1, "Escolha pontos ou cashback no resgate conforme regra Nubank."), _benefit("nu_viagens", "Nu Viagens com 9 pts/US$ ou 5% cashback", "travel", 140, 1, "Valor conservador se comprar viagens pelo app."), _benefit("nu_travel_benefits", "Beneficios de viagem Ultravioleta", "travel", 120, 1, "Inclui experiencias e vantagens informadas pelo Nubank.")], earning_rate=2.2, annual_fee=588, fee_policy=_fee(annual_fee=588, monthly_fee=49, minimum_spend=5000, waiver_discount_percent=100, notes="Ultravioleta pode ter isencao por gasto/investimento; confirme no app.")),
    "revolut_ultra_credit": _profile("Revolut Brasil / RevPoints", REVOLUT_CREDIT_CARD_URL, REVOLUT_ULTRA_CREDIT, earning_rate=3.0, annual_fee=0, fee_policy=_fee(annual_fee=0, monthly_fee=0, notes="Fonte brasileira informa a taxa Ultra por US$1; mensalidade do plano e aprovacao de credito devem ser confirmadas no app Revolut."), source_confidence="official"),
}

OFFICIAL_CARD_PROFILES.update({
    "aadvantage_mastercard_black": _profile("AAdvantage", AADVANTAGE_BLACK_URL, AADVANTAGE_CORE + [_benefit("aa_loungekey_black", "4 acessos LoungeKey por ano", "airline", 180, 4, "Beneficio informado para AAdvantage Black.")], earning_rate=2.0, annual_fee=1632, fee_policy=_fee(annual_fee=1632, monthly_fee=136, notes="Black: 12x de R$136 na fonte Santander.")),
    "altus_liv": _profile("Altus / Livelo", BB_ALTUS_URL, LIVELO_CORE + [_benefit("altus_points_no_expiration", "Pontos sem expiração", "program", 160, 1, "Beneficio do programa de alta renda BB.") , _benefit("altus_lounge_unlimited", "Salas VIP ilimitadas", "airline", 260, 1, "Beneficio oficial do Altus Liv.")], earning_rate=4.0, annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "amex_gold": _profile("American Express Gold", "https://www.americanexpress.com/us/credit-cards/card/gold-card/", [_benefit("amex_gold_restaurants", "4X pontos em restaurantes", "program", 0, 1, "Benefício oficial do American Express Gold."), _benefit("amex_gold_groceries", "4X pontos em supermercados", "program", 0, 1, "Benefício oficial do American Express Gold."), _benefit("amex_gold_hotels", "5X pontos em hotéis pré-pagos", "hotel", 0, 1, "Benefício oficial do American Express Gold."), _benefit("amex_gold_dining_credit", "Crédito anual de dining", "program", 120, 12, "Crédito mensal oficial do cartão, sujeito a adesão.")], earning_rate=1.5, annual_fee=0, source_confidence="official"),
    "amex_platinum_business": _profile("American Express Business Platinum", "https://www.americanexpress.com/us/credit-cards/business/business-credit-cards/american-express-business-platinum-credit-card-amex/", [_benefit("amex_business_lounges", "Global Lounge Collection", "airline", 240, 1, "Acesso a lounges globais conforme benefícios oficiais do Business Platinum."), _benefit("amex_business_hotel_credit", "Créditos em hotéis e viagens", "hotel", 180, 1, "Créditos oficiais de viagem e hotelaria do Business Platinum."), _benefit("amex_business_rewards", "Membership Rewards", "program", 120, 1, "Programa oficial American Express.")], earning_rate=1.5, annual_fee=0, source_confidence="official"),
    "amex_tpc": _profile("Bradesco The Platinum Card", "https://banco.bradesco/cartoes/theplatinumcardmetal/", [_benefit("amex_tpc_priority", "2 acessos anuais Priority Pass", "airline", 180, 2, "Benefício oficial do The Platinum Card metal."), _benefit("amex_tpc_bradesco_lounge", "Bradesco Lounge e salas parceiras", "airline", 220, 1, "Benefício oficial do cartão no Brasil."), _benefit("amex_tpc_centurion", "Salas VIP no exterior", "airline", 220, 1, "Acesso às salas The Centurion Lounge e Delta Sky Club conforme a página oficial."), _benefit("amex_tpc_concierge", "Viagens e Concierge Bradesco", "travel", 180, 1, "Atendimento exclusivo 7 dias por semana."), _benefit("amex_tpc_fhr", "Fine Hotels & Resorts", "hotel", 180, 1, "Programa mundial de viagens American Express.")], earning_rate=2.2, annual_fee=1680, source_confidence="official"),
    "azul_skyline": _profile("Azul Fidelidade", AZUL_URL, AZUL_PREMIUM + [_benefit("azul_skyline_extra", "Até 3,5 pontos por dólar", "program", 0, 1, "Página oficial da Azul informa a taxa do Skyline / Infinite.", feeds_decision=False)], earning_rate=3.5, fee_policy=_fee(minimum_spend=20000, partial_discount_minimum_spend=10000, waiver_discount_percent=100, partial_discount_percent=50, notes="Azul Itaú Skyline e Infinite dependem do gasto mensal.")),
    "azul_visa_infinite": _profile("Azul Fidelidade", AZUL_URL, AZUL_PREMIUM + [_benefit("azul_infinite_extra", "Até 3,5 pontos por dólar", "program", 0, 1, "Página oficial da Azul informa a taxa do Visa Infinite.", feeds_decision=False)], earning_rate=3.5, fee_policy=_fee(minimum_spend=20000, partial_discount_minimum_spend=10000, waiver_discount_percent=100, partial_discount_percent=50, notes="Azul Itaú Skyline e Infinite dependem do gasto mensal.")),
    "bb_altus_infinite": _profile("Altus / Livelo", BB_ALTUS_URL, LIVELO_CORE + [_benefit("altus_points_no_expiration", "Pontos sem expiração", "program", 160, 1, "Benefício oficial do Altus."), _benefit("altus_lounge_unlimited", "Salas VIP ilimitadas", "airline", 260, 1, "Benefício oficial do Altus Visa Infinite.")], earning_rate=4.0),
    "bb_elo_diners_club": _profile("Ourocard Elo Diners Club", "https://bb.com.br/site/private/cartoes/ourocard-elo-diners-club/", [_benefit("bb_elo_diners_points", "Até 3 pontos por dólar gasto", "program", 0, 1, "Até 3 pontos por US$1, com 3 em compras internacionais e 2,2 em compras nacionais.", feeds_decision=False), _benefit("bb_elo_diners_priority", "4 acessos Priority Pass por ano", "airline", 180, 4, "Benefício oficial do Ourocard Elo Diners Club."), _benefit("bb_elo_diners_zero", "Desconto na parcela da anuidade por uso", "fee", 80, 1, "O cartão pode zerar a parcela conforme regra oficial.")], earning_rate=2.2, annual_fee=0, source_confidence="official"),
    "bb_elo_empresarial": _profile("Banco do Brasil Empresas", "https://www.bb.com.br/site/pro-seu-negocio/microempreendedor-individual/", [_benefit("bb_elo_emp_tariff", "Isenção de tarifa de cadastro e manutenção", "fee", 80, 1, "A página oficial do BB para MEI informa isenção de tarifas no relacionamento PJ."), _benefit("bb_elo_emp_card", "Cartão empresarial Ourocard", "fee", 60, 1, "A solução oficial menciona cartão Ourocard Empresarial de múltiplas funções."), _benefit("bb_elo_emp_pix", "Gestão financeira digital", "program", 60, 1, "Conta digital com ferramentas para empresas e MEI.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "bb_elo_nanquim": _profile("Ourocard Elo Nanquim", "https://www.bb.com.br/site/pra-voce/cartoes-de-credito/todos-os-cartoes/ourocard-elo-nanquim/", [_benefit("bb_elo_nanquim_points", "Até 3 pontos por dólar gasto", "program", 0, 1, "Até 3 pontos por US$1, com 3 em compras internacionais e 2,2 em compras nacionais.", feeds_decision=False), _benefit("bb_elo_nanquim_vip", "2 acessos anuais a salas VIP", "airline", 180, 2, "Benefício oficial do Ourocard Elo Nanquim."), _benefit("bb_elo_nanquim_concierge", "Concierge e IOF reduzido", "travel", 120, 1, "Benefícios oficiais BB / Elo para o Nanquim.")], earning_rate=2.2, annual_fee=0, source_confidence="official"),
    "bb_ourocard_mastercard_black": _profile("Ourocard Mastercard Black", "https://www.bb.com.br/site/pra-voce/cartoes-de-credito/todos-os-cartoes/ourocard-mastercard-black/", [_benefit("bb_black_points", "Até 3 pontos por dólar gasto", "program", 0, 1, "Até 3 pontos por US$1, com 3 em compras internacionais e 2 em compras nacionais.", feeds_decision=False), _benefit("bb_black_vip", "Sala VIP e LoungeKey", "airline", 200, 1, "Benefício oficial do BB Mastercard Black."), _benefit("bb_black_travel", "Concierge, seguros e Priceless Cities", "travel", 120, 1, "Benefícios oficiais BB e Mastercard Black.")], earning_rate=2.0, annual_fee=0, source_confidence="official"),
    "bb_ourocard_visa_infinite": _profile("Ourocard Visa Infinite BB", "https://www.bb.com.br/site/pra-voce/cartoes-de-credito/todos-os-cartoes/ourocard-visa-infinite/", [_benefit("bb_visa_infinite_points", "Até 3 pontos por dólar gasto", "program", 0, 1, "Página oficial do Ourocard Visa Infinite.", feeds_decision=False), _benefit("bb_visa_infinite_lounge", "4 acessos anuais à Visa Airport Companion", "airline", 200, 4, "Benefício oficial do Ourocard Visa Infinite."), _benefit("bb_visa_infinite_protection", "Seguro proteção de compra e garantia estendida", "security", 120, 1, "Benefícios oficiais Visa e BB.")], earning_rate=2.0, annual_fee=0),
    "bb_ourocard_visa_internacional": _profile("Ourocard Visa Internacional", "https://www.bb.com.br/site/pra-voce/cartoes-de-credito/todos-os-cartoes/ourocard-visa-internacional/", [_benefit("bb_visa_internacional_free", "Sem anuidade", "fee", 80, 1, "Cartão sem anuidade conforme página oficial do BB."), _benefit("bb_visa_internacional_use", "Aceitação internacional", "travel", 60, 1, "Uso no Brasil e no exterior."), _benefit("bb_visa_internacional_online", "Contratação 100% online", "program", 40, 1, "Benefício oficial da página de cartões BB.")], earning_rate=0.5, annual_fee=0, source_confidence="official"),
    "bb_visa_altus": _profile("Altus / BB Private", BB_ALTUS_URL, LIVELO_CORE + [_benefit("altus_lounge_unlimited", "Salas VIP ilimitadas", "airline", 260, 1, "Benefício oficial do Altus Private.")], earning_rate=4.0),
    "bb_visa_pj": _profile("Conta PJ Digital BB", "https://www.bb.com.br/site/pro-seu-negocio/contas/conta-pj-digital/", [_benefit("bb_pj_free_card", "Cartão sem anuidade", "fee", 80, 1, "Página oficial do BB informa cartão sem anuidade para a Conta PJ Digital."), _benefit("bb_pj_pix", "Pix ilimitado", "program", 60, 1, "Benefício oficial da Conta PJ Digital BB."), _benefit("bb_pj_boleto", "Emissão de boleto", "program", 40, 1, "Solução oficial para gestão de cobrança da empresa.")], annual_fee=0, source_confidence="official"),
    "banestes_absoluto": _profile("Banestes RI", "https://ri.banestes.com.br/o-banestes/a-companhia", BANESTES_ABSOLUTO, earning_rate=4.0, annual_fee=0),
    "banrisul_mastercard_black": _profile("Banriclube Banrisul", "https://lp.banrisul.com.br/bdg/link/vantagens-banrisul-banriclube.html", [_benefit("banrisul_black_points", "2,2 pontos por dólar", "program", 0, 1, "Fonte oficial Banriclube.", feeds_decision=False), _benefit("banrisul_black_discount", "Desconto de anuidade por gasto", "fee", 80, 1, "Isenção por fatura descrita na página Banrisul.")], earning_rate=2.2, annual_fee=0, source_confidence="official"),
    "btg_ultra_blue": _profile("BTG Ultrablue", "https://banking.btgpactual.com/cartao-de-credito/cartao-ultrablue", BTG_ULTRABLUE, earning_rate=3.5, annual_fee=0, source_confidence="official"),
    "brb_dux": _profile("BRB DUX Visa", "https://www.brbcard.com.br/cartoes-de-credito/dux/", BRB_DUX, earning_rate=5.0, annual_fee=0),
    "brb_platinum": _profile("BRBCARD Platinum", "https://www.brbcard.com.br/cartoes-de-credito/platinum/", [_benefit("brb_platinum_points", "Pontuação turbinada no Curtaí", "program", 80, 1, "Pontuação oficial BRBCARD Platinum, com até 1,7 ponto por dólar em compras nacionais para assinantes elegíveis."), _benefit("brb_platinum_fee", "Desconto progressivo de anuidade", "fee", 80, 1, "BRBCARD aplica desconto progressivo de anuidade conforme uso.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "c6_black": _profile("C6 Mastercard Black", "https://www.c6bank.com.br/cartao-black/", C6_BLACK, earning_rate=2.5, annual_fee=0),
    "c6_platinum": _profile("C6 Platinum", "https://www.c6bank.com.br/cartao-platinum/", C6_PLATINUM, annual_fee=0),
    "caixa_elo_diners_club": _profile("CAIXA Elo Diners Club", "https://www.caixa.gov.br/voce/cartoes/credito/elodiners/Paginas/default.aspx", [_benefit("caixa_diners_points", "Programa Pontos CAIXA", "program", 120, 1, "Cartão elegível ao Programa Pontos CAIXA e à plataforma Elo Flex."), _benefit("caixa_diners_flex", "13 benefícios com 4 flex", "travel", 160, 1, "Página oficial informa 9 benefícios fixos e 4 flex para personalização."), _benefit("caixa_diners_lounge", "Priority Pass e salas VIP", "airline", 180, 4, "Benefício oficial da linha Diners Club CAIXA.")], annual_fee=0, source_confidence="official"),
    "caixa_icone": _profile("CAIXA Ícone Visa", "https://www.caixa.gov.br/voce/cartoes/credito/icone/Paginas/default.aspx", CAIXA_ICONE, earning_rate=5.0, annual_fee=0),
    "caixa_mastercard_black": _profile("CAIXA Mastercard Black", "https://www.caixa.gov.br/voce/cartoes/credito/black/Paginas/default.aspx", [_benefit("caixa_black_surpreenda", "Mastercard Surpreenda", "program", 80, 1, "Programa de ofertas 2 por 1 da bandeira Mastercard."), _benefit("caixa_black_lounge", "Sala VIP Guarulhos e LoungeKey", "airline", 200, 1, "Benefícios oficiais do CAIXA Mastercard Black."), _benefit("caixa_black_protection", "Seguro viagem e proteção de compras", "security", 120, 1, "Benefícios oficiais da bandeira Mastercard Black.")], annual_fee=0, source_confidence="official"),
    "caixa_visa_infinite": _profile("CAIXA VISA Infinite", "https://www.caixa.gov.br/voce/cartoes/credito/infinite/Paginas/default.aspx", CAIXA_INFINITE, annual_fee=0),
    "capital_one": _profile("Capital One Credit Cards", "https://www.capitalone.com/credit-cards/", CAPITAL_ONE, annual_fee=0, source_confidence="official"),
    "centurion": _profile("Centurion Card Benefits", "https://global.americanexpress.com/card-benefits/terms/centurion/", [_benefit("centurion_service", "Serviços e benefícios Centurion", "travel", 260, 1, "Termos oficiais Centurion."), _benefit("centurion_points_back", "1 ponto de volta a cada 5 resgatados", "program", 120, 1, "Benefício oficial Centurion para devolução parcial de pontos.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "centurion_eua": _profile("American Express Platinum US", "https://www.americanexpress.com/us/credit-cards/card/platinum/", [_benefit("amex_us_lounge", "The Centurion Lounge e lounges parceiros", "airline", 260, 1, "Benefício oficial da Platinum US."), _benefit("amex_us_global_entry", "Crédito Global Entry / TSA PreCheck", "travel", 140, 1, "Crédito oficial de inscrição da Platinum US."), _benefit("amex_us_fhr", "Fine Hotels & Resorts", "hotel", 180, 1, "Benefício oficial de hotelaria da Platinum US.")], annual_fee=0, source_confidence="official"),
    "chase_sapphire": _profile("Chase Sapphire Credit Cards", "https://creditcards.chase.com/rewards-credit-cards/sapphire", CHASE_SAPPHIRE, annual_fee=0),
    "credicard": _profile("Credicard", "https://www.credicard.com.br/", [_benefit("credicard_virtual_temp", "Cartão virtual temporário", "security", 60, 1, "Ideal para compras feitas na internet e uso único."), _benefit("credicard_virtual_recurring", "Cartão virtual recorrente", "security", 60, 1, "Indicado para assinaturas e serviços recorrentes."), _benefit("credicard_online_use", "Mais segurança e praticidade online", "security", 40, 1, "Benefício oficial do cartão virtual Credicard.")], annual_fee=0, source_confidence="official"),
    "cresol_black": _profile("Cresol", "https://blog.cresol.com.br/categoria/cooperados/", [_benefit("cresol_black_travel", "Gastos podem virar viagens", "program", 80, 1, "Blog oficial da Cresol destaca cartões com milhas e viagens."), _benefit("cresol_black_miles", "Cartão com milhas", "program", 80, 1, "Conteúdo oficial da Cresol sobre opções de cartão com milhas."), _benefit("cresol_black_loyalty", "Programa de pontos da cooperativa", "program", 60, 1, "A proposta oficial da Cresol é converter gastos em recompensas.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "elo_grafite_empresarial": _profile("Bradesco Elo Grafite", "https://www.bradesco.com.br/html/classic/produtos-servicos/cartoes/index.shtm", [_benefit("elo_grafite_livelo", "Pontos Livelo", "program", 80, 1, "Pontos Livelo e resgate por produtos, viagens ou dinheiro."), _benefit("elo_grafite_menu", "Programa Menu", "lifestyle", 80, 1, "Até 15% de desconto em restaurantes parceiros."), _benefit("elo_grafite_virtual", "Cartão virtual e carteiras digitais", "security", 60, 1, "Pagamento por aproximação e cartão virtual no app Bradesco.")], annual_fee=0, source_confidence="official"),
    "gol_smiles": _profile("GOL Smiles Santander", "https://www.santander.com.br/hotsite/cartaosmiles/", SMILES_PREMIUM, earning_rate=3.0, annual_fee=0),
    "inter_gold": _profile("Inter Gold", "https://inter.co/pra-voce/cartoes/", INTER_GOLD, earning_rate=0.1, annual_fee=0, source_confidence="official"),
    "inter_prime": _profile("Inter Prime", "https://inter.co/pra-voce/relacionamento/inter-prime/", INTER_PRIME, earning_rate=0.4, annual_fee=0, source_confidence="official"),
    "inter_win": _profile("Inter Win", "https://inter.co/pra-voce/relacionamento/inter-win/", INTER_WIN, earning_rate=0.5, annual_fee=0, source_confidence="official"),
    "inter_black": _profile("Inter Black", "https://inter.co/pra-voce/cartoes/", INTER_BLACK, earning_rate=0.4, annual_fee=0, source_confidence="official"),
    "itau_empresarial": _profile("Itaú Empresas", "https://www.itau.com.br/empresas/cartao-empresarial", [_benefit("itau_emp_annual", "Anuidade grátis para correntista", "fee", 80, 1, "Isenção de anuidade depende da categoria e do uso por portadores."), _benefit("itau_emp_digits", "Fatura e desbloqueio digitais", "security", 60, 1, "Consulta de fatura e desbloqueio pelos canais digitais Itaú Empresas."), _benefit("itau_emp_term", "Até 15 dias para entrega", "fee", 40, 1, "Prazo informado na página oficial para solicitação de cartão empresarial.")], annual_fee=0, source_confidence="official"),
    "itau_personnalite_mastercard_black": _profile("Itaú Personnalité Black", "https://www.itau.com.br/personnalite/cartoes/personnalite-mastercard-black", ITAU_PERSONNALITE_BLACK, earning_rate=3.0, annual_fee=0),
    "itau_pj": _profile("Itaú Emps", "https://www.itau.com.br/emps", [_benefit("itau_pj_free", "Conta PJ gratuita e sem mensalidade", "fee", 80, 1, "Itaú Emps é 100% digital, gratuito e sem mensalidade."), _benefit("itau_pj_card_free", "Cartão PJ sem anuidade", "fee", 80, 1, "Cartão de crédito PJ do Itaú Emps é gratuito e sem mensalidade."), _benefit("itau_pj_mastersurpreenda", "Mastercard Surpreenda", "program", 60, 1, "Benefício oficial do cartão PJ do Itaú Emps.")], annual_fee=0, source_confidence="official"),
    "itau_the_one": _profile("Itaú Personnalité The One", "https://www.itau.com.br/personnalite/cartoes/theone", ITAU_THE_ONE, annual_fee=0),
    "itau_uniclass_mastercard_black": _profile("Itaú Uniclass Mastercard Black", "https://www.itau.com.br/uniclass/cartoes/cartao-de-credito-mastercard-black", ITAU_UNICLASS_BLACK, annual_fee=0),
    "itau_uniclass_visa_infinite": _profile("Itaú Uniclass Visa Infinite", "https://www.itau.com.br/uniclass/cartoes/cartao-de-credito-visa-infinite", ITAU_UNICLASS_VISA, annual_fee=0),
    "itau_visa_gold_multiplus": _profile("Itaú Cartões", "https://www.itau.com.br/cartoes", [_benefit("itau_multiplus_points", "Pontos convertidos em cashback ou milhas", "program", 120, 1, "Programa oficial Itaú/Pão de Açúcar para resgate em pontos e milhas."), _benefit("itau_multiplus_app", "Controle completo pelo app", "program", 60, 1, "Benefício operacional de acompanhamento dos gastos no app.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "j_p_morgan_reserve": _profile("Chase Sapphire Reserve", "https://creditcards.chase.com/rewards-credit-cards/sapphire/reserve", JPM_RESERVE, annual_fee=0, source_confidence="official"),
    "latam_platinum": _profile("LATAM Pass Itaú Platinum", "https://www.itau.com.br/cartoes/escolha/g/latam-pass-mastercard-platinum/", LATAM_PREMIUM, earning_rate=2.0, annual_fee=0, source_confidence="official"),
    "latam_visa_infinite": _profile("LATAM Pass Itaú Visa Infinite", "https://www.itau.com.br/personnalite/cartoes/cartao-de-credito-latam-pass-visa-infinite", LATAM_BLACK, earning_rate=3.5, annual_fee=0, source_confidence="official"),
    "mercado_pago": _profile("Mercado Pago", "https://www.mercadopago.com.br/cartao/lista-de-espera", [_benefit("mercado_pago_free_fee", "Anuidade totalmente grátis", "fee", 80, 1, "Cartão sem anuidade conforme página oficial."), _benefit("mercado_pago_cashback", "Até 3% de cashback no Mercado Livre", "cashback", 120, 1, "Cashback oficial para assinantes Meli+."), _benefit("mercado_pago_installments", "Até 18x sem juros no Mercado Livre", "program", 80, 1, "Condição oficial destacada pela página do cartão.")], annual_fee=0, source_confidence="official"),
    "nomad": _profile("Nomad Explorer Visa Infinite", "https://www.nomadglobal.com/nomad-explorer-infinite", NOMAD_EXPLORE, earning_rate=3.0, annual_fee=0),
    "pao_de_acucar": _profile("Pão de Açúcar Mais Itaú", "https://www.itau.com.br/cartoes/beneficios/programa-pontos-pao-de-acucar-cartoes-itau", [_benefit("pao_cashback", "Pontos convertidos em cashback ou milhas", "program", 120, 1, "Compras podem virar cashback nas lojas e e-commerce Pão de Açúcar ou milhas aéreas."), _benefit("pao_partner", "Programa de pontos Pão de Açúcar Mais", "program", 80, 1, "Benefício oficial do programa de relacionamento do cartão.")], annual_fee=0, source_confidence="official"),
    "picpay": _profile("PicPay Card", "https://picpay.com/pt-br/pf/cartao-de-credito", [_benefit("picpay_zero_fee", "Zero anuidade", "fee", 80, 1, "Cartão sem anuidade conforme página oficial."), _benefit("picpay_cashback", "Dinheiro de volta", "cashback", 100, 1, "Benefício oficial do PicPay Card."), _benefit("picpay_virtual", "Cartão virtual", "security", 60, 1, "Disponível no app para compras online e assinaturas.")], annual_fee=0, source_confidence="official"),
    "porto_bank_gold": _profile("Porto Bank Gold", "https://www.portoseguro.com.br/cartao-de-credito", PORTO_GOLD, earning_rate=1.0, annual_fee=0),
    "porto_bank_master_black": _profile("Porto Bank Mastercard Black", "https://www.portoseguro.com.br/cartao-de-credito", PORTO_PREMIUM, earning_rate=3.5, annual_fee=0),
    "porto_bank_platinum": _profile("Porto Bank Platinum", "https://www.portoseguro.com.br/cartao-de-credito/visa", PORTO_PLATINUM, earning_rate=1.5, annual_fee=0),
    "porto_bank_visa_infinite": _profile("Porto Bank Visa Infinite", "https://www.portoseguro.com.br/cartao-de-credito/visa", PORTO_PREMIUM, earning_rate=3.5, annual_fee=0),
    "safra_mastercard_black": _profile("Safra Mastercard Black", "https://www.safra.com.br/cartoes/", [_benefit("safra_black_points", "1,3 ponto por dólar", "program", 0, 1, "Pontuação oficial do Safra Mastercard Black.", feeds_decision=False), _benefit("safra_rewards", "Safra Rewards", "program", 80, 1, "Programa de pontos oficial Safra."), _benefit("safra_virtual_card", "Cartão virtual e carteiras digitais", "security", 60, 1, "Cartão virtual e Apple Pay / Samsung Wallet no app Safra."), _benefit("safra_purchase_protection", "Proteção de compra e garantia estendida", "security", 120, 1, "Seguro proteção de compra e garantia estendida da bandeira Mastercard Black.")], earning_rate=1.3, annual_fee=0, source_confidence="official"),
    "santander_master_card_empresarial": _profile("Santander Empresas", "https://www.santander.com.br/empresas/cartao-credito", SANTANDER_BUSINESS, earning_rate=1.3, annual_fee=0),
    "santander_pj": _profile("Santander Empresas", "https://www.santander.com.br/banco/abrasuacontapj", SANTANDER_BUSINESS, annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "santander_smiles_platinum": _profile("GOL Smiles Santander Platinum", "https://www.santander.com.br/cartao-credito-santander/smiles-platinum", SANTANDER_SMILES_PLATINUM, earning_rate=2.3, annual_fee=726),
    "sicoob_empresarial": _profile("Sicoob Empresarial", "https://www.sicoob.com.br/web/sicoobempresarial/mastercard-empresarial-pj", [_benefit("sicoob_emp_approx", "Pagamento por aproximação", "security", 40, 1, "Benefício oficial do Sicoob Empresarial."), _benefit("sicoob_emp_virtual", "Cartão virtual", "security", 60, 1, "Cartão virtual de uso único ou recorrente nos apps Sicoob."), _benefit("sicoob_emp_fx", "Cotação por dólar PTAX + IOF", "travel", 60, 1, "Conversão internacional sem taxas adicionais no câmbio.")], annual_fee=0, source_confidence="official"),
    "sicoob_mastercard_black": _profile("Sicoob Mastercard Black", "https://www.sicoob.com.br/web/sicoob/mastercard-black-pf", SICOOB_BLACK, annual_fee=0),
    "sicoob_merit": _profile("Sicoob Visa Infinite Zenith", "https://www.sicoob.com.br/web/sicoob/visa-zenith", SICOOB_ZENITH, earning_rate=2.5, annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "sicoob_pj": _profile("Sicoob PJ", "https://www.sicoob.com.br/web/sicoobempresarial/mastercard-empresarial-pj", [_benefit("sicoob_pj_approx", "Pagamento por aproximação", "security", 40, 1, "Benefício oficial para PJ."), _benefit("sicoob_pj_virtual", "Cartão virtual", "security", 60, 1, "Cartão virtual nos apps Sicoob ou Sicoobcard."), _benefit("sicoob_pj_fx", "Cotação por dólar PTAX + IOF", "travel", 60, 1, "Conversão internacional sem taxas adicionais no câmbio.")], annual_fee=0, source_confidence="official"),
    "sicoob_platinum": _profile("Sicoob Platinum", "https://www.sicoob.com.br/web/sicoobmaxicredito/visa-platinum-pf", [_benefit("sicoob_platinum_points", "Programa Sicoobcard Prêmios", "program", 80, 1, "Pontos podem virar produtos, crédito na fatura, milhas e aportes no Sicoob Previ."), _benefit("sicoob_platinum_travel", "Benefícios Mastercard/Visa Platinum", "travel", 120, 1, "Benefícios de viagem e compras da bandeira Platinum.")], annual_fee=0, source_confidence="official"),
    "sicoob_visa_infinite": _profile("Sicoob Visa Infinite Zenith", "https://www.sicoob.com.br/web/sicoob/visa-zenith", SICOOB_ZENITH, earning_rate=4.0, annual_fee=0),
    "sicoob_zenith": _profile("Sicoob Visa Infinite Zenith", "https://www.sicoob.com.br/web/sicoob/visa-zenith", SICOOB_ZENITH, earning_rate=4.0, annual_fee=0),
    "sicredi_gold": _profile("Sicredi Gold", "https://www.sicredi.com.br/site/cartoes/cartao-sicredi-gold/", [_benefit("sicredi_gold_points", "1 ponto por dólar gasto", "program", 0, 1, "Pontuação oficial do Sicredi Gold.", feeds_decision=False), _benefit("sicredi_gold_limit", "Maior limite de crédito", "fee", 40, 1, "Benefício oficial do cartão para compras e organização financeira."), _benefit("sicredi_gold_rewards", "Programa de Recompensas Sicredi", "program", 80, 1, "Pontos podem ir para produtos, viagens e benefícios do programa.")], annual_fee=0, source_confidence="official"),
    "sicredi_mastercard_black": _profile("Sicredi Mastercard Black", "https://www.sicredi.com.br/site/cartoes/cartao-para-voce/", SICREDI_BLACK, earning_rate=2.0, annual_fee=0),
    "sicredi_platinum": _profile("Sicredi Platinum", "https://www.sicredi.com.br/site/cartoes/cartao-sicredi-platinum/", [_benefit("sicredi_platinum_points", "1,5 pontos por dólar gasto", "program", 0, 1, "Pontuação oficial do Sicredi Platinum.", feeds_decision=False), _benefit("sicredi_platinum_concierge", "Concierge e assistência em viagens", "travel", 120, 1, "Atendimento concierge 24h e serviços de viagem."), _benefit("sicredi_platinum_medical", "Assistência médica internacional", "travel", 120, 1, "Serviços médicos de emergência internacional quando usa passagens internacionais.")], annual_fee=0, source_confidence="official"),
    "sicredi_visa_infinite": _profile("Sicredi Visa Infinite", "https://www.sicredi.com.br/site/cartoes/cartao-sicredi-visa-infinite/", SICREDI_VISA, earning_rate=3.0, annual_fee=0),
    "sisprime_mastercard_black": _profile("Sisprime Mastercard Black", "https://www.sisprime.com.br/", [_benefit("sisprime_black_points", "Cartão premium para alta renda", "program", 60, 1, "Produto oficial Sisprime com foco em viagens e relacionamento premium."), _benefit("sisprime_black_benefits", "Benefícios Mastercard Black", "travel", 120, 1, "Benefícios da bandeira para compras e viagens.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "tribanco_empresarial": _profile("Tribanco Empresarial", "https://www.tribanco.com.br/", [_benefit("tribanco_emp_approx", "Pagamento por aproximação", "security", 40, 1, "Benefício operacional do cartão empresarial."), _benefit("tribanco_emp_virtual", "Cartão virtual e compras online", "security", 60, 1, "Recurso para compras online com mais controle.")], annual_fee=0, source_confidence="official_benefit_with_issuer_estimate"),
    "unicred_impar_visa_infinite": _profile("Unicred Ímpar", "https://www.unicred.com.br/solucoes/impar", UNICRED_IMPAR, earning_rate=4.5, annual_fee=0),
    "unicred_visa_infinite": _profile("Unicred Visa", "https://unicred.com.br/solucoes/cartoes", UNICRED_VISA, earning_rate=2.2, annual_fee=0),
    "unicred_visa_privilege": _profile("Unicred Visa Infinite Privilege", "https://www.unicred.com.br/solucoes/privilege", UNICRED_VISA + [_benefit("unicred_privilege_luxury", "Visa Infinite Privilege", "travel", 120, 1, "Benefícios premium do cartão Privilege.")], earning_rate=2.2, annual_fee=0),
    "unique_mastercard_black": _profile("Santander Unique Cashback", "https://www.santander.com.br/banco/unique-black", SANTANDER_UNIQUE, earning_rate=2.0, annual_fee=0),
    "unique_visa_infinite": _profile("Santander Unique Cashback", "https://www.santander.com.br/banco/unique-black", SANTANDER_UNIQUE, earning_rate=2.0, annual_fee=0),
    "unlimited_mastercard_black": _profile("Santander Unlimited Black", "https://www.santander.com.br/cartao-credito-santander/unlimited", SANTANDER_UNLIMITED, earning_rate=2.6, annual_fee=2199.96),
    "unlimited_visa_infinite": _profile("Santander Unlimited Black", "https://www.santander.com.br/cartao-credito-santander/unlimited", SANTANDER_UNLIMITED, earning_rate=3.0, annual_fee=2199.96),
    "xp_legacy": _profile("XP Visa Infinite", XP_CARD_URL, [_benefit("xp_legacy_investback", "1% Investback ou 2,2 pts./US$", "cashback", 120, 1, "Versão legado da proposta oficial da XP."), _benefit("xp_legacy_lounge", "4 acessos gratuitos à Sala VIP Infinite", "airline", 180, 4, "Benefício oficial da XP para o cartão Visa Infinite."), _benefit("xp_legacy_advice", "Assessoria de investimentos 360º", "program", 80, 1, "Benefício oficial da plataforma XP.")], earning_rate=3.0, annual_fee=0),
    "xp_visa_infinite": _profile("XP Visa Infinite", XP_CARD_URL, [_benefit("xp_visa_investback", "1% Investback ou 2,2 pts./US$", "cashback", 120, 1, "Versão oficial da XP Visa Infinite."), _benefit("xp_visa_lounge", "4 acessos gratuitos à Sala VIP Infinite", "airline", 180, 4, "Benefício oficial da XP para o cartão Visa Infinite."), _benefit("xp_visa_advice", "Assessoria de investimentos 360º", "program", 80, 1, "Benefício oficial da plataforma XP.")], earning_rate=2.2, annual_fee=0),
})


PROGRAM_FALLBACK_PROFILES: dict[str, dict[str, Any]] = {
    "azul_fidelidade": _profile("Azul Fidelidade", AZUL_URL, AZUL_CORE, source_confidence="official_program_fallback"),
    "latam_pass": _profile("LATAM Pass", LATAM_URL, LATAM_CORE, source_confidence="official_program_fallback"),
    "smiles": _profile("Smiles", SMILES_URL, SMILES_CORE, source_confidence="official_program_fallback"),
    "aadvantage": _profile("AAdvantage", AADVANTAGE_QUARTZ_URL, AADVANTAGE_CORE, source_confidence="official_program_fallback"),
    "livelo": _profile("Livelo", BRADESCO_LIVELO_URL, LIVELO_CORE, source_confidence="official_program_fallback"),
    "esfera": _profile("Esfera", SANTANDER_ESFERA_URL, ESFERA_CORE, source_confidence="official_program_fallback"),
    "membership_rewards": _profile("Membership Rewards / Livelo", AMEX_PLATINUM_METAL_URL, [_benefit("membership_flex", "Pontos flexiveis para parceiros", "transfer", 140, 1, "Confirme parceiros e ratios antes de transferir.")], source_confidence="official_program_fallback"),
    "revpoints": _profile("RevPoints", REVOLUT_CREDIT_CARD_URL, [_benefit("revpoints_airline_miles", "RevPoints para milhas aereas", "transfer", 140, 1, "Revolut Brasil informa troca por milhas Qatar Airways, Iberia e Etihad.")], source_confidence="official_program_fallback"),
}
