#!/usr/bin/env python3
"""
classify_model.py

Classifica tarefas como 'Agêntico' (usa SDD com descrição estruturada)
ou 'Tradicional' (descrição simples).

Critério: Presença do padrão de descrição SDD:
- "Context / Problem Statement"
- "Objective"
- "User Story"
- "Acceptance Criteria"

Saída: DataFrame original + coluna 'Model_Type'
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import re

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent
SANITIZED_DIR = DATA_DIR / "output_sanitized"

SOURCE_FILES = {
    'A': DATA_DIR / 'source' / 'PROJ-A-Jan-20-May.csv',
    'B': DATA_DIR / 'source' / 'PROJ-B-Jan-20-May.csv',
    'C': DATA_DIR / 'source' / 'PROJ-C-Jan-20-May.csv'
}

# Palavras-chave do padrão SDD
SDD_KEYWORDS = [
    r'Context\s*[:/].*Problem\s*Statement',
    r'Objective',
    r'User\s*Story',
    r'Acceptance\s*Criteria',
    r'BDD',
    r'Scenario\s*\d+:',
    r'Given.*When.*Then'
]

def is_sdd_description(description):
    """
    Verifica se descrição segue padrão SDD.
    Retorna True se encontrar ≥2 keywords SDD, False caso contrário.
    """
    if pd.isna(description) or str(description).strip() == '':
        return False

    description_str = str(description).lower()

    keywords_found = 0
    for pattern in SDD_KEYWORDS:
        if re.search(pattern, description_str, re.IGNORECASE):
            keywords_found += 1

    # Precisa encontrar pelo menos 3 keywords para ser considerado SDD
    return keywords_found >= 3


def classify_model(df):
    """Classifica cada linha como Agêntico ou Tradicional"""
    logger.info("\n=== Classificando Modelo (SDD vs Tradicional) ===")

    df['Model_Type'] = df['Description'].apply(
        lambda x: 'Agêntico (SDD)' if is_sdd_description(x) else 'Tradicional'
    )

    # Contar
    counts = df['Model_Type'].value_counts()
    logger.info(f"\nDistribuição:")
    for model_type, count in counts.items():
        pct = (count / len(df)) * 100
        logger.info(f"  {model_type}: {count} ({pct:.1f}%)")

    # Por projeto
    logger.info(f"\nPor Projeto:")
    for project in sorted(df['Project'].unique()):
        df_proj = df[df['Project'] == project]
        counts_proj = df_proj['Model_Type'].value_counts()
        logger.info(f"\n{project}:")
        for model_type, count in counts_proj.items():
            pct = (count / len(df_proj)) * 100
            logger.info(f"  {model_type}: {count} ({pct:.1f}%)")

    # REMOVER Description após classificação (privacidade)
    df = df.drop('Description', axis=1)

    return df


def main():
    logger.info("=== Iniciando Classificação de Modelo ===")

    file_path = SANITIZED_DIR / "consolidated_sanitized.csv"

    if not file_path.exists():
        logger.error(f"Arquivo não encontrado: {file_path}")
        return None

    # Carregar dados sanitizados (sem Description)
    df = pd.read_csv(file_path)
    df['Created'] = pd.to_datetime(df['Created'])
    df['Updated'] = pd.to_datetime(df['Updated'])

    logger.info(f"Carregados {len(df)} registros")

    # Carregar Description dos CSVs originais para classificação (sem salvar nos outputs)
    description_map = {}
    project_map = {'A': 'ATD', 'B': 'COP', 'C': 'EXR'}
    for project_code, source_file in SOURCE_FILES.items():
        if source_file.exists():
            src = pd.read_csv(source_file, encoding='utf-8', quoting=1, on_bad_lines='skip')
            if 'Issue key' in src.columns and 'Description' in src.columns:
                prefix = project_map[project_code]
                for _, row in src.iterrows():
                    original_key = str(row['Issue key']).strip()
                    parts = original_key.split('-', 1)
                    anon_key = f"{project_code}-{parts[1]}" if len(parts) == 2 else original_key
                    description_map[anon_key] = row['Description']

    # Aplicar Description temporariamente para classificação
    df['Description'] = df['Issue_Key'].map(description_map)
    logger.info(f"Descriptions carregadas: {df['Description'].notna().sum()} de {len(df)}")

    # Classificar
    df = classify_model(df)

    # Salvar
    output_dir = DATA_DIR / "output_classified"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "data_with_model_classification.csv"
    df.to_csv(output_file, index=False)
    logger.info(f"\nSalvo: {output_file}")

    return df


if __name__ == "__main__":
    df = main()
