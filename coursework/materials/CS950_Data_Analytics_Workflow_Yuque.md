# CS950 Foundations of Computational Data Analytics — 数据分析完整流程与全课程复习

课程：CS950 Foundations of Computational Data Analytics

范围：Topic 1–13

用途：将十三讲的知识按照实际数据分析工作的顺序串联起来，形成考前速记版、详细操作版和不同分析任务的流程模板。

说明：本讲义依据上一份课程综合总结重新排版，并非原课件中的逐页翻译。数据泄漏防范、部分 Python 实践方法、回归指标及工作流细节属于【补充理解】。交互式图表改为静态表格和流程图，方便语雀导入。

## Part 1 — 简洁版：完整数据分析流程

### 1. 一张图记住整个流程

```text
01 Problem Definition               明确分析问题
              ↓
02 Data Collection & Sampling       数据收集与采样
              ↓
03 Data Understanding              理解数据类型和结构
              ↓
04 Data Cleaning & Integration      基础清洗与整合
              ↓
05 Exploratory Data Analysis        初步探索性分析
              ↓
06 Data Partitioning                划分数据集（预测任务）
              ↓
07 Data Transformation              数据转换与特征处理
              ↓
08 Data Analysis                    正式分析或建模
              ↓
09 Evaluation & Optimisation        评价与优化
              ↓
10 Interpretation & Presentation    解释与展示结果
              ↓
11 Deployment & Monitoring          部署与持续监测（按需）
```

对于预测任务，应尽早保留独立测试集。Step 4 的基础格式检查可以先做，但需要从数据估计参数的插补、异常值处理规则、标准化、特征选择、PCA 等应在划分后，仅用训练数据拟合。影响模型选择的 EDA 也应在训练数据上进行。上述流程不是只能向前执行的固定流水线。

### 2. 简洁流程对照表

| 阶段 | 英文名称 | 主要工作 | 对应 Topic |
| --- | --- | --- | --- |
| 1 | Problem Definition | 明确研究目的、总体、目标变量和评价标准 | 1 |
| 2 | Data Collection & Sampling | 收集数据、随机或分层采样、减少采样偏差 | 7 |
| 3 | Data Understanding | 判断数值/类别属性、数据模态、记录结构 | 2 |
| 4 | Data Cleaning & Integration | 缺失值、噪声、异常值、重复记录、数据整合 | 3 |
| 5 | Exploratory Data Analysis | 描述性统计、分布、可视化、初步规律 | 4、5 |
| 6 | Data Partitioning | 训练集、验证集、测试集、交叉验证 | 8 |
| 7 | Feature Processing | 归一化、标准化、特征构造、选择、PCA | 3、10、11、13 |
| 8 | Data Analysis | 相关性、互信息、偏相关、关联规则、聚类、预测 | 9、10、13 |
| 9 | Evaluation & Optimisation | 性能指标、类别不平衡、模型选择 | 6、8 |
| 10 | Interpretation & Presentation | 解释结果、可视化、说明局限 | 4、7、10、13 |
| 11 | Deployment & Monitoring | 大规模处理、应用、概念漂移监测 | 8、12 |

### 3. 一句话记忆

```text
明确问题 → 收集数据 → 理解数据 → 清洗数据 → 探索数据
→ 划分数据（按需）→ 转换特征 → 分析/建模 → 评价优化
→ 解释展示 → 部署监测（按需）
```

### 4. 五个核心问题

| 核心问题 | 知识体系 |
| --- | --- |
| 数据是否可靠？ | Sampling、Bias、Missing Data、Cleaning |
| 数据有什么特点？ | Data Types、EDA、Statistics、Visualisation |
| 数据有什么规律？ | Pattern Discovery、Correlation、Mutual Information、Partial Correlation |
| 怎样利用数据预测？ | Partitioning、Feature Selection、PCA、Model Training |
| 结果是否可靠、有用？ | Performance Metrics、Class Imbalance、Generalisation、Scalability |

## Part 2 — 数据准备：明确问题、采样与理解数据

### Step 1. Problem Definition — 明确分析目标（Topic 1）

原课件 Topic 4 对整体流程的概括：

> Understand your data, preprocess the data, perform the analysis, evaluate/understand the results, and present the results.

即理解数据、预处理数据、进行分析、评价并理解结果、展示结果。

首先问：我究竟希望通过数据回答什么问题？

【补充理解】可以按照以下四类目的组织分析：

| 类型 | 回答的问题 | 例子 |
| --- | --- | --- |
| Descriptive Analysis | 发生了什么？ | 学生的平均成绩是多少？ |
| Diagnostic Analysis | 哪些因素可能解释现象？ | 为什么部分学生成绩较差？ |
| Predictive Analysis | 未来可能发生什么？ | 预测学生能否通过考试 |
| Prescriptive Analysis | 应采取什么行动？ | 如何分配教学资源？ |

需要明确 Population（研究总体）、Data Object（数据对象）、Features（特征）、Target Variable（目标变量）、Evaluation Criteria（评价标准）。并非所有问题都有预测目标变量。

**核心思想** ：先明确问题，再选择分析方法，而不是先选择算法再寻找问题。

### Step 2. Data Collection & Sampling — 数据收集与采样（Topic 7）

#### 总体与样本

| 概念 | 含义 |
| --- | --- |
| Population | 希望研究的全部对象 |
| Sample | 实际收集到的部分对象 |
| Sample Size | 样本数量 |
| Sampling Bias | 样本不能代表总体所产生的系统性偏差 |

例如，研究整个华威大学学生的学习情况，却只调查计算机学院的研究生，那么即使收集数千份问卷，也不一定能够代表整个学校。

#### 采样方法

