"""
ml_prediction.py - 机器学习预测模块
"""
import pandas as pd
import numpy as np
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score, KFold
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import YEARS, PROCESSED_DATA_DIR, RANDOM_STATE
from utils import save_figure, save_table, print_section


class MLPrediction:
    """机器学习预测类"""
    
    def __init__(self, df):
        self.df = df
        self.results = {}
        
    def time_series_forecast(self):
        """时间序列预测"""
        print_section("1. 时间序列预测")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        target_col = numeric_cols[0]
        print(f"预测目标: {target_col}")
        
        yearly_data = self.df.groupby('年份')[target_col].mean()
        
        forecasts = {}
        
        # 移动平均
        ma = yearly_data.rolling(window=3).mean()
        last_ma = ma.iloc[-1]
        trend = (yearly_data.iloc[-1] - yearly_data.iloc[-3]) / 3
        forecasts['移动平均'] = {'2024': last_ma + trend, '2025': last_ma + 2*trend}
        
        # 线性趋势
        X = np.arange(len(yearly_data)).reshape(-1, 1)
        y = yearly_data.values
        model = LinearRegression()
        model.fit(X, y)
        forecasts['线性趋势'] = {
            '2024': model.predict([[len(yearly_data)]])[0],
            '2025': model.predict([[len(yearly_data)+1]])[0]
        }
        
        # 指数平滑
        alpha = 0.3
        fitted = [yearly_data.iloc[0]]
        for i in range(1, len(yearly_data)):
            fitted.append(alpha * yearly_data.iloc[i] + (1-alpha) * fitted[-1])
        last_val = fitted[-1]
        trend_es = fitted[-1] - fitted[-2] if len(fitted) > 1 else 0
        forecasts['指数平滑'] = {'2024': last_val + trend_es, '2025': last_val + 2*trend_es}
        
        # 结果表
        results = []
        for method, vals in forecasts.items():
            results.append({
                '方法': method,
                '2024年预测': round(vals['2024'], 2),
                '2025年预测': round(vals['2025'], 2)
            })
        
        results_df = pd.DataFrame(results)
        save_table(results_df, '时间序列预测结果')
        print(results_df)
        
        # 可视化
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(yearly_data.index, yearly_data.values, 'ko-', linewidth=2, markersize=8, label='实际值')
        
        colors = ['blue', 'red', 'green']
        for idx, (method, vals) in enumerate(forecasts.items()):
            ax.plot([2024, 2025], [vals['2024'], vals['2025']], 's--', 
                   color=colors[idx], linewidth=2, markersize=8, label=f'{method}预测')
        
        ax.set_xlabel('年份', fontsize=11)
        ax.set_ylabel(target_col, fontsize=11)
        ax.set_title(f'{target_col}时间序列预测', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        save_figure(fig, '时间序列预测')
        
        self.results['time_series'] = results_df
        return results_df
    
    def regression_prediction(self):
        """回归预测"""
        print_section("2. 回归预测模型")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        y_col = numeric_cols[0]
        x_cols = numeric_cols[1:min(10, len(numeric_cols))]
        
        print(f"目标变量: {y_col}")
        print(f"特征变量: {x_cols}")
        
        data = self.df[x_cols + [y_col]].dropna()
        X = data[x_cols].values
        y = data[y_col].values
        
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        models = {
            'LinearRegression': LinearRegression(),
            'Ridge': Ridge(alpha=1.0),
            'Lasso': Lasso(alpha=0.1),
            'RandomForest': RandomForestRegressor(n_estimators=100, random_state=RANDOM_STATE),
            'GradientBoosting': GradientBoostingRegressor(n_estimators=100, random_state=RANDOM_STATE),
            'SVR': SVR(kernel='rbf')
        }
        
        kfold = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
        
        results = []
        best_model = None
        best_score = -np.inf
        
        for name, model in models.items():
            cv_r2 = cross_val_score(model, X_scaled, y, cv=kfold, scoring='r2')
            cv_rmse = np.sqrt(-cross_val_score(model, X_scaled, y, cv=kfold, scoring='neg_mean_squared_error'))
            
            results.append({
                '模型': name,
                'R²均值': round(cv_r2.mean(), 4),
                'R²标准差': round(cv_r2.std(), 4),
                'RMSE均值': round(cv_rmse.mean(), 4)
            })
            
            if cv_r2.mean() > best_score:
                best_score = cv_r2.mean()
                best_model = (name, model)
            
            print(f"{name}: R² = {cv_r2.mean():.4f} ± {cv_r2.std():.4f}")
        
        results_df = pd.DataFrame(results)
        save_table(results_df, '回归模型对比')
        print("\n模型对比:")
        print(results_df)
        
        print(f"\n最佳模型: {best_model[0]}")
        
        # 训练最佳模型
        best_model[1].fit(X_scaled, y)
        
        # 特征重要性
        if hasattr(best_model[1], 'feature_importances_'):
            importance = best_model[1].feature_importances_
            imp_df = pd.DataFrame({
                '特征': x_cols,
                '重要性': importance
            }).sort_values('重要性', ascending=False)
            save_table(imp_df, '特征重要性')
            
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.barh(imp_df['特征'], imp_df['重要性'], color='steelblue')
            ax.set_xlabel('重要性')
            ax.set_title(f'{best_model[0]}特征重要性', fontsize=14, fontweight='bold')
            ax.invert_yaxis()
            plt.tight_layout()
            save_figure(fig, '特征重要性')
        
        # 模型对比可视化
        fig, ax = plt.subplots(figsize=(10, 6))
        sorted_df = results_df.sort_values('R²均值', ascending=True)
        ax.barh(sorted_df['模型'], sorted_df['R²均值'], xerr=sorted_df['R²标准差'], capsize=3)
        ax.set_xlabel('R²')
        ax.set_title('模型R²对比', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, '回归模型对比')
        
        self.results['regression'] = {
            'comparison': results_df,
            'best_model': best_model[0]
        }
        
        return results_df, best_model
    
    def shap_analysis(self):
        """SHAP分析"""
        print_section("3. SHAP模型解释")
        
        try:
            import shap
        except ImportError:
            print("未安装shap库，跳过SHAP分析")
            print("安装: pip install shap")
            return None
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in numeric_cols:
            numeric_cols.remove('年份')
        
        y_col = numeric_cols[0]
        x_cols = numeric_cols[1:min(10, len(numeric_cols))]
        
        data = self.df[x_cols + [y_col]].dropna()
        X = data[x_cols]
        y = data[y_col]
        
        model = RandomForestRegressor(n_estimators=100, random_state=RANDOM_STATE)
        model.fit(X, y)
        
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X)
        
        # SHAP摘要图
        plt.figure(figsize=(10, 8))
        shap.summary_plot(shap_values, X, plot_type="bar", show=False)
        plt.title('SHAP特征重要性', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(plt.gcf(), 'SHAP特征重要性')
        plt.close()
        
        print("SHAP分析完成")
        
        self.results['shap'] = shap_values
        return shap_values
    
    def run_all(self):
        """执行完整预测"""
        print_section("开始机器学习预测")
        
        self.time_series_forecast()
        self.regression_prediction()
        self.shap_analysis()
        
        print_section("机器学习预测完成")
        
        return self.results


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DATA_DIR / 'merged_data.csv')
    ml = MLPrediction(df)
    results = ml.run_all()