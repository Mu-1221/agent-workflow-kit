"""Offline example: a worker proposes data, and a host verifies it."""
from queue_core import Queue

q=Queue(':memory:')
q.add('cases','List the first three positive even numbers')
q.add('use','Consume verified cases',['cases'])
def check(data):
    return {'pass':data==[2,4,6],'evidence':'compared to first three positive even numbers'}
receipt=q.verify('cases',[2,4,6],check)
print(receipt['state'],receipt['report'])
# Simulate the owner reviewing the evidence. No automatic approval in Queue.
q.control('cases','accept','demo owner checked values')
print(q.get('cases')['state'],q.get('use')['deps'])
