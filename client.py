import socket, ssl
import json
import threading
import sys

serverIP = "127.0.0.1"  # The server's hostname or IP address
serverPort = 4300  # The port used by the server

def sendUserCreds(sock):
    print("     Login       ")
    user = input("Username: ")
    passwrd = input("Password:   ")
    creds = '{"user":"'+ user +'", "pass":"'+ passwrd +'"}'
    print("logging in as: "+creds)
    sock.sendall(creds.encode())

    message = sock.recv(1024).decode()

    if message == "login successful, Welcome":
        print(message)
        return True
    else:
        print(message)
        return False
    

def receiveMessage(sock):
    while True:
        try:
            message = sock.recv(1024).decode()
            if message and message != "login failed":
                sys.stdout.write('\r' + ' ' * 80 + '\r')
                print(message)
                sys.stdout.write("> ")
                sys.stdout.flush()
            elif message:
                print("login failed, incorrect username or password")
                sendUserCreds(sock)
            else:
                print("Error while receiving message")
                break
        except:
            print("Connection closed by server")
            break

#ssl certification setup
context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
#turns off verification as we are using self-signed certificates
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    with context.wrap_socket(sock, server_hostname=serverIP) as ssock:
        ssock.connect((serverIP, serverPort))

        while True:
            if sendUserCreds(ssock):
                break

        receiveMessageThread = threading.Thread(target=receiveMessage, args=(ssock,))
        receiveMessageThread.start()

        while True:
            try:
                message = input("> ")
                if message == "/quit":
                    ssock.sendall(b"*----quit----*")
                    break
                ssock.sendall(message.encode())
            except KeyboardInterrupt:
                ssock.sendall(b"*----quit----*")
                break
    

