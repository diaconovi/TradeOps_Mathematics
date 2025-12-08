from trade.modules.session import Session
from trade.modules.commons import custom_datetime_serializer
from trade.modules.commons import get_weekday
from trade.modules.trade_maths import TradeMaths
from trade.modules.trade_analizer import TradeAnalizer
from trade.modules.collector import Collector
from trade.modules.trade_maths import ListTypes
from flask import request, Blueprint, current_app
from datetime import datetime, timedelta, time
from operator import itemgetter
import logging
import requests
import json

log = logging.getLogger(__name__)
bp = Blueprint('math', __name__)

# Analize price data in given dates
# analize by week and month not supported yet.
# recieves days with out time 
@bp.route('/math/market', methods=['GET'])
def market():
    if request.is_json:
        data = request.json
        epic = data['epic']
        start__date = data['start_date']
        end__date = data['end_date'] if 'end_date' in data else start__date
        interval = data['interval'] # day, week, month
        traces = True if "traces" in data else False

        #session = Session.get_last_session_keys()
        
        date_format = "%Y-%m-%d"
        try:
            start_datetime = datetime.strptime(start__date, date_format)
            end_datetime = datetime.strptime(end__date, date_format)
        except ValueError as e:
            return {'error': 'invalid date format, should recive YYYY-MM-DD'}

        iterations_days = (end_datetime - start_datetime).days
        list_prices = []

        for day in list(range(iterations_days + 1)):
            day_delta = timedelta(days = day)
            one_day_delta = timedelta(days = 1)
            second_day_delta = timedelta(seconds= 1)
            start = start_datetime + day_delta
            end = start + one_day_delta - second_day_delta
            log.info(f'Analizing date: {start}')
            if start.weekday() < 5:
                prices = TradeMaths.get_db_prices(epic, start, end)
                if len(prices) != 0:
                    results = TradeMaths.stats_prices(prices, traces)
                    results['date'] = start
                    list_prices.append(results)

            else:
                continue
        
        return json.dumps(list_prices, default=custom_datetime_serializer)
    else:
        return 'Not a json body'

@bp.route('/math/top_risers', methods=['GET'])
def top_risers():
    if request.is_json:

        date_format = "%Y-%m-%dT%H:%M:%S"
        date_price = "%Y-%m-%d"

        data = request.json
        start__date = data['start_date']
        end__date = data['end_date']

        start_datetime = datetime.strptime(start__date, date_format)
        end_datetime = datetime.strptime(end__date, date_format)

        if 'price_date' in data:
            price_start_date = data['price_date']['start_date']
            price_end_date = data['price_date']['end_date'] if 'end_date' in data['price_date'] else price_start_date
            price_start_datetime = datetime.strptime(price_start_date, date_price)
            price_end_datetime = datetime.strptime(price_end_date, date_price)
        else:
            price_start_datetime = start_datetime.replace(hour=0,minute=0, second=0)
            price_end_datetime = start_datetime.replace(hour=0,minute=0, second=0)

        print(price_start_datetime)
        print(price_end_datetime)
        #session = Session.get_last_session_keys()

        price_iterations_days = (price_end_datetime - price_start_datetime).days

        top_risers = TradeMaths.get_db_top_risers(start_datetime,end_datetime)
        
        risers_prices_list = []
        for risers_list in top_risers:
            for market in risers_list['markets']:
                list_prices = []
                for day in list(range(price_iterations_days + 1)):
                    day_delta = timedelta(days = day)
                    one_day_delta = timedelta(days = 1)
                    second_day_delta = timedelta(seconds= 1)
                    start = price_start_datetime + day_delta
                    end = start + one_day_delta - second_day_delta
                    log.info(f'Analizing date: {start}')
                    if start.weekday() < 5:
                        prices = TradeMaths.get_db_prices(market['epic'], start, end)
                        if len(prices) != 0:
                            results = TradeMaths.stats_prices(prices)
                            results['date'] = start
                            list_prices.append(results)

                    else:
                        continue
                market['prices'] = list_prices
                risers_prices_list.append(market)

        
        return json.dumps(risers_prices_list, default=custom_datetime_serializer)
    else:
        return 'Not a json body'

