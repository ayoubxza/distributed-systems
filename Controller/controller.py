import socket
import time
import threading
import os
import logging
from threading import Thread, Lock
import random
import json
import matrixHandler



activLocker = Lock()
deactivLocker = Lock()
activWorker =[]
deactivWorker =[]
TIMETOSLEEP = 10
PORT = 8888


def is_alive(workerIp):
    with deactivLocker:
        if workerIp in deactivWorker:
            return False
    return True

def getIpAdress():
    _,_,ipAddress = socket.gethostbyname_ex("worker")
    activWorker.extend(ipAddress)

def generate_matrix(rows, cols, min_value=0, max_value=10):
    return [[random.randint(min_value, max_value) for _ in range(cols)] for _ in range(rows)]
def startController():
    getIpAdress()
    healthThread = threading.Thread(target=healthCheck)
    healthThread.daemon = True
    healthThread.start()
    inactiveThread = threading.Thread(target=inactiveCheck)
    inactiveThread.daemon = True
    inactiveThread.start()
    time.sleep(20)
    rows_A, cols_A = 100, 100
    rows_B, cols_B = 100, 100


    A = generate_matrix(rows_A, cols_A)
    B = generate_matrix(rows_B, cols_B)
    startTime = time.time()
    matrixHandler.multiplyMatrix(A, B)
    endTime = time.time()

    print(f"************* DAS ENDE WIR BENÖTIGEN NUR: {(endTime - startTime) * 1000:.3f} MS ***************")




def healthCheck():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(1) # nur eine Sekunde auf antwort warten
    while True:
        for ipAdress in list(activWorker):
            try:
                startTime = time.time()
                message = "Ich bin der Controller, ich brauche ein Lebenssignal pls"
                sock.sendto(message.encode(), (str(ipAdress), PORT))
                data, _ = sock.recvfrom(1024)
                endTime = time.time()
                responseTime = (endTime - startTime) * 1000  # in ms
                logging.debug(responseTime)
            except socket.error as error:
                print(error)
                with activLocker:
                    activWorker.remove(ipAdress)
                with deactivLocker:
                    deactivWorker.append(ipAdress)
                print(deactivWorker)
                print(activWorker)
        time.sleep(TIMETOSLEEP)

def inactiveCheck():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(1)
    while True:
        if deactivWorker:
            for ipAdress in list(deactivWorker):
                try:
                    message = "Ich bin der Controller, ich brauche ein Lebenssignal pls"
                    sock.sendto(message.encode(), (str(ipAdress), PORT))
                    data, _ = sock.recvfrom(1024)
                    print("***********Worker ist wieder da!********")
                    with deactivLocker:
                        deactivWorker.remove(ipAdress)
                    with activLocker:
                        activWorker.append(ipAdress)
                except socket.error as error:
                    print(error)
        time.sleep(TIMETOSLEEP)
