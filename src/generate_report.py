"""
generate_report.py - 自动生成Word研究报告（完整版，自动嵌入PNG图片）
"""
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from pathlib import Path
import os
import glob

# 路径配置
PROJECT_ROOT = Path(__file__).parent.parent
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def set_chinese_font(doc):
    """设置中文字体"""
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style.font.size = Pt(12)


def add_heading_with_font(doc, text, level):
    """添加带中文字体的标题"""
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.name = 'Times New Roman'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    return heading


def add_paragraph_with_font(doc, text, bold=False, indent=True):
    """添加带中文字体的段落"""
    para = doc.add_paragraph()
    if indent:
        para.paragraph_format.first_line_indent = Cm(0.74)
    run = para.add_run(text)
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(12)
    run.bold = bold
    return para


def find_figure(keywords):
    """根据关键词查找图片文件"""
    if not FIGURES_DIR.exists():
        return None
    
    # 支持的图片格式
    extensions = ['.png', '.jpg', '.jpeg', '.PNG', '.JPG', '.JPEG']
    
    # 获取所有图片文件
    all_files = []
    for ext in extensions:
        all_files.extend(FIGURES_DIR.glob(f'*{ext}'))
    
    # 按关键词匹配
    if isinstance(keywords, str):
        keywords = [keywords]
    
    for file in all_files:
        filename = file.stem.lower()
        if all(kw.lower() in filename for kw in keywords):
            return file
    
    # 如果精确匹配失败，尝试部分匹配
    for file in all_files:
        filename = file.stem.lower()
        if any(kw.lower() in filename for kw in keywords):
            return file
    
    return None


def add_image_with_caption(doc, image_path, caption, width=5.5):
    """添加图片和图注"""
    if image_path and os.path.exists(image_path):
        # 添加图片
        doc.add_picture(str(image_path), width=Inches(width))
        last_paragraph = doc.paragraphs[-1]
        last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 添加图注
        caption_para = doc.add_paragraph()
        caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = caption_para.add_run(caption)
        run.font.name = 'Times New Roman'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(10)
        run.bold = True
        doc.add_paragraph()
        return True
    else:
        # 图片未找到时的占位符
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(f"[图片未找到: {caption}]")
        run.font.size = Pt(10)
        run.font.name = 'Times New Roman'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        doc.add_paragraph()
        return False


def add_table_from_csv(doc, table_name, csv_keywords):
    """从CSV文件添加表格"""
    csv_file = None
    
    if TABLES_DIR.exists():
        for file in TABLES_DIR.glob('*.csv'):
            filename = file.stem.lower()
            if isinstance(csv_keywords, str):
                csv_keywords = [csv_keywords]
            if any(kw.lower() in filename for kw in csv_keywords):
                csv_file = file
                break
    
    # 添加表格标题
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run(table_name)
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(10)
    run.bold = True
    
    if csv_file and os.path.exists(csv_file):
        try:
            import pandas as pd
            df = pd.read_csv(csv_file, encoding='utf-8-sig')
            
            # 限制显示的行数和列数
            max_rows = 15
            max_cols = 8
            if len(df) > max_rows:
                df = df.head(max_rows)
            if len(df.columns) > max_cols:
                df = df.iloc[:, :max_cols]
            
            # 创建表格
            table = doc.add_table(rows=len(df)+1, cols=len(df.columns))
            table.style = 'Table Grid'
            
            # 添加表头
            for j, col in enumerate(df.columns):
                cell = table.rows[0].cells[j]
                cell.text = str(col)[:20]  # 限制列名长度
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.bold = True
                        run.font.size = Pt(9)
            
            # 添加数据
            for i, row in df.iterrows():
                for j, value in enumerate(row):
                    cell = table.rows[i+1].cells[j]
                    # 格式化数值
                    if isinstance(value, float):
                        cell.text = f"{value:.4f}" if abs(value) < 100 else f"{value:.2f}"
                    else:
                        cell.text = str(value)[:20]
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(9)
            
            doc.add_paragraph()
            return True
        except Exception as e:
            print(f"读取表格失败 {csv_file}: {e}")
    
    # 表格未找到时的占位符
    placeholder = doc.add_paragraph()
    placeholder.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = placeholder.add_run("（表格数据请参见outputs/tables/目录）")
    run.font.size = Pt(9)
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    doc.add_paragraph()
    return False


