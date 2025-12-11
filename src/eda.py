"""
eda.py - 探索性数据分析模块
"""
import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import CITIES, YEARS, PROCESSED_DATA_DIR
from utils import save_figure, save_table, print_section, create_correlation_heatmap


class ExploratoryAnalysis:
    """探索性数据分析类"""
    
    def __init__(self, df, od_matrices=None):
        self.df = df
        self.od_matrices = od_matrices or {}
        self.results = {}
        
    def descriptive_statistics(self):
        """描述性统计分析"""
        print_section("1. 描述性统计分析")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        desc_stats = []
        for col in numeric_cols[:15]:
            data = self.df[col].dropna()
            desc = {
                '变量': col,
                '均值': round(data.mean(), 4),
                '标准差': round(data.std(), 4),
                '最小值': round(data.min(), 4),
                '中位数': round(data.median(), 4),
                '最大值': round(data.max(), 4),
                '偏度': round(stats.skew(data), 4),
                '峰度': round(stats.kurtosis(data), 4)
            }
            desc_stats.append(desc)
        
        desc_df = pd.DataFrame(desc_stats)
        save_table(desc_df, '描述性统计结果')
        print(desc_df.to_string())
        
        self.results['descriptive'] = desc_df
        return desc_df
    
    def inequality_analysis(self):
        """不平等性分析"""
        print_section("2. 不平等性分析")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        results = []
        for year in YEARS:
            year_data = self.df[self.df['年份'] == year]
            for col in numeric_cols[:3]:
                data = year_data[col].dropna().values
                if len(data) > 0 and data.sum() > 0:
                    gini = self._calculate_gini(data)
                    results.append({
                        '年份': year,
                        '指标': col,
                        '基尼系数': round(gini, 4)
                    })
        
        inequality_df = pd.DataFrame(results)
        save_table(inequality_df, '不平等性分析结果')
        print(inequality_df)
        
        self.results['inequality'] = inequality_df
        return inequality_df
    
    def _calculate_gini(self, data):
        """计算基尼系数"""
        data = np.sort(data)
        n = len(data)
        cumsum = np.cumsum(data)
        return (n + 1 - 2 * np.sum(cumsum) / cumsum[-1]) / n
    
    def correlation_analysis(self):
        """相关性分析"""
        print_section("3. 相关性分析")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        if len(numeric_cols) > 12:
            numeric_cols = numeric_cols[:12]
        
        data = self.df[numeric_cols].dropna()
        
        # Pearson相关
        corr_pearson = data.corr(method='pearson')
        fig = create_correlation_heatmap(corr_pearson, 'Pearson相关系数矩阵')
        save_figure(fig, '相关系数矩阵_Pearson')
        
        save_table(corr_pearson, '相关系数矩阵_Pearson')
        
        self.results['correlation'] = corr_pearson
        return corr_pearson
    
    def spatial_distribution(self):
        """空间分布可视化"""
        print_section("4. 空间分布可视化")
        
        latest_year = self.df['年份'].max()
        latest_data = self.df[self.df['年份'] == latest_year]
        
        numeric_cols = latest_data.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        city_data = latest_data.set_index('城市')[numeric_cols[:8]]
        
        fig, ax = plt.subplots(figsize=(12, 8))
        sns.heatmap(city_data, annot=True, fmt='.1f', cmap='YlOrRd',
                    linewidths=0.5, ax=ax, annot_kws={'size': 8})
        ax.set_title(f'{latest_year}年各城市指标热力图', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, '城市指标热力图')
        
        return city_data
    
    def run_all(self):
        """执行完整的探索性分析"""
        print_section("开始探索性数据分析")
        
        self.descriptive_statistics()
        self.inequality_analysis()
        self.correlation_analysis()
        self.spatial_distribution()
        
        print_section("探索性数据分析完成")
        
        return self.results


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DATA_DIR / 'merged_data.csv')
    eda = ExploratoryAnalysis(df)
    results = eda.run_all()