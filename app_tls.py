import socket
import sys
import argparse
import struct
import ssl
import os

def send_message(sock, message):
    encoded_message = message.encode('utf-8')
    prefix = struct.pack('!I', len(encoded_message))
    sock.sendall(prefix + encoded_message)

def receive_message(sock):
    prefix_data = receive_all(sock, 4)
    if not prefix_data:
        return None
    message_length = struct.unpack('!I', prefix_data)[0]
    return receive_all(sock, message_length).decode('utf-8')

def receive_all(sock, n):
    buffer = bytearray()
    while len(buffer) < n:
        packet = sock.recv(n - len(buffer))
        if not packet:
            return None
        buffer.extend(packet)
    return buffer

def tcp_server(host, port, certfile, keyfile):
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    
    try:
        context.load_cert_chain(certfile=certfile, keyfile=keyfile)
    except FileNotFoundError:
        print(f"Error: Certificate or key file not found.")
        sys.exit(1)
    
    keylog_file = os.environ.get('SSLKEYLOGFILE')
    if keylog_file:
        print(f"Keylog file: {keylog_file}")
        context.keylog_filename = keylog_file

    socket_listening = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    socket_listening.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    socket_listening.bind((host, port))
    socket_listening.listen(5)
    print(f"TCP-TLS Server started on {host}:{port}")
    
    while True:
        client_socket, client_address = socket_listening.accept()
        print(f"Connection from {client_address}")
        try:
            with context.wrap_socket(client_socket, server_side=True) as ssock:
                while True:
                    received_message = receive_message(ssock)
                    if received_message is None:
                        print(f"Connection with client {client_address} closed.")
                        break
                    print(f"Got ({len(received_message)} bytes): {received_message[:70]}...")
                    answer = input("Enter answer: ")
                    send_message(ssock, answer)
        except ssl.SSLError as e:
            print(f"SSL Error: {e}")
        except ConnectionResetError:
            print(f"Connection with {client_address} reset.")
        print("Server is ready for new connection.")

def tcp_client(host, port, ca_cert=None):
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
    context.check_hostname = True

    if ca_cert:
        context.load_verify_locations(cafile=ca_cert)
    
    keylog_file = os.environ.get('SSLKEYLOGFILE')
    if keylog_file:
        print(f"Keylog file: {keylog_file}")
        context.keylog_filename = keylog_file

    socket_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        with context.wrap_socket(socket_client, server_hostname=host) as ssock:
            ssock.connect((host, port))
            print(f"Successfully connected to {host}:{port} over TLS")
            
            while True:
                message = input("Enter message or 'exit' or 'large': ")
                if message.lower() == 'exit':
                    break
                
                payload = message
                if message.lower() == 'large':
                    payload = 'Z' * 300000
                
                send_message(ssock, payload)
                
                server_answer = receive_message(ssock)
                if server_answer is None:
                    print("Server closed the connection.")
                    break
                print(f"Server answer: {server_answer}")

    except ConnectionRefusedError:
        print(f"Error: Connection refused. Is the server running on {host}:{port}?")
    except ssl.SSLCertVerificationError as e:
        print(f"Error: SSL Certificate verification failed: {e}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('role', choices=['server', 'client'])
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=9999)
    parser.add_argument('--cert')
    parser.add_argument('--key')
    parser.add_argument('--ca-cert')
    
    args = parser.parse_args()

    if args.role == "server":
        if not args.cert or not args.key:
            parser.error("For server role, --cert and --key are required.")
        tcp_server(args.host, args.port, args.cert, args.key)
    elif args.role == "client":
        tcp_client(args.host, args.port, args.ca_cert)