| 方法 | 原理 | 适用情况 |
| --- | --- | --- |
| Random Sampling | 从总体随机抽取样本 | 有合适的抽样框时 |
| Stratified Sampling | 先分层，再在各层内抽样 | 总体含有多个重要群体 |
| Post-stratification | 收集数据后按已知总体构成加权 | 样本构成与总体构成不同 |

#### Sampling Bias — 常见偏差

| 偏差 | 含义 |
| --- | --- |
| Self-selection Bias | 特定人群更愿意主动参加调查 |
| Survivorship Bias | 只研究成功者而忽略失败者 |
| Non-response Bias | 未回应者与回应者存在系统性差异 |
| Berkson's Fallacy | 样本筛选机制引入虚假关联 |

问卷设计也需要注意措辞是否清晰、中立，是否提供合理的其他选项。

#### Post-stratification Weight — 后分层权重

$$
w_g=\frac{P_{\mathrm{population},g}}{P_{\mathrm{sample},g}}
$$

**公式目的** ：让样本中代表不足的群体获得更大权重，代表过多的群体获得更小权重。

| 符号 | 英文名称 | 意义 |
| --- | --- | --- |
| `g` | Group Index | 群体编号 |
| `w_g` | Group Weight | 群体的权重 |
| `P_population,g` | Population Proportion | 群体在总体中的比例 |
| `P_sample,g` | Sample Proportion | 群体在样本中的比例 |

对每个样本 i，赋予它所属群体的权重 `w_i`，然后计算加权平均：

$$
\bar{x}_w=\frac{\sum_{i=1}^{n}w_ix_i}{\sum_{i=1}^{n}w_i}
$$

| 符号 | 意义 |
| --- | --- |
| `n` | 样本总数 |
| `x_i` | 第 i 个样本的观测值 |
| `w_i` | 第 i 个样本所属群体的权重 |
| `sum(w_i)` | 权重总和 |
| `x_bar_w` | 加权平均值 |

分子是各数据值乘权重后求和，分母用于将权重归一化。加权只能在一定假设下缓解已知的构成偏差；无法直接补偿完全没有被采样的群体，也不能自动消除组内偏差。

**核心思想** ：代表性与样本数量同样重要。

### Step 3. Data Understanding — 理解数据（Topic 2）

#### Attribute Types — 属性类型

```text
Attribute Types
├── Numerical 数值型
│   ├── Discrete 离散型：人数、次数
│   └── Continuous 连续型：身高、温度
└── Categorical 类别型
    ├── Nominal 名义型：国籍、专业
    └── Ordinal 有序型：等级、满意度
```

判断数据类型决定后续使用什么数学运算、图表和模型。例如工资可以计算平均值，但国籍不能计算平均值；满意度具有顺序，但等级之间不一定具有相等的间距。

#### Data Modalities — 数据模态

| 模态 | 含义 | 示例 |
| --- | --- | --- |
| Tabular Data | 表格数据 | CSV、Excel、SQL |
| Transactional Data | 交易数据 | 超市购物篮 |
| Time Series | 时间序列 | 每日股票价格、温度 |
| Spatial Data | 空间数据 | 地图、地理位置 |
| Text Data | 文本数据 | 新闻、评论 |
| Image Data | 图像数据 | 医学影像 |
| Graph Data | 图结构数据 | 社交网络 |

#### 【补充理解】Pandas 初步检查

| 方法 | 作用 |
| --- | --- |
| `df.head()` | 查看数据样例 |
| `df.shape` | 查看样本数量与属性数量 |
| `df.info()` | 查看类型与非空数量 |
| `df.describe()` | 查看数值统计信息 |
| `df.isna().sum()` | 检查缺失值数量 |
| `df.nunique()` | 查看各属性不同取值数量 |
| `df.duplicated().sum()` | 检查重复记录 |
| `df['label'].value_counts()` | 查看类别分布（假设标签列名为 label） |

## Part 3 — 数据清洗与探索性分析

### Step 4. Data Cleaning & Integration — 数据清洗与整合（Topic 3）

原课件强调：

> Low quality data leads to low quality analysis!

数据质量差，分析结果也难以信任。

#### Missing Data — 缺失值机制

| 机制 | 英文全称 | 含义 | 示例 |
| --- | --- | --- | --- |
| MCAR | Missing Completely at Random | 缺失与观测及未观测数据值无关 | 文件随机损坏 |
| MAR | Missing at Random | 给定已观测变量后，缺失不再依赖未观测值 | 缺失概率与已记录年龄有关 |
| MNAR | Missing Not at Random | 给定已观测变量后，缺失仍依赖未观测值 | 工资低的人不愿报告工资 |

不要看到缺失值就直接填充，先考虑为什么缺失，以及缺失是否是真正的信息缺失。

例如，没有驾驶执照的人不填写驾驶执照号码，是 Not Applicable，不应人为生成一个号码。

#### Missing Data — 处理方法

| 方法 | 原理 | 主要问题 |
| --- | --- | --- |
| Listwise Deletion | 删除包含缺失值的样本 | 损失数据，可能引入偏差 |
| Pairwise Deletion | 每次分析使用相关变量完整的样本 | 不同分析的样本可能不同 |
| Mean Imputation | 使用均值填补 | 降低变异程度，可能扭曲相关性 |
| Median Imputation | 使用中位数填补 | 相对不受异常值影响，但仍可能扭曲分布 |
| Class-based Imputation | 使用同类样本的信息填补 | 预测时必须避免使用未知目标标签 |
| Regression Imputation | 使用其他变量预测缺失值 | 依赖模型假设 |
| MICE | Multiple Imputation by Chained Equations | 计算较复杂，需要处理插补不确定性 |

【补充理解】MICE 生成多份插补数据集，分别分析后合并估计，而不是简单生成一份填满的数据。对于预测模型，插补器必须只在训练集或当前训练 Fold 上拟合。

#### Noisy Data — 噪声与平滑

