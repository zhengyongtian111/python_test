"""
config.py - 项目配置文件
"""
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 数据路径
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# 输出路径
OUTPUT_DIR = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUT_DIR / "figures"
TABLES_DIR = OUTPUT_DIR / "tables"
REPORTS_DIR = OUTPUT_DIR / "reports"

# 创建目录
for dir_path in [RAW_DATA_DIR, PROCESSED_DATA_DIR, FIGURES_DIR, TABLES_DIR, REPORTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ============ 数据文件配置 ============
# 主数据文件
MAIN_DATA_FILE = RAW_DATA_DIR / "main_data_advanced.csv"

# OD矩阵文件
OD_MATRIX_FILES = {
    2019: RAW_DATA_DIR / "od_matrix_2019.csv",
    2020: RAW_DATA_DIR / "od_matrix_2020.csv",
    2021: RAW_DATA_DIR / "od_matrix_2021.csv",
    2022: RAW_DATA_DIR / "od_matrix_2022.csv",
    2023: RAW_DATA_DIR / "od_matrix_2023.csv",
}

# 汇总OD矩阵
OD_MATRIX_SUMMARY = RAW_DATA_DIR / "od_matrix.csv"

# 保留兼容性
RAW_DATA_FILE = MAIN_DATA_FILE

# ============ 基本配置 ============
# 城市列表
CITIES = ['广州', '深圳', '珠海', '佛山', '惠州', '东莞', '中山', '江门', '肇庆', '香港', '澳门']

# 年份范围
YEARS = [2019, 2020, 2021, 2022, 2023]

# 随机种子
RANDOM_STATE = 42

# 图表设置
FIGURE_DPI = 300
FIGURE_FORMAT = 'pdf'

# 中文字体设置
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False