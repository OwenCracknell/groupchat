import socket
import json
import threading
import sys

serverIP = "127.0.0.1"  # The server's hostname or IP address
serverPort = 4301  # The port used by the server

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


     
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.connect((serverIP, serverPort))
    
    while True:
        if sendUserCreds(sock):
            break

    
    receiveMessageThread = threading.Thread(target=receiveMessage, args=(sock,))
    receiveMessageThread.start()

    while True:
        try:
            message = input("> ")
            if message == "/quit":
                sock.sendall(b"*----quit----*")  
                break
            #will only send if its done twice i dont know if its a loop back issue or what
            sock.sendall(message.encode())
        except KeyboardInterrupt:
            sock.sendall(b"*----quit----*")
            break
    

