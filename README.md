# 粤港澳大湾区数据要素流动多元统计分析

## 项目概述
本项目对粤港澳大湾区11个城市2019-2023年数据要素跨境流动进行量化研究，运用多元统计分析、空间计量经济学、网络科学、机器学习等方法。

## 环境配置

### 方法1：使用conda
```bash
conda env create -f environment.yml
conda activate gba_analysis
```

### 方法2：使用pip
```bash
pip install -r requirements.txt
```

## 项目结构
```
GBA_Data_Flow_Analysis/
├── data/
│   ├── raw/                    # 原始数据
│   └── processed/              # 处理后数据
├── src/                        # 源代码
├── outputs/
│   ├── figures/               # 图表
│   └── tables/                # 表格
├── report/                     # 研究报告
└── README.md
```

## 运行说明

### 完整分析流程
```bash
python src/main.py
```

### 单独运行各模块
```bash
python src/01_data_preprocessing.py    # 数据预处理
python src/02_eda.py                   # 探索性分析
python src/03_pca_factor.py            # PCA与因子分析
python src/04_clustering.py            # 聚类分析
python src/05_cca.py                   # 典型相关分析
python src/06_spatial.py               # 空间计量分析
python src/07_network.py               # 网络分析
python src/08_ml_prediction.py         # 机器学习预测
```

## 数据说明
- 11个城市：广州、深圳、珠海、佛山、惠州、东莞、中山、江门、肇庆、香港、澳门
- 时间跨度：2019-2023年
- 指标维度：数据流动、经济发展、创新能力、信息基础设施

## 作者
[你的姓名]

## 许可证
MIT License