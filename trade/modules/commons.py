from datetime import datetime, timedelta
from bson.objectid  import ObjectId

def custom_datetime_serializer(obj):
    if isinstance(obj, datetime):
        return obj.strftime("%Y-%m-%dT%H:%M:%S") 
    if isinstance(obj, ObjectId):
        return str(obj)
    raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

# Iterates through each day within a given date range (inclusive).
# Args: datetime.datetime start_date, datetime.datetime end_date
def iterate_days(start_datetime, end_datetime):
        current_date = start_datetime
        while current_date <= end_datetime:
            yield current_date
            current_date += timedelta(days=1)

def get_weekday():
    datetime_now = datetime.now()
    weekday_names = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    return weekday_names[datetime_now.weekday()]