#!/usr/bin/env python3
"""
calculate_metrics.py

Calcula métricas de desempenho por projeto e complexidade:
- Lead Time (mediana, média, std)
- Time Spent (mediana, média)
- Complexidade média (Story Points)
- Eficiência (Lead Time / Story Points - velocidade de resolução)

Comparação JUSTA: Mesma quantidade de tarefas por modelo

Saída: DataFrame com agregações e métricas
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent
CLASSIFIED_DIR = DATA_DIR / "output_classified"

def load_classified_data():
    """Carrega o arquivo com classificação de modelo"""
    file_path = CLASSIFIED_DIR / "data_with_model_classification.csv"

    if not file_path.exists():
        logger.error(f"Arquivo não encontrado: {file_path}")
        return None

    df = pd.read_csv(file_path)

    # Converter colunas de data de volta para datetime
    df['Created'] = pd.to_datetime(df['Created'])
    df['Updated'] = pd.to_datetime(df['Updated'])

    logger.info(f"Carregados {len(df)} registros")
    return df


def classify_complexity(story_points):
    """Classifica tarefa por complexidade baseado em Story Points"""
    if pd.isna(story_points):
        return 'Desconhecida'

    if story_points <= 2:
        return 'Baixa (1-2 SP)'
    elif story_points <= 4:
        return 'Média (3-4 SP)'
    elif story_points <= 6:
        return 'Alta (5-6 SP)'
    else:
        return 'Muito Alta (8+ SP)'


def balance_models_by_complexity(df):
    """
    Cria comparação JUSTA: seleciona mesma quantidade de tarefas
    de cada modelo (Tradicional e Agêntico) por nível de complexidade
    """
    logger.info("\n=== Balanceando Dados para Comparação Justa ===")

    df['Complexity'] = df['Story_Points'].apply(classify_complexity)

    balanced_dfs = []

    # Para cada complexidade
    for complexity in df['Complexity'].unique():
        df_complexity = df[df['Complexity'] == complexity]

        # Contar por modelo
        tradicional = df_complexity[df_complexity['Model_Type'] == 'Tradicional']
        agentico = df_complexity[df_complexity['Model_Type'] == 'Agêntico (SDD)']

        # Pegar quantidade mínima (para ser justo)
        min_count = min(len(tradicional), len(agentico))

        if min_count > 0:
            logger.info(f"\n{complexity}:")
            logger.info(f"  Tradicional: {len(tradicional)} → selecionando {min_count}")
            logger.info(f"  Agêntico: {len(agentico)} → selecionando {min_count}")

            # Selecionar aleatoriamente
            tradicional_balanced = tradicional.sample(n=min_count, random_state=42)
            agentico_balanced = agentico.sample(n=min_count, random_state=42)

            balanced_dfs.append(tradicional_balanced)
            balanced_dfs.append(agentico_balanced)

    df_balanced = pd.concat(balanced_dfs, ignore_index=True)
    logger.info(f"\nTotal após balanceamento: {len(df_balanced)} registros")
    logger.info(f"  Tradicional: {len(df_balanced[df_balanced['Model_Type'] == 'Tradicional'])}")
    logger.info(f"  Agêntico: {len(df_balanced[df_balanced['Model_Type'] == 'Agêntico (SDD)'])}")

    return df_balanced


def calculate_model_metrics(df):
    """Calcula métricas agregadas por modelo (Tradicional vs Agêntico)"""
    logger.info("\n=== Comparação: Modelo Tradicional vs Agêntico ===")

    metrics_by_model = []

    for model_type in sorted(df['Model_Type'].unique()):
        df_model = df[df['Model_Type'] == model_type]

        # Calcular velocidade = Lead Time / Story Points (dias por ponto de complexidade)
        df_model_clean = df_model[(df_model['Story_Points'].notna()) & (df_model['Story_Points'] > 0)]
        velocity = None
        if len(df_model_clean) > 0:
            velocity = (df_model_clean['Lead_Time_Days'] / df_model_clean['Story_Points']).mean()

        metrics = {
            'Model_Type': model_type,
            'Total_Issues': len(df_model),
            'Avg_Story_Points': df_model['Story_Points'].mean(),
            'Lead_Time_Mean_Days': df_model['Lead_Time_Days'].mean(),
            'Lead_Time_Median_Days': df_model['Lead_Time_Days'].median(),
            'Lead_Time_Std_Days': df_model['Lead_Time_Days'].std(),
            'Time_Spent_Mean_Hours': df_model['Time_Spent'].mean() / 60 if df_model['Time_Spent'].notna().any() else np.nan,
            'Time_Spent_Median_Hours': df_model['Time_Spent'].median() / 60 if df_model['Time_Spent'].notna().any() else np.nan,
            'Velocity_Days_Per_SP': velocity,  # Lead Time / Story Points
        }

        metrics_by_model.append(metrics)

        logger.info(f"\n{model_type}:")
        logger.info(f"  Issues: {metrics['Total_Issues']}")
        logger.info(f"  Avg Story Points: {metrics['Avg_Story_Points']:.2f}")
        logger.info(f"  Lead Time médio: {metrics['Lead_Time_Mean_Days']:.2f} dias")
        logger.info(f"  Lead Time mediano: {metrics['Lead_Time_Median_Days']:.2f} dias")
        logger.info(f"  Velocidade: {velocity:.2f} dias/SP (menor = mais rápido)" if velocity else "  Velocidade: N/A")

    return pd.DataFrame(metrics_by_model)


def calculate_model_metrics_by_complexity(df):
    """Calcula métricas por modelo E complexidade"""
    logger.info("\n=== Comparação por Complexidade ===")

    metrics_list = []

    for complexity in sorted(df['Complexity'].unique()):
        for model_type in sorted(df['Model_Type'].unique()):
            df_subset = df[(df['Complexity'] == complexity) & (df['Model_Type'] == model_type)]

            if len(df_subset) > 0:
                # Calcular velocidade
                df_clean = df_subset[(df_subset['Story_Points'].notna()) & (df_subset['Story_Points'] > 0)]
                velocity = None
                if len(df_clean) > 0:
                    velocity = (df_clean['Lead_Time_Days'] / df_clean['Story_Points']).mean()

                metrics = {
                    'Complexity': complexity,
                    'Model_Type': model_type,
                    'Count': len(df_subset),
                    'Avg_Lead_Time_Days': df_subset['Lead_Time_Days'].mean(),
                    'Median_Lead_Time_Days': df_subset['Lead_Time_Days'].median(),
                    'Avg_Story_Points': df_subset['Story_Points'].mean(),
                    'Velocity_Days_Per_SP': velocity,
                }

                metrics_list.append(metrics)

                logger.info(f"\n{complexity} - {model_type}:")
                logger.info(f"  Count: {metrics['Count']}")
                logger.info(f"  Lead Time médio: {metrics['Avg_Lead_Time_Days']:.2f} dias")
                logger.info(f"  Velocidade: {velocity:.2f} dias/SP" if velocity else "  Velocidade: N/A")

    return pd.DataFrame(metrics_list)


def main():
    logger.info("=== Calculando Métricas com Comparação Justa ===")

    df = load_classified_data()
    if df is None:
        return None

    # Step 1: Balancear dados para comparação justa
    df_balanced = balance_models_by_complexity(df)

    # Step 2: Calcular complexidade
    df_balanced['Complexity'] = df_balanced['Story_Points'].apply(classify_complexity)

    # Step 3: Calcular métricas por modelo
    metrics_model = calculate_model_metrics(df_balanced)

    # Step 4: Calcular métricas por modelo e complexidade
    metrics_model_complexity = calculate_model_metrics_by_complexity(df_balanced)

    # Salvar resultados
    output_dir = DATA_DIR / "output_metrics"
    output_dir.mkdir(exist_ok=True)

    metrics_model.to_csv(output_dir / "metrics_by_model.csv", index=False)
    metrics_model_complexity.to_csv(output_dir / "metrics_by_model_complexity.csv", index=False)
    df_balanced.to_csv(output_dir / "data_balanced_for_comparison.csv", index=False)

    logger.info(f"\nMétricas salvas em {output_dir}")

    return {
        'df_balanced': df_balanced,
        'metrics_model': metrics_model,
        'metrics_model_complexity': metrics_model_complexity,
    }


if __name__ == "__main__":
    results = main()
