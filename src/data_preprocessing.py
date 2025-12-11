"""
data_preprocessing.py - 数据预处理模块
"""
import pandas as pd
import numpy as np
from scipy import stats
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import (MAIN_DATA_FILE, OD_MATRIX_FILES, OD_MATRIX_SUMMARY,
                    PROCESSED_DATA_DIR, REPORTS_DIR, CITIES, YEARS, RANDOM_STATE)
from utils import save_figure, save_table, print_section


class DataPreprocessor:
    """数据预处理类"""
    
    def __init__(self, data_file=None):
        self.data_file = data_file or MAIN_DATA_FILE
        self.raw_data = None
        self.od_matrices = {}
        self.processed_data = {}
        
    def load_data(self):
        """加载数据"""
        print_section("1. 数据加载")
        
        # 加载主数据
        print(f"加载主数据: {self.data_file}")
        try:
            self.raw_data = pd.read_csv(self.data_file, encoding='utf-8')
        except:
            try:
                self.raw_data = pd.read_csv(self.data_file, encoding='gbk')
            except:
                self.raw_data = pd.read_csv(self.data_file, encoding='utf-8-sig')
        
        print(f"  主数据形状: {self.raw_data.shape}")
        print(f"  列名: {list(self.raw_data.columns[:10])}...")
        
        # 加载OD矩阵
        print("\n加载OD矩阵:")
        for year, file_path in OD_MATRIX_FILES.items():
            try:
                od = pd.read_csv(file_path, index_col=0, encoding='utf-8')
                self.od_matrices[year] = od
                print(f"  {year}年: {od.shape}")
            except Exception as e:
                print(f"  {year}年加载失败: {e}")
        
        # 加载汇总OD矩阵
        try:
            self.od_summary = pd.read_csv(OD_MATRIX_SUMMARY, index_col=0, encoding='utf-8')
            print(f"  汇总OD矩阵: {self.od_summary.shape}")
        except:
            self.od_summary = None
        
        return self.raw_data
    
    def explore_data_structure(self):
        """探索数据结构"""
        print_section("2. 数据结构探索")
        
        df = self.raw_data
        
        print(f"数据形状: {df.shape}")
        print(f"\n列名列表:")
        for i, col in enumerate(df.columns):
            print(f"  {i+1}. {col}")
        
        print(f"\n数据类型:")
        print(df.dtypes.value_counts())
        
        print(f"\n前5行数据:")
        print(df.head())
        
        print(f"\n缺失值统计:")
        missing = df.isnull().sum()
        missing_pct = (missing / len(df) * 100).round(2)
        missing_df = pd.DataFrame({
            '缺失数量': missing,
            '缺失率%': missing_pct
        })
        missing_df = missing_df[missing_df['缺失数量'] > 0]
        if len(missing_df) > 0:
            print(missing_df)
        else:
            print("  无缺失值")
        
        # 检查是否有城市和年份列
        print(f"\n关键列检查:")
        if '城市' in df.columns:
            print(f"  城市: {df['城市'].unique()}")
        elif 'city' in df.columns:
            print(f"  city: {df['city'].unique()}")
        
        if '年份' in df.columns:
            print(f"  年份: {df['年份'].unique()}")
        elif 'year' in df.columns:
            print(f"  year: {df['year'].unique()}")
        
        # 保存结构信息
        structure_info = {
            '指标': ['行数', '列数', '缺失值总数', '缺失率%'],
            '值': [df.shape[0], df.shape[1], df.isnull().sum().sum(), 
                   round(df.isnull().sum().sum() / (df.shape[0] * df.shape[1]) * 100, 2)]
        }
        structure_df = pd.DataFrame(structure_info)
        save_table(structure_df, '数据结构概览')
        
        return df
    
    def standardize_columns(self, df):
        """标准化列名"""
        print_section("3. 标准化列名")
        
        # 列名映射（根据实际情况调整）
        column_mapping = {
            'city': '城市',
            'year': '年份',
            'City': '城市',
            'Year': '年份'
        }
        
        df = df.rename(columns=column_mapping)
        
        # 确保有城市和年份列
        if '城市' not in df.columns:
            print("警告: 未找到'城市'列，请检查数据")
        if '年份' not in df.columns:
            print("警告: 未找到'年份'列，请检查数据")
        
        print(f"标准化后列名: {list(df.columns[:10])}...")
        
        return df
    
    def handle_missing_values(self, df, numeric_cols):
        """缺失值处理"""
        print_section("4. 缺失值处理")
        
        original_missing = df[numeric_cols].isnull().sum().sum()
        print(f"原始缺失值数量: {original_missing}")
        
        if original_missing == 0:
            print("无缺失值，跳过处理")
            return df
        
        # KNN插补
        imputer = KNNImputer(n_neighbors=5)
        df[numeric_cols] = imputer.fit_transform(df[numeric_cols])
        
        print("缺失值处理完成（KNN插补）")
        return df
    
    def detect_outliers(self, df, numeric_cols):
        """异常值检测"""
        print_section("5. 异常值检测")
        
        outlier_report = {}
        
        for col in numeric_cols[:10]:
            data = df[col].dropna().values
            if len(data) == 0:
                continue
                
            Q1, Q3 = np.percentile(data, [25, 75])
            IQR = Q3 - Q1
            outliers_iqr = np.sum((data < Q1 - 1.5 * IQR) | (data > Q3 + 1.5 * IQR))
            
            outlier_report[col] = {'IQR异常值数': outliers_iqr}
        
        outlier_df = pd.DataFrame(outlier_report).T
        save_table(outlier_df, '异常值检测报告')
        print(outlier_df)
        
        # 箱线图
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        axes = axes.flatten()
        
        for idx, col in enumerate(numeric_cols[:6]):
            axes[idx].boxplot(df[col].dropna())
            axes[idx].set_title(col[:20], fontsize=10)
        
        plt.suptitle('异常值检测箱线图', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, '异常值箱线图')
        
        return outlier_df
    
    def transform_data(self, df, numeric_cols):
        """数据变换"""
        print_section("6. 数据变换与正态性检验")
        
        # 正态性检验
        normality_results = []
        for col in numeric_cols[:15]:
            data = df[col].dropna().values
            if len(data) >= 20:
                stat, p_value = stats.shapiro(data[:5000])
                normality_results.append({
                    '变量': col,
                    'Shapiro统计量': round(stat, 4),
                    'p值': round(p_value, 4),
                    '是否正态': '是' if p_value > 0.05 else '否'
                })
        
        normality_df = pd.DataFrame(normality_results)
        save_table(normality_df, '正态性检验结果')
        print(normality_df)
        
        # 标准化
        scaler = StandardScaler()
        df_scaled = df.copy()
        df_scaled[numeric_cols] = scaler.fit_transform(df[numeric_cols])
        
        print("\n数据标准化完成")
        return df_scaled, normality_df
    
    def check_multicollinearity(self, df, numeric_cols):
        """多重共线性检验"""
        print_section("7. 多重共线性检验(VIF)")
        
        from statsmodels.stats.outliers_influence import variance_inflation_factor
        
        # 选择部分变量
        cols_to_check = numeric_cols[:10]
        X = df[cols_to_check].dropna()
        
        if len(X) < 10:
            print("样本量不足，跳过VIF检验")
            return None
        
        X_scaled = StandardScaler().fit_transform(X)
        
        vif_data = []
        for i, col in enumerate(cols_to_check):
            try:
                vif = variance_inflation_factor(X_scaled, i)
                vif_data.append({
                    '变量': col,
                    'VIF': round(vif, 2),
                    '共线性': '严重' if vif > 10 else ('中等' if vif > 5 else '轻微')
                })
            except:
                pass
        
        vif_df = pd.DataFrame(vif_data)
        vif_df = vif_df.sort_values('VIF', ascending=False)
        save_table(vif_df, 'VIF多重共线性检验')
        print(vif_df)
        
        return vif_df
    
    def process_all(self):
        """执行完整的数据预处理流程"""
        print_section("开始数据预处理")
        
        # 1. 加载数据
        self.load_data()
        
        if self.raw_data is None:
            print("错误：数据加载失败")
            return None, None
        
        # 2. 探索数据结构
        self.explore_data_structure()
        
        # 3. 标准化列名
        df = self.standardize_columns(self.raw_data.copy())
        
        # 4. 获取数值列
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # 移除年份列（如果存在）
        for col in ['年份', 'year', 'Year']:
            if col in numeric_cols:
                numeric_cols.remove(col)
        
        print(f"\n数值变量数量: {len(numeric_cols)}")
        
        # 5. 缺失值处理
        df = self.handle_missing_values(df, numeric_cols)
        
        # 6. 异常值检测
        self.detect_outliers(df, numeric_cols)
        
        # 7. 数据变换
        df_scaled, normality_df = self.transform_data(df, numeric_cols)
        
        # 8. VIF检验
        self.check_multicollinearity(df, numeric_cols)
        
        # 9. 保存处理后数据
        df.to_csv(PROCESSED_DATA_DIR / 'merged_data.csv', index=False, encoding='utf-8-sig')
        df_scaled.to_csv(PROCESSED_DATA_DIR / 'merged_data_scaled.csv', index=False, encoding='utf-8-sig')
        
        # 保存OD矩阵
        for year, od in self.od_matrices.items():
            od.to_csv(PROCESSED_DATA_DIR / f'od_matrix_{year}_processed.csv', encoding='utf-8-sig')
        
        print_section("数据预处理完成")
        print(f"处理后数据已保存至: {PROCESSED_DATA_DIR}")
        
        return df, df_scaled


if __name__ == "__main__":
    preprocessor = DataPreprocessor()
    df_processed, df_scaled = preprocessor.process_all()