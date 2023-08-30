import redis
import pmt
import json
import numpy as np
import threading

redis_db = redis.Redis(host='127.0.0.1', port=6379, db=0)

def check_pdu(pdu):
    try:
        int(pdu, 16)
        return True
    except ValueError:
        return False


def event_handler(msg):
    print(f"[event handler] {msg}")
    try:
        key = msg["channel"].decode()
        print(f"key = {key}")
        split_key = key.split(":")
        db_key = ":".join([i for i in split_key[1:]])
        print(f"db_key: {db_key}")

        if db_key:
            msg = redis_db.get(db_key).decode()
            print(f"msg: {msg}")
            print(check_pdu(msg))


    except Exception as exp:
        print(f"Exception {exp}")
        return

def main():
    print("..")
    pubsub = redis_db.pubsub()
    pubsub.psubscribe(**{f"__keyspace@0__:Test:*": event_handler})
    redis_thread = pubsub.run_in_thread(sleep_time=0.01)


if __name__ == "__main__":
    main()