Noise 是测量值中的随机误差或波动。Topic 3 介绍 Binning 和 Regression 等平滑方法。

原课件等频分箱例子：

```text
原始数据：4, 8, 15, 21, 21, 24, 25, 28, 34

Bin 1: 4, 8, 15   → mean = 9
Bin 2: 21, 21, 24 → mean = 22
Bin 3: 25, 28, 34 → mean = 29

平滑结果：9, 9, 9, 22, 22, 22, 29, 29, 29
```

平滑能够减少随机波动，但过度平滑可能删除真实变化和极端事件。

#### Outliers — 异常值

Topic 5 的 IQR 方法可辅助发现潜在异常值。

$$
IQR=Q_3-Q_1
$$

$$
\mathrm{Lower\ Bound}=Q_1-1.5IQR
$$

$$
\mathrm{Upper\ Bound}=Q_3+1.5IQR
$$

**公式目的** ：根据中间 50% 数据的分布宽度，建立识别潜在异常值的参考围栏。

| 符号 | 含义 |
| --- | --- |
| `Q1` | 第一四分位数 |
| `Q3` | 第三四分位数 |
| `IQR` | 四分位距 |
| `1.5` | 常用箱线图规则的倍数 |

```text
异常点      下须       Q1      Median       Q3       上须       异常点
  o          |---------[----------|----------]---------|          o
                       <---------- IQR ------->
```

注意：箱线图的须线一般延伸到围栏内最远的实际观测值，而不是直接延伸到围栏数值。异常值不一定是错误值。欺诈检测中的极端数据可能恰好是最重要的信息。

#### Data Integration — 数据整合

```text
Student Data ───────────┐
Exam Data ──────────────┤
Lecture Attendance ────┼──> Integrated Dataset
Online Learning Activity┘
```

需要解决 Entity Identification Problem：如何判断多个数据源中的记录是不是对应同一个现实对象？

例如统一 student_id、单位、日期格式和类别命名；检查连接键的唯一性、重复记录和错误匹配。

### Step 5. Exploratory Data Analysis — 探索性数据分析（Topic 4、5）

EDA 不是立即训练模型，而是了解数据的主要特征、发现潜在规律、检查异常，为下一步分析选择合适的方法。

#### Central Tendency — 集中趋势

| 指标 | 用途 |
| --- | --- |
| Mean | 数据平均水平 |
| Median | 排序后的中间位置 |
| Mode | 最常出现的值 |
| Weighted Mean | 根据权重计算平均值 |

存在较大极端值时，中位数往往比均值更能代表典型水平。

#### Dispersion — 离散程度

| 指标 | 用途 |
| --- | --- |
| Range | 最大值与最小值之差 |
| Variance | 偏离均值的平方程度 |
| Standard Deviation | 与原始数据单位相同的波动程度 |
| Quantile | 将排序数据划分为若干部分 |
| IQR | 中间 50% 数据的分布宽度 |

样本方差与标准差：

$$
s^2=\frac{\sum_{i=1}^{n}(x_i-\bar{x})^2}{n-1}
$$

$$
s=\sqrt{s^2}
$$

分子是每个样本距离均值的平方之和，n−1 是样本方差的自由度修正，开平方后恢复原始单位。

#### Distribution Shape — 分布形状

| 特征 | 含义 |
| --- | --- |
| Negative Skew | 负偏，左侧长尾 |
| Symmetric | 对称分布 |
| Positive Skew | 正偏，右侧长尾 |
| Kurtosis | 尾部和极端值倾向；常用超额峰度以正态分布为 0 |
| Multimodal | 多峰分布，可能存在多个子群体 |

检查不同群体是否存在分布差异，总体和分组趋势是否一致，例如 Simpson's Paradox（辛普森悖论）。

#### Data Visualisation — 可视化选择

| 图表 | 适用场景 |
| --- | --- |
| Histogram | 连续数值的分布、偏度、峰值 |
| Bar Chart | 类别的数量、比例、统计值 |
| Boxplot | 中位数、四分位距、潜在异常值 |
| Scatter Plot | 两个数值变量的关系、非线性趋势 |
| Line Chart | 时间趋势、周期变化 |
| Heatmap | 相关性矩阵、多变量关系 |

可视化既是分析工具，也是表达工具。不要通过截断坐标轴、误导性比例或不合适的颜色编码夸大结果。

**EDA 是迭代过程** ：发现数据质量问题，就返回数据清洗阶段；预测任务中，影响模型选择的探索应在训练数据上完成，避免反复查看测试集。

## Part 4 — 数据集划分、转换与特征处理

### Step 6. Data Partitioning — 数据集划分（Topic 8）

#### Training / Validation / Testing

| 数据集 | 作用 | 示例比例 | 10,000 条数据示例 |
| --- | --- | --- | --- |
| Training Set | 学习模型参数 | 70% | 7,000 |
| Validation Set | 选择模型、超参数、分类阈值 | 15% | 1,500 |
| Testing Set | 独立评价最终模型 | 15% | 1,500 |

70/15/15 只是例子，不是固定规定。

```text
原始数据（10,000）
├── Train      7,000  → fit model & preprocessing
├── Validation 1,500  → select model / hyperparameters
└── Test       1,500  → final evaluation
```

训练集回答“模型能否学到规律”，验证集回答“应该选哪个模型”，测试集回答“最终模型能否泛化到未知样本”。

#### 数据划分方法

| 方法 | 原理 | 特点 |
| --- | --- | --- |
| Holdout | 直接划分训练集和测试集 | 简单快速 |
| K-Fold Cross Validation | 分成 K 份轮流验证 | 减少单次划分的偶然性 |
| Stratified Cross Validation | 维持各 Fold 类别比例 | 适合类别不平衡 |
| Leave-One-Out | 每次留一个样本验证 | 计算成本高 |
| Bootstrapping | 有放回随机采样 | 可用于评价与不确定性估计 |

