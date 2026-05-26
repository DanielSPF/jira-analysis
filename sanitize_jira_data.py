#!/usr/bin/env python3
"""
sanitize_jira_data.py - VERSÃO REFATORADA

Estratégia:
1. Lead Time: calcular de Created para Updated (principal métrica do artigo)
2. Story Points: usar Custom field (Story point estimate) ou calcular de acordo com as horas trabalhas, 2 horas é igual 1 SP e menos de 2 horas vamos considerar 1 SP
3. Time Spent: usar coluna de "Time Spent" ou "Σ Time Spent" se disponível
4. Remover apenas linhas com Created/Updated/Lead_Time_Days faltantes

Saída: dados prontos para análise
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent
OUTPUT_DIR = DATA_DIR / "output_sanitized"
OUTPUT_DIR.mkdir(exist_ok=True)

PROJECTS = {
    'A': DATA_DIR / 'source' / 'PROJ-A-Jan-20-May.csv',  # Projeto A 
    'B': DATA_DIR / 'source' / 'PROJ-B-20-May.csv',  # Projeto B 
    'C': DATA_DIR / 'source' / 'PROJ-C-20-May.csv'   # Projeto C
}

def parse_jira_date(date_str):
    """Converte formato Jira 'DD/MMM/YY HH:MM AM/PM' para datetime"""
    if pd.isna(date_str) or str(date_str).strip() == '':
        return pd.NaT

    try:
        return pd.to_datetime(date_str, format='%d/%b/%y %I:%M %p', errors='coerce')
    except:
        logger.warning(f"Erro ao parsear data: {date_str}")
        return pd.NaT


def parse_sigma_time_spent(time_str):
    """
    Converte tempo em minutos.
    Formato esperado: '16800' (segundos) ou '4h 40m' ou '1d'
    Retorna float (minutos)
    """
    if pd.isna(time_str) or str(time_str).strip() == '' or str(time_str) == '0':
        return np.nan

    time_str = str(time_str).strip()

    try:
        # Tenta como número puro (segundos)
        if time_str.replace('.', '').isdigit():
            return float(time_str) / 60  # segundos para minutos

        # Tenta formato com dias/horas/minutos
        total_minutes = 0
        for part in time_str.split():
            if 'd' in part:
                total_minutes += float(part.replace('d', '')) * 480  # 1 dia = 8h = 480min
            elif 'h' in part:
                total_minutes += float(part.replace('h', '')) * 60
            elif 'm' in part:
                total_minutes += float(part.replace('m', ''))

        return total_minutes if total_minutes > 0 else np.nan
    except:
        logger.warning(f"Erro ao parsear tempo: {time_str}")
        return np.nan


def extract_total_time_spent(row, log_work_cols):
    """
    Extrai tempo total gasto a partir das colunas Log Work
    Tenta encontrar o padrão de tempo total
    """
    for col in log_work_cols:
        if pd.isna(row[col]):
            continue

        log_entry = str(row[col]).lower()
        # Procura por padrão de tempo (e.g., "16800 seconds", "4h 40m", etc.)
        if any(unit in log_entry for unit in ['second', 'minute', 'hour', 'day', 'h', 'm', 'd']):
            return parse_sigma_time_spent(row[col])

    return np.nan


def calculate_story_points_from_time_spent(time_spent_minutes):
    """
    Calcula Story Points a partir de Time Spent:
    - 2 horas = 1 SP
    - Menos de 2 horas = 1 SP

    Entrada: tempo em minutos
    Saída: Story Points (int)
    """
    if pd.isna(time_spent_minutes):
        return np.nan

    hours = time_spent_minutes / 60

    if hours < 2:
        return 1
    else:
        # Para cada 2 horas, 1 SP
        return int(np.ceil(hours / 2))


def anonymize_issue_key(issue_key, project_code):
    """
    Transforma Issue Key de projeto específico para código anônimo:
    """
    if pd.isna(issue_key):
        return issue_key

    key_str = str(issue_key).strip()
    # Remove project prefix and add project code
    # E.g., "ATD-123" → "A-123"
    parts = key_str.split('-', 1)
    if len(parts) == 2:
        return f"{project_code}-{parts[1]}"

    return key_str


def sanitize_project_data(project_code, file_path):
    """Lê e sanitiza arquivo CSV do Jira"""
    logger.info(f"Processando {project_code}: {file_path}")

    try:
        df = pd.read_csv(file_path, encoding='utf-8', quoting=1, on_bad_lines='skip')
    except Exception as e:
        logger.error(f"Erro ao ler {file_path}: {e}")
        return None

    logger.info(f"{project_code}: {len(df)} linhas lidas")

    # Selecionar colunas importantes que existem
    df_clean = pd.DataFrame()

    # Colunas críticas que DEVEM existir
    required_cols = ['Issue key', 'Issue Type', 'Status', 'Priority', 'Created', 'Updated']

    # Colunas opcionais
    optional_cols = ['Description', 'Custom field (Story point estimate)']

    # Validar que Issue Key existe
    if 'Issue key' not in df.columns:
        logger.error(f"Coluna crítica ausente: Issue key")
        return None

    # Copiar colunas críticas
    for col in required_cols:
        if col in df.columns:
            df_clean[col] = df[col]
        else:
            logger.error(f"Coluna crítica ausente: {col}")
            return None

    # Copiar colunas opcionais se existirem
    for col in optional_cols:
        if col in df.columns:
            df_clean[col] = df[col]
        else:
            df_clean[col] = np.nan

    # Time Spent: usar coluna "Time Spent" ou "Σ Time Spent" se disponível (valores em segundos)
    if 'Time Spent' in df.columns and df['Time Spent'].notna().any():
        df_clean['Time_Spent'] = pd.to_numeric(df['Time Spent'], errors='coerce') / 60  # segundos → minutos
        logger.info(f"{project_code}: usando coluna 'Time Spent' ({df['Time Spent'].notna().sum()} valores)")
    elif 'Σ Time Spent' in df.columns and df['Σ Time Spent'].notna().any():
        df_clean['Time_Spent'] = pd.to_numeric(df['Σ Time Spent'], errors='coerce') / 60  # segundos → minutos
        logger.info(f"{project_code}: usando coluna 'Σ Time Spent' ({df['Σ Time Spent'].notna().sum()} valores)")
    else:
        # Fallback: extrair de colunas Log Work
        log_work_cols = [col for col in df.columns if col.startswith('Log Work')]
        if log_work_cols:
            df_clean['Time_Spent'] = df.apply(lambda row: extract_total_time_spent(row, log_work_cols), axis=1)
        else:
            df_clean['Time_Spent'] = np.nan

    # Renomear colunas
    df_clean.columns = ['Issue_Key', 'Issue_Type', 'Status', 'Priority',
                        'Created', 'Updated', 'Description', 'Story_Points', 'Time_Spent']

    # Converter datas
    df_clean['Created'] = df_clean['Created'].apply(parse_jira_date)
    df_clean['Updated'] = df_clean['Updated'].apply(parse_jira_date)

    # Converter Story Points para float
    try:
        df_clean['Story_Points'] = pd.to_numeric(df_clean['Story_Points'], errors='coerce')
    except:
        pass

    # Converter Time Spent para minutos (já é minutos, apenas assegurar float)
    df_clean['Time_Spent'] = pd.to_numeric(df_clean['Time_Spent'], errors='coerce')

    # Calcular Story Points a partir de Time Spent se não existir
    df_clean['Story_Points'] = df_clean.apply(
        lambda row: calculate_story_points_from_time_spent(row['Time_Spent'])
        if pd.isna(row['Story_Points']) else row['Story_Points'],
        axis=1
    )

    # Calcular Lead Time em dias
    df_clean['Lead_Time_Days'] = (df_clean['Updated'] - df_clean['Created']).dt.total_seconds() / (24 * 3600)

    # Adicionar projeto
    df_clean['Project'] = project_code

    # Anonimizar Issue Key (ATD-123 → A-123, COP-456 → B-456, etc)
    df_clean['Issue_Key'] = df_clean['Issue_Key'].apply(lambda x: anonymize_issue_key(x, project_code))

    logger.info(f"{project_code}: {len(df_clean)} linhas após limpeza")

    # Reportar dados faltantes antes de remover Description
    missing = df_clean.isnull().sum()
    if missing.any():
        logger.info(f"{project_code} - Dados faltantes:\n{missing[missing > 0]}")

    # Remover Description dos dados sanitizados (privacidade: revela informações da empresa)
    # Description é mantida apenas em memória para classificação SDD no próximo passo
    df_clean = df_clean.drop(columns=['Description'])

    return df_clean


def remove_rows_with_critical_nulls(df):
    """
    Remove linhas com valores críticos faltantes:
    - Lead_Time_Days (calculado de Created/Updated)
    - Created ou Updated

    Time_Spent e Story_Points são opcionais (podem estar NaN)
    """
    initial_count = len(df)

    # Remover linhas sem datas ou lead time inválido
    df_filtered = df[df['Created'].notna() & df['Updated'].notna() & df['Lead_Time_Days'].notna()].copy()

    # Remover lead times negativos (erro de data)
    df_filtered = df_filtered[df_filtered['Lead_Time_Days'] >= 0]

    removed = initial_count - len(df_filtered)
    logger.info(f"Removidas {removed} linhas com dados críticos faltantes ou inválidos")

    return df_filtered


def main():
    logger.info("=== Iniciando sanitização de dados Jira ===")

    all_dfs = []

    for project_code, file_path in PROJECTS.items():
        if not file_path.exists():
            logger.warning(f"Arquivo não encontrado: {file_path}")
            continue

        df_clean = sanitize_project_data(project_code, file_path)
        if df_clean is not None:
            all_dfs.append(df_clean)

            # Salvar projeto sanitizado
            output_file = OUTPUT_DIR / f"{project_code}_sanitized.csv"
            df_clean.to_csv(output_file, index=False)
            logger.info(f"Salvo: {output_file}")

    if all_dfs:
        df_consolidated = pd.concat(all_dfs, ignore_index=True)
        logger.info(f"\nConsolidado: {len(df_consolidated)} linhas de {len(all_dfs)} projetos")

        # Aplicar filtro de dados críticos
        df_filtered = remove_rows_with_critical_nulls(df_consolidated)
        logger.info(f"Após filtro: {len(df_filtered)} linhas")

        # Salvar consolidado
        output_file = OUTPUT_DIR / "consolidated_sanitized.csv"
        df_filtered.to_csv(output_file, index=False)
        logger.info(f"Salvo: {output_file}")

        # Estatísticas
        logger.info("\n=== Estatísticas Básicas ===")
        logger.info(f"Período: {df_filtered['Created'].min().date()} a {df_filtered['Updated'].max().date()}")
        logger.info(f"Lead Time médio: {df_filtered['Lead_Time_Days'].mean():.2f} dias")
        logger.info(f"Lead Time mediano: {df_filtered['Lead_Time_Days'].median():.2f} dias")
        logger.info(f"Story Points: {len(df_filtered[df_filtered['Story_Points'].notna()])} com valores")
        logger.info(f"Time Spent: {len(df_filtered[df_filtered['Time_Spent'].notna()])} com valores")

        return df_filtered
    else:
        logger.error("Nenhum arquivo foi processado")
        return None


if __name__ == "__main__":
    df = main()
