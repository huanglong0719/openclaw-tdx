import os

DEFAULT_TDX_PATH = r"D:\通达信金融终端(开心果整合版)V2025"

def get_tdx_path():
    """获取通达信安装路径，优先使用环境变量"""
    return os.environ.get('TONGDAXIN_PATH', DEFAULT_TDX_PATH)

def get_all_stocks_from_tdx():
    """从通达信本地文件获取全市场 A 股列表"""
    tdx_path = get_tdx_path()
    filepath = os.path.join(tdx_path, "T0002", "hq_cache", "infoharbor_ex.code")
    
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"通达信文件不存在: {filepath}")
    
    all_stocks = []
    
    with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
        lines = f.readlines()
    
    for line in lines:
        parts = line.strip().split('|')
        if len(parts) >= 2:
            code = parts[0].strip()
            name = parts[1].strip()
            
            if code.startswith(('00', '30', '60', '68')):
                if 'ST' not in name and '*ST' not in name:
                    if code.startswith('68'):
                        market = 1
                    elif code.startswith('60'):
                        market = 1
                    else:
                        market = 0
                    all_stocks.append({'market': market, 'code': code, 'name': name})
    
    return all_stocks

if __name__ == "__main__":
    stocks = get_all_stocks_from_tdx()
    print(f"获取到 {len(stocks)} 只 A 股（非 ST）")
    
    sz = [s for s in stocks if s['market'] == 0]
    sh = [s for s in stocks if s['market'] == 1]
    print(f"深圳市场：{len(sz)} 只")
    print(f"上海市场：{len(sh)} 只")
