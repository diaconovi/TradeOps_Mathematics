from trade.modules.trade_maths import TradeMaths
from trade.modules.collector import Collector
from trade.modules.trade_maths import ListTypes
from datetime import datetime, timedelta
from datetime import time
from operator import itemgetter
import logging
import requests
import json

class TradeAnalizer:

    def analaize_winners(start_datetime, end_datetime, opening_hour, list_types, max_profit_percent, weekday, days_analize):
        posible_buys = []

        for list_type in list_types:
            if not ListTypes.is_type_valid(list_type):
                return json.dumps({'error': 'not valid listType', 'accepted_types': ListTypes.get_valid_values()})

        winners = TradeMaths.get_db_last_winner_day(start_datetime, end_datetime, list_types)
        for winner in winners[-1]['winners']:
            print(winner)
            open_hour = Collector.get_open_hours(winner['epic'])
            print(open_hour)
            for hour in open_hour['openingHours'][weekday]:
                print(hour)
                print(opening_hour)
                if opening_hour == hour['open'] and winner['profit_percent'] < max_profit_percent:
                    winner['open_hour'] = hour['open']
                    posible_buys.append(winner)

        sorted_buys = sorted(posible_buys, key=itemgetter('profit_percent'), reverse = True)

        for buy in sorted_buys:
            epic = buy["epic"]
            days_start_datetime = end_datetime - timedelta(days=days_analize)
            buy["per_day_stats"] = TradeMaths.get_days_status(epic, days_start_datetime, end_datetime)

        return sorted_buys

    def winner_days_stat_analize(per_day_stats, profit_percent):
        steak = 0
        for stats in per_day_stats:
            if stats["profit_percent"] > profit_percent:
                steak += 1
            else:
                break
        min_profit = sorted(per_day_stats, key=itemgetter('profit_percent'))[0]["profit_percent"]
        max_profit = sorted(per_day_stats, key=itemgetter('profit_percent'))[-1]["profit_percent"]

        return {'steak': steak, 'min_profit': min_profit, 'max_profit': max_profit}
        