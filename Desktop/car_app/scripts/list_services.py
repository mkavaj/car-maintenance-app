import sqlite3
import os
p = os.path.join(os.path.dirname(__file__), '..', 'db.sqlite3')
con = sqlite3.connect(os.path.abspath(p))
cur = con.cursor()
try:
    for row in cur.execute("SELECT id, car_id, date, service_type, tire_type, mileage FROM cars_servicerecord ORDER BY date DESC LIMIT 100"):
        print(row)
except Exception as e:
    print('ERROR', e)
finally:
    con.close()

