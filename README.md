# Automação de Pesquisa de Preços

Bot de automação que pesquisa produtos em e-commerces brasileiros (Google Shopping e Buscapé), filtra por faixa de preço e termos banidos, exporta os resultados para Excel e envia notificação por email via Outlook.

## Pipeline de Execução

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐     ┌─────────────┐
│  Lê produtos do │────▶│  Pesquisa em cada │────▶│  Filtra ofertas │────▶│  Salva Excel │
│  arquivo Excel  │     │  e-commerce        │     │  por preço e    │     │  + envia     │
│  (buscas.xlsx)  │     │  (Playwright)      │     │  termos banidos │     │  email       │
└─────────────────┘     └──────────────────┘     └─────────────────┘     └─────────────┘
```

1. **Leitura**: Carrega a lista de produtos de `data/buscas.xlsx` com nome, termos banidos, preço mínimo e máximo
2. **Scraping**: Para cada produto, navega no Google Shopping e Buscapé usando Playwright
3. **Filtragem**: Descarta resultados que contenham termos banidos ou estejam fora da faixa de preço
4. **Exportação**: Salva as ofertas encontradas em `data/ofertas.xlsx`
5. **Notificação**: Envia email via Outlook com a tabela de ofertas (se configurado)

## Estrutura do Projeto

```
automacao-pesquisa-precos/
├── src/
│   ├── main.py                  # Orquestrador do pipeline
│   ├── config.py                # Configurações via .env
│   ├── models.py                # Dataclasses (Product, Offer)
│   ├── scrapers/
│   │   ├── base.py              # Classe abstrata BaseScraper
│   │   ├── google_shopping.py   # Scraper do Google Shopping
│   │   └── buscape.py           # Scraper do Buscapé
│   ├── services/
│   │   ├── excel_service.py     # Leitura/escrita de Excel
│   │   └── email_service.py     # Envio de email via Outlook
│   └── utils/
│       └── text.py              # Utilitários (parse de preço, filtros)
├── data/
│   └── buscas.xlsx              # Arquivo de entrada com produtos
├── legado/                      # Notebooks Jupyter originais
├── pyproject.toml               # Configuração do Poetry
├── .env.example                 # Template de variáveis de ambiente
└── .gitignore
```

## Design Pattern

O projeto utiliza **Strategy Pattern** para os scrapers:

- `BaseScraper` define a interface abstrata com o método `search(product) -> list[Offer]`
- `GoogleShoppingScraper` e `BuscapeScraper` implementam as estratégias concretas de scraping
- O orquestrador (`main.py`) itera sobre os scrapers de forma uniforme

## Pré-requisitos

- Python 3.10+
- [Poetry](https://python-poetry.org/docs/#installation)
- Windows com Microsoft Outlook (para envio de email)

## Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/automacao-pesquisa-precos.git
cd automacao-pesquisa-precos

# 2. Instale as dependências
poetry install

# 3. Instale o navegador Chromium para o Playwright
poetry run playwright install chromium

# 4. Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env com seu email e preferências
```

## Configuração

Copie `.env.example` para `.env` e configure:

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `EMAIL_RECIPIENT` | Email para receber as ofertas | *(obrigatório)* |
| `INPUT_FILE` | Nome do arquivo de entrada | `buscas.xlsx` |
| `OUTPUT_FILE` | Nome do arquivo de saída | `ofertas.xlsx` |
| `HEADLESS` | Rodar sem interface gráfica | `false` |

## Arquivo de Entrada

O arquivo `data/buscas.xlsx` deve conter as seguintes colunas:

| Coluna | Descrição | Exemplo |
|--------|-----------|---------|
| Nome | Nome do produto a pesquisar | `iphone 12 64 gb` |
| Termos banidos | Palavras que excluem resultados | `mini watch` |
| Preço mínimo | Valor mínimo aceitável | `3000` |
| Preço máximo | Valor máximo aceitável | `3500` |

## Como Executar

```bash
# Usando Poetry
poetry run python -m src.main

# Ou via script registrado
poetry run pesquisa-precos
```

## Tecnologias

- **[Playwright](https://playwright.dev/python/)** — Automação de navegador (substitui Selenium)
- **[Pandas](https://pandas.pydata.org/)** — Manipulação de dados e Excel
- **[Poetry](https://python-poetry.org/)** — Gerenciamento de dependências
- **[python-dotenv](https://github.com/theskumar/python-dotenv)** — Variáveis de ambiente
- **[pywin32](https://github.com/mhammond/pywin32)** — Integração com Outlook (Windows)
