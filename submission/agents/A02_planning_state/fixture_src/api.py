from flights import fetch_flights

def handler(db):
    return fetch_flights(db)
