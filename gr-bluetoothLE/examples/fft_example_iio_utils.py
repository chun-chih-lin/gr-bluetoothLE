# this module will be imported in the into your flowgraph

import redis
def get_iio_ip():
    r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    ret = r.get("TEST:IP")
    return ret