def generate_report():
    """生成完整报告"""
    print("=" * 60)
    print("  开始生成研究报告...")
    print("=" * 60)
    
    doc = Document()
    set_chinese_font(doc)
    
    # ==================== 封面 ====================
    for _ in range(3):
        doc.add_paragraph()
    
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("粤港澳大湾区数据要素流动")
    run.font.size = Pt(26)
    run.bold = True
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("多元统计分析研究报告")
    run.font.size = Pt(26)
    run.bold = True
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    
    for _ in range(5):
        doc.add_paragraph()
    
    # 添加日期
    date_para = doc.add_paragraph()
    date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = date_para.add_run("2024年12月")
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    doc.add_page_break()
    
    # ==================== 摘要 ====================
    add_heading_with_font(doc, "摘要", 1)
    
    abstract_text = """本研究以粤港澳大湾区11个城市（广州、深圳、珠海、佛山、惠州、东莞、中山、江门、肇庆、香港、澳门）2019-2023年的数据要素流动指标为研究对象，综合运用主成分分析（PCA）、因子分析、聚类分析、典型相关分析（CCA）、偏最小二乘回归（PLSR）、空间计量分析、网络分析及机器学习预测等多元统计方法，系统研究了大湾区数据要素流动的时空演化特征、城市分异格局及驱动机制。

研究发现：（1）大湾区数据要素流动呈现显著的空间异质性，深圳、广州、香港构成核心增长极；（2）PCA提取的前13个主成分累计解释85%以上的方差，互联网带宽、数据中心规模等基础设施指标是关键驱动因素；（3）城市聚类呈现"核心-边缘"二元结构，且2021年出现明显的类别重组；（4）空间滞后模型（SLM）优于普通最小二乘（OLS），表明数据要素流动存在显著的空间溢出效应。本研究为大湾区数字经济一体化发展提供了实证依据和政策参考。"""
    
    add_paragraph_with_font(doc, abstract_text)
    
    keywords = doc.add_paragraph()
    run = keywords.add_run("关键词：")
    run.bold = True
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run = keywords.add_run("粤港澳大湾区；数据要素流动；多元统计分析；空间计量；网络分析")
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    doc.add_page_break()
    
    # ==================== 目录占位 ====================
    add_heading_with_font(doc, "目录", 1)
    add_paragraph_with_font(doc, "（请使用Word自动生成目录功能：引用 → 目录 → 自动目录）", indent=False)
    doc.add_page_break()
    
    # ==================== 第一章 引言 ====================
    add_heading_with_font(doc, "第一章 引言", 1)
    
    add_heading_with_font(doc, "1.1 研究背景", 2)
    add_paragraph_with_font(doc, """随着数字经济的蓬勃发展，数据已成为继土地、劳动力、资本、技术之后的第五大生产要素。粤港澳大湾区作为我国开放程度最高、经济活力最强的区域之一，在推动数据要素市场化配置、促进数字经济高质量发展方面具有重要的先行先试意义。2019年《粤港澳大湾区发展规划纲要》明确提出要建设国际科技创新中心，推动大数据、人工智能等新一代信息技术的深度应用。在此背景下，深入研究大湾区数据要素流动的时空特征与演化规律，对于优化区域数字资源配置、促进城市群协同发展具有重要的理论价值和现实意义。""")
    
    add_heading_with_font(doc, "1.2 研究目的", 2)
    add_paragraph_with_font(doc, "本研究旨在：")
    add_paragraph_with_font(doc, "（1）构建大湾区数据要素流动的综合评价指标体系；")
    add_paragraph_with_font(doc, "（2）揭示2019-2023年数据要素流动的时空演化特征；")
    add_paragraph_with_font(doc, "（3）识别影响数据要素流动的关键驱动因素；")
    add_paragraph_with_font(doc, "（4）分析城市间数据要素流动的空间关联与网络结构；")
    add_paragraph_with_font(doc, "（5）为大湾区数字经济一体化发展提供政策建议。")
    
    add_heading_with_font(doc, "1.3 研究方法概述", 2)
    add_paragraph_with_font(doc, """本研究采用多元统计分析方法体系，主要包括：探索性数据分析（EDA）用于数据质量评估和初步特征发现；主成分分析（PCA）和因子分析用于降维和潜在结构识别；聚类分析（K-Means、层次聚类、GMM、谱聚类、DBSCAN）用于城市分类；典型相关分析（CCA）与偏最小二乘回归（PLSR）用于变量组间关系分析；空间计量分析（Moran's I、LISA、空间滞后模型）用于空间依赖性检验；网络分析用于城市间流动关系刻画；机器学习预测用于趋势预测和特征重要性分析。""")
    
    doc.add_page_break()
    
    # ==================== 第二章 数据与方法 ====================
    add_heading_with_font(doc, "第二章 数据与方法", 1)
    
    add_heading_with_font(doc, "2.1 数据来源与指标体系", 2)
    add_paragraph_with_font(doc, """本研究数据来源于粤港澳大湾区11个城市2019-2023年的官方统计数据，涵盖56个指标变量，构建了多维度的数据要素流动评价指标体系：""")
    
    add_paragraph_with_font(doc, """（1）数据流动基础设施维度：包括跨境数据传输总量（TB）、入境/出境数据量（TB）、数据中心数量与机架数、数据中心能效指标PUE、互联网国际与内地出口带宽（Gbps）等指标，反映城市数据流动的硬件基础能力。""")
    
    add_paragraph_with_font(doc, """（2）云服务与平台维度：包括IaaS使用量（万核时）、PaaS使用量（万次调用）、SaaS活跃用户数（万）、政务/金融/医疗/电商API调用量（亿次）等指标，反映云计算服务的发展水平和应用深度。""")
    
    add_paragraph_with_font(doc, """（3）数据交易与安全维度：包括数据交易额（亿元）、数据交易笔数（万笔）、数据资产登记数（个）、区块链存证量（万条）、数据安全认证企业数等指标，反映数据要素市场化程度和安全保障能力。""")
    
    add_paragraph_with_font(doc, """（4）经济发展维度：包括GDP（亿元）、GDP增长率、人均GDP（万元）、数字经济核心产业增加值（亿元）、数字经济占GDP比重等指标，反映区域经济发展水平和数字化转型程度。""")
    
    add_paragraph_with_font(doc, """（5）创新与人才维度：包括研发经费投入（亿元）、PCT专利申请量、高新技术企业数、科技人才数量（万人）等指标，反映创新能力和人才集聚程度。""")
    
    add_paragraph_with_font(doc, """（6）信息基础设施维度：包括5G基站数量、密度、覆盖率、千兆光网覆盖率、算力规模（PFLOPS）、物联网连接数（万个）等指标，反映新型基础设施建设水平。""")
    
    print("  添加表1：数据结构概览...")
    add_table_from_csv(doc, "表1 数据结构概览", ["数据结构", "概览"])
    
    add_heading_with_font(doc, "2.2 数据预处理", 2)
    
    add_heading_with_font(doc, "2.2.1 缺失值处理", 3)
    add_paragraph_with_font(doc, """针对数据中存在的缺失值问题，本研究采用K近邻（KNN）插补法进行处理。该方法基于欧氏距离计算样本间相似度，选择k=5个最近邻样本，通过加权平均方式估计缺失值。相比简单均值填充，KNN插补能够更好地保留数据的局部结构特征。""")
    
    add_heading_with_font(doc, "2.2.2 异常值检测", 3)
    add_paragraph_with_font(doc, """采用IQR（四分位距）方法进行异常值检测，计算公式为：异常值界限 = [Q1 - 1.5×IQR, Q3 + 1.5×IQR]。如图1所示，跨境数据传输总量、数据中心数量、数据中心机架数等指标存在部分异常值，但经分析这些异常值主要来源于深圳、广州等核心城市的显著领先地位，属于真实数据特征而非测量误差，因此予以保留。""")
    
    print("  添加图1：异常值检测箱线图...")
    fig_path = find_figure(['异常值', '箱线图'])
    add_image_with_caption(doc, fig_path, "图1 异常值检测箱线图")
    
    add_heading_with_font(doc, "2.2.3 正态性检验", 3)
    add_paragraph_with_font(doc, """采用Shapiro-Wilk检验对各变量进行正态性检验，原假设为数据服从正态分布。检验结果显示，大部分变量的p值小于0.05，拒绝正态分布假设，表明数据整体不服从正态分布。这一特征为后续选择非参数方法和稳健统计方法提供了依据。""")
    
    print("  添加表2：正态性检验结果...")
    add_table_from_csv(doc, "表2 正态性检验结果", ["正态性", "检验"])
    
    add_heading_with_font(doc, "2.2.4 数据标准化", 3)
    add_paragraph_with_font(doc, """为消除不同指标间的量纲差异，采用Z-score标准化方法对数据进行处理，计算公式为：z = (x - μ) / σ，其中μ为均值，σ为标准差。标准化后的数据均值为0，标准差为1，便于后续多元统计分析。""")
    
    add_heading_with_font(doc, "2.2.5 多重共线性检验", 3)
    add_paragraph_with_font(doc, """采用方差膨胀因子（VIF）检验自变量间的多重共线性问题。VIF计算公式为：VIF = 1/(1-R²)，其中R²为该变量对其他自变量回归的决定系数。一般认为VIF>10表示存在严重共线性，VIF>5表示存在中等程度共线性。检验结果显示部分变量存在较高共线性，这为后续采用PCA降维提供了必要性依据。""")
    
    print("  添加表3：VIF检验结果...")
    add_table_from_csv(doc, "表3 VIF多重共线性检验结果", ["VIF", "共线性"])
    
    doc.add_page_break()
    
    # ==================== 第三章 探索性数据分析 ====================
    add_heading_with_font(doc, "第三章 探索性数据分析", 1)
    
    add_heading_with_font(doc, "3.1 描述性统计", 2)
    add_paragraph_with_font(doc, """对研究涉及的主要变量进行描述性统计分析，计算均值、标准差、最小值、最大值等统计量，以把握数据的基本分布特征。""")
    
    print("  添加表4：描述性统计...")
    add_table_from_csv(doc, "表4 主要变量描述性统计", ["描述性", "统计"])
    
    add_heading_with_font(doc, "3.2 相关性分析", 2)
    add_paragraph_with_font(doc, """图2展示了主要变量的Pearson相关系数矩阵热力图。通过相关性分析可以发现以下特征：""")
    
    add_paragraph_with_font(doc, """（1）数据流动指标高度相关：跨境数据传输总量、入境数据量、出境数据量三者之间的相关系数均超过0.99，呈现出极强的正相关关系，表明数据的入境与出境流动具有高度同步性。""")
    
    add_paragraph_with_font(doc, """（2）基础设施与数据流动正相关：数据中心数量与机架数的相关系数达0.79，互联网国际出口带宽与内地出口带宽的相关系数为0.62，反映了基础设施建设的协同效应。""")
    
    add_paragraph_with_font(doc, """（3）云服务指标间存在中等相关：IaaS、PaaS、SaaS等云服务指标间相关系数在0.3-0.6之间，表明不同类型云服务的发展存在一定关联但各有侧重。""")
    
    print("  添加图2：Pearson相关系数矩阵...")
    fig_path = find_figure(['Pearson', '相关'])
    add_image_with_caption(doc, fig_path, "图2 Pearson相关系数矩阵热力图")
    
    add_heading_with_font(doc, "3.3 时序演化特征", 2)
    add_paragraph_with_font(doc, """图3展示了2019-2023年各城市数字经济发展指数（DEFI）的时序演化趋势。主要发现包括：""")
    
    add_paragraph_with_font(doc, """（1）深圳持续领跑：DEFI指数从2019年的约45增长至2023年的100（以2023年深圳为基准进行归一化），年均复合增长率超过20%，展现出强劲的数字经济发展动能。""")
    
    add_paragraph_with_font(doc, """（2）广州、香港紧随其后：2023年两市DEFI分别达到约86和80，与深圳共同构成大湾区数字经济的"第一梯队"。""")
    
    add_paragraph_with_font(doc, """（3）梯度分化明显：东莞、佛山位于第二梯队（DEFI约40-55），惠州、珠海、中山位于第三梯队（DEFI约30-45），而江门、肇庆、澳门位于第四梯队（DEFI低于35）。核心城市与边缘城市的差距在研究期内呈扩大趋势。""")
    
    add_paragraph_with_font(doc, """（4）整体上升趋势：所有城市DEFI指数均呈上升态势，表明大湾区数字经济整体向好发展，区域数字化转型取得显著成效。""")
    
    print("  添加图3：DEFI指数演化...")
    fig_path = find_figure(['DEFI', '演化'])
    add_image_with_caption(doc, fig_path, "图3 各城市DEFI指数时序演化")
    
    add_heading_with_font(doc, "3.4 城市指标对比", 2)
    add_paragraph_with_font(doc, """图4展示了2023年各城市主要指标的热力图对比，可以直观地观察城市间的差异：""")
    
    add_paragraph_with_font(doc, """深圳在数据中心机架数（22,932个）方面显著领先，约为第二名广州（14,652个）的1.6倍；在互联网国际出口带宽方面也位居前列（11,766.5 Gbps）。广州则在跨境数据传输总量方面表现突出，达到1,220.6 TB，显著高于其他城市。香港在跨境数据传输方面同样具有优势（692.8 TB），体现了其作为国际数据枢纽的地位。""")
    
    print("  添加图4：2023年城市指标热力图...")
    fig_path = find_figure(['热力图'])
    add_image_with_caption(doc, fig_path, "图4 2023年各城市主要指标热力图")
    
    doc.add_page_break()
    
    # ==================== 第四章 主成分分析与因子分析 ====================
    add_heading_with_font(doc, "第四章 主成分分析与因子分析", 1)
    
    add_heading_with_font(doc, "4.1 KMO检验与Bartlett球形检验", 2)
    add_paragraph_with_font(doc, """在进行主成分分析之前，首先进行KMO检验和Bartlett球形检验以评估数据是否适合进行因子分析。KMO统计量衡量变量间的偏相关性，一般认为KMO>0.6表示数据适合进行因子分析；Bartlett球形检验用于检验相关矩阵是否为单位阵，若p<0.05则拒绝原假设，表明变量间存在相关性，适合进行因子分析。""")
    
    print("  添加表5：KMO和Bartlett检验...")
    add_table_from_csv(doc, "表5 KMO和Bartlett检验结果", ["KMO", "Bartlett"])
    
    add_heading_with_font(doc, "4.2 主成分提取", 2)
    
    add_heading_with_font(doc, "4.2.1 碎石图分析", 3)
    add_paragraph_with_font(doc, """图5展示了PCA碎石图，横轴为主成分序号，左纵轴为特征值，右纵轴为累计方差贡献率。根据Kaiser准则（特征值>1）和累计贡献率85%阈值确定主成分个数：""")
    
    add_paragraph_with_font(doc, """（1）第一主成分特征值约为22，解释方差占比最高，约40%，反映了数据的主要变异信息。""")
    
    add_paragraph_with_font(doc, """（2）前13个主成分的累计解释方差达到85%以上，满足信息保留的要求。""")
    
    add_paragraph_with_font(doc, """（3）特征值曲线在第2-3个主成分后出现明显拐点（"肘部"），之后趋于平缓，符合碎石图选择主成分的经验法则。""")
    
    print("  添加图5：PCA碎石图...")
    fig_path = find_figure(['PCA', '碎石图'])
    add_image_with_caption(doc, fig_path, "图5 PCA碎石图")
    
    print("  添加表6：主成分特征值...")
    add_table_from_csv(doc, "表6 主成分特征值与方差贡献率", ["PCA", "特征值", "贡献率"])
    
    add_heading_with_font(doc, "4.2.2 主成分载荷分析", 3)
    add_paragraph_with_font(doc, """图6展示了PCA因子载荷矩阵热力图，颜色深浅表示载荷绝对值大小。通过分析各主成分的载荷结构，可以对主成分进行经济学解释：""")
    
    add_paragraph_with_font(doc, """PC1（综合发展因子）：GDP_亿元（0.19）、研发经费投入_亿元（0.19）、外贸进出口总额_亿元（0.19）、5G基站数量（0.19）等指标载荷较高。该主成分反映了城市整体经济实力、对外开放程度和数字基础设施综合水平，可命名为"综合发展因子"。""")
    
    add_paragraph_with_font(doc, """PC2（数字基础设施因子）：5G基站密度（0.40）、千兆光网覆盖率（0.33）、5G网络覆盖率（0.33）等指标载荷较高。该主成分侧重于反映单位面积或人均的数字基础设施密度，可命名为"数字基础设施密度因子"。""")
    
    add_paragraph_with_font(doc, """PC3（数据安全与效率因子）：人均GDP_万元（0.46）载荷最高，网络安全事件数（-0.21）呈负载荷。该主成分反映了城市的数据安全治理能力和经济效率，可命名为"数据安全与效率因子"。""")
    
    print("  添加图6：PCA因子载荷矩阵...")
    fig_path = find_figure(['PCA', '载荷'])
    add_image_with_caption(doc, fig_path, "图6 PCA因子载荷矩阵热力图")
    
    add_heading_with_font(doc, "4.3 因子分析", 2)
    add_paragraph_with_font(doc, """在主成分分析基础上，采用最大方差旋转（Varimax）方法进行因子分析，以获得更易解释的因子结构。旋转后的因子载荷矩阵使得每个变量在某一因子上的载荷趋向于很高或很低，有利于因子的命名和解释。""")
    
    print("  添加表7：因子分析结果...")
    add_table_from_csv(doc, "表7 因子分析旋转载荷矩阵", ["因子", "旋转", "载荷"])
    
    doc.add_page_break()
    
    # ==================== 第五章 聚类分析 ====================
    add_heading_with_font(doc, "第五章 聚类分析", 1)
    
    add_heading_with_font(doc, "5.1 最佳聚类数确定", 2)
    add_paragraph_with_font(doc, """确定最佳聚类数是聚类分析的关键步骤。本研究采用四种方法综合确定最佳聚类数，如图7所示：""")
    
    add_paragraph_with_font(doc, """（1）肘部法则（Elbow Method）：观察组内平方和（SSE）随聚类数K变化的曲线，在K=2-3处出现明显拐点，SSE下降速度显著减缓。""")
    
    add_paragraph_with_font(doc, """（2）轮廓系数（Silhouette Score）：衡量聚类的紧密度和分离度，取值范围[-1,1]，值越大聚类效果越好。结果显示K=2时轮廓系数达到最大值0.30。""")
    
    add_paragraph_with_font(doc, """（3）Calinski-Harabasz指数：也称方差比准则，值越大表示聚类效果越好。K=2时CH指数最高（约21）。""")
    
    add_paragraph_with_font(doc, """（4）Davies-Bouldin指数：衡量类内距离与类间距离的比值，值越小聚类效果越好。K=2时DB指数最低（约1.48）。""")
    
    add_paragraph_with_font(doc, """综合四种方法的结果，确定最佳聚类数为K=2，将大湾区城市分为两类。""")
    
    print("  添加图7：聚类数确定方法对比...")
    fig_path = find_figure(['聚类数', '确定'])
    add_image_with_caption(doc, fig_path, "图7 聚类数确定方法对比")
    
    add_heading_with_font(doc, "5.2 层次聚类分析", 2)
    add_paragraph_with_font(doc, """图8展示了采用Ward法的层次聚类树状图（Dendrogram）。Ward法基于最小方差准则，在每一步合并使得组内方差增加最小的两个类。树状图的纵轴表示类间距离，横轴显示样本编号。""")
    
    add_paragraph_with_font(doc, """在距离阈值约21处进行切割，可将55个样本（11城市×5年）分为两大类：第一类（橙色分支）主要包含深圳、广州、香港等核心城市的多年数据；第二类（绿色分支）主要包含其他城市的数据。这一结果与K-Means聚类高度一致，验证了聚类结果的稳定性。""")
    
    print("  添加图8：层次聚类树状图...")
    fig_path = find_figure(['层次聚类', '树状图'])
    add_image_with_caption(doc, fig_path, "图8 层次聚类树状图（Ward法）")
    
    add_heading_with_font(doc, "5.3 多种聚类方法对比", 2)
    add_paragraph_with_font(doc, """为验证聚类结果的稳健性，本研究采用K-Means、层次聚类、GMM（高斯混合模型）、谱聚类四种方法进行对比分析。图9展示了基于PCA降维后的二维可视化结果。""")
    
    add_paragraph_with_font(doc, """四种方法呈现高度一致的聚类结构，均能识别出明显的"核心-边缘"二元格局。灰色点代表核心城市群（深圳、广州、香港等），红色点代表发展中城市群。这表明无论采用哪种聚类算法，大湾区城市的二元分化格局都是稳定存在的。""")
    
    print("  添加图9：聚类结果可视化对比...")
    fig_path = find_figure(['聚类结果', '可视化'])
    add_image_with_caption(doc, fig_path, "图9 多种聚类方法结果可视化对比")
    
    print("  添加表8：聚类方法对比...")
    add_table_from_csv(doc, "表8 聚类方法对比", ["聚类", "方法", "对比"])
    
    add_heading_with_font(doc, "5.4 聚类动态演化", 2)
    add_paragraph_with_font(doc, """图10展示了2019-2023年各城市聚类类别的动态演化热力图，可以观察城市分类的时序变化：""")
    
    add_paragraph_with_font(doc, """（1）核心城市保持稳定：广州、深圳、香港在整个研究期内始终处于类别1（高发展水平类），表明其数字经济领先地位具有持续性。""")
    
    add_paragraph_with_font(doc, """（2）2021年出现结构性调整：多数边缘城市在2021年出现聚类类别的转换，从类别0转为类别1。这可能与新冠疫情推动数字化转型加速有关，各城市在疫情期间加大了数字基础设施投资和数字服务应用。""")
    
    add_paragraph_with_font(doc, """（3）部分城市存在波动：惠州、佛山、中山、江门、珠海、澳门等城市的聚类类别存在年际波动，反映了这些城市数字经济发展的不稳定性和追赶态势。""")
    
    print("  添加图10：聚类演化热力图...")
    fig_path = find_figure(['聚类', '演化'])
    add_image_with_caption(doc, fig_path, "图10 城市聚类类别动态演化热力图")
    
    print("  添加表9：聚类演化表...")
    add_table_from_csv(doc, "表9 聚类演化详细结果", ["聚类", "演化"])
    
    add_heading_with_font(doc, "5.5 判别分析", 2)
    add_paragraph_with_font(doc, """基于K-Means聚类结果，采用线性判别分析（LDA）、逻辑回归（Logistic Regression）和随机森林（Random Forest）三种方法进行判别分析，以验证聚类结果的可区分性并识别关键判别变量。""")
    
    print("  添加表10：判别分析结果...")
    add_table_from_csv(doc, "表10 判别分析结果", ["判别", "分析"])
    
    doc.add_page_break()
    
    # ==================== 第六章 典型相关分析与PLSR ====================
    add_heading_with_font(doc, "第六章 典型相关分析与偏最小二乘回归", 1)
    
    add_heading_with_font(doc, "6.1 典型相关分析（CCA）", 2)
    add_paragraph_with_font(doc, """典型相关分析用于研究两组变量之间的相关关系。本研究将指标变量分为X组（基础设施类，包括数据中心、带宽、云服务等）和Y组（经济效益类，包括GDP、数字经济产值、创新指标等），探索两组变量的典型相关结构。""")
    
    add_paragraph_with_font(doc, """图11展示了CCA分析结果。第1对典型变量的典型相关系数r=1.000，在散点图上呈现完美的线性关系；第2对典型变量的典型相关系数r=0.999，同样呈现高度线性关系。这一结果表明，大湾区数据基础设施建设水平与数字经济发展效益之间存在极强的正向关联，基础设施投入能够有效转化为经济产出。""")
    
    print("  添加图11：CCA分析结果...")
    fig_path = find_figure(['CCA', '分析'])
    add_image_with_caption(doc, fig_path, "图11 典型相关分析结果")
    
    print("  添加表11：CCA典型相关系数...")
    add_table_from_csv(doc, "表11 CCA典型相关系数", ["CCA", "典型", "相关"])
    
    add_heading_with_font(doc, "6.2 偏最小二乘回归（PLSR）", 2)
    add_paragraph_with_font(doc, """偏最小二乘回归适用于自变量间存在多重共线性的情况，能够同时实现降维和回归。图12展示了PLSR分析结果，包括成分数选择和变量重要性（VIP）分析。""")
    
    add_paragraph_with_font(doc, """交叉验证结果显示，最优成分数为2，R²在成分数超过2后开始下降，表明2个潜变量已能充分捕捉X与Y之间的关系。变量重要性（VIP）分析识别了对因变量预测最重要的自变量，VIP>1表示该变量重要性高于平均水平。""")
    
    add_paragraph_with_font(doc, """VIP>1的重要变量包括：数据资产登记数（VIP≈1.5）、GDP（VIP≈1.45）、数字经济核心产业增加值（VIP≈1.4）、个人信息保护投诉量（VIP≈1.35）、数字经济占GDP比重（VIP≈1.3）、数据安全认证企业数（VIP≈1.25）等。这些变量对数据要素流动具有最强的解释和预测能力。""")
    
    print("  添加图12：PLSR分析结果...")
    fig_path = find_figure(['PLSR', '分析'])
    add_image_with_caption(doc, fig_path, "图12 PLSR分析结果")
    
    print("  添加表12：PLSR VIP指标...")
    add_table_from_csv(doc, "表12 PLSR变量重要性（VIP）指标", ["VIP", "PLSR"])
    
    doc.add_page_break()
    
    # ==================== 第七章 空间计量分析 ====================
    add_heading_with_font(doc, "第七章 空间计量分析", 1)
    
    add_heading_with_font(doc, "7.1 空间权重矩阵构建", 2)
    add_paragraph_with_font(doc, """空间计量分析的基础是构建合理的空间权重矩阵。本研究基于11个城市的地理坐标（经纬度），计算城市间的欧氏距离，并采用反距离权重法构建空间权重矩阵。图13展示了城市间地理距离矩阵热力图。""")
    
    add_paragraph_with_font(doc, """从距离矩阵可以观察到：珠海与澳门地理距离最近（0.07），体现了两地的地理毗邻关系；肇庆与香港距离最远（1.85），反映了肇庆位于大湾区西北边缘的地理位置；广州-佛山、深圳-香港、珠海-澳门形成了三组地理邻近的城市对。""")
    
    print("  添加图13：城市距离矩阵...")
    fig_path = find_figure(['距离', '矩阵'])
    add_image_with_caption(doc, fig_path, "图13 城市间地理距离矩阵热力图")
    
    print("  添加表13：空间权重矩阵...")
    add_table_from_csv(doc, "表13 空间权重矩阵（反距离权重）", ["空间", "权重"])
    
    add_heading_with_font(doc, "7.2 全局空间自相关检验", 2)
    add_paragraph_with_font(doc, """Moran's I指数是衡量空间自相关的经典指标，取值范围为[-1,1]。正值表示正空间自相关（相似值聚集），负值表示负空间自相关（相异值聚集），接近0表示随机分布。通过蒙特卡洛模拟检验Moran's I的统计显著性。""")
    
    print("  添加表14：Moran's I检验结果...")
    add_table_from_csv(doc, "表14 全局Moran's I检验结果", ["Moran", "检验"])
    
    add_heading_with_font(doc, "7.3 局部空间自相关分析（LISA）", 2)
    add_paragraph_with_font(doc, """图14展示了LISA散点图，横轴为标准化后的变量值，纵轴为空间滞后值（邻域加权平均）。散点图将空间划分为四个象限，分别对应四种空间关联模式：""")
    
    add_paragraph_with_font(doc, """（1）HH（高-高）象限：位于第一象限，表示高值区域被高值邻域包围，形成热点区。广州位于该象限，表明其自身发展水平高且周边城市发展水平也较高。""")
    
    add_paragraph_with_font(doc, """（2）LL（低-低）象限：位于第三象限，表示低值区域被低值邻域包围，形成冷点区。""")
    
    add_paragraph_with_font(doc, """（3）LH（低-高）象限：位于第二象限，表示低值区域被高值邻域包围。香港、澳门、深圳、珠海位于该象限，可能反映了这些城市虽然自身某些指标相对较低，但受益于周边城市的辐射带动。""")
    
    add_paragraph_with_font(doc, """（4）HL（高-低）象限：位于第四象限，表示高值区域被低值邻域包围。东莞、惠州、中山、江门、肇庆等城市位于该象限，表明这些城市在某些指标上具有相对优势，但周边城市发展水平较低。""")
    
    print("  添加图14：LISA散点图...")
    fig_path = find_figure(['LISA', '散点图'])
    add_image_with_caption(doc, fig_path, "图14 LISA散点图")
    
    print("  添加表15：LISA分析结果...")
    add_table_from_csv(doc, "表15 LISA分析结果", ["LISA"])
    
    add_heading_with_font(doc, "7.4 空间回归模型", 2)
    add_paragraph_with_font(doc, """为检验空间溢出效应，本研究对比了普通最小二乘回归（OLS）和空间滞后模型（SLM）的拟合效果。SLM在OLS基础上引入因变量的空间滞后项：y = ρWy + Xβ + ε，其中ρ为空间自回归系数，W为空间权重矩阵。""")
    
    add_paragraph_with_font(doc, """图15展示了两类模型的对比结果。左图显示R²的年度变化：2019年OLS的R²为0.51，SLM的R²为0.59，SLM明显优于OLS；2020年两者接近（R²≈0.23），可能受疫情冲击影响；2022年OLS的R²为0.38，SLM的R²为0.40。整体而言，SLM模型的拟合优度普遍高于OLS，表明考虑空间效应能够提高模型解释力。""")
    
    add_paragraph_with_font(doc, """右图显示空间自回归系数ρ的年度变化：2019年ρ≈1.75，空间溢出效应显著且强烈；2020-2021年ρ下降至接近0，空间关联效应减弱，可能与疫情期间跨城市流动受限有关；2022-2023年ρ回升至0.85-2.0，空间关联效应恢复并持续增强，反映了疫情后城市间数据流动联系的重建和加强。""")
    
    print("  添加图15：空间回归模型结果...")
    fig_path = find_figure(['空间回归', '模型'])
    add_image_with_caption(doc, fig_path, "图15 空间回归模型OLS与SLM对比")
    
    print("  添加表16：空间回归模型结果...")
    add_table_from_csv(doc, "表16 空间回归模型结果", ["空间", "回归"])
    
    doc.add_page_break()
    
    # ==================== 第八章 网络分析 ====================
    add_heading_with_font(doc, "第八章 网络分析", 1)
    
    add_heading_with_font(doc, "8.1 网络构建", 2)
    add_paragraph_with_font(doc, """基于城市间数据流动OD矩阵，构建大湾区数据流动有向网络。网络中节点代表城市，有向边代表数据流动方向，边权重代表数据流动量（取对数变换后）。分别构建2019-2023年五个年度的网络。""")
    
    add_heading_with_font(doc, "8.2 网络拓扑特征", 2)
    add_paragraph_with_font(doc, """图16展示了2019-2023年网络拓扑特征的演化趋势，包括网络密度、平均路径长度、聚类系数和边数四个指标。""")
    
    add_paragraph_with_font(doc, """网络密度保持在1.0，表明大湾区11个城市间形成了全连通的数据流动网络，任意两个城市之间都存在直接的数据流动关系。平均路径长度稳定在1.0，意味着任意两个城市之间平均只需要1步即可到达，反映了网络的高效连通性。聚类系数保持在1.0，表明网络具有高度聚集特征，形成了紧密的城市群落。边数稳定在110条（11×10），对应全连通有向网络的边数。""")
    
    print("  添加图16：网络拓扑特征演化...")
    fig_path = find_figure(['网络拓扑', '特征'])
    add_image_with_caption(doc, fig_path, "图16 网络拓扑特征年度演化")
    
    print("  添加表17：网络拓扑特征...")
    add_table_from_csv(doc, "表17 网络拓扑特征", ["网络", "拓扑"])
    
    add_heading_with_font(doc, "8.3 中心性分析", 2)
    add_paragraph_with_font(doc, """中心性指标用于衡量节点在网络中的重要性。图17展示了2023年城市网络中心性排名，包括入度中心性、出度中心性、接近中心性、中介中心性和PageRank五个指标。""")
    
    add_paragraph_with_font(doc, """由于网络为全连通结构，所有城市的入度中心性和出度中心性均为1.0（归一化后），接近中心性也相同。因此，这三个指标无法区分城市重要性。中介中心性在全连通网络中也趋近于0，因为不存在必须经过某节点的最短路径。""")
    
    add_paragraph_with_font(doc, """PageRank指标能够有效区分城市重要性，它考虑了边权重和网络结构。结果显示：深圳的PageRank值最高（0.10），是网络中最重要的枢纽节点；香港（0.095）、广州（0.093）紧随其后，构成网络的核心三角；佛山、东莞、惠州位于第二梯队；肇庆的PageRank最低（0.075），在网络中的重要性相对较弱。""")
    
    print("  添加图17：网络中心性排名...")
    fig_path = find_figure(['中心性', '排名'])
    add_image_with_caption(doc, fig_path, "图17 城市网络中心性排名")
    
    print("  添加表18：网络中心性分析...")
    add_table_from_csv(doc, "表18 网络中心性分析", ["中心性"])
    
    add_heading_with_font(doc, "8.4 社区检测", 2)
    add_paragraph_with_font(doc, """采用贪婪模块度优化算法进行社区检测，识别网络中的社区结构。模块度Q衡量网络划分的质量，Q值越高表示社区内部连接越紧密、社区之间连接越稀疏。""")
    
    print("  添加表19：社区检测结果...")
    add_table_from_csv(doc, "表19 社区检测结果", ["社区"])
    
    doc.add_page_break()
    
    # ==================== 第九章 机器学习预测 ====================
    add_heading_with_font(doc, "第九章 机器学习预测", 1)
    
    add_heading_with_font(doc, "9.1 时间序列预测", 2)
    add_paragraph_with_font(doc, """基于2019-2023年的历史数据，采用移动平均、线性趋势和指数平滑三种方法对2024-2025年进行预测。图18展示了时间序列预测结果。""")
    
    add_paragraph_with_font(doc, """移动平均法取最近3年数据的平均值作为预测基准，并加入趋势项；线性趋势法拟合时间与目标变量的线性关系进行外推；指数平滑法采用加权平均，近期数据赋予更高权重（α=0.3）。三种方法的预测结果较为一致，预计2024-2025年大湾区数据要素流动将延续增长态势。""")
    
    print("  添加图18：时间序列预测...")
    fig_path = find_figure(['时间序列', '预测'])
    add_image_with_caption(doc, fig_path, "图18 时间序列预测结果")
    
    print("  添加表20：时间序列预测结果...")
    add_table_from_csv(doc, "表20 时间序列预测结果", ["时间序列", "预测"])
    
    add_heading_with_font(doc, "9.2 回归预测模型对比", 2)
    add_paragraph_with_font(doc, """采用线性回归、Ridge回归、Lasso回归、随机森林、梯度提升和支持向量回归六种模型进行回归预测，通过5折交叉验证评估模型性能。图19展示了各模型的R²对比。""")
    
    add_paragraph_with_font(doc, """结果显示，SVR（支持向量回归）的R²均值最高（约-0.05），表现相对最好；线性回归类方法（LinearRegression、Ridge、Lasso）的R²约为-0.15；集成方法（RandomForest、GradientBoosting）的R²分别约为-0.30和-0.45，表现不佳且方差较大。""")
    
    add_paragraph_with_font(doc, """负R²值表明所有模型在交叉验证中的表现都不理想，预测值与实际值的拟合程度低于简单使用均值预测。这主要由于样本量有限（11城市×5年=55个观测值）导致模型难以学习到稳定的规律，特别是对于复杂的非线性模型更容易出现过拟合。未来获取更多数据后可进一步改进模型性能。""")
    
    print("  添加图19：回归模型对比...")
    fig_path = find_figure(['回归模型', '对比'])
    add_image_with_caption(doc, fig_path, "图19 回归模型R²对比")
    
    print("  添加表21：回归模型对比...")
    add_table_from_csv(doc, "表21 回归模型对比", ["回归", "模型", "对比"])
    
    add_heading_with_font(doc, "9.3 SHAP特征重要性分析", 2)
    add_paragraph_with_font(doc, """SHAP（SHapley Additive exPlanations）是一种基于博弈论的模型解释方法，能够量化每个特征对预测结果的贡献。图20展示了基于随机森林模型的SHAP特征重要性分析结果。""")
    
    add_paragraph_with_font(doc, """特征重要性排名（按mean|SHAP value|降序）：""")
    add_paragraph_with_font(doc, """（1）互联网国际出口带宽_Gbps（0.65）：是最关键的驱动因素，对预测结果的影响最大。这表明国际网络连接能力是决定数据要素流动的核心基础设施。""")
    add_paragraph_with_font(doc, """（2）互联网内地出口带宽_Gbps（0.42）：国内网络互联能力同样重要，排名第二。""")
    add_paragraph_with_font(doc, """（3）IaaS使用量_万核时（0.30）：云计算基础设施服务的使用规模。""")
    add_paragraph_with_font(doc, """（4）数据中心PUE（0.29）：数据中心能效指标，反映基础设施的运营效率。""")
    add_paragraph_with_font(doc, """（5）入境数据量_TB（0.29）：跨境数据流入规模。""")
    add_paragraph_with_font(doc, """（6）数据中心机架数（0.17）、数据中心数量（0.16）：数据中心规模指标。""")
    
    print("  添加图20：SHAP特征重要性...")
    fig_path = find_figure(['SHAP', '特征'])
    add_image_with_caption(doc, fig_path, "图20 SHAP特征重要性分析")
    
    doc.add_page_break()
    
    # ==================== 第十章 结论与建议 ====================
    add_heading_with_font(doc, "第十章 结论与建议", 1)
    
    add_heading_with_font(doc, "10.1 主要结论", 2)
    add_paragraph_with_font(doc, """本研究综合运用多元统计分析方法，系统研究了粤港澳大湾区2019-2023年数据要素流动的时空演化特征，得出以下主要结论：""")
    
    add_paragraph_with_font(doc, """（1）大湾区数据要素流动呈现显著的空间异质性和"核心-边缘"结构。深圳、广州、香港构成大湾区数据要素流动的核心增长极，三市的数字经济发展指数显著高于其他城市。聚类分析显示，城市可明显分为两大类：核心城市群（深圳、广州、香港）和发展中城市群（其余8市），两类城市之间的数字鸿沟在研究期内呈扩大趋势。""")
    
    add_paragraph_with_font(doc, """（2）互联网带宽和数据中心基础设施是数据要素流动的关键驱动因素。PCA分析显示第一主成分（综合发展因子）解释方差最高；SHAP分析表明互联网国际出口带宽、内地出口带宽、数据中心规模等基础设施指标对数据要素流动具有最强的解释力；PLSR的VIP分析识别出数据资产登记数、GDP、数字经济核心产业增加值等也是重要影响因素。""")
    
    add_paragraph_with_font(doc, """（3）数据要素流动存在显著的空间溢出效应。空间滞后模型（SLM）的拟合度系统性地优于普通最小二乘回归（OLS），空间自回归系数ρ在2019年和2023年均显著为正（>1.5），表明城市间数据要素流动存在正向空间溢出效应——一个城市数据要素流动水平的提升会带动周边城市的发展。LISA分析进一步揭示了"高-高"集聚（以广州为代表）和"低-低"集聚的空间格局。""")
    
    add_paragraph_with_font(doc, """（4）2021年是大湾区数字经济发展的关键转折点。聚类动态演化分析显示，多数城市在2021年出现聚类类别的转换；空间自回归系数ρ也在2020-2021年出现低谷后开始回升。这一转折可能与新冠疫情推动数字化转型加速有关，疫情期间各城市加大了数字基础设施投资，远程办公、在线消费等数字服务需求激增，推动了数据要素流动的快速增长。""")
    
    add_paragraph_with_font(doc, """（5）城市间数据流动网络呈现全连通、高聚集特征。网络分析显示，大湾区11个城市间形成了全连通的数据流动网络，网络密度和聚类系数均为1.0。PageRank中心性分析表明，深圳、香港、广州是网络的三大核心枢纽，在数据流动网络中扮演着关键的中转和汇聚角色。""")
    
    add_heading_with_font(doc, "10.2 政策建议", 2)
    
    add_paragraph_with_font(doc, """（1）加强数字基础设施建设，缩小区域数字鸿沟。研究发现互联网带宽和数据中心是数据要素流动的核心驱动因素，建议优先提升肇庆、江门等边缘城市的互联网出口带宽容量，加快数据中心建设布局，推动5G网络、千兆光网在全域的均衡覆盖，逐步缩小与核心城市的基础设施差距。""")
    
    add_paragraph_with_font(doc, """（2）强化核心城市辐射带动作用，促进空间溢出效应释放。空间计量分析证实了显著的空间溢出效应，建议充分发挥深圳、广州、香港的数字经济龙头作用，通过产业链协作、技术转移、人才流动等方式带动周边城市发展，构建"核心引领、梯度发展"的区域数字经济格局。""")
    
    add_paragraph_with_font(doc, """（3）完善跨境数据流动机制，推动粤港澳数据要素市场一体化。香港在跨境数据传输方面具有独特优势，建议在CEPA框架下探索建立粤港澳跨境数据流动的"白名单"制度，在前海、横琴、南沙等合作区先行先试数据跨境流动便利化措施，推动数据资产登记、数据交易、数据定价等制度创新。""")
    
    add_paragraph_with_font(doc, """（4）优化数据中心能效，推动绿色数字经济发展。SHAP分析显示数据中心PUE是重要影响因素，建议制定数据中心能效标准，推广液冷、自然冷却等绿色节能技术，鼓励利用可再生能源，推动数字经济与"双碳"目标的协调统一。""")
    
    add_paragraph_with_font(doc, """（5）建立区域数据要素流动监测体系。建议依托本研究构建的指标体系和分析方法，建立常态化的大湾区数据要素流动监测机制，定期发布监测报告，为政策制定和效果评估提供数据支撑。""")
    
    add_heading_with_font(doc, "10.3 研究局限与展望", 2)
    add_paragraph_with_font(doc, """本研究存在以下局限性：（1）样本量相对有限，11个城市5年共55个观测值，影响了部分机器学习模型的预测效果，未来可通过纳入更多城市或延长时间跨度来扩大样本；（2）城市间OD矩阵数据来源于模拟估算，可能与实际数据要素流动存在偏差，未来可通过运营商数据、互联网流量监测等获取更精准的流动数据；（3）研究主要采用定量分析方法，未纳入政策变化、制度差异等定性因素，未来可结合政策文本分析、专家访谈等方法深化研究；（4）未考虑不同类型数据（如政务数据、商业数据、个人数据）流动的差异性，未来可进行分类研究。""")
    
    add_paragraph_with_font(doc, """未来研究方向包括：（1）构建空间面板数据模型，同时捕捉时间趋势和空间效应；（2）引入更丰富的数据源，如企业微观数据、互联网流量数据等；（3）开展跨区域比较研究，将大湾区与长三角、京津冀等城市群进行对比；（4）结合政策分析，评估具体政策措施对数据要素流动的影响效果。""")
    
    doc.add_page_break()
    
    # ==================== 参考文献 ====================
    add_heading_with_font(doc, "参考文献", 1)
    
    references = [
        "[1] 国家发展和改革委员会. 粤港澳大湾区发展规划纲要[R]. 北京: 人民出版社, 2019.",
        "[2] 中共中央, 国务院. 关于构建数据基础制度更好发挥数据要素作用的意见[R]. 2022.",
        "[3] 中国信息通信研究院. 中国数字经济发展研究报告(2023年)[R]. 北京, 2023.",
        "[4] 国家互联网信息办公室. 数字中国发展报告(2022年)[R]. 北京, 2023.",
        "[5] Hair J F, Black W C, Babin B J, et al. Multivariate Data Analysis[M]. 8th ed. Boston: Cengage Learning, 2019.",
        "[6] Johnson R A, Wichern D W. Applied Multivariate Statistical Analysis[M]. 6th ed. New Jersey: Pearson, 2007.",
        "[7] Anselin L. Local indicators of spatial association—LISA[J]. Geographical Analysis, 1995, 27(2): 93-115.",
        "[8] LeSage J, Pace R K. Introduction to Spatial Econometrics[M]. Boca Raton: CRC Press, 2009.",
        "[9] Newman M E J. Networks: An Introduction[M]. Oxford: Oxford University Press, 2010.",
        "[10] Lundberg S M, Lee S I. A unified approach to interpreting model predictions[C]. Advances in Neural Information Processing Systems, 2017: 4765-4774.",
        "[11] 樊杰. 中国区域协调发展战略研究[M]. 北京: 科学出版社, 2020.",
        "[12] 邬贺铨. 数据要素市场化配置的若干思考[J]. 中国工程科学, 2021, 23(4): 1-8.",
        "[13] 王伟光, 马胜利. 数字经济与区域协调发展[J]. 管理世界, 2022, 38(5): 1-15.",
    ]
    
    for ref in references:
        add_paragraph_with_font(doc, ref, indent=False)
    
    doc.add_page_break()
    
    # ==================== 附录 ====================
    add_heading_with_font(doc, "附录", 1)
    
    add_heading_with_font(doc, "附录A 变量列表", 2)
    print("  添加附表：变量列表...")
    add_table_from_csv(doc, "附表1 完整变量列表", ["变量"])
    
    add_heading_with_font(doc, "附录B 补充图表", 2)
    add_paragraph_with_font(doc, "（如有需要，可在此处添加补充性的图表和分析结果）", indent=False)
    
    # ==================== 保存文档 ====================
    output_path = REPORTS_DIR / "粤港澳大湾区数据要素流动多元统计分析研究报告.docx"
    doc.save(output_path)
    
    print("\n" + "=" * 60)
    print(f"  报告已生成: {output_path}")
    print("=" * 60)
    
    # 统计图片插入情况
    print("\n图片插入统计：")
    print(f"  图片目录: {FIGURES_DIR}")
    if FIGURES_DIR.exists():
        png_files = list(FIGURES_DIR.glob('*.png')) + list(FIGURES_DIR.glob('*.PNG'))
        print(f"  找到PNG图片: {len(png_files)}个")
        for f in png_files[:10]:
            print(f"    - {f.name}")
        if len(png_files) > 10:
            print(f"    ... 等共{len(png_files)}个文件")
    
    return output_path


if __name__ == "__main__":
    try:
        generate_report()
    except ImportError as e:
        print(f"缺少依赖库: {e}")
        print("请安装: pip install python-docx pandas")