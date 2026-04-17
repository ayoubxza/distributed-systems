from threading import Lock, Thread
from dataclasses import dataclass
from queue import PriorityQueue, Queue, Empty
from typing import Dict, Tuple
import amqp_router
import worker
import uuid


@dataclass
class DatabaseRequest:
    matrix_id: int
    row: int
    col: int
    value: int
    num_acks: int = 0


backlog: Queue[DatabaseRequest] = Queue()


lamport_timestamp_lock = Lock()
LAMPORT_TIMESTAMP: int = 0

WORKER_ID: str = str(uuid.uuid4())
NUM_WORKERS: int = 0

sent_requests_lock = Lock()
sent_requests_dict: Dict[int, DatabaseRequest] = {} # alle requests die gesendet wurden von diesem worker &

request_queue = PriorityQueue()
request_queue_lock = Lock()     # jeder hat seine eigene queue


def increment_lamport_time() -> int:
    global LAMPORT_TIMESTAMP
    with lamport_timestamp_lock:
        LAMPORT_TIMESTAMP += 1
        return LAMPORT_TIMESTAMP


def update_lamport(received_timestamp: int) -> int:
    global LAMPORT_TIMESTAMP
    with lamport_timestamp_lock:
        LAMPORT_TIMESTAMP = max(received_timestamp, LAMPORT_TIMESTAMP) + 1
        return LAMPORT_TIMESTAMP


def add_request(new_request: Tuple[int, str]):
    with request_queue_lock:
        request_queue.put(new_request)


def peek_request() -> Tuple[int, str]:
    with request_queue_lock:
        try:
            timestamp, worker_id = request_queue.get_nowait()   # get_nowait() er soll nicht warten wenn die queue leer ist
            request_queue.put((timestamp, worker_id))
            return timestamp, worker_id
        except Empty:
            return -1, 'empty_queue'


def remove_request():
    with request_queue_lock:
        request_queue.get()


def get_request(request_id: int) -> DatabaseRequest:
    with sent_requests_lock:
        return sent_requests_dict[request_id]


def add_ack(request_id: int) -> int:
    with sent_requests_lock:
        request = sent_requests_dict[request_id]
        request.num_acks += 1
        return request.num_acks


def get_ack(request_id: int) -> int:
    with sent_requests_lock:
        acks = sent_requests_dict[request_id].num_acks
        return acks


def try_enter_cs():
    timestamp, worker_id = peek_request()
    if worker_id != WORKER_ID:
        return
    num_acks = get_ack(timestamp)
    if num_acks != (NUM_WORKERS - 1):
        return
    request = get_request(timestamp)
    worker.writeMatrix(request.matrix_id, request.row, request.col, request.value)
    remove_request()
    new_timestamp = increment_lamport_time()
    amqp_router.send_release(new_timestamp)

def on_new_request(request: DatabaseRequest):
    timestamp = increment_lamport_time()
    add_request((timestamp, WORKER_ID))
    with sent_requests_lock:
        sent_requests_dict[timestamp] = request
    if NUM_WORKERS == 1:
        try_enter_cs()
    amqp_router.send_request(timestamp)


def on_received_request(worker_id: str, received_timestamp: int):
    update_lamport(received_timestamp)
    add_request((received_timestamp, worker_id))
    new_timestamp = increment_lamport_time()
    amqp_router.send_reply(new_timestamp, received_timestamp, worker_id)


def on_received_reply(
        worker_id: str,
        timestamp: int,
        request_id: int
):
    update_lamport(timestamp)
    num_acks = add_ack(request_id)
    if num_acks == (NUM_WORKERS - 1):
        try_enter_cs()


def on_received_release(timestamp: int):
    update_lamport(timestamp)
    remove_request()
    try_enter_cs()


def event_loop():
    while True:
        new_request = backlog.get()
        on_new_request(new_request)


def init_lamport():
    lamport_thread = Thread(target=event_loop, daemon=True)
    lamport_thread.start()