#### K-Fold Cross Validation — 五折示例

| Round | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
| --- | --- | --- | --- | --- | --- |
| 1 | Validation | Train | Train | Train | Train |
| 2 | Train | Validation | Train | Train | Train |
| 3 | Train | Train | Validation | Train | Train |
| 4 | Train | Train | Train | Validation | Train |
| 5 | Train | Train | Train | Train | Validation |

$$
\overline{\mathrm{Score}}=\frac{1}{K}\sum_{i=1}^{K}\mathrm{Score}_i
$$

**公式目的** ：将每个验证 Fold 的评价结果取平均，估计模型表现。

| 符号 | 含义 |
| --- | --- |
| `K` | Fold 数量 |
| `i` | 第 i 次验证 |
| `Score_i` | 该次验证的评价分数 |
| `Score_bar` | 平均验证分数 |

原课件典型选择 K=10，此处用 K=5 帮助理解。

【补充理解】在模型选择之后，最好使用独立的测试集进行最终评价。时间序列应考虑按时间顺序划分；同一个人或同一实体的重复记录可能需要 Group Split，避免泄漏。

#### Data Leakage — 数据泄漏（补充理解）

错误流程：

```text
全部数据 → 计算均值、标准差 → 标准化全部数据 → 划分 Train/Test
```

正确流程：

```text
原始数据 → 基础格式清洗、识别重复记录
         → 划分 Train / Validation / Test
         → 只用 Train 拟合预处理参数
         → 用相同参数转换 Validation / Test
```

需要遵守这个规则的操作包括缺失值插补、标准化、归一化、PCA、基于目标的特征选择、SMOTE。交叉验证时，每个训练 Fold 都要独立拟合预处理器，不能先对全部数据 fit 再交叉验证。SMOTE 只作用于训练数据，不应用于验证或测试数据。

### Step 7. Data Transformation & Feature Processing — 特征处理（Topic 3、10、11、13）

#### Data Transformation — 数据转换

| 方法 | 目的 |
| --- | --- |
| Smoothing | 减少噪声 |
| Aggregation | 将详细数据汇总为更高层级数据 |
| Attribute Construction | 构造新属性，如面积=长×宽 |
| Normalisation | 调整数值尺度 |
| Discretisation | 将连续数据转换成离散区间 |
| Concept Hierarchy | 将低层级概念转成高层级概念，如街道→城市 |

【补充理解】类别属性可根据实际含义选择 One-hot Encoding 或合适的 Ordinal Encoding，不应随意将名义属性编码为具有距离含义的数值。

#### Min-Max Normalisation

$$
x'=\frac{x-x_{\min}}{x_{\max}-x_{\min}}
$$

**公式目的** ：按照训练数据的最小值和最大值，将训练数据的数值缩放至 0–1。

| 符号 | 含义 |
| --- | --- |
| `x` | 原始数值 |
| `x_min` | 训练数据最小值 |
| `x_max` | 训练数据最大值 |
| `x_prime` | 转换后的数值 |

先减最小值，使最小值变为 0；再除以范围，使最大值变为 1。新样本超出训练范围时，转换后可能小于 0 或大于 1；常量特征需要单独处理。

#### Z-score Standardisation

$$
z=\frac{x-\mu}{\sigma}
$$

**公式目的** ：将原始数值转换成距离均值多少个标准差，从而统一数值尺度。

| 符号 | 含义 |
| --- | --- |
| `x` | 原始值 |
| `mu` | 训练数据均值 |
| `sigma` | 训练数据标准差 |
| `z` | 标准化结果 |

| 方法 | 转换效果 | 注意事项 |
| --- | --- | --- |
| Min-Max | 训练数据缩放到指定范围 | 对极端值敏感 |
| Z-score | 训练数据中心化并统一标准差尺度 | 不保证固定范围，也可能受极端值影响 |

例子：工资的数值范围远大于年龄。如果直接使用 Euclidean Distance，工资可能主导距离。因此 K-Means、PCA 等方法通常需要考虑标准化。标准化并非所有算法的强制步骤。

#### Feature Selection — 特征选择

从原始变量中选择有价值的属性，而不是构造新的属性。

| 方法 | 作用 |
| --- | --- |
| Variance | 识别变化很小的特征 |
| Pearson Correlation | 识别线性相关和冗余特征 |
| Mutual Information | 识别一般依赖关系，包括非线性依赖 |
| Domain Knowledge | 根据实际问题判断变量是否有意义 |

例如，利用 Mutual Information 判断某个单词是否有助于区分新闻类别。

#### Feature Extraction — 特征提取与 PCA（Topic 11）

PCA 将原始多个属性组合成新的 Principal Components，寻找数据方差较大的方向，并投影到这些方向。

```text
原始高维数据
→ Center / Standardise（中心化，按需标准化）
→ Calculate Covariance Matrix
→ Eigenvalues & Eigenvectors
→ Sort Eigenvalues（从大到小）
→ Select Principal Components
→ Project Data（得到低维表示）
```

$$
\Sigma v=\lambda v
$$

**公式目的** ：寻找协方差结构的主方向，以及数据在该单位方向上的方差。

| 符号 | 含义 |
| --- | --- |
| `Sigma` | 协方差矩阵 |
| `v` | 特征向量，归一化后作为主成分方向 |
| `lambda` | 特征值，等于相应单位方向上的方差 |

$$
EVR_i=\frac{\lambda_i}{\sum_{j=1}^{d}\lambda_j}
$$

**公式目的** ：计算第 i 个主成分解释了总方差的多少比例。

| 符号 | 含义 |
| --- | --- |
| `i` | 当前主成分编号 |
| `lambda_i` | 当前主成分的特征值 |
| `d` | 原始维度数（所有特征值数量） |
| `sum(lambda_j)` | 所有主成分的总方差 |

