# openclaw-tdx

基于 pytdx 的通达信行情数据获取 OpenClaw 技能

## 功能特性

- 📈 **指数行情** - 获取上证、深证等各大指数实时数据
- 📊 **个股行情** - 获取A股个股实时行情（价格、涨幅、成交量等）
- 📋 **盘口数据** - 五档买卖盘口数据
- 📈 **历史K线** - 日线、周线、月线及分钟K线数据
- 🔍 **全市场选股** - 尾盘突击选股策略筛选
- 📉 **技术分析** - 均线、起涨点、一阳穿多线信号检测

## 安装

```bash
pip install pytdx>=1.71 pandas>=1.3.0
```

## 快速开始

### 选股（指定股票）

```bash
python select_and_analyze.py 600222,002224,300606
```

### 选股（全市场）

```bash
python select_and_analyze.py
```

### 代码调用

```python
from tdx_market import TdxMarketData

with TdxMarketData() as tdx:
    # 获取上证指数
    index = tdx.get_index_quotes(market=1, code="000001")
    print(f"上证指数：{index['price']}")

    # 获取个股行情
    stock = tdx.get_stock_quotes(market=1, code="600519")
    print(f"贵州茅台：{stock['price']}")

    # 获取历史K线
    kline = tdx.get_history_kline(market=1, code="600519", category='day')
    print(f"K线数据：{len(kline)} 条")
```

## 选股策略

### 筛选条件

1. 涨幅 3%-5%
2. 量比 > 1（成交额计算）
3. 成交额 > 5亿
4. 股价接近240日最高价（90%以上）
5. 5日均线 > 10日均线，股价 > 5日均线
6. 非ST、非停牌

### 排序评分

| 信号 | 分数 |
|------|------|
| 起涨点 | +25 |
| 一阳穿多线 | +20 |
| 两线突破 | +15 |
| 上穿MA5 | +10 |
| 振幅 | 0-16 |
| 量比 | 0-6 |
| 成交额 | 0-4 |
| 240日高位 | 0-5 |
| 多头排列 | +5 |
| 股价站上MA5 | +3 |

## 配置

### 通达信路径

可通过环境变量配置通达信本地文件路径：

```powershell
$env:TONGDAXIN_PATH = "D:\通达信金融终端(开心果整合版)V2025"
```

```python
import os
os.environ['TONGDAXIN_PATH'] = r"D:\通达信金融终端(开心果整合版)V2025"
```

### 定时任务（Windows）

创建定时任务，每个交易日14:30自动执行选股：

```powershell
powershell -ExecutionPolicy Bypass -File create_task.ps1
```

## 项目结构

```
openclaw-tdx/
├── SKILL.md              # OpenClaw 技能定义
├── README.md             # 本文档
├── tdx_market.py         # 核心行情模块
├── stock_list.py         # 股票列表获取
├── select_and_analyze.py # 选股分析一体化脚本
├── example.py            # 使用示例
├── create_task.ps1      # 定时任务创建脚本
└── requirements.txt      # 依赖
```

## 环境要求

- Python 3.7+
- pytdx >= 1.71
- pandas >= 1.3.0
- Windows（需要通达信软件用于获取股票列表）

## 许可证

MIT License

## 免责声明

本项目仅供学习交流使用，不构成任何投资建议。股票市场有风险，投资需谨慎。
