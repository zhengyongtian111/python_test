"""
network.py - 网络分析模块
"""
import pandas as pd
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

from config import CITIES, YEARS, PROCESSED_DATA_DIR, OD_MATRIX_FILES, RANDOM_STATE
from utils import save_figure, save_table, print_section


class NetworkAnalysis:
    """网络分析类"""
    
    def __init__(self, df=None):
        """
        初始化网络分析类
        
        Parameters:
        -----------
        df : DataFrame, optional
            主数据框
        """
        self.df = df
        self.cities = CITIES
        self.results = {}
        self.networks = {}
        self.od_matrices = {}
    
    def load_real_od_matrices(self):
        """加载真实OD矩阵"""
        print("加载OD矩阵...")
        
        for year, file_path in OD_MATRIX_FILES.items():
            try:
                # 尝试不同编码
                try:
                    od = pd.read_csv(file_path, index_col=0, encoding='utf-8')
                except:
                    try:
                        od = pd.read_csv(file_path, index_col=0, encoding='gbk')
                    except:
                        od = pd.read_csv(file_path, index_col=0, encoding='utf-8-sig')
                
                self.od_matrices[year] = od
                print(f"  {year}年: {od.shape}")
            except Exception as e:
                print(f"  {year}年加载失败: {e}")
        
        if not self.od_matrices:
            print("OD矩阵加载失败，使用模拟数据")
            self._generate_synthetic_od()
        
        return self.od_matrices
    
    def _generate_synthetic_od(self):
        """生成模拟OD矩阵"""
        n = len(self.cities)
        
        city_weights = {
            '广州': 1.0, '深圳': 1.2, '香港': 0.9, '东莞': 0.7,
            '佛山': 0.6, '惠州': 0.5, '珠海': 0.4, '中山': 0.4,
            '江门': 0.3, '肇庆': 0.3, '澳门': 0.3
        }
        
        for year in YEARS:
            matrix = np.zeros((n, n))
            for i, city_i in enumerate(self.cities):
                for j, city_j in enumerate(self.cities):
                    if i != j:
                        w_i = city_weights.get(city_i, 0.5)
                        w_j = city_weights.get(city_j, 0.5)
                        base = w_i * w_j * 1000
                        growth = 1 + (year - 2019) * 0.15
                        matrix[i, j] = base * growth * (0.8 + 0.4 * np.random.random())
            
            self.od_matrices[year] = pd.DataFrame(matrix, index=self.cities, columns=self.cities)
        
        print("已生成模拟OD矩阵")
    
    def build_networks(self):
        """构建网络"""
        print_section("1. 网络构建")
        
        if not self.od_matrices:
            self.load_real_od_matrices()
        
        for year, od_matrix in self.od_matrices.items():
            G = nx.DiGraph()
            
            # 获取城市列表（从OD矩阵）
            cities = list(od_matrix.index)
            G.add_nodes_from(cities)
            
            for i, city_i in enumerate(cities):
                for j, city_j in enumerate(cities):
                    if i != j:
                        try:
                            weight = od_matrix.iloc[i, j]
                            if pd.notna(weight) and weight > 0:
                                G.add_edge(city_i, city_j, weight=np.log1p(float(weight)))
                        except:
                            pass
            
            self.networks[year] = G
            print(f"{year}年网络: {G.number_of_nodes()}节点, {G.number_of_edges()}边")
        
        return self.networks
    
    def network_topology(self):
        """网络拓扑特征"""
        print_section("2. 网络拓扑特征")
        
        if not self.networks:
            self.build_networks()
        
        results = []
        
        for year, G in self.networks.items():
            if G.number_of_nodes() == 0:
                continue
                
            G_undirected = G.to_undirected()
            
            density = nx.density(G)
            
            # 平均路径长度
            try:
                if nx.is_connected(G_undirected):
                    avg_path = nx.average_shortest_path_length(G_undirected)
                else:
                    largest_cc = max(nx.connected_components(G_undirected), key=len)
                    subgraph = G_undirected.subgraph(largest_cc)
                    if len(subgraph) > 1:
                        avg_path = nx.average_shortest_path_length(subgraph)
                    else:
                        avg_path = 0
            except:
                avg_path = 0
            
            # 聚类系数
            try:
                clustering = nx.average_clustering(G_undirected)
            except:
                clustering = 0
            
            results.append({
                '年份': year,
                '节点数': G.number_of_nodes(),
                '边数': G.number_of_edges(),
                '网络密度': round(density, 4),
                '平均路径长度': round(avg_path, 4),
                '聚类系数': round(clustering, 4)
            })
        
        results_df = pd.DataFrame(results)
        save_table(results_df, '网络拓扑特征')
        print(results_df)
        
        # 可视化
        if len(results_df) > 0:
            fig, axes = plt.subplots(2, 2, figsize=(12, 10))
            
            axes[0, 0].plot(results_df['年份'], results_df['网络密度'], 'o-', linewidth=2)
            axes[0, 0].set_title('网络密度演化', fontsize=12, fontweight='bold')
            axes[0, 0].set_xlabel('年份')
            axes[0, 0].grid(True, alpha=0.3)
            
            axes[0, 1].plot(results_df['年份'], results_df['平均路径长度'], 'o-', linewidth=2)
            axes[0, 1].set_title('平均路径长度演化', fontsize=12, fontweight='bold')
            axes[0, 1].set_xlabel('年份')
            axes[0, 1].grid(True, alpha=0.3)
            
            axes[1, 0].plot(results_df['年份'], results_df['聚类系数'], 'o-', linewidth=2)
            axes[1, 0].set_title('聚类系数演化', fontsize=12, fontweight='bold')
            axes[1, 0].set_xlabel('年份')
            axes[1, 0].grid(True, alpha=0.3)
            
            axes[1, 1].plot(results_df['年份'], results_df['边数'], 'o-', linewidth=2)
            axes[1, 1].set_title('边数演化', fontsize=12, fontweight='bold')
            axes[1, 1].set_xlabel('年份')
            axes[1, 1].grid(True, alpha=0.3)
            
            plt.suptitle('网络拓扑特征演化', fontsize=14, fontweight='bold')
            plt.tight_layout()
            save_figure(fig, '网络拓扑特征演化')
        
        self.results['topology'] = results_df
        return results_df
    
    def centrality_analysis(self):
        """中心性分析"""
        print_section("3. 中心性分析")
        
        if not self.networks:
            self.build_networks()
        
        # 使用最新年份网络
        if not self.networks:
            print("无可用网络，跳过中心性分析")
            return None
        
        latest_year = max(self.networks.keys())
        G = self.networks[latest_year]
        
        if G.number_of_nodes() == 0:
            print("网络为空，跳过中心性分析")
            return None
        
        G_undirected = G.to_undirected()
        
        # 计算各种中心性
        in_degree = nx.in_degree_centrality(G)
        out_degree = nx.out_degree_centrality(G)
        
        try:
            closeness = nx.closeness_centrality(G_undirected)
        except:
            closeness = {n: 0 for n in G.nodes()}
        
        try:
            betweenness = nx.betweenness_centrality(G)
        except:
            betweenness = {n: 0 for n in G.nodes()}
        
        try:
            pagerank = nx.pagerank(G)
        except:
            pagerank = {n: 1/G.number_of_nodes() for n in G.nodes()}
        
        results = []
        for city in G.nodes():
            results.append({
                '城市': city,
                '入度中心性': round(in_degree.get(city, 0), 4),
                '出度中心性': round(out_degree.get(city, 0), 4),
                '接近中心性': round(closeness.get(city, 0), 4),
                '中介中心性': round(betweenness.get(city, 0), 4),
                'PageRank': round(pagerank.get(city, 0), 4)
            })
        
        results_df = pd.DataFrame(results)
        save_table(results_df, '网络中心性分析')
        print(results_df)
        
        # 可视化
        if len(results_df) > 0:
            fig, axes = plt.subplots(2, 3, figsize=(16, 10))
            axes = axes.flatten()
            
            metrics = ['入度中心性', '出度中心性', '接近中心性', '中介中心性', 'PageRank']
            for idx, metric in enumerate(metrics):
                sorted_df = results_df.sort_values(metric, ascending=True)
                axes[idx].barh(sorted_df['城市'], sorted_df[metric])
                axes[idx].set_title(metric, fontsize=11, fontweight='bold')
            
            axes[5].axis('off')
            
            plt.suptitle('城市网络中心性排名', fontsize=14, fontweight='bold')
            plt.tight_layout()
            save_figure(fig, '网络中心性排名')
        
        self.results['centrality'] = results_df
        return results_df
    
    def community_detection(self):
        """社区检测"""
        print_section("4. 社区检测")
        
        if not self.networks:
            print("无可用网络，跳过社区检测")
            return None, 0
        
        latest_year = max(self.networks.keys())
        G = self.networks[latest_year]
        
        if G.number_of_nodes() == 0:
            print("网络为空，跳过社区检测")
            return None, 0
        
        G_undirected = G.to_undirected()
        
        # Greedy modularity
        try:
            from networkx.algorithms import community as nx_comm
            communities = list(nx_comm.greedy_modularity_communities(G_undirected))
            
            partition = {}
            for idx, comm in enumerate(communities):
                for node in comm:
                    partition[node] = idx
            
            modularity = nx_comm.modularity(G_undirected, communities)
            
            print(f"模块度Q: {modularity:.4f}")
            print(f"社区数量: {len(communities)}")
            
            for idx, comm in enumerate(communities):
                print(f"  社区{idx}: {list(comm)}")
            
            # 保存结果
            comm_df = pd.DataFrame([
                {'城市': city, '社区': comm_id}
                for city, comm_id in partition.items()
            ])
            save_table(comm_df, '社区检测结果')
            
            self.results['community'] = {
                'partition': partition,
                'modularity': modularity
            }
            
            return partition, modularity
            
        except Exception as e:
            print(f"社区检测失败: {e}")
            return None, 0
    
    def visualize_network(self):
        """网络可视化"""
        print_section("5. 网络可视化")
        
        if not self.networks:
            print("无可用网络，跳过可视化")
            return
        
        latest_year = max(self.networks.keys())
        G = self.networks[latest_year]
        
        if G.number_of_nodes() == 0:
            print("网络为空，跳过可视化")
            return
        
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))
        
        # 布局
        try:
            pos = nx.spring_layout(G, k=2, iterations=50, seed=RANDOM_STATE)
        except:
            pos = nx.circular_layout(G)
        
        # 节点大小基于PageRank
        try:
            pagerank = nx.pagerank(G)
            node_sizes = [pagerank[node] * 5000 for node in G.nodes()]
        except:
            node_sizes = [300] * G.number_of_nodes()
        
        # 边宽度
        edge_weights = []
        for u, v in G.edges():
            w = G[u][v].get('weight', 1)
            edge_weights.append(w)
        
        if edge_weights:
            max_weight = max(edge_weights)
            edge_widths = [w / max_weight * 3 for w in edge_weights]
        else:
            edge_widths = [1] * G.number_of_edges()
        
        # 力导向布局
        nx.draw_networkx_nodes(G, pos, ax=axes[0], node_size=node_sizes, 
                               node_color='steelblue', alpha=0.7)
        nx.draw_networkx_edges(G, pos, ax=axes[0], width=edge_widths,
                               alpha=0.5, edge_color='gray', arrows=True, arrowsize=10)
        nx.draw_networkx_labels(G, pos, ax=axes[0], font_size=9)
        axes[0].set_title(f'{latest_year}年网络（力导向布局）', fontsize=12, fontweight='bold')
        axes[0].axis('off')
        
        # 环形布局
        pos_circular = nx.circular_layout(G)
        nx.draw_networkx_nodes(G, pos_circular, ax=axes[1], node_size=node_sizes,
                               node_color='coral', alpha=0.7)
        nx.draw_networkx_edges(G, pos_circular, ax=axes[1], width=edge_widths,
                               alpha=0.5, edge_color='gray', arrows=True, arrowsize=10)
        nx.draw_networkx_labels(G, pos_circular, ax=axes[1], font_size=9)
        axes[1].set_title(f'{latest_year}年网络（环形布局）', fontsize=12, fontweight='bold')
        axes[1].axis('off')
        
        plt.tight_layout()
        save_figure(fig, '网络可视化')
        
        print("网络可视化完成")
    
    def run_all(self, data_file=None):
        """执行完整分析"""
        print_section("开始网络分析")
        
        # 加载OD矩阵
        self.load_real_od_matrices()
        
        # 构建网络
        self.build_networks()
        
        # 网络拓扑
        self.network_topology()
        
        # 中心性分析
        self.centrality_analysis()
        
        # 社区检测
        self.community_detection()
        
        # 可视化
        self.visualize_network()
        
        print_section("网络分析完成")
        
        return self.results


if __name__ == "__main__":
    network = NetworkAnalysis()
    results = network.run_all()