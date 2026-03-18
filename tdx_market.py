"""
OpenClaw 通达信行情数据获取模块

使用 pytdx 库实现通达信行情数据的获取与处理
支持指数、板块、个股、盘口、历史数据的查询
"""

import sys
import os

# 设置环境变量，禁用 pytdx 的警告
os.environ['PYTHONWARNINGS'] = 'ignore'

# 在导入 pytdx 之前重定向 stdout 和 stderr
class OutputFilter:
    """过滤输出中的特定警告信息"""
    def __init__(self, stream):
        self._stream = stream
        self._skip_messages = [
            "'bool' object does not support the context manager protocol",
            "Tushare 内置的 pytdx 版本和最新的 pytdx 版本不同",
            "pip uninstall pytdx",
            "pip install pytdx",
            "以解决此问题"
        ]
    
    def write(self, message):
        # 检查是否是需要过滤的警告
        skip = any(skip_msg in message for skip_msg in self._skip_messages)
        if not skip:
            self._stream.write(message)
    
    def flush(self):
        if hasattr(self._stream, 'flush'):
            self._stream.flush()

# 临时重定向输出
_old_stdout = sys.stdout
_old_stderr = sys.stderr
sys.stdout = OutputFilter(_old_stdout)
sys.stderr = OutputFilter(_old_stderr)

try:
    # 导入 pytdx（警告会被过滤）
    from pytdx.hq import TdxHq_API
    from pytdx.params import TDXParams
    from pytdx.util.best_ip import select_best_ip
except Exception as e:
    # 恢复输出
    sys.stdout = _old_stdout
    sys.stderr = _old_stderr
    raise
finally:
    # 恢复标准输出
    sys.stdout = _old_stdout
    sys.stderr = _old_stderr

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import time
from collections import OrderedDict
import warnings

# 抑制 Python warnings
warnings.filterwarnings("ignore")


