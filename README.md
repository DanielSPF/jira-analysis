# Pipeline de Analise de Dados Jira

Este projeto processa exportacoes CSV do Jira para:

- sanitizar e padronizar dados;
- classificar tarefas por modelo de desenvolvimento;
- calcular metricas comparativas;
- gerar visualizacoes e tabelas para analise.

## Requisitos

- macOS, Linux ou Windows
- Python 3.9+
- Ambiente virtual Python (recomendado)

## Estrutura esperada

Os CSVs de entrada devem ficar na pasta `source/`.

Exemplo:

```
source/
PROJ-1-Jan-20-May.csv
PROJ-2-Jan-20-May.csv
PROJ-3-Jan-20-May.csv
```

## Como executar

Antes de executar, certifique-se te atualizar os arquivos `sanitize_jira_data.py` e `classify_model.py` alterando as variáveis *PROJECTS* e *SOURCE_FILES* nos respectivos arquivos.

### 1) Acesse a pasta do projeto

```bash
cd ~/jira-analysis
```

### 2) Crie e ative o ambiente virtual (se necessario)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3) Instale as dependencias

```bash
pip install pandas numpy scipy matplotlib seaborn
```

### 4) Execute o pipeline completo

```bash
python3 main.py
```

Para executar limpando as pastas de saida e salvando log:

```bash
rm -rf output_* && python3 main.py 2>&1 | tee pipeline_run.log
```

## Saidas geradas

Ao final, os principais artefatos sao:

- `output_sanitized/`: dados sanitizados por projeto e consolidado.
- `output_classified/`: base com classificacao por modelo.
- `output_metrics/`: metricas agregadas e por complexidade.
- `output_visualizations/`: figuras comparativas.
- `treated_data_consolidated.csv`: base final tratada.
- `Tabela_1_Comparativo.md`: tabela comparativa para artigo.
- `relatorio_validacao_estatistica.txt`: validacao estatistica.

## Execucao por etapa (opcional)

Se quiser rodar manualmente por etapa:

```bash
python3 sanitize_jira_data.py
python3 classify_model.py
python3 calculate_metrics.py
python3 generate_visualizations.py
```

## Solucao de problemas

- Erro de modulo nao encontrado:
- Reative o ambiente virtual (`source .venv/bin/activate`) e reinstale dependencias.
- Nenhum dado processado:
- Verifique se os CSVs estao em `source/` e se os nomes/colunas estao corretos.
- Falha na execucao:
- Consulte o arquivo de log (`pipeline_run.log`) para identificar a etapa com erro.
