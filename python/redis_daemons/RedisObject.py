import redis as redis

class RedisObject(object):
    """docstring for RedisObject"""
    def __init__(self, agent_name, subprefix, agentkey):
        super(RedisObject, self).__init__()
        print(f"Initialing Redis for {agent_name}...")

        self.agent_name = agent_name
        
        self.subprefix = subprefix
        self.agentkey = agentkey

        self.db = redis.Redis(host='localhost', port=6379, db=0)
        self.subpattern = f'__keyspace@0__:{self.subprefix}'
        self.agentpattern = f'__keyspace@0__:{self.agentkey}'

        self.db.config_set('notify-keyspace-events', 'KEAx')
        self.pubsub = self.db.pubsub()
        self.pubsub.psubscribe(**{self.subpattern: self.event_handler})
        self.pubsub.psubscribe(**{self.agentpattern: self.agent_event_handler})
        self.thread = self.pubsub.run_in_thread(sleep_time=0.001)
        print(f'Redis-db in {agent_name} Initialization done.')

    def event_handler(self, msg):
        pass

    def agent_event_handler(self, msg):
        try:
            key = msg['channel'].decode()
            if key:
                db_key = self.db.get(self.agentkey).decode().upper()
                if db_key == "QUIT":
                    self.db.set(self.agentkey, 'STOP')
                    self.thread.stop()
        except Exception as exp:
            print(f'[Action] Exception occurs: {exp}')