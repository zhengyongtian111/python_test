"""
clustering.py - 聚类与分类分析模块
"""
import pandas as pd
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import KMeans, DBSCAN, SpectralClustering, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, KFold
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import CITIES, YEARS, PROCESSED_DATA_DIR, RANDOM_STATE
from utils import save_figure, save_table, print_section


class ClusteringAnalysis:
    """聚类与分类分析类"""
    
    def __init__(self, df):
        self.df = df
        self.numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if '年份' in self.numeric_cols:
            self.numeric_cols.remove('年份')
        self.results = {}
        
        # 标准化数据
        self.scaler = StandardScaler()
        self.data_scaled = self.scaler.fit_transform(df[self.numeric_cols].dropna())
        
    def determine_optimal_clusters(self, max_k=8):
        """确定最佳聚类数"""
        print_section("1. 确定最佳聚类数")
        
        K_range = range(2, max_k + 1)
        
        inertias = []
        silhouettes = []
        chs = []
        dbs = []
        
        for k in K_range:
            kmeans = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
            labels = kmeans.fit_predict(self.data_scaled)
            
            inertias.append(kmeans.inertia_)
            silhouettes.append(silhouette_score(self.data_scaled, labels))
            chs.append(calinski_harabasz_score(self.data_scaled, labels))
            dbs.append(davies_bouldin_score(self.data_scaled, labels))
        
        # 可视化
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        axes[0, 0].plot(K_range, inertias, 'bo-', linewidth=2)
        axes[0, 0].set_title('Elbow Method (SSE)', fontsize=12)
        axes[0, 0].set_xlabel('聚类数K')
        axes[0, 0].set_ylabel('SSE')
        
        axes[0, 1].plot(K_range, silhouettes, 'go-', linewidth=2)
        axes[0, 1].set_title('Silhouette Score', fontsize=12)
        axes[0, 1].set_xlabel('聚类数K')
        axes[0, 1].set_ylabel('轮廓系数')
        
        axes[1, 0].plot(K_range, chs, 'ro-', linewidth=2)
        axes[1, 0].set_title('Calinski-Harabasz Index', fontsize=12)
        axes[1, 0].set_xlabel('聚类数K')
        axes[1, 0].set_ylabel('CH指数')
        
        axes[1, 1].plot(K_range, dbs, 'mo-', linewidth=2)
        axes[1, 1].set_title('Davies-Bouldin Index', fontsize=12)
        axes[1, 1].set_xlabel('聚类数K')
        axes[1, 1].set_ylabel('DB指数')
        
        plt.suptitle('聚类数确定方法对比', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, '聚类数确定方法对比')
        
        # 选择最佳K（轮廓系数最大）
        optimal_k = K_range[np.argmax(silhouettes)]
        print(f"最佳聚类数: {optimal_k}")
        
        self.optimal_k = optimal_k
        return optimal_k
    
    def kmeans_clustering(self, n_clusters=None):
        """K-Means聚类"""
        print_section("2. K-Means聚类")
        
        if n_clusters is None:
            n_clusters = getattr(self, 'optimal_k', 3)
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=RANDOM_STATE, n_init=10)
        labels = kmeans.fit_predict(self.data_scaled)
        
        silhouette = silhouette_score(self.data_scaled, labels)
        print(f"K-Means聚类完成，轮廓系数: {silhouette:.4f}")
        
        self.results['kmeans'] = {
            'labels': labels,
            'silhouette': silhouette
        }
        
        return labels
    
    def hierarchical_clustering(self, n_clusters=None):
        """层次聚类"""
        print_section("3. 层次聚类")
        
        if n_clusters is None:
            n_clusters = getattr(self, 'optimal_k', 3)
        
        # 树状图
        fig, ax = plt.subplots(figsize=(12, 6))
        Z = linkage(self.data_scaled, method='ward')
        dendrogram(Z, ax=ax, leaf_rotation=90, leaf_font_size=8)
        ax.set_title('层次聚类树状图 (Ward)', fontsize=14, fontweight='bold')
        ax.set_xlabel('样本')
        ax.set_ylabel('距离')
        plt.tight_layout()
        save_figure(fig, '层次聚类树状图')
        
        hc = AgglomerativeClustering(n_clusters=n_clusters, linkage='ward')
        labels = hc.fit_predict(self.data_scaled)
        
        silhouette = silhouette_score(self.data_scaled, labels)
        print(f"层次聚类完成，轮廓系数: {silhouette:.4f}")
        
        self.results['hierarchical'] = {
            'labels': labels,
            'silhouette': silhouette
        }
        
        return labels
    
    def dbscan_clustering(self):
        """DBSCAN聚类"""
        print_section("4. DBSCAN聚类")
        
        best_score = -1
        best_params = {'eps': 0.5, 'min_samples': 5}
        best_labels = None
        
        for eps in np.arange(0.3, 2.0, 0.3):
            for min_samples in range(3, 8):
                dbscan = DBSCAN(eps=eps, min_samples=min_samples)
                labels = dbscan.fit_predict(self.data_scaled)
                
                n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
                if n_clusters >= 2:
                    mask = labels != -1
                    if mask.sum() > n_clusters:
                        score = silhouette_score(self.data_scaled[mask], labels[mask])
                        if score > best_score:
                            best_score = score
                            best_params = {'eps': eps, 'min_samples': min_samples}
                            best_labels = labels
        
        if best_labels is None:
            best_labels = np.zeros(len(self.data_scaled), dtype=int)
            best_score = 0
        
        n_clusters = len(set(best_labels)) - (1 if -1 in best_labels else 0)
        print(f"DBSCAN聚类完成: {n_clusters}个簇，轮廓系数: {best_score:.4f}")
        
        self.results['dbscan'] = {
            'labels': best_labels,
            'silhouette': best_score,
            'params': best_params
        }
        
        return best_labels
    
    def gmm_clustering(self, n_clusters=None):
        """GMM聚类"""
        print_section("5. GMM聚类")
        
        if n_clusters is None:
            n_clusters = getattr(self, 'optimal_k', 3)
        
        gmm = GaussianMixture(n_components=n_clusters, random_state=RANDOM_STATE)
        gmm.fit(self.data_scaled)
        labels = gmm.predict(self.data_scaled)
        
        silhouette = silhouette_score(self.data_scaled, labels)
        print(f"GMM聚类完成，轮廓系数: {silhouette:.4f}")
        
        self.results['gmm'] = {
            'labels': labels,
            'silhouette': silhouette
        }
        
        return labels
    
    def spectral_clustering(self, n_clusters=None):
        """谱聚类"""
        print_section("6. 谱聚类")
        
        if n_clusters is None:
            n_clusters = getattr(self, 'optimal_k', 3)
        
        spectral = SpectralClustering(n_clusters=n_clusters, random_state=RANDOM_STATE,
                                      affinity='rbf', assign_labels='kmeans')
        labels = spectral.fit_predict(self.data_scaled)
        
        silhouette = silhouette_score(self.data_scaled, labels)
        print(f"谱聚类完成，轮廓系数: {silhouette:.4f}")
        
        self.results['spectral'] = {
            'labels': labels,
            'silhouette': silhouette
        }
        
        return labels
    
    def compare_clustering_results(self):
        """对比聚类结果"""
        print_section("7. 聚类结果对比")
        
        comparison = []
        for method, result in self.results.items():
            if 'labels' in result:
                labels = result['labels']
                n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
                comparison.append({
                    '方法': method,
                    '聚类数': n_clusters,
                    '轮廓系数': round(result.get('silhouette', 0), 4)
                })
        
        comparison_df = pd.DataFrame(comparison)
        save_table(comparison_df, '聚类方法对比')
        print(comparison_df)
        
        # 可视化
        self._visualize_clustering_results()
        
        return comparison_df
    
    def _visualize_clustering_results(self):
        """可视化聚类结果"""
        pca = PCA(n_components=2)
        data_2d = pca.fit_transform(self.data_scaled)
        
        methods = ['kmeans', 'hierarchical', 'gmm', 'spectral']
        available = [m for m in methods if m in self.results]
        
        n_plots = len(available)
        if n_plots == 0:
            return
        
        cols = min(2, n_plots)
        rows = (n_plots + 1) // 2
        
        fig, axes = plt.subplots(rows, cols, figsize=(7*cols, 6*rows))
        if n_plots == 1:
            axes = [axes]
        else:
            axes = axes.flatten()
        
        for idx, method in enumerate(available):
            labels = self.results[method]['labels']
            scatter = axes[idx].scatter(data_2d[:, 0], data_2d[:, 1], 
                                       c=labels, cmap='Set1', alpha=0.7, s=60)
            axes[idx].set_title(f'{method.upper()}聚类结果', fontsize=12, fontweight='bold')
            axes[idx].set_xlabel('PC1')
            axes[idx].set_ylabel('PC2')
        
        plt.suptitle('聚类结果可视化对比', fontsize=14, fontweight='bold')
        plt.tight_layout()
        save_figure(fig, '聚类结果可视化对比')
    
    def dynamic_clustering(self):
        """动态聚类演化"""
        print_section("8. 动态聚类演化")
        
        n_clusters = getattr(self, 'optimal_k', 3)
        evolution_data = []
        
        for year in YEARS:
            year_data = self.df[self.df['年份'] == year][self.numeric_cols].dropna()
            if len(year_data) > n_clusters:
                year_scaled = self.scaler.fit_transform(year_data)
                kmeans = KMeans(n_clusters=n_clusters, random_state=RANDOM_STATE, n_init=10)
                labels = kmeans.fit_predict(year_scaled)
                
                year_df = self.df[self.df['年份'] == year].iloc[:len(labels)]
                for i, (_, row) in enumerate(year_df.iterrows()):
                    evolution_data.append({
                        '年份': year,
                        '城市': row['城市'],
                        '聚类': labels[i]
                    })
        
        evolution_df = pd.DataFrame(evolution_data)
        save_table(evolution_df, '聚类演化表')
        
        # 热力图
        if len(evolution_df) > 0:
            pivot = evolution_df.pivot(index='城市', columns='年份', values='聚类')
            
            fig, ax = plt.subplots(figsize=(10, 8))
            sns.heatmap(pivot, annot=True, fmt='d', cmap='Set1', ax=ax, linewidths=0.5)
            ax.set_title('城市聚类类别演化', fontsize=14, fontweight='bold')
            plt.tight_layout()
            save_figure(fig, '聚类演化热力图')
        
        return evolution_df
    
    def discriminant_analysis(self):
        """判别分析"""
        print_section("9. 判别分析")
        
        if 'kmeans' not in self.results:
            self.kmeans_clustering()
        
        labels = self.results['kmeans']['labels']
        X = self.data_scaled
        y = labels
        
        models = {
            'LDA': LinearDiscriminantAnalysis(),
            'Logistic': LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
            'RandomForest': RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE)
        }
        
        kfold = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
        
        results = []
        for name, model in models.items():
            scores = cross_val_score(model, X, y, cv=kfold, scoring='accuracy')
            results.append({
                '模型': name,
                '平均准确率': round(scores.mean(), 4),
                '标准差': round(scores.std(), 4)
            })
            print(f"{name}: 准确率 = {scores.mean():.4f} ± {scores.std():.4f}")
        
        results_df = pd.DataFrame(results)
        save_table(results_df, '判别分析结果')
        
        return results_df
    
    def run_all(self):
        """执行完整的聚类分析"""
        print_section("开始聚类与分类分析")
        
        self.determine_optimal_clusters()
        self.kmeans_clustering()
        self.hierarchical_clustering()
        self.dbscan_clustering()
        self.gmm_clustering()
        self.spectral_clustering()
        self.compare_clustering_results()
        self.dynamic_clustering()
        self.discriminant_analysis()
        
        print_section("聚类与分类分析完成")
        
        return self.results


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DATA_DIR / 'merged_data.csv')
    clustering = ClusteringAnalysis(df)
    results = clustering.run_all()