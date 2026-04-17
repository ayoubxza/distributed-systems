import socket
import random
import json
import time
import grpc
import Calculate_pb2
import Calculate_pb2_grpc
import threading

workerWithoutTask = []

def getIpAdress():
    global workerWithoutTask
    _,_,ipAddress = socket.gethostbyname_ex("worker")
    workerWithoutTask = ipAddress

def multiplyMatrix(matrixA, matrixB):
    getIpAdress()
    if len(matrixA[0]) != len(matrixB):  # spalte matrix A und zeile matrix B
        raise "Matrix A and B can't be multiplied"
    matrixID = createMatrix(len(matrixA), len(matrixB[0]))
    notCalculatedValuesInQueue = []
    for i in range(len(matrixA)):
        for j in range(len(matrixB[0])):  # beschreibe ergebnis matrix C
            notCalculatedValuesInQueue.append((matrixID, i, j))   # matrixID, rowIndex, columIndex

    while len(notCalculatedValuesInQueue) > 0:
        task = notCalculatedValuesInQueue.pop(0)
        row = matrixA[task[1]]  # index der Zeile bzw welche Spalte da ist
        colum = [matrixB[i][task[2]] for i in range(len(matrixB))]
        workerIp = ""

        while True:
            print(len(workerWithoutTask))
            if not workerWithoutTask:
                time.sleep(0.5)
                continue
            workerIp = workerWithoutTask.pop(0)
            break

        workerManager(task, row, colum, workerIp)
        # workerThread = threading.Thread(target=workerManager, args=(task, row, colum, workerIp))
        # workerThread.start()
        workerWithoutTask.append(workerIp)


def workerManager(task, row, colum, workerIp):
    result = gRPCCalculateMatrix(row, colum, workerIp)
    gRPCWriteMatrix(task[0], task[1], task[2], result, workerIp)  #indecies von task


def gRPCCalculateMatrix(row, colum, workerIp):
    grpc.insecure_channel(f'{workerIp}:50051')
    stub = Calculate_pb2_grpc.calculateServiceStub(grpc.insecure_channel(f'{workerIp}:50051'))
    request = Calculate_pb2.calculateRequest(
        row=row,
        colum=colum
    )
    response = stub.calculate(request)
    return response.result

def gRPCWriteMatrix(matrix_id, rowIndex, columIndex, value, workerIp):
    with grpc.insecure_channel(f'{workerIp}:50051') as channel:      # auf allen arten unsicher
        stub = Calculate_pb2_grpc.calculateServiceStub(channel)
        request = Calculate_pb2.writeInDbRequest(
            matrixID=matrix_id,
            rowIndex=rowIndex,
            columIndex=columIndex,
            value=value
        )
        response = stub.writeInDb(request)
        return response.message


def createMatrix(row, colum):
    matrix_id = ""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    portNr = 8000
    try:
        sock.connect(('http-server', portNr))
        #row = random.randint(1, 10)
        #colum = random.randint(1, 10)
        json_data = f'{{"row": {row}, "colum": {colum}}}'
        request = (
            "POST /vs/matrix HTTP/1.1\r\n"
            "Host: database\r\n"
            "Content-Type: application/json\r\n"
            f"Content-Length: {len(json_data)}\r\n"
            "\r\n"
            f"{json_data}"
        )
        sock.sendall(request.encode('utf-8'))
        response = sock.recv(1024)
        response_decoded = response.decode()
        print(response.decode())
        if "\r\n\r\n" in response_decoded:
            body = response_decoded.split("\r\n\r\n", 1)[1]
            response_json = json.loads(body)
            matrix_id = response_json.get("matrixID")
    except Exception as e:
        print(f"An error occurred: {e}")

    sock.close()
    return int(matrix_id)
