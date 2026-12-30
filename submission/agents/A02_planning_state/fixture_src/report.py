import flights

def build(db):
    return [r for r in flights.fetch_flights(db)]
