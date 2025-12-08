from trade.modules.mongo_client import MongoDBClient
from trade.modules.collector import Collector
from datetime import datetime
from datetime import time
import numpy as np
from operator import itemgetter
from scipy.signal import find_peaks

format_string = "%Y-%m-%dT%H:%M:%S"

class ListTypes:
    ALLMARKETS = 'allMarkets'
    ONLYOPEN = 'onlyOpen'
    ONLYCLOSE = 'onlyClose'

    @classmethod
    def get_valid_values(cls):
        attributes = [ types for types in cls.__dict__ if not callable(getattr(cls, types)) and not types.startswith('__') ]
        attr = [cls.__dict__[attr] for attr in attributes]
        return attr

    @classmethod
    def is_type_valid(cls, class_type):
        attributes = [ types for types in cls.__dict__ if not callable(getattr(cls, types)) and not types.startswith('__') ]
        values = cls.__dict__
        for attr in attributes:
            if values[attr] == class_type:
                return True
        return False

class TradeMaths:
    def get_db_prices(epic, start_datetime, end_datetime):
        aggregation = [
            {
                '$match': {
                    '$expr': {
                        '$and': [
                            { '$gte': [{ '$dateFromString': { 'dateString': "$snapshotTimeUTC", 'format': format_string} }, start_datetime] },
                            { '$lt': [{ '$dateFromString': { 'dateString': "$snapshotTimeUTC" ,  'format': format_string} }, end_datetime] }
                        ]
                    }
                }
            }
        ]

        prices_db = MongoDBClient('PRICES_DB')
        prices_list = prices_db.aggregate(epic, aggregation)
        
        if len(prices_list) < 10:
            
            prices = Collector.get_prices(epic, 'MINUTE_5', start_datetime.timestamp(), end_datetime.timestamp())
            prices_list = prices

        return prices_list
    
    def get_db_top_risers(start_datetime, end_datetime):
        collection = 'top_risers'
        query = {
            'createdAt': {
                '$gte': start_datetime,
                '$lte': end_datetime
            }
        }
        market_db = MongoDBClient('MARKET_DB')
        top_list = market_db.find(collection, query)
        
        return top_list

    # maybe deprecate this one and change for get_db_day_winner?
    def get_db_last_winner_day(start_datetime, end_datetime, list_type = ListTypes.get_valid_values()):
        init_of_start_datetime = datetime.combine(start_datetime, time.min)
        end_of_end_datetime = datetime.combine(end_datetime, time.max)

        collection = 'winners'
        query = [
            {
                '$match': {
                    'createdAt': {
                        '$gte': init_of_start_datetime,
                        '$lt': end_of_end_datetime
                    },
                    'listType': { '$in': list_type }
                }
            },
            {
                '$sort': {
                    'createdAt': 1
                }
            },
            {
                '$group': {
                    '_id': {
                        '$dateToString': {
                            'format': '%Y-%m-%d',
                            'date': '$createdAt'
                        }
                    },
                    'lastDocument': {
                        '$last': '$$ROOT'
                    }
                }
            },
            {
                '$replaceRoot': {
                    'newRoot': '$lastDocument'
                }
            },
            {
                '$sort': {
                    'createdAt': 1
                }
            }
        ]

        market_db = MongoDBClient('MARKET_DB')
        winners = market_db.aggregate(collection, query)
        if len(winners) > 0:
            return winners
        else:
            return []

    # date format: yyyy-mm-dd
    def get_db_day_winner(day_datetime, list_type):

        start_of_day = datetime.combine(day_datetime, time.min)
        end_of_yesterday = datetime.combine(day_datetime, time.max)
        collection = 'winners'
        query = {
            'createdAt': {
                '$gte': start_of_day,
                '$lte': end_of_yesterday
            },
            'listType': { '$in': list_type }
        }
        market_db = MongoDBClient('MARKET_DB')
        winners = market_db.find(collection, query)

        if len(winners) > 0:
            sorted_winners = sorted(winners, key=itemgetter('createdAt'), reverse = False)
            return sorted_winners[-1]
        else:
            return []


    def get_db_winners(start_datetime, end_datetime):
        collection = 'winners'
        query = {
            'createdAt': {
                '$gte': start_datetime,
                '$lte': end_datetime
            }
        }
        market_db = MongoDBClient('MARKET_DB')
        winners = market_db.find(collection, query)
        if len(winners) > 0:
            return winners
        else:
            return []

    def stats_prices(prices_list, traces = False):
        total_peaks = 3
        bids_open = []
        bids_close = []
        bids_high = []
        bids_low = []
        asks_open = []
        asks_close = []
        asks_high = []
        asks_low = []
        times = []
        peak_bids = []
        peak_history = []

        for doc in prices_list:
            time = datetime.strptime(doc['snapshotTimeUTC'],format_string)
            times.append(time)
            bids_open.append(doc['openPrice']['bid'])
            bids_close.append(doc['closePrice']['bid'])
            bids_high.append(doc['highPrice']['bid'])
            bids_low.append(doc['lowPrice']['bid'])
            asks_open.append(doc['openPrice']['ask'])
            asks_close.append(doc['closePrice']['ask'])
            asks_high.append(doc['highPrice']['ask'])
            asks_low.append(doc['lowPrice']['ask'])  

        
        data = np.array(bids_high)
        peaks, _ = find_peaks(data)

        for peak in peaks:
            peak_bids.append(bids_high[peak])
            peak_history.append({"time": times[peak], "peak_value": bids_high[peak]})

        open_bid = bids_open[0]
        close_bid = bids_close[-1]
        close_bid_high = bids_high[-1]
        open_ask = asks_open[0]
        close_ask = asks_close[-1]
        
        if len(peaks) >= total_peaks:
            high_peaks = sorted(peak_bids, reverse=True)[:total_peaks]
            higher_peak = sorted(peak_bids, reverse=True)[0]
            high_peak_history = sorted(peak_history, key=itemgetter('time'))[:total_peaks]
        else:
            high_peaks = None
            higher_peak = close_bid_high
            high_peak_history = None

        max_profit = round(higher_peak - open_ask, 2)
        profit_percent = round(max_profit/open_ask*100,2)

        trade_data = {
            'total_occurrences': len(bids_open),
            'open_bid': open_bid,
            'close_bid' :close_bid,
            'close_bid_high' :close_bid_high,
            'open_ask': open_ask,
            'close_ask': close_ask,
            'high_peaks': high_peaks,
            'higher_peak': higher_peak,
            'high_peak_history': high_peak_history,
            'max_profit': max_profit,
            'profit_percent': profit_percent
            }

        if traces:
            trade_data['traces'] =  {
                    'times': times,
                    'bids_open': bids_open,
                    'bids_close': bids_close,
                    'bids_high': bids_high,
                    'bids_low': bids_low,
                    'asks_open': asks_open,
                    'asks_close': asks_close,
                    'asks_high': asks_high,
                    'asks_low': asks_low,
                    'peak_bids': peak_bids,
                    'peak_history': peak_history
                    }
        return trade_data

    def store_winners(list_type, winners_list, losers_list):
        market_db = MongoDBClient('MARKET_DB')
        collection = 'winners'
        markets_dict = {
        "createdAt": datetime.now(), 
        "listType": list_type,
        "winners": winners_list,
        "losers": losers_list
        }

        return_json = market_db.insert_one(markets_dict, collection)
        return return_json
    
    def get_days_status(epic, start_datetime, end_datetime):
        stats = []

        start_timestamp = start_datetime.timestamp()
        end_timestamp = end_datetime.timestamp()
        prices = Collector.get_prices(epic, 'DAY',start_timestamp, end_timestamp)
        
        for price in prices:
            stat = TradeMaths.stats_prices([price])
            stat["snapshotTimeUTC"] = price["snapshotTimeUTC"]
            stats.append(stat)
        
        return stats

