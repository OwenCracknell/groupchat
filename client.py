import socket, ssl
import json
import threading
import sys
from websockets.sync.server import serve

serverIP = "127.0.0.1"  # server hostname or ip, loopback for now
serverPort = 4300

websocketPort = 4301  # port for frontend websocket

def sendUserCreds(sock, user, passwrd):
    creds = '{"user":"'+ user +'", "pass":"'+ passwrd +'"}'
    sock.sendall(creds.encode())

    message = sock.recv(1024).decode()

    if message == "login successful, Welcome":
        return True
    else:
        return False
    

def receiveMessage(sock, websocket, stopEvent):
    while not stopEvent.is_set():
        try:
            message = sock.recv(1024).decode()
            if message: #message received successfully 
                #send message to websocket
                websocket.send(json.dumps({"type": "message", "content": message}))
                pass

            else: #recieved no data
                #send error on websocket
                websocket.send(json.dumps({"type": "error", "message": "Error while receiving message"}))
                break
        except:
            #send connection closed on websocket
            websocket.send(json.dumps({"type": "error", "message": "Connection closed by server"}))
            break

#ssl certification setup
context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
#turns off verification as we are using self-signed certificates
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

def websocketHandler(websocket):
    #recives message user wants to send from front end and sends it
    #also starts recive message threads

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with context.wrap_socket(sock, server_hostname=serverIP) as ssock:
            ssock.connect((serverIP, serverPort))

            #stop event to signal threads to stop when exiting
            stopEvent = threading.Event()

            receiveMessageThread = threading.Thread(target=receiveMessage, args=(ssock, websocket, stopEvent))
            receiveMessageThread.start()

            while True:
                try:
                    for message in websocket:
                        try:
                            jsonMessage = json.loads(message)
                            #login recieved
                            if jsonMessage.get("type") == "login":
                                if sendUserCreds(ssock, jsonMessage.get("user"), jsonMessage.get("passwrd")):
                                    websocket.send(json.dumps({"type": "login", "status": "success"}))
                                else:
                                    websocket.send(json.dumps({"type": "login", "status": "failed"}))
                            #message recieved
                            elif jsonMessage.get("type") == "message":
                                ssock.sendall(jsonMessage.get("content").encode())

                        except json.JSONDecodeError:
                            print("Invalid JSON received")
                            #send error on websocket
                            websocket.send(json.dumps({"type": "error", "message": "Invalid JSON"}))
                except KeyboardInterrupt:
                    stopEvent.set()
                    receiveMessageThread.join()
                    ssock.sendall(b"*----quit----*")
                    break

with serve(websocketHandler, "localhost", websocketPort) as server:
    server.serve_forever()

    

