"""
cca.py - 典型相关分析模块
"""
import pandas as pd
import numpy as np
from scipy import stats
from sklearn.cross_decomposition import CCA, PLSRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import PROCESSED_DATA_DIR
from utils import save_figure, save_table, print_section


class CanonicalCorrelationAnalysis:
    """典型相关分析类"""
    
    def __init__(self, df):
        self.df = df
        self.results = {}
        self._define_variable_groups()
        
    def _define_variable_groups(self):
        """定义变量组"""
        all_cols = self.df.columns.tolist()
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        
        # 移除年份列
        for col in ['年份', 'year', 'Year']:
            if col in numeric_cols:
                numeric_cols.remove(col)
        
        # 分成两组
        mid = len(numeric_cols) // 2
        self.x_cols = numeric_cols[:mid]
        self.y_cols = numeric_cols[mid:]
        
        # 确保每组至少有2个变量
        if len(self.x_cols) < 2:
            self.x_cols = numeric_cols[:max(2, len(numeric_cols)//2)]
        if len(self.y_cols) < 2:
            self.y_cols = numeric_cols[len(self.x_cols):]
        
        print(f"X组变量({len(self.x_cols)}个): {self.x_cols[:3]}...")
        print(f"Y组变量({len(self.y_cols)}个): {self.y_cols[:3]}...")
    
    def cca_analysis(self):
        """典型相关分析"""
        print_section("1. 典型相关分析(CCA)")
        
        X = self.df[self.x_cols].dropna()
        Y = self.df[self.y_cols].dropna()
        
        common_idx = X.index.intersection(Y.index)
        X = X.loc[common_idx]
        Y = Y.loc[common_idx]
        
        if len(X) < 10:
            print("样本量不足，跳过CCA分析")
            return None, None
        
        scaler_x = StandardScaler()
        scaler_y = StandardScaler()
        X_scaled = scaler_x.fit_transform(X)
        Y_scaled = scaler_y.fit_transform(Y)
        
        n_components = min(len(self.x_cols), len(self.y_cols), 3, len(X) - 1)
        n_components = max(1, n_components)
        
        cca = CCA(n_components=n_components)
        X_c, Y_c = cca.fit_transform(X_scaled, Y_scaled)
        
        # 典型相关系数
        canonical_corrs = []
        for i in range(n_components):
            corr = np.corrcoef(X_c[:, i], Y_c[:, i])[0, 1]
            canonical_corrs.append(corr)
        
        print("\n典型相关系数:")
        for i, corr in enumerate(canonical_corrs):
            print(f"  第{i+1}对典型变量: r = {corr:.4f}")
        
        # 结果表
        results_df = pd.DataFrame({
            '典型变量对': [f'CV{i+1}' for i in range(n_components)],
            '典型相关系数': canonical_corrs,
            '相关系数平方': [c**2 for c in canonical_corrs]
        })
        save_table(results_df, 'CCA典型相关系数')
        
        # 可视化
        self._plot_cca(X_c, Y_c, canonical_corrs)
        
        self.results['cca'] = {
            'canonical_corrs': canonical_corrs,
            'x_scores': X_c,
            'y_scores': Y_c
        }
        
        return cca, canonical_corrs
    
    def _plot_cca(self, X_c, Y_c, canonical_corrs):
        """CCA可视化"""
        n_plots = min(2, X_c.shape[1])
        fig, axes = plt.subplots(1, n_plots, figsize=(7*n_plots, 5))
        
        if n_plots == 1:
            axes = [axes]
        
        # 第1对典型变量
        axes[0].scatter(X_c[:, 0], Y_c[:, 0], alpha=0.6, s=50, c='steelblue')
        z = np.polyfit(X_c[:, 0], Y_c[:, 0], 1)
        p = np.poly1d(z)
        x_line = np.linspace(X_c[:, 0].min(), X_c[:, 0].max(), 100)
        axes[0].plot(x_line, p(x_line), 'r--', linewidth=2)
        axes[0].set_xlabel('X典型变量1', fontsize=11)
        axes[0].set_ylabel('Y典型变量1', fontsize=11)
        axes[0].set_title(f'第1对典型变量 (r={canonical_corrs[0]:.3f})', fontsize=12, fontweight='bold')
        axes[0].grid(True, alpha=0.3)
        
        # 第2对典型变量
        if n_plots > 1 and X_c.shape[1] > 1:
            axes[1].scatter(X_c[:, 1], Y_c[:, 1], alpha=0.6, s=50, c='coral')
            axes[1].set_xlabel('X典型变量2', fontsize=11)
            axes[1].set_ylabel('Y典型变量2', fontsize=11)
            axes[1].set_title(f'第2对典型变量 (r={canonical_corrs[1]:.3f})', fontsize=12, fontweight='bold')
            axes[1].grid(True, alpha=0.3)
        
        plt.suptitle('典型相关分析结果', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, 'CCA分析结果')
    
    def plsr_analysis(self):
        """偏最小二乘回归"""
        print_section("2. 偏最小二乘回归(PLSR)")
        
        X = self.df[self.x_cols].dropna()
        Y = self.df[self.y_cols].dropna()
        
        common_idx = X.index.intersection(Y.index)
        X = X.loc[common_idx]
        Y = Y.loc[common_idx]
        
        if len(X) < 10:
            print("样本量不足，跳过PLSR分析")
            return None, None
        
        scaler_x = StandardScaler()
        scaler_y = StandardScaler()
        X_scaled = scaler_x.fit_transform(X)
        Y_scaled = scaler_y.fit_transform(Y)
        
        # 交叉验证确定成分数
        max_comp = min(10, X.shape[1], X.shape[0] // 3)
        max_comp = max(1, max_comp)
        
        cv_scores = []
        for n in range(1, max_comp + 1):
            pls = PLSRegression(n_components=n)
            try:
                scores = cross_val_score(pls, X_scaled, Y_scaled, cv=min(5, len(X)//2), scoring='r2')
                cv_scores.append(scores.mean())
            except:
                cv_scores.append(-1)
        
        if not cv_scores or max(cv_scores) < -0.5:
            print("交叉验证失败，使用默认成分数")
            optimal_n = min(2, max_comp)
        else:
            optimal_n = np.argmax(cv_scores) + 1
        
        print(f"最优成分数: {optimal_n}")
        
        pls = PLSRegression(n_components=optimal_n)
        pls.fit(X_scaled, Y_scaled)
        
        # VIP指标（修复后的计算方法）
        vip = self._calculate_vip_fixed(pls, X_scaled, Y_scaled)
        
        vip_df = pd.DataFrame({
            '变量': self.x_cols,
            'VIP': vip
        }).sort_values('VIP', ascending=False)
        
        save_table(vip_df, 'PLSR_VIP指标')
        print("\nVIP指标(前10):")
        print(vip_df.head(10))
        
        # 可视化
        self._plot_plsr(cv_scores, vip_df)
        
        self.results['plsr'] = {
            'optimal_n': optimal_n,
            'vip': vip_df
        }
        
        return pls, vip_df
    
    def _calculate_vip_fixed(self, pls, X, Y):
        """
        修复后的VIP计算方法
        VIP = sqrt(p * sum(SS * w^2) / sum(SS))
        """
        # 获取参数
        W = pls.x_weights_  # shape: (p, n_components)
        T = pls.x_scores_   # shape: (n, n_components)
        Q = pls.y_loadings_ # shape: (q, n_components)
        
        p, h = W.shape  # p=特征数, h=成分数
        
        # 计算每个成分解释的Y方差
        # SS_j = ||T_j||^2 * ||Q_j||^2
        SS = np.zeros(h)
        for j in range(h):
            SS[j] = np.sum(T[:, j]**2) * np.sum(Q[:, j]**2)
        
        total_SS = np.sum(SS)
        
        if total_SS == 0:
            return np.ones(p)
        
        # 计算VIP
        # VIP_i = sqrt(p * sum_j(SS_j * W_ij^2) / total_SS)
        vip = np.zeros(p)
        for i in range(p):
            weighted_sum = 0
            for j in range(h):
                weighted_sum += SS[j] * (W[i, j] ** 2)
            vip[i] = np.sqrt(p * weighted_sum / total_SS)
        
        return vip
    
    def _plot_plsr(self, cv_scores, vip_df):
        """PLSR可视化"""
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # 交叉验证曲线
        if cv_scores:
            axes[0].plot(range(1, len(cv_scores) + 1), cv_scores, 'o-', linewidth=2, markersize=8)
            best_n = np.argmax(cv_scores) + 1
            axes[0].axvline(x=best_n, color='red', linestyle='--', label=f'最优={best_n}')
            axes[0].set_xlabel('成分数', fontsize=11)
            axes[0].set_ylabel('交叉验证R²', fontsize=11)
            axes[0].set_title('PLSR成分数选择', fontsize=12, fontweight='bold')
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)
        
        # VIP条形图
        top_vip = vip_df.head(min(10, len(vip_df)))
        colors = ['red' if v >= 1 else 'steelblue' for v in top_vip['VIP']]
        axes[1].barh(range(len(top_vip)), top_vip['VIP'].values, color=colors)
        axes[1].set_yticks(range(len(top_vip)))
        axes[1].set_yticklabels(top_vip['变量'].values)
        axes[1].axvline(x=1, color='red', linestyle='--', label='VIP=1')
        axes[1].set_xlabel('VIP值', fontsize=11)
        axes[1].set_title('变量重要性(VIP)', fontsize=12, fontweight='bold')
        axes[1].legend()
        axes[1].invert_yaxis()
        
        plt.tight_layout()
        save_figure(fig, 'PLSR分析结果')
    
    def run_all(self):
        """执行完整分析"""
        print_section("开始典型相关分析")
        
        self.cca_analysis()
        self.plsr_analysis()
        
        print_section("典型相关分析完成")
        
        return self.results


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DATA_DIR / 'merged_data.csv')
    cca = CanonicalCorrelationAnalysis(df)
    results = cca.run_all()