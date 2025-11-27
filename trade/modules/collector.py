from trade import config
from datetime import datetime, timedelta
import logging
import requests
log = logging.getLogger(__name__)

collector_url = f'{config.COLLECTOR_URL}:{config.COLLECTOR_PORT}'
class Collector:
    def get_top_risers(market, document_limit):
        collector_endpoint = f'{collector_url}/collector/markets/top-share-risers'
        headers = {
            'Content-Type': 'application/json'
        }
        body = {
            'market': market,   
            'limit': document_limit
        }

        log.debug(f'Endpoint: {collector_endpoint}')
        log.debug(f'Headers: {headers}')
        log.debug(f'parameters: {body}')
        api_request = requests.post(collector_endpoint, headers=headers, json=body)
        if api_request.status_code == 200:
            request_json = api_request.json()

            return request_json
        
    def get_open_hours(epic):
        collector_endpoint = f'{collector_url}/collector/markets/open-hours'
        headers = {
            'Content-Type': 'application/json'
        }
        body = {
            'epic': epic,   
        }

        log.debug(f'Endpoint: {collector_endpoint}')
        log.debug(f'Headers: {headers}')
        log.debug(f'parameters: {body}')
        api_request = requests.post(collector_endpoint, headers=headers, json=body)
        if api_request.status_code == 200:
            request_json = api_request.json()

            return request_json

    def get_market_info(epic):
        
        collector_endpoint = f'{config.COLLECTOR_URL}:{config.COLLECTOR_PORT}/collector/markets'
        headers = {
            'Content-Type': 'application/json'
        }
        body = {
            'epic': epic,   
        }

        log.debug(f'Endpoint: {collector_endpoint}')
        log.debug(f'Headers: {headers}')
        log.debug(f'parameters: {body}')
        api_request = requests.get(collector_endpoint, headers=headers, json=body)
        if api_request.status_code == 200:
            request_json = api_request.json()

            return request_json

    def get_prices(epic, interval, from_timestamp, to_timestamp):
        collector_endpoint = f'{config.COLLECTOR_URL}:{config.COLLECTOR_PORT}/collector/prices'
        headers = {
            'Content-Type': 'application/json'
        }
        body = {
            'epic': epic,   
            'interval': interval,
            'max_documents': 1000,
            'from_timestamp': from_timestamp,
            'to_timestamp': to_timestamp
        }

        log.debug(f'Endpoint: {collector_endpoint}')
        log.debug(f'Headers: {headers}')
        log.debug(f'parameters: {body}')
        api_request = requests.post(collector_endpoint, headers=headers, json=body)
        if api_request.status_code == 200:
            request_json = api_request.json()
            return request_json

    def is_open(epic):
        datetime_now = datetime.now()
        weekday_names = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
        weekday = weekday_names[datetime_now.weekday()]
        collector_endpoint = f'{config.COLLECTOR_URL}:{config.COLLECTOR_PORT}/collector/markets/open-hours'
        headers = {
            'Content-Type': 'application/json'
        }
        body = {
            'epic': epic
        }

        log.debug(f'Endpoint: {collector_endpoint}')
        log.debug(f'Headers: {headers}')
        log.debug(f'parameters: {body}')
        api_request = requests.get(collector_endpoint, headers=headers, json=body)
        if api_request.status_code == 200:
            is_open = False 
            request_json = api_request.json()
            format = request_json['hourFormat']
            for hours in request_json['openingHours'][weekday]:
                open_hour = hours['open']
                close_hour = hours['close']
                print(request_json['epic'])
                open_time = datetime.strptime(open_hour, format).time()
                close_time = datetime.strptime(close_hour, format).time()
                date_now = datetime_now.date()

                open_datetime = datetime.combine(date_now, open_time)
                close_datetime = datetime.combine(date_now, close_time)

                if (close_datetime < open_datetime):
                    close_datetime += close_datetime + timedelta(days=1)

                print (open_datetime)
                print (close_datetime)
                print (datetime_now)        
                print(datetime_now > open_datetime)
                print(datetime_now < close_datetime)
                print(datetime_now > open_datetime and datetime_now < close_datetime)
                if datetime_now > open_datetime and datetime_now < close_datetime:
                    is_open = True

            return is_open