class TdxMarketData:
    """通达信行情数据获取类"""
    
    def __init__(self, ip: str = None, port: int = 7709, timeout: int = 30, auto_select: bool = True):
        """
        初始化通达信行情数据获取器
        
        Args:
            ip: 行情服务器 IP 地址（如果为 None 且 auto_select=True，则自动选择最快 IP）
            port: 行情服务器端口
            timeout: 连接超时时间（秒）
            auto_select: 是否自动选择最快的服务器（默认 True）
        """
        self.timeout = timeout
        self.cache = OrderedDict()
        self.cache_max_size = 1000
        self.cache_ttl = 60
        
        # 自动选择最快 IP
        if auto_select or ip is None:
            try:
                import warnings
                from io import StringIO
                
                # 临时重定向输出以过滤警告
                _old_stdout = sys.stdout
                _old_stderr = sys.stderr
                sys.stdout = OutputFilter(_old_stdout)
                sys.stderr = OutputFilter(_old_stderr)
                
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    print("正在选择最快的行情服务器...")
                    best_ip_info = select_best_ip()
                    self.ip = best_ip_info['ip']
                    self.port = best_ip_info['port']
                    print(f"已选择最快服务器：{self.ip}:{self.port}")
                
                # 恢复输出
                sys.stdout = _old_stdout
                sys.stderr = _old_stderr
            except Exception as e:
                print(f"自动选择 IP 失败：{e}，使用默认服务器")
                self.ip = ip if ip else "119.147.212.81"
                self.port = port
        else:
            self.ip = ip
            self.port = port
            
        self.api = None
        self.connected = False
        
    def connect(self) -> bool:
        """
        连接到行情服务器
        
        Returns:
            bool: 连接是否成功
        """
        try:
            self.api = TdxHq_API()
            if self.api.connect(self.ip, self.port):
                self.api.setup()
                self.connected = True
                return True
            return False
        except Exception as e:
            print(f"连接失败：{e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        if self.api and self.connected:
            self.api.disconnect()
            self.connected = False
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.disconnect()
    
    def _get_from_cache(self, key: str) -> Optional[Any]:
        """
        从缓存获取数据
        
        Args:
            key: 缓存键
            
        Returns:
            缓存的数据，如果不存在或已过期则返回 None
        """
        if key in self.cache:
            data, timestamp = self.cache[key]
            if time.time() - timestamp < self.cache_ttl:
                self.cache.move_to_end(key)
                return data
            else:
                del self.cache[key]
        return None
    
    def _set_cache(self, key: str, data: Any):
        """
        设置缓存
        
        Args:
            key: 缓存键
            data: 要缓存的数据
        """
        if len(self.cache) >= self.cache_max_size:
            self.cache.popitem(last=False)
        self.cache[key] = (data, time.time())
    
    def get_index_quotes(self, market: int = 1, code: str = "000001") -> Dict:
        """
        获取指数行情数据
        
        Args:
            market: 市场代码 (1=上海，0=深圳)
            code: 指数代码 (默认：000001=上证指数)
            
        Returns:
            dict: 指数行情数据
        """
        cache_key = f"index_{market}_{code}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
            
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            result = self.api.get_security_quotes([(market, code)])
            if result and len(result) > 0:
                data = self._parse_quote(result[0])
                data['type'] = 'index'
                data['market'] = market
                data['code'] = code
                data['timestamp'] = datetime.now().isoformat()
                self._set_cache(cache_key, data)
                return data
            return {}
        except Exception as e:
            raise Exception(f"获取指数行情失败：{e}")
    
    def get_sector_quotes(self, sector_type: str = "hy") -> List[Dict]:
        """
        获取板块行情数据
        
        Args:
            sector_type: 板块类型 (hy=行业，dq=地区，gn=概念)
            
        Returns:
            list: 板块行情数据列表
        """
        cache_key = f"sector_{sector_type}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
            
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            if sector_type == "hy":
                result = self.api.get_block_info("block.dat", 0, 100)
            elif sector_type == "gn":
                result = self.api.get_block_info("block_gn.dat", 0, 100)
            else:
                result = []
            
            sectors = []
            for item in result:
                try:
                    sector_data = {
                        'name': item.get('blockname', ''),
                        'code': item.get('blockcode', ''),
                        'type': sector_type
                    }
                    sectors.append(sector_data)
                except:
                    continue
            
            self._set_cache(cache_key, sectors)
            return sectors
        except Exception as e:
            raise Exception(f"获取板块行情失败：{e}")
    
    def get_stock_quotes(self, market: int, code: str) -> Dict:
        """
        获取个股行情数据
        
        Args:
            market: 市场代码 (1=上海，0=深圳)
            code: 股票代码
            
        Returns:
            dict: 个股行情数据
        """
        cache_key = f"stock_{market}_{code}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
            
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            result = self.api.get_security_quotes([(market, code)])
            if result and len(result) > 0:
                data = self._parse_quote(result[0])
                data['type'] = 'stock'
                data['market'] = market
                data['code'] = code
                data['timestamp'] = datetime.now().isoformat()
                self._set_cache(cache_key, data)
                return data
            return {}
        except Exception as e:
            raise Exception(f"获取个股行情失败：{e}")
    
    def get_order_book(self, market: int, code: str) -> Dict:
        """
        获取实时盘口数据（五档行情）
        
        Args:
            market: 市场代码 (1=上海，0=深圳)
            code: 证券代码
            
        Returns:
            dict: 盘口数据
        """
        cache_key = f"orderbook_{market}_{code}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
            
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            # 使用 get_security_quotes 获取包含五档盘口的数据
            result = self.api.get_security_quotes([(market, code)])
            if result and len(result) > 0:
                quote = result[0]
                data = {
                    'market': market,
                    'code': code,
                    'bids': [],
                    'asks': [],
                    'timestamp': datetime.now().isoformat()
                }
                
                # 提取五档盘口数据
                for i in range(1, 6):
                    bid_price_key = f'bid{i}'
                    bid_vol_key = f'bid_vol{i}'
                    ask_price_key = f'ask{i}'
                    ask_vol_key = f'ask_vol{i}'
                    
                    bid_price = quote.get(bid_price_key, 0)
                    bid_vol = quote.get(bid_vol_key, 0)
                    ask_price = quote.get(ask_price_key, 0)
                    ask_vol = quote.get(ask_vol_key, 0)
                    
                    if bid_price > 0:
                        data['bids'].append({'price': bid_price, 'volume': bid_vol})
                    if ask_price > 0:
                        data['asks'].append({'price': ask_price, 'volume': ask_vol})
                
                self._set_cache(cache_key, data)
                return data
            return {}
        except Exception as e:
            raise Exception(f"获取盘口数据失败：{e}")
    
    def get_history_kline(self, 
                         market: int, 
                         code: str, 
                         category: str = "day",
                         start_date: str = None,
                         end_date: str = None) -> pd.DataFrame:
        """
        获取历史 K 线数据
        
        Args:
            market: 市场代码 (1=上海，0=深圳)
            code: 证券代码
            category: K 线类型 (day=日线，week=周线，month=月线，
                              1min=1 分钟，5min=5 分钟，15min=15 分钟)
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            DataFrame: K 线数据
        """
        cache_key = f"kline_{market}_{code}_{category}_{start_date}_{end_date}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
            
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            category_map = {
                'day': TDXParams.KLINE_TYPE_DAILY,
                'week': TDXParams.KLINE_TYPE_WEEKLY,
                'month': TDXParams.KLINE_TYPE_MONTHLY,
                '1min': TDXParams.KLINE_TYPE_1MIN,
                '5min': TDXParams.KLINE_TYPE_5MIN,
                '15min': TDXParams.KLINE_TYPE_15MIN,
                '30min': TDXParams.KLINE_TYPE_30MIN,
                '60min': TDXParams.KLINE_TYPE_1HOUR
            }
            
            kline_type = category_map.get(category, TDXParams.KLINE_TYPE_DAILY)
            
            result = self.api.get_security_bars(
                category=kline_type,
                market=market,
                code=code,
                start=0,
                count=800
            )
            
            if result:
                df = pd.DataFrame(result)
                df['datetime'] = pd.to_datetime(df['datetime'])
                
                if start_date:
                    df = df[df['datetime'] >= start_date]
                if end_date:
                    df = df[df['datetime'] <= end_date]
                
                df = df.sort_values('datetime')
                df.reset_index(drop=True, inplace=True)
                
                self._set_cache(cache_key, df)
                return df
            return pd.DataFrame()
        except Exception as e:
            raise Exception(f"获取 K 线数据失败：{e}")
    
    def _parse_quote(self, quote: Dict) -> Dict:
        """
        解析行情数据
        
        Args:
            quote: 原始行情数据
            
        Returns:
            dict: 解析后的行情数据
        """
        # 获取基础数据
        price = quote.get('price', 0)
        last_close = quote.get('last_close', 0)
        
        # 计算涨跌幅和涨跌额
        if last_close > 0 and price > 0:
            increase = price - last_close
            increase_percent = (increase / last_close) * 100
        else:
            increase = 0
            increase_percent = 0
        
        return {
            'code': quote.get('code', ''),
            'price': price,
            'open': quote.get('open', 0),
            'high': quote.get('high', 0),
            'low': quote.get('low', 0),
            'close': quote.get('close', 0),
            'volume': quote.get('vol', 0),
            'amount': quote.get('amount', 0),
            'bid1': quote.get('bid1', 0),
            'bid1_vol': quote.get('bid_vol1', 0),
            'ask1': quote.get('ask1', 0),
            'ask1_vol': quote.get('ask_vol1', 0),
            '涨速': quote.get('increase_speed', 0),
            '涨幅': increase_percent,
            '涨跌': increase,
            '昨收': last_close,
            '内盘': quote.get('inside', 0),
            '外盘': quote.get('outside', 0),
        }
    
    def get_all_stocks(self, market: int = 1) -> List[Dict]:
        """
        获取市场所有股票列表
        
        Args:
            market: 市场代码 (1=上海，0=深圳)
            
        Returns:
            list: 股票列表
        """
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            count = self.api.get_security_count(market)
            result = self.api.get_security_list(market, 0, count)
            
            stocks = []
            for item in result:
                stocks.append({
                    'market': market,
                    'code': item.get('code', ''),
                    'name': item.get('name', ''),
                    'pre_close': item.get('pre_close', 0)
                })
            
            return stocks
        except Exception as e:
            raise Exception(f"获取股票列表失败：{e}")
    
    def get_finance_info(self, market: int, code: str) -> Dict:
        """
        获取财务数据
        
        Args:
            market: 市场代码
            code: 证券代码
            
        Returns:
            dict: 财务数据
        """
        if not self.connected:
            raise Exception("未连接到行情服务器")
            
        try:
            result = self.api.get_finance_info(market, code)
            if result:
                return result
            return {}
        except Exception as e:
            raise Exception(f"获取财务数据失败：{e}")


class TdxMarketDataManager:
    """通达信行情数据管理器
    
    支持定时更新和实时查询两种模式
    """
    
    def __init__(self, ip: str = None, port: int = 7709, auto_select: bool = True):
        """
        初始化数据管理器
        
        Args:
            ip: 行情服务器 IP（None 则自动选择）
            port: 行情服务器端口
            auto_select: 是否自动选择最快服务器
        """
        # 只在初始化时选择一次服务器
        if auto_select or ip is None:
            try:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    print("正在选择最快的行情服务器...")
                    best_ip_info = select_best_ip()
                    ip = best_ip_info['ip']
                    port = best_ip_info['port']
                    print(f"已选择最快服务器：{ip}:{port}")
            except Exception as e:
                print(f"自动选择 IP 失败：{e}，使用默认服务器")
                ip = ip if ip else "119.147.212.81"
        
        self.tdx = TdxMarketData(ip, port, auto_select=False)
        self.running = False
        self.update_interval = 5
        self._connected = False
        
    def start_realtime(self, callback=None, interval: int = 5):
        """
        启动实时查询模式
        
        Args:
            callback: 回调函数
            interval: 更新间隔（秒）
        """
        self.running = True
        self.update_interval = interval
        
        if not self.tdx.connected:
            self.tdx.connect()
        
        while self.running:
            try:
                if callback:
                    callback(self.tdx)
                time.sleep(self.update_interval)
            except KeyboardInterrupt:
                self.stop()
            except Exception as e:
                print(f"实时查询异常：{e}")
                time.sleep(self.update_interval)
    
    def stop(self):
        """停止实时查询"""
        self.running = False
        self.tdx.disconnect()
    
    def query(self, query_type: str, **kwargs) -> Any:
        """
        单次查询（保持连接，不重复选择服务器）
        
        Args:
            query_type: 查询类型 (index/stock/orderbook/kline/sector)
            **kwargs: 查询参数
            
        Returns:
            查询结果
        """
        # 只在未连接时才连接，避免重复连接
        if not self._connected:
            self.tdx.connect()
            self._connected = True
            
        try:
            if query_type == 'index':
                return self.tdx.get_index_quotes(
                    kwargs.get('market', 1),
                    kwargs.get('code', '000001')
                )
            elif query_type == 'stock':
                return self.tdx.get_stock_quotes(
                    kwargs.get('market', 1),
                    kwargs.get('code')
                )
            elif query_type == 'orderbook':
                return self.tdx.get_order_book(
                    kwargs.get('market', 1),
                    kwargs.get('code')
                )
            elif query_type == 'kline':
                return self.tdx.get_history_kline(
                    kwargs.get('market', 1),
                    kwargs.get('code'),
                    kwargs.get('category', 'day'),
                    kwargs.get('start_date'),
                    kwargs.get('end_date')
                )
            elif query_type == 'sector':
                return self.tdx.get_sector_quotes(
                    kwargs.get('sector_type', 'hy')
                )
            else:
                raise ValueError(f"未知的查询类型：{query_type}")
        except Exception as e:
            # 连接断开时尝试重连一次
            self._connected = False
            raise e


def format_output(data: Any, format_type: str = "json") -> str:
    """
    格式化输出数据
    
    Args:
        data: 数据
        format_type: 输出格式 (json/table/text)
        
    Returns:
        str: 格式化后的字符串
    """
    import json
    
    if format_type == "json":
        if isinstance(data, pd.DataFrame):
            return data.to_json(orient='records', force_ascii=False, indent=2)
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)
    elif format_type == "table":
        if isinstance(data, pd.DataFrame):
            return data.to_string(index=False)
        elif isinstance(data, dict):
            df = pd.DataFrame([data])
            return df.to_string(index=False)
        return str(data)
    else:
        return str(data)
