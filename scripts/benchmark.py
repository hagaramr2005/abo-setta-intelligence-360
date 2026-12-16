"""Measure the live HTTP API of a running local instance; not a production load test."""
import argparse, json, statistics, time
from urllib.request import urlopen


def measure(base):
    results={}
    for route in ('home','store','catalog','assistant','decisions','executive','sales','finance','customers','suppliers','inventory','forecast','actions','quality','etl','warehouse','reports'):
        samples=[]
        for _ in range(4):
            start=time.perf_counter()
            with urlopen(f'{base}/api/view/{route}',timeout=60) as r:
                assert r.status==200
                json.load(r)
            samples.append(round((time.perf_counter()-start)*1000,2))
        results[route]={'first_ms':samples[0],'warm_median_ms':round(statistics.median(samples[1:]),2)}
    return results

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--base',default='http://127.0.0.1:8765');args=parser.parse_args()
    print(json.dumps(measure(args.base),indent=2))
