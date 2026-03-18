from tdx_market import TdxMarketData
from stock_list import get_all_stocks_from_tdx
from datetime import datetime
import time
import sys

def select_and_analyze(stock_codes=None):
    """选股+分析一体化脚本"""
    
    print("=" * 80)
    print("                    尾盘突击选股（全市场版）")
    print("=" * 80)
    
    tdx = TdxMarketData()
    tdx.connect()
    
    print("\n【选股条件】")
    print("1. 涨幅 3%-5%")
    print("2. 量比>1（成交额计算）")
    print("3. 成交额>5亿")
    print("4. 股价接近240日最高价（90%以上）")
    print("5. 5日均线>10日均线，股价>5日均线")
    print("6. 非ST、非停牌")
    
    stock_name_map = {}
    all_stocks_raw = get_all_stocks_from_tdx()
    for s in all_stocks_raw:
        stock_name_map[s['code']] = s['name']
    
    if stock_codes:
        print(f"\n【指定分析股票】: {', '.join(stock_codes)}")
        all_stocks = []
        for code in stock_codes:
            code = code.strip().zfill(6)
            if code.startswith('60') or code.startswith('68'):
                market = 1
            else:
                market = 0
            name = stock_name_map.get(code, code)
            all_stocks.append({'code': code, 'market': market, 'name': name})
    else:
        print("\n正在获取全市场股票列表...")
        all_stocks = all_stocks_raw
        print(f"全市场总计：{len(all_stocks)} 只非ST股票，开始筛选...")
    
    selected_stocks = []
    total = len(all_stocks)
    count = 0
    
    for stock_info in all_stocks:
        count += 1
        if not stock_codes and count % 500 == 0:
            print(f"已扫描 {count}/{total} 只股票...")
        
        try:
            code = stock_info['code']
            market = stock_info['market']
            name = stock_info.get('name', code)
            
            if code.startswith('688'):
                continue
            
            quotes = tdx.api.get_security_quotes([(market, code)])
            if not quotes:
                continue
            
            quote = quotes[0]
            
            current_price = quote.get('price', 0)
            last_close = quote.get('last_close', 0)
            if current_price == 0 or last_close == 0:
                continue
            
            change_percent = (current_price - last_close) / last_close * 100
            if change_percent < 3 or change_percent > 5:
                continue
            
            kline = tdx.get_history_kline(market=market, code=code, category='day')
            if kline.empty or len(kline) < 240:
                continue
            
            amount = quote.get('amount', 0) / 100000000
            ma_amount_5 = kline['amount'].rolling(window=5).mean().iloc[-1] / 100000000
            volume_ratio = amount / ma_amount_5 if ma_amount_5 > 0 else 0
            
            if volume_ratio <= 1 or amount <= 5:
                continue
            
            ma5 = kline['close'].rolling(window=5).mean().iloc[-1]
            ma10 = kline['close'].rolling(window=10).mean().iloc[-1]
            ma20 = kline['close'].rolling(window=20).mean().iloc[-1]
            
            if ma5 <= ma10 or current_price <= ma5:
                continue
            
            high_240 = kline['high'].rolling(window=240).max().iloc[-1]
            price_ratio = current_price / high_240
            
            if price_ratio < 0.90:
                continue
            
            ma5_yesterday = kline['close'].rolling(window=5).mean().iloc[-2]
            ma10_yesterday = kline['close'].rolling(window=10).mean().iloc[-2]
            ma20_yesterday = kline['close'].rolling(window=20).mean().iloc[-2]
            yesterday_close = kline['close'].iloc[-2]
            
            through_ma5 = last_close < ma5_yesterday and current_price > ma5
            through_ma10 = last_close < ma10_yesterday and current_price > ma10
            through_ma20 = last_close < ma20_yesterday and current_price > ma20
            
            one_line_through = through_ma5 and through_ma10 and through_ma20
            
            was_below = yesterday_close < ma5_yesterday and yesterday_close < ma10_yesterday
            rising_start = was_below and current_price > ma5
            
            high = quote.get('high', 0)
            low = quote.get('low', 0)
            amplitude = (high - low) / last_close * 100 if last_close > 0 else 0
            
            selected_stocks.append({
                'code': code,
                'name': name,
                'price': current_price,
                'change': change_percent,
                'amplitude': amplitude,
                'volume_ratio': volume_ratio,
                'amount': amount,
                'ma5': ma5,
                'ma10': ma10,
                'ma20': ma20,
                'high_240': high_240,
                'price_ratio': price_ratio,
                'through_ma5': through_ma5,
                'through_ma10': through_ma10,
                'through_ma20': through_ma20,
                'one_line_through': one_line_through,
                'rising_start': rising_start,
            })
            
        except Exception as e:
            continue
        
        if count % 1000 == 0:
            time.sleep(0.3)
    
    tdx.disconnect()
    
    scored = []
    for s in selected_stocks:
        score = 0
        
        if s['rising_start']:
            score += 25
        elif s['one_line_through']:
            score += 20
        elif s['through_ma5'] and s['through_ma10']:
            score += 15
        elif s['through_ma5']:
            score += 10
        
        score += min(s['amplitude'], 8) * 2
        score += s['volume_ratio'] * 3
        
        if s['amount'] > 10:
            score += 3
        elif s['amount'] > 5:
            score += 1
        
        score += s['price_ratio'] * 5
        
        if s['ma5'] > s['ma10'] > s['ma20']:
            score += 5
        if s['price'] > s['ma5']:
            score += 3
        
        scored.append({**s, 'score': score})
    
    scored.sort(key=lambda x: -x['score'])
    
    print("\n" + "=" * 80)
    print(f"【筛选结果】共选出 {len(scored)} 只符合条件的股票")
    print("=" * 80)
    
    if scored:
        print("\n【选股结果】")
        print("-" * 100)
        print(f"{'排名':<4} {'代码':<8} {'名称':<10} {'现价':<8} {'涨幅':<8} {'量比':<6} {'起涨点':<10} {'评分':<6}")
        print("-" * 100)
        
        for i, s in enumerate(scored, 1):
            rising_str = "✓起涨点" if s['rising_start'] else ""
            print(f"{i:<4} {s['code']:<8} {s['name']:<10} {s['price']:<8.2f} "
                  f"{s['change']:+.2f}% {s['volume_ratio']:<6.2f} {rising_str:<10} {s['score']:.1f}")
        
        print("\n【起涨点股票】（昨天在均线下方，今天刚突破上来）")
        rising = [s for s in scored if s['rising_start']]
        if rising:
            for s in rising:
                print(f"  ★ {s['code']} {s['name']} - 涨幅{s['change']:+.2f}%")
        else:
            print("  今日无典型起涨点信号")
        
        print("\n【其他强势股】")
        for s in scored[:5]:
            signal = []
            if s['amplitude'] > 5:
                signal.append("振幅大")
            if s['volume_ratio'] > 1.5:
                signal.append("量比高")
            if s['through_ma5'] and s['through_ma10']:
                signal.append("两线突破")
            elif s['through_ma5']:
                signal.append("上穿MA5")
            if s['ma5'] > s['ma10'] > s['ma20']:
                signal.append("多头")
            
            print(f"  {s['code']} {s['name']}: {', '.join(signal) if signal else '一般'}")
    else:
        print("\n未找到符合条件的股票")
    
    print(f"\n分析时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    return scored

if __name__ == "__main__":
    codes = None
    if len(sys.argv) > 1:
        codes = sys.argv[1].split(',')
    
    select_and_analyze(codes)
