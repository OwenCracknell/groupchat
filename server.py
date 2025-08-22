import sqlite3
import socket, ssl
import json
import threading
import hashlib
import bcrypt

serverIP = "127.0.0.1" #loopback
serverPort = 4300

clientTimeoutRate = 300 # seconds

def commandPrompt():
    while True:
        command = input("> ")
        if command == "addUser":
            username = input("Enter username: ")
            password = input("Enter password: ")
            addUser(username, password)
        else:
            print("Unknown command")

#define connection and cursor

#connection used to connect to db
connection = sqlite3.connect("users.db")

#cursor used to create and motify tables within db

cursor = connection.cursor()

createUserTableCommand = """CREATE TABLE IF NOT EXISTS
users(username TEXT PRIMARY KEY, passhash TEXT)"""

cursor.execute(createUserTableCommand)

def addUser(username, passwrd):
    with sqlite3.connect("users.db") as connection:
        cursor = connection.cursor()
        passhash = bcrypt.hashpw(passwrd.encode(), bcrypt.gensalt()) #generate hash password
        cursor.execute(f"INSERT OR IGNORE INTO users VALUES (?, ?)", (username, passhash))
        connection.commit();

def login(username, providedPass, ip):
    with sqlite3.connect("users.db") as connection:
        cursor = connection.cursor()
        cursor.execute(f"SELECT passhash FROM users WHERE username = ?", (username,))
        correctPassHash = cursor.fetchone()
        if correctPassHash is None: #username not found
            return False
        correctPassHash = correctPassHash[0] #extract hash from tuple
        if bcrypt.checkpw(providedPass.encode(), correctPassHash): #bcrypt handles salt
            return True
        return False

#tcp sockets
connectedClientSockets = []

def sendMessage(user, message):
    disconected = []
    message = f"{user}:   {message}"
    message = message.encode()
    for sock in connectedClientSockets:
        try:
            sock.sendall(message)
        except (BrokenPipeError, ConnectionResetError, OSError): # errors related to socket disconnection
            disconected.append(sock)
    for sock in disconected:
        connectedClientSockets.remove(sock)
        sendMessage("Server", f"a user has disconnected")

def handleClient(clientSocket, addr):
    loggedIn = False
    failedLoginAttempts = 0
    with clientSocket:
        clientSocket.settimeout(clientTimeoutRate)
        print(f"{addr} connected")

        while failedLoginAttempts < 3:
            try:
                data = clientSocket.recv(1024)
                data = data.decode() #from bytes to string
                if not data: #client closed connection
                    break
                elif data == "*----quit----*" and loggedIn == True:
                    exitMessage = f"{user} has left the chat"
                    sendMessage("Server", exitMessage)
                    connectedClientSockets.remove(clientSocket)
                    break
            except (BrokenPipeError, ConnectionResetError, OSError): #errors related to socket disconnection
                connectedClientSockets.remove(clientSocket)
                break

            if loggedIn != True:
                try:
                    creds = json.loads(data)

                    user = creds.get("user")
                    passwrd = creds.get("pass")

                    if user and passwrd:
                        if login(user, passwrd, addr):
                            clientSocket.sendall(b"login successful, Welcome")
                            print(f"{user} loggedIn with ip: {addr}")
                            loggedIn = True
                            connectedClientSockets.append(clientSocket)

                        else:
                            clientSocket.sendall(b"login failed")
                            print("login failed")
                            failedLoginAttempts = failedLoginAttempts +1
                    else:
                        clientSocket.sendall(b"incorrect formmat")
                        print("login incorrect formmat")
                        failedLoginAttempts = failedLoginAttempts +1
                except json.JSONDecodeError:
                    clientSocket.sendall(b"invalid login request, please login")
                    print("login invalid login request")
                    failedLoginAttempts = failedLoginAttempts +1
            else:
                sendMessage(user, data)

commandThread = threading.Thread(target=commandPrompt)
commandThread.start()

#ssl certification
context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
context.load_cert_chain(certfile="server.crt", keyfile="server.key")

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:

    sock.bind((serverIP, serverPort))

    sock.listen()
    with context.wrap_socket(sock, server_side=True) as ssock:
        while True:
            try:
                conn, addr = ssock.accept()
                clientThread = threading.Thread(target=handleClient, args=(conn, addr))
                clientThread.start()
            #close client sockets and sqlite connection on keyboard interrupt
            except (KeyboardInterrupt):
                for clientSocket in connectedClientSockets: 
                    clientSocket.close()
                connection.close()
                break