"""Exit 0 for our gateway, 2 for another listener, 3 for a stale/missing socket."""
import socket
import sys

with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
    client.settimeout(2)
    try:
        client.connect(sys.argv[1])
    except (FileNotFoundError, ConnectionRefusedError):
        sys.exit(3)
    client.sendall(b"GET /app/jupyterlab/lab HTTP/1.0\r\nHost: localhost\r\n\r\n")
    status = client.makefile("rb").readline(256).split()
    sys.exit(0 if status[1:2] == [b"403"] else 2)
