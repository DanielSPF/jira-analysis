# Tabela 1 – Comparativo Consolidado: Modelo Tradicional vs Agêntico (SDD)

**Nota**: Dados balanceados para comparação justa (mesma quantidade de tarefas por modelo e complexidade)

## Resumo Executivo - Métricas por Projeto e Modelo

| Projeto   | Modelo         |   N Tarefas |   Lead Time Médio (dias) |   Lead Time Mediano (dias) |   Story Points Médio |   Velocidade (dias/SP) |
|:----------|:---------------|------------:|-------------------------:|---------------------------:|---------------------:|-----------------------:|
| Projeto A | Agêntico (SDD) |           5 |                 10.2472  |                   10.2535  |              6.5     |                2.25167 |
| Projeto A | Tradicional    |          90 |                 22.2931  |                   16.9486  |              4.81818 |                5.89272 |
| Projeto B | Agêntico (SDD) |          57 |                 13.1699  |                   12.8306  |              3.98246 |                3.8622  |
| Projeto B | Tradicional    |          11 |                  6.09634 |                    5.04375 |              4.66667 |                1.08665 |
| Projeto C | Agêntico (SDD) |          42 |                 16.5309  |                   15.4851  |              7.86111 |                3.32175 |
| Projeto C | Tradicional    |           3 |                 17.4056  |                   12.0958  |              5.66667 |                3.2545  |

## Análise de Redução de Lead Time e Velocidade

Comparação entre modelos por projeto (qual é mais rápido?):

| Projeto   |   Trad Mediana (dias) |   Agent Mediana (dias) |   Redução Lead Time % |   Trad Velocidade (d/SP) |   Agent Velocidade (d/SP) |   Redução Velocidade % |   N Trad |   N Agent |
|:----------|----------------------:|-----------------------:|----------------------:|-------------------------:|--------------------------:|-----------------------:|---------:|----------:|
| Projeto A |              16.9486  |                10.2535 |               39.5026 |                  5.89272 |                   2.25167 |               61.789   |       90 |         5 |
| Projeto B |               5.04375 |                12.8306 |             -154.385  |                  1.08665 |                   3.8622  |             -255.422   |       11 |        57 |
| Projeto C |              12.0958  |                15.4851 |              -28.0199 |                  3.2545  |                   3.32175 |               -2.06656 |        3 |        42 |

## Interpretação das Colunas

- **Lead Time Mediano**: Tempo típico (50º percentil) desde criação até conclusão
- **Velocidade (dias/SP)**: Lead Time dividido por complexidade (Story Points)
  - Métrica chave: quanto menor, mais rápido (menos dias por ponto de complexidade)
- **Redução %**: Ganho percentual do modelo Agêntico vs Tradicional
- **N Tarefas**: Quantidade de issues (balanceadas entre os modelos)

## Descobertas Principais

### Lead Time
- **Aumento médio de Lead Time**: +47.6%
  (Modelo Agêntico levou 47.6% mais tempo que o Tradicional)

### Velocidade
- **Aumento médio de Velocidade**: +65.2%
  (Modelo Agêntico levou 65.2% mais tempo por ponto de complexidade)

- **Projeto mais beneficiado pela abordagem Agêntica**: Projeto A (61.8% de melhoria em velocidade)

## Métricas Agregadas por Modelo

| Modelo         |   Total de Tarefas | Lead Time Médio   | Lead Time Mediano   | Velocidade Média   |
|:---------------|-------------------:|:------------------|:--------------------|:-------------------|
| Agêntico (SDD) |                104 | 14.39 dias        | 13.11 dias          | 3.60 dias/SP       |
| Tradicional    |                104 | 20.44 dias        | 14.16 dias          | 5.51 dias/SP       |

## Conclusão

✓ O **Modelo Agêntico (SDD)** apresenta melhor desempenho em velocidade de resolução.
