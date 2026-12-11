# Orquestração de Agentes de IA com Claude

![testes](https://github.com/hugo808ts/orquestrador-multiagente-claude/actions/workflows/testes.yml/badge.svg)

Este repositório mostra **como eu organizo um time de agentes de IA** para trabalhar junto: um agente **Coordenador** recebe o pedido em linguagem natural, divide o trabalho entre **agentes especialistas** (cada um com contexto, regras, ferramentas e banco próprios) e devolve uma resposta única. As regras críticas ficam **no código, não no prompt**: nenhuma gravação acontece sem prévia e aprovação humana.

O cenário de demonstração é a operação de uma empresa de refeições (dados fictícios, "Cozinha Exemplo"), com quatro especialistas: Atendimento, Estoque e Compras, Financeiro e GitHub.

## Por que este padrão

| Problema de usar um agente só | Como o padrão resolve |
|---|---|
| Contexto enorme e misturado: o modelo se perde e erra mais | Cada especialista carrega só as regras e os dados da sua área |
| A IA pode gravar dado errado se o prompt falhar | O modelo só chama scripts; os scripts validam e só gravam com `--confirmar` |
| Pedidos que envolvem várias áreas viram vários vaivéns | O Coordenador delega **em paralelo** (áreas independentes) ou **em sequência** (uma depende da outra) e pede **uma** aprovação |
| Difícil crescer | Novo agente = nova pasta + um arquivo de subagente + uma linha no Coordenador |

## Exemplo de um pedido com três áreas

> **Usuário:** chegou a NF do Atacado Alfa: 10 pacotes de arroz 5kg a R$ 23,50, vence dia 10. E o que falta comprar pra produção de amanhã?

1. O Coordenador identifica três áreas: **Estoque** (entrada da nota), **Financeiro** (conta a pagar) e **Atendimento** (produção de amanhã).
2. Estoque e Financeiro montam as prévias **em paralelo**. Atendimento soma os pedidos do dia e passa o total para o Estoque, que cruza com o saldo e com as cotações.
3. O usuário recebe uma resposta só: as duas prévias para aprovar, a lista de compra com o fornecedor mais barato e o alerta de itens abaixo do mínimo.
4. Depois do OK, cada agente grava no próprio banco, com backup antes.

## O que os agentes chamam por baixo (saída real)

Os agentes não escrevem no banco direto: eles rodam as ferramentas abaixo. Sem `--confirmar`, nada é gravado.

```text
$ python agentes/AGENTE_ESTOQUE/estoque.py saida --produto "Arroz 5kg" --qtd 3
PRÉVIA (nada gravado) {'acao': 'saida', 'produto': 'Arroz 5kg', 'quantidade': 3.0, 'saldo_depois': 9.0}

$ python agentes/AGENTE_ESTOQUE/estoque.py repor
Óleo de soja 900ml: 10.00 un (mínimo 12.00)

$ python agentes/AGENTE_FINANCEIRO/financeiro.py em-aberto --dias 7
#3 2026-12-10 pagar       R$ 180,00 Transportes Gama - Frete semanal VENCIDA
#2 2026-12-14 pagar     R$ 1.032,00 Distribuidora Beta - NF 2210 - frango
#5 2026-12-17 receber   R$ 7.200,00 Unidade Norte - Contrato mensal
```

## Como eu uso isso no dia a dia

O mesmo jeito de trabalhar (coordenador + especialistas com escopo fechado + aprovação humana) é o que uso para **desenvolver software com vários agentes em paralelo**: cada agente fica numa branch própria (git worktrees) e eu reviso e integro. O app [daily_planner](https://github.com/hugo808ts/daily_planner) foi construído assim.

## Funcionalidades

**Coordenador**
- Roteamento por intenção, com delegação em paralelo ou em sequência quando uma área depende da outra
- Aprovação humana centralizada: uma confirmação para o pedido inteiro
- Alertas no topo (conta vencida, item abaixo do mínimo)

**Agentes**

| Agente | O que faz | Técnica |
|---|---|---|
| Atendimento | Transforma mensagem de cliente em pedido estruturado e soma a produção do dia | Extração para JSON pelo modelo + validação em Python |
| Estoque e Compras | Saldo, entradas e saídas, reposição, melhor cotação por fornecedor | SQLite com views de saldo, custo médio ponderado e reposição |
| Financeiro | Contas a pagar e a receber, baixas, fluxo mensal, despesas por centro de custo | SQLite com views de fluxo de caixa |
| GitHub | README, commits, push e releases | API REST do GitHub + varredura de segredos antes do push |

## Tecnologias
- **Claude Code**: subagentes e instruções por projeto (`CLAUDE.md`)
- **Python 3.10+** (só biblioteca padrão) e **SQLite**
- **SQL**: constraints, chaves estrangeiras e views para as regras de negócio
- **API REST do GitHub**
- **GitHub Actions**: testes automatizados a cada push (Python 3.10 e 3.12)

## Como executar

Requer Python 3.10+ e, para usar os agentes, o [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) (plano pago do Claude).

```bash
git clone https://github.com/hugo808ts/orquestrador-multiagente-claude.git
cd orquestrador-multiagente-claude

python scripts/iniciar_dados.py --demo     # cria os bancos com dados fictícios
python -m unittest discover -s tests       # roda os 22 testes

claude                                     # abre o Coordenador
```

As ferramentas também funcionam direto no terminal, sem IA:

```bash
python agentes/AGENTE_ESTOQUE/estoque.py repor
python agentes/AGENTE_ESTOQUE/estoque.py saida --produto "Arroz 5kg" --qtd 3      # só prévia
python agentes/AGENTE_ATENDIMENTO/atendimento.py validar --json dados_exemplo/pedido_exemplo.json
python agentes/AGENTE_FINANCEIRO/financeiro.py em-aberto --dias 7
```

## Testes

- `tests/test_agentes.py`: regras das ferramentas (saldo, custo médio, prévia que não grava, validações).
- `tests/test_estrutura.py`: coerência da orquestração. Todo agente listado no Coordenador tem pasta, regras e subagente registrado; todo subagente exige prévia antes de gravar; os agentes de dados não têm permissão para editar arquivos.

## Arquitetura

O modelo interpreta o pedido; o código garante as regras. Cada agente só acessa o banco pelos próprios scripts, que validam os dados e, nas escritas, mostram uma **prévia** e só gravam com `--confirmar`. Assim a aprovação humana fica no código, não depende apenas do prompt.

Diagramas, estrutura de pastas e decisões de projeto: [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## Autor
Hugo Vieira, estudante de Sistemas de Informação na UFU. [GitHub](https://github.com/hugo808ts) · [LinkedIn](https://www.linkedin.com/in/hugo-vieira06)
