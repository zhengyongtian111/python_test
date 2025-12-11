"""
spatial.py - 空间计量分析模块
"""
import pandas as pd
import numpy as np
from scipy import stats
from scipy.spatial.distance import cdist
from sklearn.linear_model import LinearRegression
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import CITIES, YEARS, PROCESSED_DATA_DIR
from utils import save_figure, save_table, print_section


class SpatialAnalysis:
    """空间计量分析类"""
    
    def __init__(self, df):
        self.df = df
        self.cities = CITIES
        self.n_cities = len(self.cities)
        self.results = {}
        
        # 城市坐标
        self.city_coords = {
            '广州': (113.2644, 23.1291), '深圳': (114.0579, 22.5431),
            '珠海': (113.5439, 22.2710), '佛山': (113.1228, 23.0218),
            '惠州': (114.4161, 23.1116), '东莞': (113.7518, 23.0208),
            '中山': (113.3926, 22.5176), '江门': (113.0813, 22.5789),
            '肇庆': (112.4726, 23.0515), '香港': (114.1694, 22.3193),
            '澳门': (113.5439, 22.1987)
        }
        
    def build_spatial_weights(self):
        """构建空间权重矩阵"""
        print_section("1. 空间权重矩阵构建")
        
        coords = np.array([self.city_coords.get(city, (113.5, 22.5)) for city in self.cities])
        dist_matrix = cdist(coords, coords, metric='euclidean')
        
        # 反距离权重
        with np.errstate(divide='ignore'):
            w_inverse = 1 / dist_matrix
            np.fill_diagonal(w_inverse, 0)
        w_inverse = w_inverse / w_inverse.sum(axis=1, keepdims=True)
        
        # K近邻权重
        w_knn = np.zeros((self.n_cities, self.n_cities))
        k = 5
        for i in range(self.n_cities):
            neighbors = np.argsort(dist_matrix[i])[1:k+1]
            w_knn[i, neighbors] = 1
        w_knn = w_knn / w_knn.sum(axis=1, keepdims=True)
        
        self.spatial_weights = {
            'inverse_distance': w_inverse,
            'knn': w_knn
        }
        
        # 可视化距离矩阵
        fig, ax = plt.subplots(figsize=(10, 8))
        sns.heatmap(dist_matrix, annot=True, fmt='.2f', cmap='YlOrRd',
                    xticklabels=self.cities, yticklabels=self.cities, ax=ax)
        ax.set_title('城市间地理距离矩阵', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, '城市距离矩阵')
        
        # 保存权重矩阵
        w_df = pd.DataFrame(w_inverse, index=self.cities, columns=self.cities)
        save_table(w_df, '空间权重矩阵_反距离')
        
        print("空间权重矩阵构建完成")
        return self.spatial_weights
    
    def spatial_autocorrelation(self):
        """空间自相关检验"""
        print_section("2. 空间自相关检验(Moran's I)")
        
        if not hasattr(self, 'spatial_weights'):
            self.build_spatial_weights()
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        moran_results = []
        
        for year in YEARS:
            year_data = self.df[self.df['年份'] == year]
            
            for col in numeric_cols[:4]:
                values = []
                for city in self.cities:
                    city_data = year_data[year_data['城市'] == city]
                    if len(city_data) > 0:
                        values.append(city_data[col].values[0])
                    else:
                        values.append(np.nan)
                
                y = np.array(values)
                if np.isnan(y).sum() < len(y) // 2:
                    W = self.spatial_weights['inverse_distance']
                    moran_i, p_value = self._calculate_morans_i(y, W)
                    
                    moran_results.append({
                        '年份': year,
                        '变量': col,
                        "Moran's I": round(moran_i, 4),
                        'p值': round(p_value, 4),
                        '空间模式': '集聚' if moran_i > 0 and p_value < 0.05 else '随机'
                    })
        
        moran_df = pd.DataFrame(moran_results)
        save_table(moran_df, '全局Moran_I检验结果')
        print(moran_df)
        
        # LISA分析
        self._lisa_analysis(numeric_cols[0])
        
        self.results['moran'] = moran_df
        return moran_df
    
    def _calculate_morans_i(self, y, W, permutations=999):
        """计算Moran's I"""
        valid_mask = ~np.isnan(y)
        y_valid = y[valid_mask]
        W_valid = W[valid_mask][:, valid_mask]
        
        n = len(y_valid)
        if n < 3:
            return np.nan, np.nan
        
        y_demean = y_valid - np.mean(y_valid)
        
        numerator = n * np.sum(W_valid * np.outer(y_demean, y_demean))
        denominator = np.sum(W_valid) * np.sum(y_demean ** 2)
        
        if denominator == 0:
            return np.nan, np.nan
        
        I = numerator / denominator
        
        # 蒙特卡洛模拟
        I_sim = []
        for _ in range(permutations):
            y_perm = np.random.permutation(y_valid)
            y_perm_demean = y_perm - np.mean(y_perm)
            num = n * np.sum(W_valid * np.outer(y_perm_demean, y_perm_demean))
            den = np.sum(W_valid) * np.sum(y_perm_demean ** 2)
            if den != 0:
                I_sim.append(num / den)
        
        I_sim = np.array(I_sim)
        p_value = (np.sum(np.abs(I_sim) >= np.abs(I)) + 1) / (len(I_sim) + 1)
        
        return I, p_value
    
    def _lisa_analysis(self, col):
        """LISA分析"""
        print("\nLISA分析:")
        
        latest_year = self.df['年份'].max()
        year_data = self.df[self.df['年份'] == latest_year]
        
        values = []
        for city in self.cities:
            city_data = year_data[year_data['城市'] == city]
            if len(city_data) > 0:
                values.append(city_data[col].values[0])
            else:
                values.append(np.nan)
        
        y = np.array(values)
        y_mean = np.nanmean(y)
        y_std = np.nanstd(y)
        y_std = y_std if y_std > 0 else 1
        y_z = (y - y_mean) / y_std
        
        W = self.spatial_weights['inverse_distance']
        
        quadrant = []
        for i in range(self.n_cities):
            lag_i = np.nansum(W[i] * y_z)
            if np.isnan(y_z[i]):
                quadrant.append('NA')
            elif y_z[i] > 0 and lag_i > 0:
                quadrant.append('HH')
            elif y_z[i] < 0 and lag_i < 0:
                quadrant.append('LL')
            elif y_z[i] > 0 and lag_i < 0:
                quadrant.append('HL')
            else:
                quadrant.append('LH')
        
        lisa_df = pd.DataFrame({
            '城市': self.cities,
            'LISA类型': quadrant
        })
        save_table(lisa_df, 'LISA分析结果')
        print(lisa_df)
        
        # LISA散点图
        self._plot_lisa(y_z, W)
    
    def _plot_lisa(self, y_z, W):
        """LISA散点图"""
        fig, ax = plt.subplots(figsize=(10, 8))
        
        lag = np.array([np.nansum(W[i] * y_z) for i in range(len(y_z))])
        
        for i, city in enumerate(self.cities):
            if not np.isnan(y_z[i]):
                ax.scatter(y_z[i], lag[i], s=100, alpha=0.7)
                ax.annotate(city, (y_z[i], lag[i]), fontsize=9)
        
        ax.axhline(y=0, color='gray', linestyle='-', alpha=0.5)
        ax.axvline(x=0, color='gray', linestyle='-', alpha=0.5)
        
        ax.set_xlabel('标准化值', fontsize=11)
        ax.set_ylabel('空间滞后', fontsize=11)
        ax.set_title('LISA散点图', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        save_figure(fig, 'LISA散点图')
    
    def spatial_regression(self):
        """空间回归模型"""
        print_section("3. 空间回归模型")
        
        if not hasattr(self, 'spatial_weights'):
            self.build_spatial_weights()
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        y_col = numeric_cols[0]
        x_cols = numeric_cols[1:min(5, len(numeric_cols))]
        
        print(f"因变量: {y_col}")
        print(f"自变量: {x_cols}")
        
        results = []
        
        for year in YEARS:
            year_data = self.df[self.df['年份'] == year]
            
            y_vals = []
            x_vals = []
            
            for city in self.cities:
                city_data = year_data[year_data['城市'] == city]
                if len(city_data) > 0:
                    y_vals.append(city_data[y_col].values[0])
                    x_vals.append([city_data[c].values[0] for c in x_cols])
                else:
                    y_vals.append(np.nan)
                    x_vals.append([np.nan] * len(x_cols))
            
            y = np.array(y_vals)
            X = np.array(x_vals)
            
            valid = ~(np.isnan(y) | np.isnan(X).any(axis=1))
            
            if valid.sum() >= 5:
                y_v = y[valid]
                X_v = X[valid]
                W_v = self.spatial_weights['inverse_distance'][valid][:, valid]
                
                # OLS
                X_const = np.column_stack([np.ones(len(y_v)), X_v])
                try:
                    beta = np.linalg.lstsq(X_const, y_v, rcond=None)[0]
                    y_pred = X_const @ beta
                    r2_ols = 1 - np.sum((y_v - y_pred)**2) / np.sum((y_v - np.mean(y_v))**2)
                except:
                    r2_ols = np.nan
                
                # SLM
                Wy = W_v @ y_v
                X_slm = np.column_stack([np.ones(len(y_v)), Wy, X_v])
                try:
                    beta_slm = np.linalg.lstsq(X_slm, y_v, rcond=None)[0]
                    rho = beta_slm[1]
                    y_pred_slm = X_slm @ beta_slm
                    r2_slm = 1 - np.sum((y_v - y_pred_slm)**2) / np.sum((y_v - np.mean(y_v))**2)
                except:
                    rho = np.nan
                    r2_slm = np.nan
                
                results.append({
                    '年份': year,
                    'OLS_R2': round(r2_ols, 4) if not np.isnan(r2_ols) else np.nan,
                    'SLM_R2': round(r2_slm, 4) if not np.isnan(r2_slm) else np.nan,
                    '空间系数ρ': round(rho, 4) if not np.isnan(rho) else np.nan
                })
        
        results_df = pd.DataFrame(results)
        save_table(results_df, '空间回归模型结果')
        print(results_df)
        
        # 可视化
        if len(results_df) > 0:
            fig, axes = plt.subplots(1, 2, figsize=(14, 5))
            
            axes[0].plot(results_df['年份'], results_df['OLS_R2'], 'o-', label='OLS')
            axes[0].plot(results_df['年份'], results_df['SLM_R2'], 's-', label='SLM')
            axes[0].set_xlabel('年份')
            axes[0].set_ylabel('R²')
            axes[0].set_title('OLS vs SLM对比', fontsize=12, fontweight='bold')
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)
            
            axes[1].bar(results_df['年份'], results_df['空间系数ρ'], color='steelblue')
            axes[1].axhline(y=0, color='gray', linestyle='--')
            axes[1].set_xlabel('年份')
            axes[1].set_ylabel('ρ')
            axes[1].set_title('空间系数ρ演化', fontsize=12, fontweight='bold')
            axes[1].grid(True, alpha=0.3)
            
            plt.tight_layout()
            save_figure(fig, '空间回归模型结果')
        
        self.results['spatial_regression'] = results_df
        return results_df
    
    def run_all(self):
        """执行完整分析"""
        print_section("开始空间计量分析")
        
        self.build_spatial_weights()
        self.spatial_autocorrelation()
        self.spatial_regression()
        
        print_section("空间计量分析完成")
        
        return self.results


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DATA_DIR / 'merged_data.csv')
    spatial = SpatialAnalysis(df)
    results = spatial.run_all()