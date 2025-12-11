"""
test_imports.py - 测试各模块是否可以正确导入
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent))

print("开始测试模块导入...\n")

# 测试 config
try:
    from config import CITIES, YEARS, RAW_DATA_FILE
    print("✅ config.py 导入成功")
except Exception as e:
    print(f"❌ config.py 导入失败: {e}")

# 测试 utils
try:
    from utils import save_figure, save_table, print_section
    print("✅ utils.py 导入成功")
except Exception as e:
    print(f"❌ utils.py 导入失败: {e}")

# 测试 data_preprocessing
try:
    from data_preprocessing import DataPreprocessor
    print("✅ data_preprocessing.py 导入成功")
except Exception as e:
    print(f"❌ data_preprocessing.py 导入失败: {e}")

# 测试 eda
try:
    from eda import ExploratoryAnalysis
    print("✅ eda.py 导入成功")
except Exception as e:
    print(f"❌ eda.py 导入失败: {e}")

# 测试 pca_factor
try:
    from pca_factor import PCAFactorAnalysis
    print("✅ pca_factor.py 导入成功")
except Exception as e:
    print(f"❌ pca_factor.py 导入失败: {e}")

# 测试 clustering
try:
    from clustering import ClusteringAnalysis
    print("✅ clustering.py 导入成功")
except Exception as e:
    print(f"❌ clustering.py 导入失败: {e}")

# 测试 cca
try:
    from cca import CanonicalCorrelationAnalysis
    print("✅ cca.py 导入成功")
except Exception as e:
    print(f"❌ cca.py 导入失败: {e}")

# 测试 spatial
try:
    from spatial import SpatialAnalysis
    print("✅ spatial.py 导入成功")
except Exception as e:
    print(f"❌ spatial.py 导入失败: {e}")

# 测试 network
try:
    from network import NetworkAnalysis
    print("✅ network.py 导入成功")
except Exception as e:
    print(f"❌ network.py 导入失败: {e}")

# 测试 ml_prediction
try:
    from ml_prediction import MLPrediction
    print("✅ ml_prediction.py 导入成功")
except Exception as e:
    print(f"❌ ml_prediction.py 导入失败: {e}")

print("\n测试完成!")