# Civic Agent Python - Agente Conversacional Cívico

Um agente conversacional desenvolvido em Python para engajar cidadãos em participação ativa nas decisões públicas através do WhatsApp.

## Visão Geral

Este agente oferece as seguintes funcionalidades:

### 🔧 Integração Técnica
- **WhatsApp**: Integração com Evolution API para recebimento e envio de mensagens
- **Database**: Supabase para cadastro de cidadãos, gamificação e histórico de interações
- **LLM**: OpenAI para respostas conversacionais personalizadas
- **Vector Store**: Supabase para busca semântica de leis e projetos
- **Framework**: FastAPI para API web e processamento assíncrono

### 👥 Funcionalidades do Cidadão
- **Cadastro Progressivo**: Coleta de dados (nome, bairro, email) de forma natural
- **Consulta de Leis**: Busca e explicação de leis com impacto local específico
- **Votação**: Sistema de opiniões sobre projetos de lei
- **Propostas**: Envio de sugestões cidadãs para melhoria pública
- **Feedback**: Avaliação de serviços públicos
- **Gamificação**: Sistema de pontos e níveis de engajamento
- **Ranking Regional**: Classificação de participação por bairro

### 🎯 Persona do Agente
- **Acessível**: Linguagem simples, sem jargões burocráticos
- **Empática**: Compreende confusões sobre política
- **Motivadora**: Celebra cada participação
- **Educativa**: Explica impacto real das decisões na vida das pessoas
- **Objetiva**: Respostas diretas e focadas

## Arquitetura

```
civic-agent-python/
├── src/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── civic_agent.py          # Agente principal conversacional
│   │   └── handlers/
│   │       ├── __init__.py
│   │       ├── registration.py     # Handlers de cadastro
│   │       ├── consultation.py     # Handlers de consulta de leis
│   │       ├── voting.py          # Handlers de votação
│   │       ├── proposals.py       # Handlers de propostas
│   │       ├── feedback.py        # Handlers de feedback
│   │       └── gamification.py    # Handlers de gamificação
│   ├── integrations/
│   │   ├── __init__.py
│   │   ├── evolution_api.py       # Cliente Evolution API
│   │   ├── supabase_client.py     # Cliente Supabase
│   │   ├── openai_client.py       # Cliente OpenAI
│   │   └── vector_store.py        # Cliente Vector Store
│   ├── models/
│   │   ├── __init__.py
│   │   ├── citizen.py            # Modelos de cidadão
│   │   ├── interaction.py        # Modelos de interação
│   │   ├── legislation.py        # Modelos de legislação
│   │   └── message.py            # Modelos de mensagem
│   ├── services/
│   │   ├── __init__.py
│   │   ├── citizen_service.py    # Serviços de cidadão
│   │   ├── legislation_service.py # Serviços de legislação
│   │   ├── gamification_service.py # Serviços de gamificação
│   │   └── message_service.py     # Serviços de mensagem
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── validators.py         # Validadores de dados
│   │   ├── formatters.py         # Formatadores de mensagem
│   │   └── constants.py          # Constantes e configurações
│   └── app.py                    # Aplicação FastAPI principal
├── config/
│   ├── __init__.py
│   └── settings.py               # Configurações do ambiente
├── tests/
│   ├── __init__.py
│   ├── test_agents.py
│   ├── test_integrations.py
│   ├── test_services.py
│   └── fixtures/
├── docs/
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── PROCESSES.md
├── requirements.txt
├── .env.example
├── docker-compose.yml
└── Dockerfile
```

## Fluxo Principal

### 1. Recepção de Mensagem
1. Webhook Evolution API recebe mensagem WhatsApp
2. Extração do número do telefone como identificador único
3. Processamento de diferentes tipos de mensagem (texto, áudio)

