# MilhaCerta

Aplicacao em Python/Flask para centralizar programas de fidelidade e tomar decisoes de emissao mesmo sem acesso a APIs de companhias aereas.

O usuario informa os valores encontrados e o motor local avalia:

- valor obtido por milha;
- custo de aquisicao das milhas e custo efetivo do resgate;
- economia em relacao ao pagamento em dinheiro;
- saldo disponivel e pontos transferiveis;
- bonus de transferencia;
- proximidade do vencimento;
- referencias diferentes para voos nacionais, internacionais, executiva e hoteis.

O resultado pode ser `usar milhas`, `transferir e usar`, `pagar em dinheiro`, `comparar outras datas` ou `saldo insuficiente`, sempre acompanhado das contas e justificativas.

O motor tambem compara uma cotacao de **milhas + dinheiro**. O painel de transferencias permite cadastrar campanhas bonificadas e alerta, ao abrir o aplicativo, quando uma promocao ativa termina em ate tres dias.

A versao v5 adiciona uma calculadora de **compras com milhas** para produtos, vouchers e shopping de programas. Ela compara o valor final em dinheiro com milhas exigidas, coparticipacao, frete, custo de aquisicao e minimo aceitavel por milha.

A tela inicial tambem inclui um **guia rapido de termos, siglas e Seats.aero**. Ele explica CPM, milheiro, award, YQ, IATA, aliancas, classes J/F/Y e codigos multi-cidade como AAH, UAH, EUR e SAM.

Para uso no dia a dia, a area **Comparador rapido** concentra o fluxo principal:

- compara preco em dinheiro com cotacoes reais em milhas;
- separa cotacao por `tabela fixa`, `dinamica`, `promocao` ou `parceira`;
- estima automaticamente quantas milhas fariam sentido pelo valor do milheiro;
- ordena as opcoes por valor por milha;
- salva historico das comparacoes;
- salva carteira real de saldos, vencimentos e custo medio;
- mostra alertas de vencimento de milhas e promocoes cadastradas.

## SerpApi Google Flights

A busca de voos reais usa `https://serpapi.com/search.json?engine=google_flights`. Configure a chave sem coloca-la no codigo:

```bash
export SERPAPI_API_KEY="SUA_CHAVE"
```

Para tornar a configuracao permanente, adicione a linha ao `~/.profile` e entre novamente na sessao. O backend envia a chave diretamente para a SerpApi; ela nunca e retornada ao navegador. Sem chave ou em caso de erro/cota esgotada, o aplicativo oferece a pesquisa assistida.

Alternativamente, salve apenas a chave no arquivo `apiserp` na pasta do projeto ou em `~/.local/share/milhacerta/apiserp` (ou `$XDG_DATA_HOME/milhacerta/apiserp`). Quando o pacote Linux ou o instalador sao gerados, esse arquivo tambem pode ser copiado ao lado do executavel para ficar disponivel no app empacotado.

## Web scraping controlado

Na aba **Viagens**, informe qualquer URL HTTPS publica de uma busca de voos ou pagina de promocoes. O aplicativo respeita `robots.txt`, bloqueia enderecos locais/privados, limita cada pagina a 2 MB e encerra consultas lentas. Ele procura precos em reais, quantidades de milhas/pontos e percentuais de bonus no HTML recebido.

Paginas que exigem login, CAPTCHA, contornam `robots.txt` ou renderizam resultados somente com JavaScript podem nao retornar dados. Nesses casos, use a SerpApi ou a comparacao manual. Todo resultado extraido deve ser confirmado na fonte antes de emitir ou transferir pontos.

## Bot award integrado

Para pesquisas award, o app usa um bot local baseado em Playwright como alternativa ao scraping HTML direto. O pacote Linux gerado pelo projeto inclui o Chromium do Playwright.

Em ambiente de desenvolvimento, ou se precisar reinstalar o navegador do bot pela tela **Sobre / Diagnostico**, use:

```bash
pip install playwright
python -m playwright install chromium
```

O bot abre uma rodada multi-fonte com origem, destino, data, viajantes e cabine preenchidos automaticamente em Seats.aero, AwardFares, SeatSpy e FlightConnections. Ele nao tenta contornar login, CAPTCHA ou bloqueios; confirme disponibilidade, taxas e regras no programa emissor antes de transferir pontos.

## Aplicativo MilhaCerta

MilhaCerta roda em `/` com uma aba nativa de financas para receitas, despesas, orcamento, metas, recorrencias, portfolio, educacao, relatorios e backup local. Cartoes, CPM e milhas ficam concentrados nas abas proprias do MilhaCerta, sem depender de um app Fina separado.

Cada preco de passagem em dinheiro tambem recebe uma estimativa em milhas, calculada pelo valor configuravel de 1.000 milhas. Essa conversao e uma referencia para comparacao; a tarifa award real deve ser confirmada no programa de fidelidade.

A area de hospedagem compara dinheiro e pontos incluindo cashback, pontos gerados, beneficios de status, canal de reserva e noite gratis, alem de recomendar redes por regiao e objetivo. A locacao de carros compara dinheiro e pontos com seguro, taxas, condutor adicional, combustivel, pedagios, cashback, beneficios do cartao e quilometragem excedente.

