"""
utils.py - 通用工具函数
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

from config import FIGURES_DIR, TABLES_DIR, FIGURE_DPI


def save_figure(fig, filename, dpi=FIGURE_DPI, formats=None):
    """保存图表为多种格式"""
    if formats is None:
        formats = ['pdf', 'png']
    for fmt in formats:
        save_path = FIGURES_DIR / f"{filename}.{fmt}"
        fig.savefig(save_path, dpi=dpi, bbox_inches='tight', facecolor='white')
    print(f"图表已保存: {filename}")
    plt.close(fig)


def save_table(df, filename, formats=None):
    """保存表格为多种格式"""
    if formats is None:
        formats = ['csv', 'xlsx']
    for fmt in formats:
        save_path = TABLES_DIR / f"{filename}.{fmt}"
        if fmt == 'csv':
            df.to_csv(save_path, encoding='utf-8-sig')
        elif fmt == 'xlsx':
            df.to_excel(save_path, index=True)
    print(f"表格已保存: {filename}")


def print_section(title):
    """打印分节标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")


def create_correlation_heatmap(corr_matrix, title, figsize=(12, 10)):
    """创建相关性热力图"""
    fig, ax = plt.subplots(figsize=figsize)
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
    sns.heatmap(corr_matrix, mask=mask, annot=True, fmt='.2f',
                cmap='RdBu_r', center=0, vmin=-1, vmax=1,
                square=True, linewidths=0.5, ax=ax,
                annot_kws={'size': 8})
    ax.set_title(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    return fig


def standardize_data(df, columns=None):
    """标准化数据"""
    from sklearn.preprocessing import StandardScaler
    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns
    scaler = StandardScaler()
    df_scaled = df.copy()
    df_scaled[columns] = scaler.fit_transform(df[columns])
    return df_scaled, scaler