例如前两个主成分累计解释 95% 方差，可以考虑保留两个主成分。但 95% 方差并不等于 95% 预测准确率。

| 区别 | Feature Selection | Feature Extraction |
| --- | --- | --- |
| 操作 | 选择原始属性 | 构造新的属性 |
| 示例 | Mutual Information | PCA |
| 可解释性 | 通常较高 | 通常较低 |
| 目的 | 移除无关或冗余变量 | 压缩维度或提取结构 |

## Part 5 — 正式数据分析：统计关系、模式发现与预测

### Step 8. Data Analysis — 选择合适的分析路线

```text
Data Analysis
├── Statistical Relationship Analysis
│   ├── Covariance / Pearson
│   ├── Chi-square
│   └── Mutual Information / Partial Correlation
├── Pattern Discovery
│   ├── Frequent Itemsets / Association Rules / Apriori
│   └── Clustering / K-Means
└── Predictive Analysis
    ├── Classification
    └── Regression
```

### 8.1 Statistical Relationship Analysis — 统计关系分析（Topic 10、13）

| 研究问题 | 方法 |
| --- | --- |
| 两个数值变量是否共同变化？ | Covariance |
| 线性关系的方向和强度如何？ | Pearson Correlation |
| 两个类别变量是否有关联？ | Chi-square Test of Independence |
| 是否存在一般依赖关系，包括非线性？ | Mutual Information |
| 控制其他变量的线性影响后是否仍相关？ | Partial Correlation |

#### Covariance & Pearson Correlation

$$
\operatorname{Cov}(X,Y)=\frac{\sum_{i=1}^{n}(x_i-\bar{x})(y_i-\bar{y})}{n-1}
$$

$$
r_{XY}=\frac{\operatorname{Cov}(X,Y)}{s_Xs_Y}
$$

**公式目的** ：协方差衡量共同变化的方向，Pearson 相关系数进一步消除变量尺度的影响，衡量线性关系的方向和强度。

| 符号 | 含义 |
| --- | --- |
| `X, Y` | 两个变量 |
| `x_i, y_i` | 第 i 对观测值 |
| `x_bar, y_bar` | 两个样本均值 |
| `n` | 成对观测数 |
| `s_X, s_Y` | 两个样本标准差 |
| `r_XY` | Pearson 相关系数 |

Pearson 相关系数范围为 −1 到 1（两个变量方差均非零）。0 只表示无线性相关，不代表独立。

#### Mutual Information — 互信息

$$
I(X;Y)=H(Y)-H(Y\mid X)
$$

**公式目的** ：衡量知道 X 之后，Y 的不确定性平均减少了多少。

| 符号 | 英文名称 | 含义 |
| --- | --- | --- |
| `H(Y)` | Entropy | 尚不知道 X 时，Y 的不确定性 |
| `H(Y\|X)` | Conditional Entropy | 知道 X 后，Y 剩余的平均不确定性 |
| `I(X;Y)` | Mutual Information | X 与 Y 共享的信息量 |

对于离散随机变量：

$$
H(Y)=-\sum_y p(y)\log_2 p(y)
$$

$$
I(X;Y)=\sum_{x,y}p(x,y)\log_2\frac{p(x,y)}{p(x)p(y)}
$$

这里 `p(x,y)` 是联合概率，`p(x)` 和 `p(y)` 是边缘概率。若独立，联合概率等于边缘概率乘积，非零概率项的对数为 0，因此互信息为 0。使用以 2 为底的对数时，单位是 bits。

理论互信息非负、对称，不提供正负相关方向。有限样本中的估计值有误差，不能直接将估计值接近 0 等同于已经证明独立。

#### Partial Correlation — 偏相关

$$
r_{XY\cdot Z}=\frac{r_{XY}-r_{XZ}r_{YZ}}{\sqrt{(1-r_{XZ}^2)(1-r_{YZ}^2)}}
$$

**公式目的** ：将 X 和 Y 中能够被 Z 线性解释的部分去除，再计算两个剩余部分之间的相关性。

| 符号 | 意义 |
| --- | --- |
| `X, Y` | 关注的两个变量 |
| `Z` | 控制变量 |
| `r_XY` | X 与 Y 的原始相关系数 |
| `r_XZ` | X 与 Z 的相关系数 |
| `r_YZ` | Y 与 Z 的相关系数 |
| `r_XY.Z` | 控制 Z 后的偏相关系数 |

分子扣除与 Z 共同变化的线性部分；分母是两个标准化变量剩余标准差的乘积，用于将结果转换成相关系数。若任一剩余方差为零，公式不可直接使用。

```text
       Z（可能的共同原因）
      / \
     v   v
     X - Y

分别对 X 和 Y 回归 Z
→ 得到残差 e_X 和 e_Y
→ 计算两组残差的 Pearson Correlation
```

偏相关不能单独证明因果关系。应根据研究设计区别 Confounder（混杂变量）、Mediator（中介变量）以及可能的 Collider（碰撞变量），避免不恰当控制变量。

| 比较 | Pearson | Mutual Information | Partial Correlation |
| --- | --- | --- | --- |
| 主要目的 | 线性关系 | 一般依赖关系 | 控制其他变量后的线性关系 |
| 方向 | 有正负 | 无正负 | 有正负 |
| 范围 | −1 到 1 | 非负 | −1 到 1 |
| 0 的意义 | 无线性相关 | 理论上独立 | 无剩余线性相关，不一定条件独立 |

### 8.2 Pattern Discovery — 模式发现（Topic 9）

#### Association Rule Mining — 关联规则挖掘

以 Market Basket Analysis 为例，寻找 Milk → Bread 等购买规律。

$$
\operatorname{Support}(A\Rightarrow B)=P(A\cap B)
$$