# Get winners in DB
# Set today winners based on now top risers
@bp.route('/math/winners', methods=['GET'])
def get_winners():
            
    if request.is_json:
        request_json = request.json
        start_date = request_json['start_date']
        end_date = request_json['end_date']
        list_types = ListTypes.get_valid_values()
        if 'listTypes' in request_json:
            list_types = request_json['listTypes']

        for list_type in list_types:
            if not ListTypes.is_type_valid(list_type):
                return json.dumps({'error': 'not valid listType', 'accepted_types': ListTypes.get_valid_values()})

        date_format = "%Y-%m-%d"
        try:
            start_datetime = datetime.strptime(start_date, date_format)
            end_datetime = datetime.strptime(end_date, date_format)
        except ValueError as e:
            return {'error': 'invalid date format, should recive YYYY-MM-DD'}

        winners = TradeMaths.get_db_last_winner_day(start_datetime, end_datetime, list_types)
        for winner in winners:
            winner['winners'] = sorted(winner['winners'], key=itemgetter('profit_percent'), reverse = True)
            winner.pop('_id')

        return json.dumps(winners, default=custom_datetime_serializer)
        
    else:
        return 'Not a json body'
    
# Set today winners based on now top risers
@bp.route('/math/winners', methods=['POST'])
def set_winners():

    if request.is_json:
        data = request.json
        list_type = 'allMarkets'
        markets = data['markets']
        if 'list_type' in data:
            list_type = data['list_type']

        if not ListTypes.is_type_valid(list_type):
            return json.dumps({'error': 'not valid listType', 'accepted_types': ListTypes.get_valid_values()})

        time_now = datetime.now()
        weekday = time_now.weekday()
        if weekday != 0: 
            yesterday = time_now - timedelta(days=1)
        else:
            yesterday = time_now - timedelta(days=3)

        start_of_yesterday = datetime.combine(yesterday.date(), time.min)
        last_day__winners = TradeMaths.get_db_day_winner(start_of_yesterday, [list_type])
        log.debug(f'last day winner: {last_day__winners}')
        if len(last_day__winners) > 0: 
            last_day_winners_list = last_day__winners['winners']
        else:
            last_day_winners_list = []

        day_winners = []
        day_losers = []

        for market in markets:
            epic = market['epic']
            status = 'TRADEABLE'
            time_now = datetime.now()
            date_now = datetime.combine(time_now, time.min)
            timestamp_now = time_now.timestamp()
            timestamp_date = date_now.timestamp()
            print(f'Analizing: {epic}')
            prices_list = Collector.get_prices(epic=epic, interval='DAY', from_timestamp=timestamp_date, to_timestamp=timestamp_now)
            price_analisys = TradeMaths.stats_prices(prices_list)
            if not Collector.is_open(epic):
                status = 'CLOSED'
            instrument = {
                'epic': epic,
                'marketStatus': status,
                'profit_percent': price_analisys['profit_percent'],
                'close_bid': price_analisys['close_bid'],
                'close_ask': price_analisys['close_ask']
            }
            if price_analisys['profit_percent'] > 2:
                day_winners.append(instrument)
            else:
                day_losers.append(instrument)

            for idx, last_winners in enumerate(last_day_winners_list):
                if last_winners['epic'] == epic:
                    last_day_winners_list.pop(idx)
        print(last_day_winners_list)

        for market in last_day_winners_list:
            epic = market['epic']
            status = 'TRADEABLE'
            time_now = datetime.now()
            date_now = datetime.combine(time_now, time.min)
            timestamp_now = time_now.timestamp()
            timestamp_date = date_now.timestamp()
            print(f'Analizing: {epic}')
            prices_list = Collector.get_prices(epic=epic, interval='DAY', from_timestamp=timestamp_date, to_timestamp=timestamp_now)
            price_analisys = TradeMaths.stats_prices(prices_list)
            if not Collector.is_open(epic):
                status = 'CLOSED'
            instrument = {
                'epic': epic,
                'profit_percent': price_analisys['profit_percent'],
                'close_bid': price_analisys['close_bid'],
                'close_ask': price_analisys['close_ask']
            }
            if price_analisys['profit_percent'] > 2:
                day_winners.append(instrument)
            else:
                day_losers.append(instrument)

        action = TradeMaths.store_winners(list_type, day_winners, day_losers)
        return_json = action['json']
        return_json.pop('_id')
        return json.dumps(return_json, default=custom_datetime_serializer)
    else:
        return 'Not a json body'

