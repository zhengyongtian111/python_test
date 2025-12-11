"""
pca_factor.py - 主成分分析与因子分析模块
"""
import pandas as pd
import numpy as np
from sklearn.decomposition import PCA, KernelPCA
from sklearn.preprocessing import StandardScaler
from factor_analyzer import FactorAnalyzer
from factor_analyzer.factor_analyzer import calculate_bartlett_sphericity, calculate_kmo
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import CITIES, YEARS, PROCESSED_DATA_DIR, RANDOM_STATE
from utils import save_figure, save_table, print_section


class PCAFactorAnalysis:
    """主成分分析与因子分析类"""
    
    def __init__(self, df):
        self.df = df
        self.numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in self.numeric_cols:
            self.numeric_cols.remove('年份')
        self.results = {}
        
    def adequacy_tests(self):
        """适用性检验"""
        print_section("1. 适用性检验")
        
        data = self.df[self.numeric_cols].dropna()
        
        chi_square, p_value = calculate_bartlett_sphericity(data)
        print(f"Bartlett球形检验: 卡方={chi_square:.4f}, p值={p_value:.6f}")
        
        kmo_all, kmo_model = calculate_kmo(data)
        print(f"KMO检验: KMO值={kmo_model:.4f}")
        
        return {'bartlett_p': p_value, 'kmo': kmo_model}
    
    def pca_analysis(self):
        """主成分分析"""
        print_section("2. 主成分分析(PCA)")
        
        data = self.df[self.numeric_cols].dropna()
        scaler = StandardScaler()
        data_scaled = scaler.fit_transform(data)
        
        pca_full = PCA()
        pca_full.fit(data_scaled)
        
        eigenvalues = pca_full.explained_variance_
        variance_ratio = pca_full.explained_variance_ratio_
        cumulative_ratio = np.cumsum(variance_ratio)
        
        # 确定主成分数
        n_components = np.sum(eigenvalues > 1)
        n_components = max(2, min(n_components, len(self.numeric_cols) - 1))
        print(f"选择{n_components}个主成分")
        
        # 重新拟合
        pca = PCA(n_components=n_components)
        pc_scores = pca.fit_transform(data_scaled)
        
        # 方差解释表
        variance_df = pd.DataFrame({
            '主成分': [f'PC{i+1}' for i in range(len(eigenvalues))],
            '特征值': eigenvalues,
            '方差贡献率': variance_ratio * 100,
            '累计贡献率': cumulative_ratio * 100
        })
        save_table(variance_df, 'PCA方差解释表')
        print(variance_df.head(10))
        
        # 载荷矩阵
        loadings = pd.DataFrame(
            pca.components_.T,
            columns=[f'PC{i+1}' for i in range(n_components)],
            index=self.numeric_cols
        )
        save_table(loadings, 'PCA因子载荷矩阵')
        
        # 主成分得分
        pc_scores_df = pd.DataFrame(
            pc_scores,
            columns=[f'PC{i+1}' for i in range(n_components)]
        )
        pc_scores_df['城市'] = self.df['城市'].values[:len(pc_scores_df)]
        pc_scores_df['年份'] = self.df['年份'].values[:len(pc_scores_df)]
        save_table(pc_scores_df, 'PCA主成分得分')
        
        # 碎石图
        self._plot_scree(eigenvalues, cumulative_ratio)
        
        # 载荷热力图
        self._plot_loadings(loadings)
        
        self.results['pca'] = {
            'eigenvalues': eigenvalues,
            'variance_ratio': variance_ratio,
            'loadings': loadings,
            'scores': pc_scores_df,
            'n_components': n_components
        }
        
        return pca, pc_scores_df
    
    def _plot_scree(self, eigenvalues, cumulative_ratio):
        """碎石图"""
        fig, ax1 = plt.subplots(figsize=(10, 6))
        
        x = range(1, len(eigenvalues) + 1)
        ax1.plot(x, eigenvalues, 'o-', color='steelblue', linewidth=2, markersize=8, label='特征值')
        ax1.axhline(y=1, color='red', linestyle='--', label='Kaiser准则')
        ax1.set_xlabel('主成分', fontsize=12)
        ax1.set_ylabel('特征值', color='steelblue', fontsize=12)
        
        ax2 = ax1.twinx()
        ax2.plot(x, cumulative_ratio * 100, 's--', color='orange', linewidth=2, markersize=6, label='累计贡献率')
        ax2.axhline(y=85, color='green', linestyle=':', label='85%阈值')
        ax2.set_ylabel('累计方差贡献率(%)', color='orange', fontsize=12)
        
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='center right')
        
        plt.title('PCA碎石图', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, 'PCA碎石图')
    
    def _plot_loadings(self, loadings):
        """载荷热力图"""
        fig, ax = plt.subplots(figsize=(10, 12))
        sns.heatmap(loadings, annot=True, fmt='.2f', cmap='RdBu_r',
                    center=0, linewidths=0.5, ax=ax, annot_kws={'size': 9})
        ax.set_title('PCA因子载荷矩阵', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, 'PCA载荷热力图')
    
    def factor_analysis(self):
        """因子分析"""
        print_section("3. 因子分析(FA)")
        
        data = self.df[self.numeric_cols].dropna()
        
        fa_temp = FactorAnalyzer(rotation=None)
        fa_temp.fit(data)
        ev, _ = fa_temp.get_eigenvalues()
        n_factors = max(2, min(np.sum(ev > 1), len(self.numeric_cols) - 1))
        print(f"选择{n_factors}个因子")
        
        fa = FactorAnalyzer(n_factors=n_factors, rotation='varimax', method='principal')
        fa.fit(data)
        
        loadings = pd.DataFrame(
            fa.loadings_,
            columns=[f'Factor{i+1}' for i in range(n_factors)],
            index=self.numeric_cols
        )
        save_table(loadings, 'FA因子载荷矩阵')
        print("\n因子载荷矩阵:")
        print(loadings)
        
        # 因子得分
        factor_scores = fa.transform(data)
        factor_scores_df = pd.DataFrame(
            factor_scores,
            columns=[f'Factor{i+1}' for i in range(n_factors)]
        )
        factor_scores_df['城市'] = self.df['城市'].values[:len(factor_scores_df)]
        factor_scores_df['年份'] = self.df['年份'].values[:len(factor_scores_df)]
        save_table(factor_scores_df, 'FA因子得分')
        
        self.results['fa'] = {
            'loadings': loadings,
            'scores': factor_scores_df
        }
        
        return fa, factor_scores_df
    
    def construct_defi_index(self):
        """构建综合评价指数"""
        print_section("4. 构建综合评价指数(DEFI)")
        
        if 'pca' not in self.results:
            self.pca_analysis()
        
        scores_df = self.results['pca']['scores']
        variance_ratio = self.results['pca']['variance_ratio']
        n_components = self.results['pca']['n_components']
        
        weights = variance_ratio[:n_components] / variance_ratio[:n_components].sum()
        
        pc_cols = [f'PC{i+1}' for i in range(n_components)]
        scores_df['DEFI'] = (scores_df[pc_cols] * weights).sum(axis=1)
        
        scores_df['DEFI_标准化'] = (scores_df['DEFI'] - scores_df['DEFI'].min()) / \
                                   (scores_df['DEFI'].max() - scores_df['DEFI'].min()) * 100
        
        save_table(scores_df, 'DEFI综合评价指数')
        
        # 可视化
        fig, ax = plt.subplots(figsize=(12, 6))
        pivot = scores_df.pivot(index='年份', columns='城市', values='DEFI_标准化')
        pivot.plot(ax=ax, marker='o', linewidth=2)
        ax.set_title('各城市DEFI指数演化', fontsize=14, fontweight='bold')
        ax.set_ylabel('DEFI指数')
        ax.legend(loc='center left', bbox_to_anchor=(1, 0.5), fontsize=8)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        save_figure(fig, 'DEFI综合指数演变')
        
        return scores_df
    
    def run_all(self):
        """执行完整的PCA和因子分析"""
        print_section("开始PCA与因子分析")
        
        self.adequacy_tests()
        self.pca_analysis()
        self.factor_analysis()
        self.construct_defi_index()
        
        print_section("PCA与因子分析完成")
        
        return self.results


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DATA_DIR / 'merged_data.csv')
    pca_fa = PCAFactorAnalysis(df)
    results = pca_fa.run_all()