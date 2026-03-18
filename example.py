"""
OpenClaw 通达信行情数据获取示例

演示如何使用 tdx_market 模块获取各类行情数据
"""

from tdx_market import TdxMarketData, TdxMarketDataManager, format_output
import pandas as pd


def example_basic_usage():
    """基础使用示例"""
    print("=" * 60)
    print("基础使用示例")
    print("=" * 60)
    
    with TdxMarketData() as tdx:
        # 获取上证指数
        print("\n获取上证指数行情：")
        index_data = tdx.get_index_quotes(market=1, code="000001")
        print(format_output(index_data, "table"))
        
        # 获取深证成指
        print("\n获取深证成指行情：")
        sz_index = tdx.get_index_quotes(market=0, code="399001")
        print(format_output(sz_index, "table"))


def example_stock_quotes():
    """个股行情示例"""
    print("\n" + "=" * 60)
    print("个股行情示例")
    print("=" * 60)
    
    with TdxMarketData() as tdx:
        # 获取贵州茅台行情
        print("\n贵州茅台 (600519) 行情：")
        stock_data = tdx.get_stock_quotes(market=1, code="600519")
        print(format_output(stock_data, "table"))
        
        # 获取平安银行行情
        print("\n平安银行 (000001) 行情：")
        stock_data = tdx.get_stock_quotes(market=0, code="000001")
        print(format_output(stock_data, "table"))


def example_order_book():
    """盘口数据示例"""
    print("\n" + "=" * 60)
    print("盘口数据示例")
    print("=" * 60)
    
    with TdxMarketData() as tdx:
        # 获取贵州茅台五档盘口
        print("\n贵州茅台 (600519) 盘口：")
        orderbook = tdx.get_order_book(market=1, code="600519")
        
        if orderbook:
            print(f"\n代码：{orderbook['code']}")
            print("\n买盘:")
            for i, bid in enumerate(orderbook['bids'], 1):
                print(f"  买{i}: {bid['price']:8.2f}  {bid['volume']:8}")
            
            print("\n卖盘:")
            for i, ask in enumerate(orderbook['asks'], 1):
                print(f"  卖{i}: {ask['price']:8.2f}  {ask['volume']:8}")


def example_kline():
    """K 线数据示例"""
    print("\n" + "=" * 60)
    print("K 线数据示例")
    print("=" * 60)
    
    with TdxMarketData() as tdx:
        # 获取贵州茅台日线数据
        print("\n贵州茅台 (600519) 日线数据（最近 10 条）：")
        kline = tdx.get_history_kline(
            market=1,
            code="600519",
            category="day"
        )
        
        if not kline.empty:
            print(kline.tail(10)[['datetime', 'open', 'high', 'low', 'close', 'vol']])
        
        # 获取 5 分钟 K 线
        print("\n贵州茅台 (600519) 5 分钟 K 线（最近 10 条）：")
        kline_5min = tdx.get_history_kline(
            market=1,
            code="600519",
            category="5min"
        )
        
        if not kline_5min.empty:
            print(kline_5min.tail(10)[['datetime', 'open', 'high', 'low', 'close', 'vol']])


def example_sector():
    """板块数据示例"""
    print("\n" + "=" * 60)
    print("板块数据示例")
    print("=" * 60)
    
    with TdxMarketData() as tdx:
        # 获取行业板块
        print("\n行业板块列表：")
        sectors = tdx.get_sector_quotes(sector_type="hy")
        
        if sectors:
            for i, sector in enumerate(sectors[:10], 1):
                print(f"{i}. {sector['name']} ({sector['code']})")


def example_manager():
    """数据管理器示例"""
    print("\n" + "=" * 60)
    print("数据管理器示例")
    print("=" * 60)
    
    manager = TdxMarketDataManager()
    
    # 单次查询
    print("\n单次查询上证指数：")
    result = manager.query('index', market=1, code="000001")
    print(format_output(result, "table"))
    
    print("\n单次查询贵州茅台：")
    result = manager.query('stock', market=1, code="600519")
    print(format_output(result, "table"))
    
    print("\n单次查询 K 线数据：")
    result = manager.query('kline', market=1, code="600519", category="day")
    if isinstance(result, pd.DataFrame) and not result.empty:
        print(result.tail(5)[['datetime', 'open', 'high', 'low', 'close', 'vol']])


def example_realtime_monitor():
    """实时监控示例"""
    print("\n" + "=" * 60)
    print("实时监控示例（运行 30 秒）")
    print("=" * 60)
    
    def callback(tdx):
        try:
            index = tdx.get_index_quotes(market=1, code="000001")
            if index:
                print(f"\r上证指数：{index['price']:8.2f}  "
                      f"涨幅：{index['涨幅']:6.2f}%  "
                      f"时间：{index['timestamp']}", end="")
        except Exception as e:
            print(f"\n监控异常：{e}")
    
    manager = TdxMarketDataManager()
    
    import threading
    import time
    
    def stop_after_delay():
        time.sleep(30)
        manager.stop()
        print("\n\n监控停止")
    
    thread = threading.Thread(target=stop_after_delay)
    thread.start()
    
    manager.start_realtime(callback=callback, interval=3)
    thread.join()


def main():
    """主函数"""
    print("\nOpenClaw 通达信行情数据获取示例程序")
    print("=" * 60)
    
    try:
        # 运行示例
        example_basic_usage()
        example_stock_quotes()
        example_order_book()
        example_kline()
        example_sector()
        example_manager()
        
        # 询问是否运行实时监控
        choice = input("\n是否运行实时监控示例？(y/n): ")
        if choice.lower() == 'y':
            example_realtime_monitor()
            
    except Exception as e:
        print(f"\n程序运行出错：{e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
