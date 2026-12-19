Português | [English](README.en.md)

# Relatório de conversas do chatbot

Lê o histórico de conversas de um chatbot (CSV) e gera um relatório HTML com as mensagens que o bot não entendeu, os pontos de transbordo para atendente e as intenções com menor confiança.

![Prévia do relatório](docs/report-preview.png)

## Por que eu fiz

No dia a dia com chatbots, analisar conversas para achar mensagens não reconhecidas e motivos de transbordo é uma tarefa que se repete. Este projeto automatiza uma versão dessa análise. Os dados do exemplo são **fictícios** (um chatbot de app de entregas), gerados por um script do próprio repositório.

## Funcionalidades

- Indicadores gerais: conversas, taxa de não reconhecimento, taxa de transbordo, confiança média e satisfação.
- Mensagens não reconhecidas mais comuns, agrupadas mesmo quando escritas de formas diferentes ("Não caiu!!" e "nao caiu").
- Palavras mais frequentes nas mensagens não reconhecidas, para descobrir assuntos novos.
- Intenções que mais geram transbordo e as de menor confiança, para priorizar melhorias.
- Comparação por canal (WhatsApp, site, app).
- Relatório em um único arquivo HTML, com tema claro e escuro e leitura boa no celular.

## Tecnologias e por que as escolhi

| Tecnologia | Motivo |
|---|---|
| Python 3.10+ (só biblioteca padrão) | Sem dependências para instalar: `csv`, `argparse`, `dataclasses` e `html` resolvem tudo |
| `unittest` | Já vem com o Python, então os testes rodam em qualquer máquina |
| HTML e CSS puros | O relatório abre em qualquer navegador e pode ser enviado por e-mail |

## Como rodar

### Pré-requisitos

- Python 3.10 ou superior (testado no 3.13)

### Instalação

```bash
git clone https://github.com/ALEX-OLIVEIRA-git/chatbot-conversation-report.git
cd chatbot-conversation-report
```

### Execução

```bash
python -m chatbot_insights data/sample_conversations.csv -o report.html
```

Abra o `report.html` no navegador. Opções:

| Opção | O que faz | Padrão |
|---|---|---|
| `-o`, `--output` | Arquivo HTML de saída | `report.html` |
| `--threshold` | Confiança mínima (0 a 1) para a mensagem contar como reconhecida | `0.4` |
| `--top` | Quantos itens mostrar em cada ranking | `10` |
| `--title` | Título do relatório | Relatório de conversas do chatbot |

Para gerar os dados de exemplo de novo: `python scripts/generate_sample_data.py`.

### Formato do CSV

| Coluna | Descrição |
|---|---|
| `conversation_id` | Identificador da conversa |
| `timestamp` | Data e hora no formato ISO, como `2026-12-01T10:30:00` |
| `channel` | Canal (whatsapp, site, app...) |
| `user_message` | Mensagem do usuário |
| `intent` | Intenção reconhecida pelo bot (`fallback` quando não entendeu) |
| `confidence` | Confiança da intenção, de 0 a 1 |
| `transferred` | `yes` ou `no` (também aceita `sim` e `não`): houve transbordo para atendente |
| `satisfaction` | Nota de 1 a 5, ou vazio se o usuário não avaliou |

## Como testar

```bash
python -m unittest -v
```

## Decisões técnicas

- Os cálculos ficam em `metrics.py` como funções puras (recebem dados, devolvem resultados), o que facilita testar sem ler arquivos nem abrir navegador.
- A leitura do CSV (`loader.py`) valida cada campo e informa a linha do erro, em vez de quebrar no meio da análise.
- Uma mensagem conta como "não reconhecida" quando a intenção é `fallback` **ou** a confiança fica abaixo do limite. O limite é ajustável porque cada plataforma calibra a confiança de um jeito.

## Limitações e próximos passos

- As mensagens são agrupadas por texto igual depois de normalizado, não por significado. Frases diferentes com o mesmo sentido aparecem separadas.
- [ ] Agrupar mensagens parecidas por similaridade
- [ ] Mostrar a evolução dos indicadores por dia
- [ ] Ler direto os logs exportados por plataformas de chatbot, sem converter para CSV

## Autor

**Alex de Oliveira**
[GitHub](https://github.com/ALEX-OLIVEIRA-git) · [LinkedIn](https://www.linkedin.com/in/oalexrs/) · [Portfólio](https://alex-oliveira-git.github.io) · [oliveira.alex.art@outlook.com](mailto:oliveira.alex.art@outlook.com)

## Licença

Distribuído sob a licença MIT. Veja o arquivo `LICENSE`.
