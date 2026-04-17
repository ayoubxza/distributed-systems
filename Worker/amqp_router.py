import pika
import time
import lamport_handler
from threading import Thread, Lock
from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import BasicProperties, Basic
from pika.exceptions import AMQPConnectionError

TIMEOUT: int = 5
REQUEST_EXCHANGE = 'lamport_requests'
REPLY_EXCHANGE = 'lamport_replies'
RELEASE_EXCHANGE = 'lamport_releases'
AMQP_HOST = 'broker'

RECEIVER_CHANNEL: BlockingChannel = None
RECEIVER_CONNECTION: pika.BlockingConnection = None
receiver_lock = Lock()

SEND_REQUEST_CHANNEL: BlockingChannel = None
SEND_REQUEST_CONNECTION: pika.BlockingConnection = None

SEND_REPLY_CHANNEL: BlockingChannel = None
SEND_REPLY_CONNECTION: pika.BlockingConnection = None

SEND_RELEASE_CHANNEL: BlockingChannel = None
SEND_RELEASE_CONNECTION: pika.BlockingConnection = None


def connect_to_broker():
    while True:
        try:
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=AMQP_HOST)
            )
            channel = connection.channel()
            return connection, channel
        except AMQPConnectionError as e:
            print("Verbindung fehlgeschlagen")
            time.sleep(TIMEOUT)


def create_exchanges(receiver_channel: BlockingChannel):
    # REQUEST - fanout
    receiver_channel.exchange_declare(
        exchange=REQUEST_EXCHANGE,
        exchange_type='fanout'
    )
    result = receiver_channel.queue_declare(queue='', exclusive=True)
    receiver_channel.queue_bind(
        exchange=REQUEST_EXCHANGE,
        queue=result.method.queue
    )
    receiver_channel.basic_consume(
        queue=result.method.queue,
        on_message_callback=on_request
    )

    # REPLY - direct
    receiver_channel.exchange_declare(
        exchange=REPLY_EXCHANGE,
        exchange_type='direct'
    )
    result = receiver_channel.queue_declare(queue='', exclusive=True)
    receiver_channel.queue_bind(
        exchange=REPLY_EXCHANGE,
        queue=result.method.queue,
        routing_key=lamport_handler.WORKER_ID
    )
    receiver_channel.basic_consume(
        queue=result.method.queue,
        on_message_callback=on_reply
    )

    # RELEASE - fanout
    receiver_channel.exchange_declare(
        exchange=RELEASE_EXCHANGE,
        exchange_type='fanout'
    )
    result = receiver_channel.queue_declare(queue='', exclusive=True)
    receiver_channel.queue_bind(
        exchange=RELEASE_EXCHANGE,
        queue=result.method.queue
    )
    receiver_channel.basic_consume(
        queue=result.method.queue,
        on_message_callback=on_release
    )
    print("Exchanges erstellt!")


def on_request(
        ch: BlockingChannel,
        method: Basic.Deliver,
        properties: BasicProperties,
        body: bytes
        ):
    with receiver_lock:
        timestamp, worker_id = body.decode().split(' ')
        if worker_id != lamport_handler.WORKER_ID:
            lamport_handler.on_received_request(worker_id, int(timestamp))
            #print("Received request:" + body.decode())
        ch.basic_ack(delivery_tag=method.delivery_tag)


def send_request(timestamp: int):
    message = f"{timestamp} {lamport_handler.WORKER_ID}"
    SEND_REQUEST_CHANNEL.basic_publish(
        exchange=REQUEST_EXCHANGE,
        routing_key='',
        body=message.encode()
    )
    #print("Sent request:" + message)


def on_reply(
        ch: BlockingChannel,
        method: Basic.Deliver,
        properties: BasicProperties,
        body: bytes
        ):
    with receiver_lock:
        timestamp, worker_id, request_id = body.decode().split(' ')
        lamport_handler.on_received_reply(worker_id, int(timestamp), int(request_id))
        ch.basic_ack(delivery_tag=method.delivery_tag)
        #print("Received reply:" + body.decode())


def send_reply(timestamp: int, request_identifier: int, worker_id: str):
    message = f"{timestamp} {lamport_handler.WORKER_ID} {request_identifier}"
    SEND_REPLY_CHANNEL.basic_publish(
        exchange=REPLY_EXCHANGE,
        routing_key=worker_id,
        body=message.encode()
    )
    #print("Sent reply:" + message)


def on_release(
        ch: BlockingChannel,
        method: Basic.Deliver,
        properties: BasicProperties,
        body: bytes
        ):
    with receiver_lock:
        timestamp, worker_id = body.decode().split(' ')
        if worker_id != lamport_handler.WORKER_ID:
            lamport_handler.on_received_release(int(timestamp))
        ch.basic_ack(delivery_tag=method.delivery_tag)
        #print("Received release:" + body.decode())


def send_release(timestamp: int):
    message = f"{timestamp} {lamport_handler.WORKER_ID}"
    SEND_RELEASE_CHANNEL.basic_publish(
        exchange=RELEASE_EXCHANGE,
        routing_key='',
        body=message.encode()
    )
    #print("Sent release:" + message)


def start_consumption():
    while True:
        print('Starting consumption... ')
        try:
            RECEIVER_CHANNEL.start_consuming()
        except AMQPConnectionError as e:
            print(f"Consuming error: {e}")
            time.sleep(TIMEOUT)
        except KeyboardInterrupt:
            print("Interrupted by user")
            break
        except Exception as e:
            print(f"Unexpected error: {e}")
            time.sleep(TIMEOUT)


def init_middleware():
    global RECEIVER_CONNECTION, RECEIVER_CHANNEL
    global SEND_REQUEST_CHANNEL, SEND_REQUEST_CONNECTION
    global SEND_REPLY_CHANNEL, SEND_REPLY_CONNECTION
    global SEND_RELEASE_CHANNEL, SEND_RELEASE_CONNECTION

    receiver_connection, receiver_channel = connect_to_broker()
    RECEIVER_CONNECTION = receiver_connection
    RECEIVER_CHANNEL = receiver_channel

    SEND_REQUEST_CONNECTION, SEND_REQUEST_CHANNEL = connect_to_broker()
    SEND_REPLY_CONNECTION, SEND_REPLY_CHANNEL = connect_to_broker()
    SEND_RELEASE_CONNECTION, SEND_RELEASE_CHANNEL = connect_to_broker()

    create_exchanges(receiver_channel)
    receiver_thread = Thread(target=start_consumption)
    receiver_thread.start()

    lamport_handler.init_lamport()