# get buy markets
# date format yyyy-mm-dd
@bp.route('/math/buys', methods=['GET'])    
def get_buy_markets():
    if request.is_json:
        request_json = request.json
        start_date = request_json['start_date']
        opening_hour = request_json['opening_hour']
        list_types = request_json['list_types']
        max_profit_percent = request_json['max_profit_percent']
        min_profit_percent = request_json['min_profit_percent']
        
        days_analize = 7
        min_steak = 3
        max_steak = days_analize
        if 'days_analize' in request_json:
            min_steak = request_json['days_analize']

        if 'min_steak' in request_json:
            min_steak = request_json['min_steak']

        if 'max_steak' in request_json:
            max_steak = request_json['max_steak']

        if max_steak < min_steak:
            return 'max_steak its lower than min_steak'

        date_format = "%Y-%m-%d"
        end_datetime = datetime.now()
        if 'end_date' in request_json:
            end_date = request_json['end_date']
            try:
                end_datetime = datetime.strptime(end_date, date_format)
            except ValueError as e:
                return {'error': 'invalid date format, should recive YYYY-MM-DD'}

        try:
            start_datetime = datetime.strptime(start_date, date_format)
        except ValueError as e:
            return {'error': 'invalid date format, should recive YYYY-MM-DD'}
        
        weekday = get_weekday()
        possible_buys = []
        results = TradeAnalizer.analaize_winners(start_datetime=start_datetime, 
                                                 end_datetime=end_datetime, 
                                                 opening_hour=opening_hour, 
                                                 list_types=list_types, 
                                                 max_profit_percent=max_profit_percent, 
                                                 weekday=weekday,
                                                 days_analize = days_analize)

        for result in results:
            result['day_analize'] = TradeAnalizer.winner_days_stat_analize(result["per_day_stats"], profit_percent = min_profit_percent)

        for result in results:
            if result['day_analize']['steak'] >= min_steak and result['day_analize']['steak'] <= max_steak:
                possible_buys.append(result)
        

        return json.dumps(possible_buys, default=custom_datetime_serializer)
    else:
        return 'Not a json body'

# Recives a list of dicts with an "epic" key [{"epic": epic, ...}]
@bp.route('/math/profits', methods=['GET'])    
def verify_profit_markets():
    if request.is_json:
        request_json = request.json
        markets = request_json['markets']
        end_day = datetime.now()
        day_date = end_day.date()
        start_day = datetime.combine(day_date, time(0,0,0))
        if 'date' in request_json:
            date_format = "%Y-%m-%d"
            date = datetime.strptime(request_json['date'], date_format).date()
            if date != day_date:
                start_day = datetime.combine(date, time(0,0,0))
                end_day = start_day + timedelta(days=1) - timedelta(seconds=1)

        profitables = []
        lossers = []

        print(end_day.timestamp())
        print(start_day.timestamp())
        for market in markets:
            prices = Collector.get_prices(market["epic"],'DAY', start_day.timestamp(), end_day.timestamp())
            stats = TradeMaths.stats_prices(prices)
            stats["epic"] = market["epic"]
            if stats['profit_percent'] > 1:
                profitables.append(stats)
            else:
                lossers.append(stats)

        total_markets = len(markets)
        total_profitables = len(profitables)
        total_lossers = len(lossers)
        profit_ratio = total_profitables/total_markets 


        results = {
            'start_day':  start_day,
            'total_markets': total_markets,
            'total_profitables': total_profitables,
            'total_lossers': total_lossers,
            'profit_ratio': profit_ratio,
            'profitables': profitables,
            'lossers': lossers
        }

        return json.dumps(results, default=custom_datetime_serializer)
    else:
        return 'Not a json body'         