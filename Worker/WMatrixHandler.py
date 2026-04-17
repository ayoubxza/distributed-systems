import socket
import random
import json
import grpc
from concurrent import futures
import Calculate_pb2
import Calculate_pb2_grpc
import worker
import lamport_handler


class Calculator(Calculate_pb2_grpc.calculateService):   #Vererbung
    def calculate(self, request, context):
        row = request.row
        colum = request.colum
        result = 0
        if len(row) != len(colum):
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            return Calculate_pb2.calculateResponse(result = -1)
        for i in range(len(row)):
            result = row[i] * colum[i] + result
        return Calculate_pb2.calculateResponse(result = result)



    def writeInDb(self, request, context):
        matrixID = request.matrixID
        rowIndex = request.rowIndex
        columIndex = request.columIndex
        value = request.value
        print(f"matrixID: {matrixID}, rowIndex: {rowIndex} , colIndex: {columIndex} , value: {value}")
        request = lamport_handler.DatabaseRequest(
            matrix_id=matrixID,
            row=rowIndex,
            col=columIndex,
            value=value
        )
        lamport_handler.backlog.put(request)
        #worker.writeMatrix(matrixID, rowIndex, columIndex, value)  # in database schreiben

        return Calculate_pb2.writeInDbResponse(message = "MatrixID: "
                                                         + str(matrixID) + " RowIndex: "
                                                         + str(rowIndex) + " ColumIndex: "
                                                         + str(columIndex) + " Value: "
                                                         + str(value))

def serve(rpc_port):    #Verbindungsaufbau
    server = grpc.server(thread_pool=futures.ThreadPoolExecutor(max_workers=1))
    Calculate_pb2_grpc.add_calculateServiceServicer_to_server(
        Calculator(),
        server
    )

    server.add_insecure_port(f"[::]:{rpc_port}")
    server.start()
    server.wait_for_termination()
