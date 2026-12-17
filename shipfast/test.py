import pandas as pd 
from shipfast.parsing import parse_datetime,parse_date
import sys 
import json
sys.path.append('..')
from shipfast.cleaning import clean_shipments

raw = pd.read_csv('data/shipments.csv',dtype=str,keep_default_na=False)
import json

with open("data/carriers.json", encoding="utf-8") as file:
    carriers = json.load(file)

with open("data/cities.json", encoding="utf-8") as file:
    cities = json.load(file)

clean_shipments(raw,carriers['carriers'],cities)
