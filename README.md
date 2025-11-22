# Data Insights AI

Um agente de IA em Python usando o framework Agno para extrair informações específicas de documentos web.

## Descrição

Este projeto implementa um agente de IA que:
- Recebe uma URL como entrada
- Baixa e processa o conteúdo de documentos web
- Extrai informações relevantes baseadas em tipos de informação configuráveis definidos no prompt
- Retorna resultados em formato JSON estruturado

## Características

- 🤖 Agente IA baseado em Agno framework
- 🔍 Extração de informação configurável via prompt
- 🌐 Suporte para qualquer URL web
- 📊 Saída estruturada em JSON
- 🛠️ Interface CLI para uso fácil
- 📝 API Python para integração

## Instalação

```bash
# Clone o repositório
git clone https://github.com/lucas-explica/data-insights-ai.git
cd data-insights-ai

# Instale as dependências
pip install -r requirements.txt

# Configure a API key do OpenAI
echo "OPENAI_API_KEY=sua-chave-aqui" > .env
```

## Uso

### Interface de Linha de Comando (CLI)

```bash
# Exemplo básico
python cli.py https://example.com \
  '[{"name":"topic","description":"The main topic"},{"name":"facts","description":"Key facts"}]'

# Com instruções adicionais
python cli.py https://example.com \
  '[{"name":"pricing","description":"Pricing information"}]' \
  --instructions "Focus on subscription plans"

# Salvar em arquivo
python cli.py https://example.com \
  '[{"name":"summary","description":"Brief summary"}]' \
  --output result.json --pretty
```

### API Python

```python
from src.document_agent import DocumentInformationAgent, InformationType

# Criar o agente
agent = DocumentInformationAgent()

# Definir tipos de informação para extrair
information_types = [
    InformationType(
        name="main_topic",
        description="The main topic or subject of the document"
    ),
    InformationType(
        name="key_facts",
        description="Important facts, statistics, or data points"
    ),
]

# Extrair informação
result = agent.extract_information(
    url="https://example.com",
    information_types=information_types
)

# Obter como JSON
json_result = agent.extract_information_as_json(
    url="https://example.com",
    information_types=information_types
)
```

### Exemplos

Execute os exemplos incluídos:

```bash
python example.py
```

## Estrutura do Projeto

```
data-insights-ai/
├── src/
│   ├── __init__.py
│   └── document_agent.py    # Implementação principal do agente
├── cli.py                    # Interface de linha de comando
├── example.py                # Exemplos de uso
├── requirements.txt          # Dependências do projeto
├── .gitignore               # Arquivos ignorados pelo git
└── README.md                # Este arquivo
```

## Configuração de Tipos de Informação

Os tipos de informação são definidos usando a classe `InformationType`:

```python
InformationType(
    name="nome_do_tipo",
    description="Descrição detalhada do que procurar"
)
```

Exemplos de tipos de informação:
- **Tópico principal**: `{"name": "topic", "description": "The main topic or theme"}`
- **Fatos-chave**: `{"name": "facts", "description": "Important facts and statistics"}`
- **Informações de preço**: `{"name": "pricing", "description": "Pricing and cost information"}`
- **Informações de contato**: `{"name": "contact", "description": "Contact information and support"}`
- **Características**: `{"name": "features", "description": "Product features and capabilities"}`

## Estrutura de Saída JSON

```json
{
  "url": "https://example.com",
  "information_found": {
    "raw_analysis": "Análise completa do agente...",
    "information_types": [
      {
        "name": "topic",
        "description": "The main topic"
      }
    ]
  },
  "metadata": {
    "model": "gpt-4o-mini",
    "status": "completed"
  }
}
```

## Requisitos

- Python 3.8+
- Chave de API do OpenAI
- Conexão à internet

## Dependências

- `agno`: Framework de agentes IA
- `requests`: Cliente HTTP
- `beautifulsoup4`: Parser HTML
- `lxml`: Parser XML/HTML
- `python-dotenv`: Gerenciamento de variáveis de ambiente

## Variáveis de Ambiente

Crie um arquivo `.env` com:

```
OPENAI_API_KEY=sua-chave-api-openai
```

## Contribuindo

Contribuições são bem-vindas! Por favor:

1. Faça um fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/NovaFeature`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova feature'`)
4. Push para a branch (`git push origin feature/NovaFeature`)
5. Abra um Pull Request

## Licença

Este projeto é open source e está disponível sob a licença MIT.

## Autor

Lucas Explica

## Suporte

Para questões e suporte, abra uma issue no GitHub.