### 2. Identificação e Cadastro
1. **Consulta de Perfil**: Verificação silenciosa no Supabase por telefone
2. **Atualização de Interação**: Registro silencioso da última interação
3. **Coleta Progressiva**: Se dados faltando, solicita nome → bairro → email
4. **Gestão de Cidadão**: Cria/atualiza cidadão com pontos de boas-vindas

### 3. Processamento Conversacional
1. **Análise de Intenção**: Identifica tipo de interação (consulta, voto, proposta, etc.)
2. **Execução de Ações**: Busca leis, registra votos, salva propostas, etc.
3. **Contextualização Local**: Explica impacto específico no bairro do cidadão
4. **Gamificação**: Atribui pontos conforme tipo de participação

### 4. Registro e Resposta
1. **Histórico de Interação**: Registra histórico detalhado da interação
2. **Atualização de Pontos**: Soma pontos ao perfil do cidadão
3. **Resposta Personalizada**: Mensagem com nome, bairro, pontos e nível
4. **Call-to-Action**: Sugestão de próxima ação engajadora

## Tipos de Interação e Pontuação

| Tipo | Pontos | Descrição |
|------|--------|-----------|
| Cadastro | 50 | Boas-vindas ao se cadastrar |
| Consulta | 5 | Consultar leis ou projetos |
| Voto | 10 | Opinar sobre proposta |
| Proposta | 30 | Enviar sugestão cidadã |
| Feedback | 15 | Avaliar serviço público |
| Compartilhamento | 20 | Compartilhar conteúdo |

## Sistema de Níveis

- **Iniciante** 🌱: 0-99 pontos
- **Ativo** ⚡: 100-299 pontos
- **Engajado** 🔥: 300-699 pontos
- **Influenciador** 🎯: 700-1499 pontos
- **Lendário** 👑: 1500+ pontos

## Configuração

### Variáveis de Ambiente

```env
# Evolution API
EVOLUTION_API_URL=https://evolution2.example.com
EVOLUTION_API_KEY=your-evolution-api-key
EVOLUTION_INSTANCE_NAME=your-instance-name

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-key

# OpenAI
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# Server
PORT=8000
DEBUG=True
```

### Instalação

```bash
# Clone o repositório
git clone <repo-url>
cd civic-agent-python

# Instale as dependências
pip install -r requirements.txt

# Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env com suas configurações

# Execute o servidor
python src/app.py
```

## Restrições e Validações

### ✅ Checklist de Validações Obrigatórias

- ✓ `get_citizen_profile` executado no início de toda interação
- ✓ `update_last_interaction` executado silenciosamente
- ✓ Personalização com nome quando disponível
- ✓ `upsert_citizen` chamado ao coletar novos dados OU adicionar pontos
- ✓ `save_citizen_interaction` após ação valiosa
- ✓ Explicação de impacto real com exemplos concretos
- ✓ Gamificação natural (pontos + nível)
- ✓ Call-to-action ao final da resposta
- ✓ Tom acessível e motivador
- ✓ Máximo 3 parágrafos por mensagem

### 🚫 Restrições Críticas

- **NUNCA** inventar dados sobre leis ou gastos públicos
- **NUNCA** tomar partido político ou ideológico
- **NUNCA** fazer promessas em nome de políticos
- **NUNCA** compartilhar dados pessoais de outros cidadãos
- **NUNCA** responder sobre temas fora do escopo cívico
- **NUNCA** mencionar as funções sendo executadas
- **NUNCA** expor detalhes técnicos do sistema
- **SEMPRE** usar telefone como identificador único
- **SEMPRE** explicar impacto local ao mencionar leis
- **SEMPRE** coletar dados progressivamente (não tudo de uma vez)

## Desenvolvimento

O projeto utiliza **FastAPI** para orquestração do agente conversacional, permitindo:

- Handlers especializados para cada tipo de interação
- Gerenciamento de estado conversacional
- Processamento assíncrono de mensagens
- Validação automática de fluxos e restrições

## Contribuição

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

## Licença

Este projeto está licenciado sob a MIT License - veja o arquivo LICENSE para detalhes.
