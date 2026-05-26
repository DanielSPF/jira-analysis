#!/usr/bin/env python3
"""
generate_visualizations.py

Cria as figuras para o artigo:
- Figura 1: Comparação de Lead Time - Modelo Tradicional vs Agêntico
- Figura 2: Comparação de Velocidade (Lead Time / Story Points) - qual é mais rápido?
- Figura 3: Correlação entre Complexidade (Story Points) e Lead Time

Usa dados BALANCEADOS para comparação justa

Saída: PNG files com alta resolução
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import logging
from scipy import stats

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent
METRICS_DIR = DATA_DIR / "output_metrics"
OUTPUT_DIR = DATA_DIR / "output_visualizations"
OUTPUT_DIR.mkdir(exist_ok=True)

# Mapping de nomes de projetos
PROJECT_NAMES = {
    'A': 'Projeto A',
    'B': 'Projeto B',
    'C': 'Projeto C'
}

# Estilo
sns.set_style("whitegrid")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 10
plt.rcParams['figure.figsize'] = (12, 7)


def load_balanced_data():
    """Carrega dados balanceados para comparação justa"""
    file_path = METRICS_DIR / "data_balanced_for_comparison.csv"

    if not file_path.exists():
        logger.error(f"Arquivo não encontrado: {file_path}")
        return None

    df = pd.read_csv(file_path)
    df['Created'] = pd.to_datetime(df['Created'])
    df['Updated'] = pd.to_datetime(df['Updated'])

    # Renomear projetos para nomes genéricos
    df['Project_Display'] = df['Project'].map(PROJECT_NAMES).fillna(df['Project'])

    logger.info(f"Carregados {len(df)} registros balanceados")
    return df


def create_figura_1_lead_time_comparison(df):
    """
    Figura 1: Box plot comparando Lead Time entre Modelos
    Mostra a distribuição de Lead Time para Tradicional vs Agêntico
    """
    logger.info("Gerando Figura 1: Comparação de Lead Time")

    fig, ax = plt.subplots(figsize=(10, 7))

    # Preparar dados
    data_to_plot = []
    labels = []

    for model_type in sorted(df['Model_Type'].unique()):
        df_model = df[df['Model_Type'] == model_type]
        data_to_plot.append(df_model['Lead_Time_Days'].dropna().values)
        labels.append(model_type)

    # Criar box plot
    bp = ax.boxplot(data_to_plot, labels=labels, patch_artist=True,
                    notch=True, showmeans=True,
                    boxprops=dict(facecolor='#FFB6B6', alpha=0.7),
                    meanprops=dict(marker='D', markerfacecolor='red', markersize=8))

    # Cores alternadas
    colors = ['#FF6B6B', '#4ECDC4']
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    ax.set_ylabel('Lead Time (dias)', fontsize=12, fontweight='bold')
    ax.set_title('Figura 1 – Distribuição de Lead Time\nModelo Tradicional vs Agêntico (SDD)',
                fontsize=13, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, axis='y')

    # Adicionar estatísticas
    stats_text = "Estatísticas:\n"
    for i, model_type in enumerate(labels):
        data = data_to_plot[i]
        stats_text += f"{model_type}: μ={data.mean():.1f}d, med={np.median(data):.1f}d\n"

    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
           verticalalignment='top', horizontalalignment='left',
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
           fontsize=9, family='monospace')

    plt.tight_layout()

    output_file = OUTPUT_DIR / "Figura_1_LeadTime_Comparativo.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Salvo: {output_file}")

    plt.close()


def create_figura_2_velocity_comparison(df):
    """
    Figura 2: Comparação de Velocidade (Lead Time / Story Points)
    Menor = mais rápido. Mostra qual modelo é mais eficiente
    """
    logger.info("Gerando Figura 2: Comparação de Velocidade")

    # Calcular velocidade
    df['Velocity'] = df['Lead_Time_Days'] / df['Story_Points']
    df['Velocity'] = df['Velocity'].replace([np.inf, -np.inf], np.nan)

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # ===== SUBPLOT 1: Velocidade por Modelo =====
    ax1 = axes[0]

    velocity_by_model = []
    models = []

    for model_type in sorted(df['Model_Type'].unique()):
        df_model = df[df['Model_Type'] == model_type]
        vel = df_model['Velocity'].dropna().values
        velocity_by_model.append(vel)
        models.append(model_type)

    bp1 = ax1.boxplot(velocity_by_model, labels=models, patch_artist=True,
                     notch=True, showmeans=True)

    colors = ['#FF6B6B', '#4ECDC4']
    for patch, color in zip(bp1['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    ax1.set_ylabel('Velocidade (dias/SP)', fontsize=11, fontweight='bold')
    ax1.set_title('Velocidade por Modelo\n(menor = mais rápido)', fontsize=12, fontweight='bold', pad=15)
    ax1.grid(True, alpha=0.3, axis='y')

    # ===== SUBPLOT 2: Velocidade por Complexidade e Modelo =====
    ax2 = axes[1]

    # Classificar complexidade
    df['Complexity'] = pd.cut(df['Story_Points'],
                               bins=[0, 2, 4, 6, 100],
                               labels=['Baixa (1-2)', 'Média (3-4)', 'Alta (5-6)', 'Muito Alta (8+)'])

    complexity_order = ['Baixa (1-2)', 'Média (3-4)', 'Alta (5-6)', 'Muito Alta (8+)']

    x = np.arange(len(complexity_order))
    width = 0.35

    for i, model_type in enumerate(sorted(df['Model_Type'].unique())):
        velocities = []
        for complexity in complexity_order:
            df_subset = df[(df['Model_Type'] == model_type) & (df['Complexity'] == complexity)]
            if len(df_subset) > 0:
                velocities.append(df_subset['Velocity'].mean())
            else:
                velocities.append(0)

        offset = width * (i - 0.5)
        ax2.bar(x + offset, velocities, width, label=model_type,
               edgecolor='black', linewidth=0.5, alpha=0.7)

    ax2.set_ylabel('Velocidade Média (dias/SP)', fontsize=11, fontweight='bold')
    ax2.set_xlabel('Complexidade', fontsize=11, fontweight='bold')
    ax2.set_title('Velocidade por Complexidade', fontsize=12, fontweight='bold', pad=15)
    ax2.set_xticks(x)
    ax2.set_xticklabels(complexity_order, fontsize=9)
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3, axis='y')

    plt.suptitle('Figura 2 – Velocidade de Resolução: Qual Modelo é Mais Rápido?',
                fontsize=13, fontweight='bold', y=0.995)

    plt.tight_layout()

    output_file = OUTPUT_DIR / "Figura_2_Velocidade_Comparativo.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Salvo: {output_file}")

    plt.close()


def create_figura_3_complexity_vs_leadtime(df):
    """
    Figura 3: Scatter plot mostrando relação entre Complexidade e Lead Time
    Separado por modelo, mostra a tendência
    """
    logger.info("Gerando Figura 3: Complexidade vs Lead Time")

    fig, ax = plt.subplots(figsize=(12, 7))

    # Cores para cada modelo
    colors = {'Tradicional': '#FF6B6B', 'Agêntico (SDD)': '#4ECDC4'}

    # Plotar cada modelo
    for model_type in sorted(df['Model_Type'].unique()):
        df_model = df[df['Model_Type'] == model_type]

        ax.scatter(df_model['Story_Points'],
                  df_model['Lead_Time_Days'],
                  alpha=0.6,
                  s=100,
                  label=model_type,
                  color=colors.get(model_type, '#999999'),
                  edgecolors='black',
                  linewidth=0.5)

        # Linha de tendência
        df_model_clean = df_model[['Story_Points', 'Lead_Time_Days']].dropna()

        if len(df_model_clean) > 1:
            z = np.polyfit(df_model_clean['Story_Points'], df_model_clean['Lead_Time_Days'], 1)
            p = np.poly1d(z)

            x_line = np.linspace(df_model_clean['Story_Points'].min(),
                                 df_model_clean['Story_Points'].max(), 100)

            ax.plot(x_line, p(x_line),
                   linestyle='--',
                   linewidth=2.5,
                   color=colors.get(model_type, '#999999'),
                   alpha=0.8)

    ax.set_xlabel('Complexidade (Story Points)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Lead Time (dias)', fontsize=12, fontweight='bold')
    ax.set_title('Figura 3 – Relação entre Complexidade e Lead Time\nModelo Tradicional vs Agêntico (SDD)',
                fontsize=13, fontweight='bold', pad=20)

    ax.legend(title='Modelo de Desenvolvimento', loc='upper left', fontsize=10, title_fontsize=11)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()

    output_file = OUTPUT_DIR / "Figura_3_Complexidade_LeadTime.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Salvo: {output_file}")

    plt.close()


def main():
    logger.info("=== Gerando Visualizações com Dados Balanceados ===")

    df = load_balanced_data()
    if df is None:
        return False

    # Criar figuras
    try:
        create_figura_1_lead_time_comparison(df)
        create_figura_2_velocity_comparison(df)
        create_figura_3_complexity_vs_leadtime(df)

        logger.info(f"\n✓ Todas as visualizações foram salvas em {OUTPUT_DIR}")
        return True
    except Exception as e:
        logger.error(f"Erro ao gerar visualizações: {e}")
        return False


if __name__ == "__main__":
    success = main()