$$
\operatorname{Confidence}(A\Rightarrow B)=\frac{P(A\cap B)}{P(A)}
$$

**公式目的** ：Support 衡量组合出现得多频繁；Confidence 衡量购买 A 的交易中也购买 B 的比例。

| 符号 | 含义 |
| --- | --- |
| `A` | 交易包含前件物品集合的事件 |
| `B` | 交易包含后件物品集合的事件 |
| `P(A)` | 包含 A 的交易比例 |
| `P(A and B)` | 同时包含两者的交易比例 |

课件使用 A 与 B 项集的并集表示同时包含所有物品；这里使用事件的交集表达同一含义，两者并不矛盾。

数值例子：100 笔交易，40 笔买牛奶，20 笔同时买牛奶和面包。

```text
Support = 20/100 = 20%
Confidence = 20/40 = 50%
```

Apriori Algorithm：

```text
Generate Candidate Itemsets
→ Count Support
→ Prune Infrequent Itemsets
→ Generate Larger Itemsets
→ Repeat
→ Generate Association Rules
```

Apriori Property：一个频繁项集的所有非空子集也必须是频繁的；因此不频繁项集的超集可以剪枝。

#### Clustering — 聚类

适用于没有目标标签、希望发现内部群体的分析任务。

K-Means：

```text
指定 K（聚类数量）
→ 初始化 K 个 Centroids
→ 将样本分配给距离最近的 Centroid
→ 重新计算各 Cluster 的均值
→ 重复直到收敛
```

K-Means 尝试减小样本到所属中心的平方距离之和。结果会受尺度、初始化、K 的选择和异常值影响。可以结合实际意义、稳定性以及适用的聚类指标评价，而不是机械使用分类 Accuracy。

### 8.3 Predictive Analysis — 预测分析

| 任务 | 目标 | 例子 |
| --- | --- | --- |
| Classification | 预测类别 | 是否通过考试、是否欺诈 |
| Regression | 预测连续值 | 房价、工资、考试成绩 |

```text
Training Features X + Training Labels Y
→ Train Model
→ Predict Validation Data
→ Compare Performance
→ Adjust Hyperparameters
→ Select Final Model
→ Final Test Evaluation
```

CS950 更侧重完整数据分析工作流及评价；具体模型训练原理可结合 CS920 的课程知识学习。

## Part 6 — 评价与优化：性能指标、类别不平衡、最终测试

### Step 9. Evaluation & Optimisation（Topic 6、8）

#### Confusion Matrix — 混淆矩阵

| Actual / Predicted | Positive | Negative |
| --- | --- | --- |
| Positive | TP（True Positive） | FN（False Negative） |
| Negative | FP（False Positive） | TN（True Negative） |

| 符号 | 大白话解释 |
| --- | --- |
| TP | 真阳性：实际阳性、预测阳性 |
| TN | 真阴性：实际阴性、预测阴性 |
| FP | 假阳性：实际阴性、预测阳性 |
| FN | 假阴性：实际阳性、预测阴性 |

#### Performance Metrics — 性能指标

| 指标 | 公式（可直接记忆） | 回答的问题 |
| --- | --- | --- |
| Accuracy | `(TP+TN)/(TP+TN+FP+FN)` | 总共预测对多少？ |
| Precision | `TP/(TP+FP)` | 预测阳性中多少是真的？ |
| Recall / Sensitivity / TPR | `TP/(TP+FN)` | 实际阳性中找到了多少？ |
| Specificity / TNR | `TN/(TN+FP)` | 实际阴性中正确排除多少？ |
| FPR | `FP/(FP+TN)` | 实际阴性中误报多少？ |
| F1-score | `2PR/(P+R)` | 如何综合 Precision 和 Recall？ |
| ROC-AUC | ROC 曲线下的面积 | 区分正负样本的排序能力如何？ |

这里 `P` 表示 Precision，`R` 表示 Recall。分母为零时要注意指标可能未定义。

$$
F_1=\frac{2\cdot\mathrm{Precision}\cdot\mathrm{Recall}}{\mathrm{Precision}+\mathrm{Recall}}
$$

F1 使用调和平均，如果 Precision 或 Recall 很低，F1 通常也不会高。

【补充理解】回归任务可根据误差成本选择 MAE、MSE、RMSE；这些并不是分类指标。

#### Class Imbalance — 类别不平衡

Topic 6 的经典例子：患病率为 0.1%，总人数为 100,000。如果模型永远预测阴性：

| Actual / Predicted | Positive | Negative |
| --- | --- | --- |
| Positive | 0 | 100 |
| Negative | 0 | 99,900 |

```text
Accuracy = 99,900 / 100,000 = 99.9%
Recall = 0 / 100 = 0%
Precision = 0 / 0 = Undefined
```

准确率很高，但没有发现任何患者。对于这种任务，应根据漏报与误报的实际代价选取更合适的评价指标。

| 处理方法 | 原理 | 所属阶段 |
| --- | --- | --- |
| Oversampling | 增加少数类样本 | 训练数据处理 |
| Undersampling | 减少多数类样本 | 训练数据处理 |
| SMOTE | 在少数类近邻之间生成合成样本 | 训练数据处理 |
| Threshold Moving | 调整分类阈值 | 验证与优化 |
| Ensemble Techniques | 组合多个模型 | 训练与优化 |
| Appropriate Metrics | 选择符合任务目的的指标 | 评价 |

不要用 SMOTE 改造测试集来获得更高分数。测试集应尽量反映希望部署到的目标分布。类别比例改变会影响 Precision 等指标。

#### Final Evaluation — 最终评价流程

```text
Train → Validate → Adjust → Retrain → Finalise Model → Test
```

验证阶段可以反复调整。测试阶段在所有选择完成后进行；若根据测试分数反复调整模型，测试集就不再是独立测试集。

