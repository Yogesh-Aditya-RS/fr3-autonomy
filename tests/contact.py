"""Evaluation only. Count distinct fixture contact pairs from Gazebo."""
from fixture_contacts import TOPICS, unintended
from functools import partial
from threading import Lock
import signal
import time
import json
from pathlib import Path
from gz.transport13 import Node
from gz.msgs10.contacts_pb2 import Contacts

node=Node()
topics=Path('log/contact_topics.txt').read_text().splitlines()
if set(topics)!=TOPICS or len(topics)!=len(TOPICS):
    raise RuntimeError(f'expected 18 distinct fixture topics, got {len(topics)}')
pairs=set()
counts=dict.fromkeys(topics,0)
lock=Lock()
running=True


def observe(topic,msg):
    with lock:
        counts[topic]+=1
        record(msg)


def record(msg):
    for contact in msg.contact:
        pair=tuple(sorted((contact.collision1.name,contact.collision2.name)))
        if pair not in pairs:
            print('contact',pair,flush=True)
            pairs.add(pair)


def stop(*args):
    global running
    running=False


signal.signal(signal.SIGINT,stop)
signal.signal(signal.SIGTERM,stop)
for topic in topics:
    if not node.subscribe(Contacts,topic,partial(observe,topic)):
        raise RuntimeError(topic)
while running:
    time.sleep(.2)
    with lock:
        snapshot=sorted(pairs)
        by_topic=counts.copy()
    collisions=[p for p in snapshot if unintended(p)]
    path=Path('log/contacts.tmp')
    path.write_text(json.dumps(dict(frames=sum(by_topic.values()),by_topic=by_topic,pairs=snapshot,collisions=collisions)))
    path.replace('log/contacts.json')
