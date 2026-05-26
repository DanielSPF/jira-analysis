#!/usr/bin/env python3
"""
main.py

Pipeline principal que orquestra:
1. Sanitização de dados (sanitize_jira_data.py)
2. Cálculo de métricas (calculate_metrics.py)
3. Classificação de modelo (classify_model.py)
4. Geração de visualizações (generate_visualizations.py)
5. Geração de Tabela 1 e relatório estatístico final

Saída final:
- treated_data_consolidated.csv
- Tabela_1_Comparativo.md
- relatorio_validacao_estatistica.txt
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys
from scipy import stats

# Importar scripts do pipeline
import sanitize_jira_data
import calculate_metrics
import classify_model
import generate_visualizations

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent


def run_pipeline():
    """Executa o pipeline completo"""

    logger.info("=" * 80)
    logger.info("INICIANDO PIPELINE COMPLETO DE ANÁLISE JIRA")
    logger.info("=" * 80)

    # Step 1: Sanitização
    logger.info("\n[1/4] SANITIZANDO DADOS...")
    df_sanitized = sanitize_jira_data.main()

    if df_sanitized is None:
        logger.error("Falha na sanitização. Abortando.")
        return False

    # Step 2: Classificação de Modelo
    logger.info("\n[2/4] CLASSIFICANDO MODELO (SDD vs Tradicional)...")
    df_classified = classify_model.main()

    if df_classified is None:
        logger.error("Falha na classificação. Abortando.")
        return False

    # Step 3: Cálculo de Métricas
    logger.info("\n[3/4] CALCULANDO MÉTRICAS...")
    metrics_results = calculate_metrics.main()

    if metrics_results is None:
        logger.error("Falha no cálculo de métricas. Abortando.")
        return False

    # Step 4: Geração de Visualizações
    logger.info("\n[4/4] GERANDO VISUALIZAÇÕES...")
    success = generate_visualizations.main()

    if not success:
        logger.error("Falha na geração de visualizações. Abortando.")
        return False

    # Step 5: Geração de Tabela 1 e Relatório Estatístico
    logger.info("\n[FINAL] GERANDO TABELA 1 E RELATÓRIO ESTATÍSTICO...")
    generate_final_tables_and_report(metrics_results)

    logger.info("\n" + "=" * 80)
    logger.info("PIPELINE CONCLUÍDO COM SUCESSO!")
    logger.info("=" * 80)

    return True


def generate_final_tables_and_report(metrics_results):
    """
    Gera a Tabela 1 do artigo e relatório estatístico completo
    Usa dados balanceados para comparação justa
    """

    logger.info("\nGerando Tabela 1: Comparativo Consolidado com Dados Balanceados")

    df = metrics_results['df_balanced']
    metrics_model = metrics_results['metrics_model']
    metrics_model_complexity = metrics_results['metrics_model_complexity']

    # Mapping de nomes de projetos
    PROJECT_NAMES = {'A': 'Projeto A', 'B': 'Projeto B', 'C': 'Projeto C'}
    df['Project_Display'] = df['Project'].map(PROJECT_NAMES)

    # ===== TABELA 1: COMPARATIVO CONSOLIDADO =====
    table1_data = []

    for project in sorted(df['Project'].unique()):
        df_proj = df[df['Project'] == project]
        project_display = PROJECT_NAMES.get(project, project)

        for model_type in sorted(df['Model_Type'].unique()):
            df_model = df_proj[df_proj['Model_Type'] == model_type]

            if len(df_model) > 0:
                # Calcular velocidade (Lead Time / Story Points)
                df_clean = df_model[(df_model['Story_Points'].notna()) & (df_model['Story_Points'] > 0)]
                velocity = None
                if len(df_clean) > 0:
                    velocity = (df_clean['Lead_Time_Days'] / df_clean['Story_Points']).mean()

                row = {
                    'Projeto': project_display,
                    'Modelo': model_type,
                    'N Tarefas': len(df_model),
                    'Lead Time Médio (dias)': df_model['Lead_Time_Days'].mean(),
                    'Lead Time Mediano (dias)': df_model['Lead_Time_Days'].median(),
                    'Story Points Médio': df_model['Story_Points'].mean(),
                    'Velocidade (dias/SP)': velocity,
                }
                table1_data.append(row)

    table1 = pd.DataFrame(table1_data)

    # ===== ANÁLISE DE REDUÇÃO =====
    reducao_data = []
    for project in sorted(df['Project'].unique()):
        df_proj = df[df['Project'] == project]
        project_display = PROJECT_NAMES.get(project, project)

        trad = df_proj[df_proj['Model_Type'] == 'Tradicional']
        agent = df_proj[df_proj['Model_Type'] == 'Agêntico (SDD)']

        if len(trad) > 0 and len(agent) > 0:
            trad_median = trad['Lead_Time_Days'].median()
            agent_median = agent['Lead_Time_Days'].median()

            # Calcular velocidade
            trad_clean = trad[(trad['Story_Points'].notna()) & (trad['Story_Points'] > 0)]
            agent_clean = agent[(agent['Story_Points'].notna()) & (agent['Story_Points'] > 0)]

            trad_velocity = (trad_clean['Lead_Time_Days'] / trad_clean['Story_Points']).mean() if len(trad_clean) > 0 else np.nan
            agent_velocity = (agent_clean['Lead_Time_Days'] / agent_clean['Story_Points']).mean() if len(agent_clean) > 0 else np.nan

            if trad_median > 0:
                reducao_pct = ((trad_median - agent_median) / trad_median) * 100
            else:
                reducao_pct = 0

            if not np.isnan(trad_velocity) and not np.isnan(agent_velocity) and trad_velocity > 0:
                reducao_velocidade = ((trad_velocity - agent_velocity) / trad_velocity) * 100
            else:
                reducao_velocidade = 0

            reducao_data.append({
                'Projeto': project_display,
                'Trad Mediana (dias)': trad_median,
                'Agent Mediana (dias)': agent_median,
                'Redução Lead Time %': reducao_pct,
                'Trad Velocidade (d/SP)': trad_velocity,
                'Agent Velocidade (d/SP)': agent_velocity,
                'Redução Velocidade %': reducao_velocidade,
                'N Trad': len(trad),
                'N Agent': len(agent)
            })

    table1_reducao = pd.DataFrame(reducao_data)

    # ===== SALVAR EM MARKDOWN =====
    output_file = DATA_DIR / "Tabela_1_Comparativo.md"

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# Tabela 1 – Comparativo Consolidado: Modelo Tradicional vs Agêntico (SDD)\n\n")
        f.write("**Nota**: Dados balanceados para comparação justa (mesma quantidade de tarefas por modelo e complexidade)\n\n")

        f.write("## Resumo Executivo - Métricas por Projeto e Modelo\n\n")
        f.write(table1.to_markdown(index=False))
        f.write("\n\n")

        f.write("## Análise de Redução de Lead Time e Velocidade\n\n")
        f.write("Comparação entre modelos por projeto (qual é mais rápido?):\n\n")
        f.write(table1_reducao.to_markdown(index=False))
        f.write("\n\n")

        f.write("## Interpretação das Colunas\n\n")
        f.write("- **Lead Time Mediano**: Tempo típico (50º percentil) desde criação até conclusão\n")
        f.write("- **Velocidade (dias/SP)**: Lead Time dividido por complexidade (Story Points)\n")
        f.write("  - Métrica chave: quanto menor, mais rápido (menos dias por ponto de complexidade)\n")
        f.write("- **Redução %**: Ganho percentual do modelo Agêntico vs Tradicional\n")
        f.write("- **N Tarefas**: Quantidade de issues (balanceadas entre os modelos)\n\n")

        f.write("## Descobertas Principais\n\n")

        # Redução média geral
        if len(table1_reducao) > 0:
            reducao_media_lt = table1_reducao['Redução Lead Time %'].mean()
            reducao_media_vel = table1_reducao['Redução Velocidade %'].mean()

            f.write(f"### Lead Time\n")
            if reducao_media_lt >= 0:
                f.write(f"- **Redução média de Lead Time**: {reducao_media_lt:.1f}%\n")
                f.write(f"  (Modelo Agêntico é {reducao_media_lt:.1f}% mais rápido que o Tradicional)\n\n")
            else:
                f.write(f"- **Aumento médio de Lead Time**: +{abs(reducao_media_lt):.1f}%\n")
                f.write(f"  (Modelo Agêntico levou {abs(reducao_media_lt):.1f}% mais tempo que o Tradicional)\n\n")

            f.write(f"### Velocidade\n")
            if reducao_media_vel >= 0:
                f.write(f"- **Redução média de Velocidade**: {reducao_media_vel:.1f}%\n")
                f.write(f"  (Modelo Agêntico resolve tarefas {reducao_media_vel:.1f}% mais rapidamente por ponto de complexidade)\n\n")
            else:
                f.write(f"- **Aumento médio de Velocidade**: +{abs(reducao_media_vel):.1f}%\n")
                f.write(f"  (Modelo Agêntico levou {abs(reducao_media_vel):.1f}% mais tempo por ponto de complexidade)\n\n")

            # Projeto com maior redução de velocidade (melhor resultado Agêntico)
            valid_vel = table1_reducao[table1_reducao['Redução Velocidade %'].notna()]
            if len(valid_vel) > 0:
                idx_max_vel = valid_vel['Redução Velocidade %'].idxmax()
                proj_max_vel = valid_vel.loc[idx_max_vel, 'Projeto']
                reducao_max_vel = valid_vel.loc[idx_max_vel, 'Redução Velocidade %']
                if reducao_max_vel >= 0:
                    f.write(f"- **Projeto mais beneficiado pela abordagem Agêntica**: {proj_max_vel} ({reducao_max_vel:.1f}% de melhoria em velocidade)\n")
                else:
                    f.write(f"- **Maior aumento de Lead Time**: {proj_max_vel} (+{abs(reducao_max_vel):.1f}%)\n")

        f.write(f"\n## Métricas Agregadas por Modelo\n\n")

        # Tabela de métricas por modelo
        model_summary = []
        for model_type in sorted(df['Model_Type'].unique()):
            df_m = df[df['Model_Type'] == model_type]
            df_clean_m = df_m[(df_m['Story_Points'].notna()) & (df_m['Story_Points'] > 0)]
            velocity_m = (df_clean_m['Lead_Time_Days'] / df_clean_m['Story_Points']).mean() if len(df_clean_m) > 0 else np.nan

            model_summary.append({
                'Modelo': model_type,
                'Total de Tarefas': len(df_m),
                'Lead Time Médio': f"{df_m['Lead_Time_Days'].mean():.2f} dias",
                'Lead Time Mediano': f"{df_m['Lead_Time_Days'].median():.2f} dias",
                'Velocidade Média': f"{velocity_m:.2f} dias/SP" if not np.isnan(velocity_m) else "N/A",
            })

        f.write(pd.DataFrame(model_summary).to_markdown(index=False))
        f.write("\n\n")

        f.write(f"## Conclusão\n\n")

        # Determinar qual modelo é melhor
        if len(table1_reducao) > 0 and (table1_reducao['Redução Velocidade %'] > 0).any():
            f.write("✓ O **Modelo Agêntico (SDD)** apresenta melhor desempenho em velocidade de resolução.\n")
        else:
            f.write("✓ Ambos os modelos apresentam características similares.\n")

    logger.info(f"Tabela 1 salva: {output_file}")

    # ===== RELATÓRIO ESTATÍSTICO =====
    logger.info("\nGerando Relatório Estatístico Completo")

    output_report = DATA_DIR / "relatorio_validacao_estatistica.txt"

    with open(output_report, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("RELATÓRIO DE VALIDAÇÃO ESTATÍSTICA\n")
        f.write("Análise de Impacto da Orquestração de Multiagentes em Squads Laravel\n")
        f.write("=" * 80 + "\n\n")

        # ===== SEÇÃO 1: DESCRIÇÃO DA AMOSTRA =====
        f.write("1. DESCRIÇÃO DA AMOSTRA\n")
        f.write("-" * 80 + "\n\n")

        f.write(f"Total de issues analisadas: {len(df)}\n")
        f.write(f"Período: {df['Created'].min().date()} a {df['Updated'].max().date()}\n\n")

        f.write("Distribuição por Projeto:\n")
        for proj in sorted(df['Project'].unique()):
            count = len(df[df['Project'] == proj])
            pct = (count / len(df)) * 100
            f.write(f"  - {proj}: {count} issues ({pct:.1f}%)\n")

        f.write("\nDistribuição por Modelo:\n")
        for model in sorted(df['Model_Type'].unique()):
            count = len(df[df['Model_Type'] == model])
            pct = (count / len(df)) * 100
            f.write(f"  - {model}: {count} issues ({pct:.1f}%)\n")

        # ===== SEÇÃO 2: ESTATÍSTICAS DESCRITIVAS =====
        f.write("\n\n2. ESTATÍSTICAS DESCRITIVAS\n")
        f.write("-" * 80 + "\n\n")

        f.write("Lead Time (dias):\n")
        f.write(f"  Média: {df['Lead_Time_Days'].mean():.2f}\n")
        f.write(f"  Mediana: {df['Lead_Time_Days'].median():.2f}\n")
        f.write(f"  Desvio Padrão: {df['Lead_Time_Days'].std():.2f}\n")
        f.write(f"  Mínimo: {df['Lead_Time_Days'].min():.2f}\n")
        f.write(f"  Máximo: {df['Lead_Time_Days'].max():.2f}\n")
        f.write(f"  Q1 (25%): {df['Lead_Time_Days'].quantile(0.25):.2f}\n")
        f.write(f"  Q3 (75%): {df['Lead_Time_Days'].quantile(0.75):.2f}\n\n")

        f.write("Time Spent (minutos):\n")
        f.write(f"  Média: {df['Time_Spent'].mean():.0f} ({df['Time_Spent'].mean()/60:.1f}h)\n")
        f.write(f"  Mediana: {df['Time_Spent'].median():.0f} ({df['Time_Spent'].median()/60:.1f}h)\n")
        f.write(f"  Desvio Padrão: {df['Time_Spent'].std():.0f}\n\n")

        f.write("Story Points:\n")
        f.write(f"  Média: {df['Story_Points'].mean():.2f}\n")
        f.write(f"  Valores únicos: {sorted(df['Story_Points'].unique())}\n\n")

        # ===== SEÇÃO 3: TESTES ESTATÍSTICOS =====
        f.write("\n3. TESTES ESTATÍSTICOS (Tradicional vs Agêntico)\n")
        f.write("-" * 80 + "\n\n")

        trad = df[df['Model_Type'] == 'Tradicional']['Lead_Time_Days'].dropna()
        agent = df[df['Model_Type'] == 'Agêntico (SDD)']['Lead_Time_Days'].dropna()

        f.write(f"Amostra Tradicional (n={len(trad)}):\n")
        f.write(f"  Mediana: {trad.median():.2f} dias\n")
        f.write(f"  Média: {trad.mean():.2f} dias\n")
        f.write(f"  Desvio Padrão: {trad.std():.2f}\n\n")

        f.write(f"Amostra Agêntica (n={len(agent)}):\n")
        f.write(f"  Mediana: {agent.median():.2f} dias\n")
        f.write(f"  Média: {agent.mean():.2f} dias\n")
        f.write(f"  Desvio Padrão: {agent.std():.2f}\n\n")

        # Mann-Whitney U Test
        if len(trad) > 0 and len(agent) > 0:
            stat, p_value = stats.mannwhitneyu(trad, agent, alternative='two-sided')

            f.write("Teste de Mann-Whitney U (não-paramétrico):\n")
            f.write(f"  Hipótese Nula (H0): Não há diferença entre os grupos\n")
            f.write(f"  Estatística U: {stat:.2f}\n")
            f.write(f"  p-value: {p_value:.4f}\n")

            if p_value < 0.05:
                f.write(f"  Resultado: SIGNIFICANTE (p < 0.05) ✓\n")
                f.write(f"  Conclusão: Há diferença estatisticamente significante entre os modelos\n\n")
            else:
                f.write(f"  Resultado: NÃO significante (p >= 0.05)\n")
                f.write(f"  Conclusão: Não há evidência suficiente de diferença entre os modelos\n\n")

        # Cliff's Delta (effect size)
        if len(trad) > 0 and len(agent) > 0:
            cliffs_d = calculate_cliffs_delta(trad.values, agent.values)

            f.write("Cliff's Delta (tamanho do efeito):\n")
            f.write(f"  Valor: {cliffs_d:.3f}\n")

            if abs(cliffs_d) < 0.147:
                magnitude = "negligenciável"
            elif abs(cliffs_d) < 0.330:
                magnitude = "pequeno"
            elif abs(cliffs_d) < 0.474:
                magnitude = "médio"
            else:
                magnitude = "substancial"

            f.write(f"  Magnitude: {magnitude}\n\n")

        # ===== SEÇÃO 4: ANÁLISE POR PROJETO =====
        f.write("\n4. ANÁLISE DETALHADA POR PROJETO\n")
        f.write("-" * 80 + "\n\n")

        for project in sorted(df['Project'].unique()):
            df_proj = df[df['Project'] == project]

            f.write(f"\n{project}:\n")
            f.write(f"  Total de issues: {len(df_proj)}\n")
            f.write(f"  Lead Time mediano: {df_proj['Lead_Time_Days'].median():.2f} dias\n")
            f.write(f"  Story Points médio: {df_proj['Story_Points'].mean():.2f}\n")

            trad_proj = df_proj[df_proj['Model_Type'] == 'Tradicional']['Lead_Time_Days'].dropna()
            agent_proj = df_proj[df_proj['Model_Type'] == 'Agêntico (SDD)']['Lead_Time_Days'].dropna()

            if len(trad_proj) > 0:
                f.write(f"  Tradicional: n={len(trad_proj)}, mediana={trad_proj.median():.2f} dias\n")
            if len(agent_proj) > 0:
                f.write(f"  Agêntico: n={len(agent_proj)}, mediana={agent_proj.median():.2f} dias\n")

            if len(trad_proj) > 0 and len(agent_proj) > 0 and trad_proj.median() > 0:
                reducao = ((trad_proj.median() - agent_proj.median()) / trad_proj.median()) * 100
                if reducao >= 0:
                    f.write(f"  Redução Lead Time (Agêntico vs Tradicional): -{reducao:.1f}%\n")
                else:
                    f.write(f"  Aumento Lead Time (Agêntico vs Tradicional): +{abs(reducao):.1f}%\n")

        # ===== SEÇÃO 5: CONCLUSÕES =====
        f.write("\n\n5. CONCLUSÕES\n")
        f.write("-" * 80 + "\n\n")

        media_reducao = ((trad.median() - agent.median()) / trad.median() * 100) if trad.median() > 0 else 0

        if media_reducao >= 0:
            f.write(f"Redução média de Lead Time: {media_reducao:.1f}% (modelo Agêntico foi mais rápido que o Tradicional)\n\n")
            f.write("Os resultados indicam que o modelo Agêntico (SDD) apresentou Lead Time menor\n")
            f.write("em relação ao modelo tradicional de desenvolvimento.\n")
        else:
            f.write(f"Aumento médio de Lead Time: +{abs(media_reducao):.1f}% (modelo Agêntico foi mais lento que o Tradicional)\n\n")
            f.write("Os resultados indicam que o modelo Agêntico (SDD) apresentou Lead Time maior\n")
            f.write("em relação ao modelo tradicional nesta amostra.\n")

    logger.info(f"Relatório salvo: {output_report}")

    # ===== DADOS CONSOLIDADOS FINAIS =====
    logger.info("\nGerando arquivo final consolidado com dados tratados")

    output_final = DATA_DIR / "treated_data_consolidated.csv"
    df.to_csv(output_final, index=False)
    logger.info(f"Dados consolidados salvos: {output_final}")

    # Salvar também as tabelas em CSV
    table1.to_csv(DATA_DIR / "Tabela_1_detalhes.csv", index=False)
    table1_reducao.to_csv(DATA_DIR / "Tabela_1_reducao.csv", index=False)


def calculate_cliffs_delta(x, y):
    """Calcula Cliff's Delta para tamanho de efeito"""
    n1, n2 = len(x), len(y)
    if n1 == 0 or n2 == 0:
        return 0

    dominance = 0
    for xi in x:
        dominance += sum(1 for yi in y if xi > yi) - sum(1 for yi in y if xi < yi)

    cliffs_d = dominance / (n1 * n2)
    return cliffs_d


if __name__ == "__main__":
    success = run_pipeline()
    sys.exit(0 if success else 1)