## Part 7 — 结果解释、展示、部署与大规模分析

### Step 10. Interpretation & Presentation（Topic 4、7、10、13）

| 问题 | 需要考虑的内容 |
| --- | --- |
| 发现了什么？ | 趋势、关联、模式 |
| 结果可靠吗？ | 样本质量、采样偏差、评价方法 |
| 结果意味着什么？ | 实际应用价值 |
| 能否解释原因？ | 混杂、中介、因果研究设计 |
| 有哪些局限性？ | 缺失数据、样本不足、模型假设 |
| 能否推广？ | 样本代表性、泛化能力 |

**整门课需要牢记的结论** ：

- Correlation does not imply causation：相关不代表因果。
- Zero Pearson correlation does not imply independence：零 Pearson 相关不代表独立。
- High accuracy does not necessarily mean a good model：高准确率不代表模型有用。
- Large samples do not necessarily mean representative samples：大样本不代表有代表性。
- 控制中介变量不一定正确，具体取决于研究目标。
- PCA 的方差保留比例不是模型准确率。

最终使用合适的图表、统计表格和文字说明展示结论，避免超出数据能够支持的推断。

### Step 11. Deployment & Scalable Data Analysis（Topic 8、12）

如果任务需要处理海量数据或持续运行，才需要进一步考虑系统架构。可扩展性也是贯穿数据收集、清洗和分析各阶段的工程约束，而不是只能在最后考虑的事项。

#### Big Data & Distributed Systems

| 场景 | 可选择的技术 |
| --- | --- |
| 普通表格数据 | Pandas、NumPy |
| 大规模分布式计算 | Apache Spark、PySpark |
| 分布式文件存储 | HDFS |
| 原始多模态数据存储 | Data Lake |
| 结构化分析数据存储 | Data Warehouse |

Big Data 的 5 Vs：Volume（数量）、Velocity（速度）、Variety（多样性）、Veracity（可信度）、Value（价值）。

MapReduce 的基本过程：Input Splitting → Map → Shuffle & Sort → Reduce → Output。

#### ETL vs ELT

```text
ETL: Extract → Transform → Load
     提取数据 → 清洗与转换 → 加载目标系统

ELT: Extract → Load → Transform
     提取数据 → 加载目标系统 → 在目标系统内转换
```

ETL 先转换再加载；ELT 先保存原始数据，再利用目标系统的计算能力完成转换。

#### Batch vs Stream Processing

| 区别 | Batch Processing | Stream Processing |
| --- | --- | --- |
| 方式 | 定期或按数据量批处理 | 持续处理到达的事件 |
| 数据 | 已积累的历史数据 | 不断到达的数据 |
| 实时性 | 相对较低 | 相对较高 |
| 例子 | 每月销售报告 | 实时欺诈检测 |
| 技术 | Scheduler、ETL、MapReduce | Windowing、Watermark、Checkpoint |

Windowing 划分事件的统计范围；Watermark 表示事件时间处理进度并辅助管理迟到事件；Checkpoint 用于故障后恢复状态和进度。

#### Monitoring — 持续监测

Topic 8 提到 Concept Drift，即目标关系或类别相关规律随时间变化。

```text
Collect New Data
→ Monitor Performance
→ Detect Drift
→ Update Dataset
→ Retrain Model
→ Evaluate Again
```

例如过去的消费者购买规律不一定适用于未来。实际数据分析是循环过程。

## Part 8 — 三种分析任务的独立流程模板

### 路线 A：统计分析（Statistical Analysis）

例子：研究复习时间与考试成绩的关系。

```text
明确研究问题
→ 采样与数据收集
→ 数据清洗
→ 描述性统计与 EDA
→ Pearson / Mutual Information / Partial Correlation
→ 解释关联、混杂与局限性
→ 结果可视化
```

通常不需要专门划分训练集和测试集。如果希望确认探索阶段发现的规律，可以使用独立样本验证，并考虑统计不确定性。

### 路线 B：监督学习（Supervised Learning）

例子：预测学生能否通过考试。

```text
明确预测目标与可用特征
→ 数据收集与基础清洗
→ 划分 Train / Validation / Test（保留独立测试集）
→ 在 Train 进行 EDA
→ Train 拟合插补、标准化等转换
→ 特征选择 / PCA / SMOTE（按需，仅训练集拟合或重采样）
→ 训练模型
→ Validation / Cross Validation 评价与优化
→ 确定最终模型
→ Test 最终评价
→ 部署与监测
```

这是最强调泛化与防止数据泄漏的路线。具体预处理顺序应根据算法和数据确定，不能将所有转换和 SMOTE 无条件串联。

### 路线 C：无监督学习与模式发现（Unsupervised Learning / Pattern Discovery）

例子：发现客户群体或商品购买规律。

```text
明确分析目标
→ 数据收集与清洗
→ EDA
→ 数据转换与标准化（按需）
→ Clustering / Apriori / PCA（选择适合的方法）
→ 评价模式的稳定性与实用性
→ 解释与可视化
```

不依赖已知目标标签，评价方式与监督学习不同。如果要检验发现的结构能否推广到新样本，也可以保留独立数据。

### 三种路线的比较

| 问题 | 统计分析 | 监督学习 | 无监督学习 |
| --- | --- | --- | --- |
| 是否必须有预测标签？ | 不一定 | 是 | 否 |
| 是否必须划分训练/测试？ | 通常否 | 需要可靠独立评价 | 按任务而定 |
| 核心目的 | 解释变量关系 | 泛化到新样本并预测 | 发现内部结构 |
| 常见方法 | Pearson、MI、偏相关 | Classification、Regression | K-Means、Apriori、PCA |
| 评价方式 | 关联强度、不确定性、稳健性 | Accuracy、Recall、F1、AUC 等 | 稳定性、模式质量、实际解释 |