Os pontos transferiveis devem ser informados manualmente no motor de decisao. O saldo do programa continua separado, evitando contar a mesma milha duas vezes. As APIs recebem somente os parametros necessarios para cada simulacao.

A area **Qual programa usar?** compara Smiles, LATAM Pass e Azul Fidelidade conforme regiao, objetivo, cotacao em milhas, saldo e bonus de transferencia. O ranking usa o total de pontos bancarios consumidos e alerta contra transferencias especulativas.

A area **Pesquisa assistida** monta voos em dinheiro com Google Voos e ITA Matrix, usa programas diretos e Seats.aero para award, marca cada fonte como link preenchido, bot assistido ou conector progressivo e salva a busca com confianca no historico local. Valores lidos ou confirmados manualmente podem ser enviados diretamente para o motor de decisao.

O material de estudo fornecido tambem adicionou pesquisa award, programas internacionais para investigacao e uma calculadora de hospedagem com cashback, status, pontos gerados e quinta noite gratis. A rastreabilidade dessa incorporacao esta em [FONTES_ESTUDO.md](FONTES_ESTUDO.md).

O segundo passo de hospedagem inclui um catalogo com 20 ecossistemas hoteleiros e um recomendador por regiao, objetivo, duracao e canal. Ele apresenta beneficios de status e resgate com os respectivos alertas de elegibilidade.

As regras publicas consultadas em 23/06/2026 estao consolidadas em `/api/knowledge`. O aplicativo usa essas fontes para tratar compra de milhas, shopping de pontos, validade e beneficios de hotel como regras condicionais e atuais, nao como tabelas fixas.

## Catalogos globais e mapa

O aplicativo inclui:

- mais de 70 programas aereos, hoteleiros e moedas flexiveis;
- base pesquisavel com mais de 6 mil companhias aereas ativas e historicas;
- pesquisa assistida, ferramentas award, mapas de rotas e agencias online;
- base local comprimida com mais de 85 mil aeroportos, aerodromos e heliportos;
- busca por codigo IATA, ICAO, cidade, nome ou pais;
- mapa interativo com OpenStreetMap e Leaflet.

Atualize a base de aeroportos periodicamente:

```bash
python sync_airports.py
```

Atualize tambem a base de companhias:

```bash
python sync_airlines.py
```

A fonte do arquivo e o projeto OurAirports. O catalogo de fidelidade e amplo, mas nao pode ser considerado um registro permanente de todos os programas existentes, pois o mercado muda continuamente.

A fonte de companhias e o OpenFlights. A base inclui empresas historicas e codigos reutilizados; use-a para descoberta e pesquisa, nao como confirmacao de operacao atual.

## Executar no Linux

Requer Python 3.14.6.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Acesse `http://127.0.0.1:5000`.

Por padrao, saldos, historico e ofertas iniciam vazios para nao apresentar exemplos como dados reais. Para visualizar os dados demonstrativos:

```bash
MILHACERTA_DEMO=1 python app.py
```

Os dados do usuario ficam em `~/.local/share/milhacerta`, conforme a especificacao XDG. Para mudar esse local, defina `MILHACERTA_DATA_DIR`.

## Gerar e instalar o pacote Linux

O build gera um aplicativo independente e um arquivo `.tar.gz`:

```bash
chmod +x build.sh install-linux.sh
./build.sh
```

Se o Python 3.14 nao estiver no `PATH`, informe o executavel explicitamente:

```bash
./build.sh --python /caminho/para/python3.14
```

Saidas:

- executavel portatil: `dist/MilhaCerta/MilhaCerta`;
- pacote portatil: `release/MilhaCerta-26.0.0-linux-<arquitetura>.tar.gz`;
- instalador para Linux Mint, Ubuntu e Debian: `release/milhacerta_26.0.0_<arquitetura>.deb`.

Instale o pacote `.deb` com:

```bash
sudo apt install ./release/milhacerta_26.0.0_amd64.deb
```

Para instalar no usuario atual, incluindo o comando `milhacerta` e um atalho no menu de aplicativos:

```bash
./install-linux.sh
```

Garanta que `~/.local/bin` esteja no `PATH`. O script nao requer acesso root e instala os arquivos em `$XDG_DATA_HOME/milhacerta`.

Para encerrar o processo local quando terminar de usar o app, abra a aba **Operacao** e use **Encerrar aplicativo**.

## Usar somente no terminal

O motor de decisao nao depende do Flask:

```bash
python decision_engine.py
```

## Testes

```bash
python -m pytest
```

As ofertas de exemplo aparecem somente com `MILHACERTA_DEMO=1`. No modo normal, a busca local fica vazia e a calculadora usa exclusivamente os valores reais digitados pelo usuario. As referencias sao criterios de comparacao, nao garantia de disponibilidade ou rentabilidade.

As formulas, referencias e fatores qualitativos estao detalhados em [CONHECIMENTO.md](CONHECIMENTO.md).
