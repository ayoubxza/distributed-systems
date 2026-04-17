import random
import time
import threading
import socket
import json
import WMatrixHandler
import amqp_router
import os
import lamport_handler

# POST /vs/matrix HTTP/1.1\r\n
# Content-Type: application/json\r\n
# Content-Length: 33\r\n\r\n
# {"row":2, "colum":3}


def writeMatrix(matrix_id,row,colum,value):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    portNr = 8000
    try:
        sock.connect(('http-server', portNr))
        json_data = {
            "row": row,
            "colum": colum,
            "value": value
        }
        request = (
            f"POST /vs/matrix/{matrix_id}/values HTTP/1.1\r\n"
            "Host: database\r\n"
            "Content-Type: application/json\r\n"
            f"Content-Length: {len(json_data)}\r\n"
            "\r\n"
            f"{json.dumps(json_data)}"
        )
        # for r in range(row):
        # for c in range(colum):


        sock.sendall(request.encode('utf-8'))
        response = sock.recv(1024)
        print(response.decode())

    except Exception as e:
        print(f"An error occurred: {e}")

    sock.close()




def startWorker():
    NUM_WORKERS = int(os.environ.get('ANZWORKER', 5))
    lamport_handler.NUM_WORKERS = NUM_WORKERS
    rpc_port = 50051
    healthThread = threading.Thread(target=healthCheck)
    healthThread.daemon = True
    healthThread.start()
    amqp_router.init_middleware()
    WMatrixHandler.serve(rpc_port)
    while True:
        # print("Health thread running")
        time.sleep(15)


def healthCheck() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    portAdresse = ('', 8888)  #es kann sein dass er hier falsch lauscht normalyy: 127.0.0.1
    sock.bind(portAdresse)
    print(f"worker lauscht auf port {portAdresse} ...")
    while True:
        try:
            data, address = sock.recvfrom(1024)
            #print(data.decode())
            response = "Ich bin Aktiv"
            sock.sendto(response.encode(), address)
        except Exception as e:
            print("Fehler beim Empfangen oder Senden:", e)
