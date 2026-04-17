import socket


def send_udp_packet():
    server_address = ('127.0.0.1', 8888)

    message = "Hallo, ich bin das UDP-Paket!"

    # Erstellen des UDP-Sockets
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        # Nachricht an die Zieladresse senden
        print(f"Sende Nachricht an {server_address}: {message}")
        sock.sendto(message.encode(), server_address)

        # Antwort vom Server empfangen (optional)
        data, _ = sock.recvfrom(1024)
        print("Antwort vom Server:", data.decode())
    except Exception as e:
        print("Fehler beim Senden:", e)
    finally:
        sock.close()

send_udp_packet()
