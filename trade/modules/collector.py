from trade import config
from datetime import datetime
import requests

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

        api_request = requests.post(collector_endpoint, headers=headers, json=body)
        if api_request.status_code == 200:
            request_json = api_request.json()
            return request_json