import socket
import psycopg2
import json
import re

connectNumWorkers = 5


# GET localhost:8000/vs/matrix
# GET localhost:8000/vs/matrix/:matrixID
# POST localhost:8000/vs/matrix
# POST localhost:8000/vs/matrix/:matrixID/values

def createMatrixValues(matrixID, rows, columns, value):
    connection = psycopg2.connect(
        database="Verteilte",
        user="Systeme",
        password="Antenne123.",
        host="database",
        port=5432
    )
    cursor = connection.cursor()
    cursor.execute("INSERT INTO matrixvalues (matrixid, reihenindex, spaltenindex, values) VALUES "
                   "(%s, %s, %s, %s);", (matrixID, rows, columns, value))
    connection.commit()
    cursor.close()
    connection.close()
    result = {
        "matrixID": matrixID,
    }
    jsonString = json.dumps(result)
    return jsonString


def createMatrix(rows, columns):
    connection = psycopg2.connect(
        database="Verteilte",
        user="Systeme",
        password="Antenne123.",
        host="database",
        port=5432
    )
    cursor = connection.cursor()
    cursor.execute("INSERT INTO Metadaten (zeilen, spalten) VALUES (%s, %s) RETURNING matrixid;", (rows, columns))
    matrixID = cursor.fetchone()[0]
    connection.commit()
    cursor.close()
    connection.close()
    result = {
       "matrixID": matrixID  # rows & columns nicht übergeben aber weil sie vom Controller angefragt werden & er es weiß
    }
    jsonString = json.dumps(result)
    return jsonString



def getMatrix(matrixID):
    connection = psycopg2.connect(
        database="Verteilte",
        user="Systeme",
        password="Antenne123.",
        host="database",
        port=5432
    )
    cursor = connection.cursor()
    cursor.execute("""
    SELECT Metadaten.matrixid,zeilen,spalten,values
    FROM   Metadaten, matrixvalues
    WHERE  Metadaten.matrixid = matrixvalues.matrixid AND Metadaten.matrixid = %s
    """, (matrixID,))
    records = cursor.fetchall()
    data = []
    for row in records:
        data.append(row[3])  # values verändert sich noch
    if not data:
        return "{}"  # return empty json
    cursor.close()
    connection.close()
    result = {
        "matrixID": matrixID,
        "rows": records[0][1],
        "columns": records[0][2],
        "values": data
    }
    jsonString = json.dumps(result)
    return jsonString

def getAllMatrix():
    connection = psycopg2.connect(
        database="Verteilte",
        user="Systeme",
        password="Antenne123.",
        host="database",
        port=5432
    )
    cursor = connection.cursor()
    cursor.execute("SELECT * from Metadaten;")

    # Fetch all rows from database
    records = cursor.fetchall()
    data = []
    for row in records:
        data.append({
            "id": row[0],
            "rows": row[1],
            "columns": row[2]
        })
    cursor.close()
    connection.close()
    jsonString = json.dumps(data)
    return jsonString



def tcpSocket():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    portNr = 8000
    server.bind(('', portNr))
    server.listen(connectNumWorkers)
    # print('Server is listening on port:', portNr)
    while True:
        client, addr = server.accept()   # 3-way handshake
        # print('Connection from:', addr)
        message = client.recv(1024)
        if not message:
            response = "HTTP/1.1 400 Bad Request\r\n\r\n".encode()
            client.send(response)
            client.close()
            continue

        message = message.decode()
        # print('Received message:', message)
        header, body = message.split("\r\n\r\n")
        header = header.split("\r\n")
        if (header and header[0].startswith("GET")):
            print("GET")
            method, path, _ = header[0].split(" ")  # http version is _ not important
            if(path == "/vs/matrix"):
                jsonString = getAllMatrix()
                client.send(
                            f"HTTP/1.1 200 OK\r\n"
                            f"Content-Length: {len(jsonString)}\r\n"
                            f"Content-Type: application/json\r\n\r\n"
                            f"{jsonString}".encode())
                client.close()
                continue
            elif re.match(r'/vs/matrix/\d+', path): #regex for /vs/matrix/:matrixID
                matrix_id = re.findall(r'/vs/matrix/(\d+)', path)[0]
                jsonString = getMatrix(matrix_id)
                client.send(
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Length: {len(jsonString)}\r\n"
                    f"Content-Type: application/json\r\n\r\n"
                    f"{jsonString}".encode())
                client.close()
                continue

        elif header and header[0].startswith("POST"):
            print("POST")
            method, path, _ = header[0].split(" ")
            if(path == "/vs/matrix"):
                readJson = json.loads(body)
                row = readJson["row"]
                colum = readJson["colum"]
                jsonString = createMatrix(row, colum)
                client.send(
                    f"HTTP/1.1 201 Created\r\n"
                    f"Content-Length: {len(jsonString)}\r\n"
                    f"Content-Type: application/json\r\n\r\n"
                    f"{jsonString}".encode())
                client.close()
                continue
            elif re.match(r'/vs/matrix/\d+/values', path):  #regex for /vs/matrix/:matrixID/values
                matrix_id = re.findall(r'/vs/matrix/(\d+)/values', path)[0]
                readJson = json.loads(body)
                row = readJson["row"]
                colum = readJson["colum"]
                value = readJson["value"]
                jsonString = createMatrixValues(matrix_id, row, colum, value)
                client.send(
                    f"HTTP/1.1 201 Created\r\n"
                    f"Content-Length: {len(jsonString)}\r\n"
                    f"Content-Type: application/json\r\n\r\n"
                    f"{jsonString}".encode())
                client.close()
                continue


if __name__ == '__main__':
    tcpSocket()