## Part 9 — 全课程知识索引与思维导图

### 13 个 Topic 在流程中的位置

| Topic | 原课件主题 | 对应分析阶段 |
| --- | --- | --- |
| 1 | Introduction to Data Analytics | 明确问题与总体流程 |
| 2 | Data Types & Modalities | 理解数据 |
| 3 | Data Preprocessing & Cleaning | 数据清洗、整合、转换 |
| 4 | Data Visualisation | 数据探索与结果展示 |
| 5 | More Exploratory Data Analytics | 描述性统计与数据探索 |
| 6 | Measures of Performance and Class Imbalance | 模型评价与不平衡处理 |
| 7 | Sampling | 数据收集与采样偏差控制 |
| 8 | Data Partitioning | 数据集划分、验证与泛化 |
| 9 | Pattern Discovery | 关联规则与聚类 |
| 10 | Correlation and Covariance | 线性关系与类别关联分析 |
| 11 | Dimensionality Reduction | 特征提取与 PCA |
| 12 | Scalable Data Analysis | 大规模数据处理与系统设计 |
| 13 | Mutual Information and Partial Correlation | 一般依赖、特征选择与偏相关 |

### 考前自检：流程中容易混淆的问题

| 问题 | 答案 |
| --- | --- |
| Sampling 和 Data Partitioning 有什么不同？ | Sampling 从总体选样本；Partitioning 将已有数据划分用于训练和评价。 |
| 清洗应在划分之前还是之后？ | 固定规则的基础清洗可先做；数据驱动的预处理拟合必须在划分之后。 |
| EDA 和 Data Analysis 有何区别？ | EDA 主要探索特征和潜在问题；正式分析针对研究问题作系统分析。两者可重叠。 |
| PCA 与特征选择一样吗？ | 不一样，PCA 构造新的线性组合，特征选择保留部分原始特征。 |
| Pearson 为 0 能证明独立吗？ | 不能；它只反映线性相关。 |
| 偏相关可以证明因果吗？ | 不能，它反映控制其他变量线性影响后的关联。 |
| SMOTE 应作用于哪些数据？ | 训练数据，不是验证或测试数据。 |
| Validation 和 Test 的区别？ | 前者用于选择，后者用于最终独立评价。 |
| 什么时候用 Spark？ | 当规模、处理速度或分布式需求足以抵消工程开销时。 |

### 纯文本思维导图

```text
CS950 Foundations of Computational Data Analytics
│
├── 1. Problem Definition (Topic 1)
│   └── Research Question / Target / Criteria
│
├── 2. Data Collection & Sampling (Topic 7)
│   ├── Population / Sample
│   ├── Sampling Bias
│   ├── Random Sampling / Stratified Sampling
│   └── Post-stratification
│
├── 3. Data Understanding (Topic 2)
│   ├── Numerical / Categorical
│   ├── Discrete / Continuous
│   ├── Nominal / Ordinal
│   └── Data Modalities
│
├── 4. Data Preprocessing (Topic 3)
│   ├── Missing Data
│   │   ├── MCAR / MAR / MNAR
│   │   └── Deletion / Imputation / MICE
│   ├── Noisy Data / Binning
│   ├── Outliers / Duplicates
│   ├── Data Integration
│   └── Data Transformation
│
├── 5. Exploratory Data Analysis (Topics 4, 5)
│   ├── Visualisation / Visual Mapping
│   ├── Mean / Median / Mode
│   ├── Variance / Standard Deviation
│   ├── Skewness / Kurtosis
│   └── Quartiles / IQR
│
├── 6. Data Partitioning (Topic 8)
│   ├── Train / Validation / Test
│   ├── Holdout
│   ├── K-Fold / Stratified Cross Validation
│   ├── Leave-One-Out / Bootstrapping
│   └── Data Leakage Prevention
│
├── 7. Feature Processing (Topics 3, 10, 11, 13)
│   ├── Normalisation / Standardisation
│   ├── Feature Construction
│   ├── Feature Selection (Correlation / MI)
│   └── PCA
│       ├── Covariance Matrix
│       ├── Eigenvalues / Eigenvectors
│       └── Explained Variance
│
├── 8. Data Analysis (Topics 9, 10, 13)
│   ├── Pattern Discovery
│   │   ├── Association Rules / Support / Confidence
│   │   ├── Apriori
│   │   └── Clustering / K-Means
│   ├── Correlation / Covariance / Chi-square
│   ├── Entropy / Conditional Entropy / Mutual Information
│   ├── Partial Correlation
│   └── Predictive Modelling
│       ├── Classification
│       └── Regression
│
├── 9. Evaluation & Optimisation (Topics 6, 8)
│   ├── Confusion Matrix
│   ├── Accuracy / Precision / Recall / Specificity
│   ├── F1-score / ROC / AUC
│   ├── Class Imbalance
│   │   ├── Oversampling / Undersampling / SMOTE
│   │   └── Threshold Moving / Ensemble
│   └── Independent Test / Generalisation
│
├── 10. Interpretation & Presentation
│   ├── Visualisation
│   ├── Sampling Bias
│   ├── Simpson's Paradox
│   ├── Confounder / Mediator
│   └── Correlation vs Causation
│
└── 11. Scalable Data Analysis (Topic 12)
    ├── Big Data / 5 Vs
    ├── Distributed Systems
    ├── Data Lake / Warehouse
    ├── ETL / ELT
    ├── HDFS / MapReduce
    ├── Batch / Stream Processing
    ├── Spark / PySpark
    └── Monitoring / Concept Drift
```

### 最后一句话总结

CS950 不只是介绍数据分析算法，而是教我们如何从原始数据出发，经过可靠的采样、清洗、探索、分析和评价，最终得到能够解释、验证并具有实际应用价值的结果。

