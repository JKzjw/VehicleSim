"""Minimal HTTP CONNECT proxy with host-to-IP overrides for Git HTTPS."""

import argparse
import socket
import threading


HOST_OVERRIDES = {
    "github.com": "140.82.114.3",
    "api.github.com": "140.82.114.6",
    "codeload.github.com": "140.82.114.9",
    "media.githubusercontent.com": "185.199.108.154",
    "raw.githubusercontent.com": "185.199.108.133",
    "objects.githubusercontent.com": "185.199.108.133",
}


def relay(source, destination):
    try:
        while True:
            data = source.recv(65536)
            if not data:
                break
            destination.sendall(data)
    except OSError:
        pass
    finally:
        try:
            destination.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def handle_client(client):
    upstream = None
    try:
        request = b""
        while b"\r\n\r\n" not in request and len(request) < 65536:
            chunk = client.recv(4096)
            if not chunk:
                return
            request += chunk
        first_line = request.split(b"\r\n", 1)[0].decode(
            "ascii",
            errors="replace",
        )
        method, authority, _version = first_line.split(" ", 2)
        if method != "CONNECT":
            client.sendall(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n")
            return
        host, port_text = authority.rsplit(":", 1)
        port = int(port_text)
        upstream_address = HOST_OVERRIDES.get(host, host)
        upstream = socket.create_connection((upstream_address, port), timeout=30)
        client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        threading.Thread(
            target=relay,
            args=(client, upstream),
            daemon=True,
        ).start()
        relay(upstream, client)
    except Exception as error:
        print(f"proxy_error={error}", flush=True)
    finally:
        try:
            client.close()
        except OSError:
            pass
        if upstream:
            try:
                upstream.close()
            except OSError:
                pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=17897)
    arguments = parser.parse_args()
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", arguments.port))
    server.listen(32)
    print(f"proxy_ready=127.0.0.1:{arguments.port}", flush=True)
    while True:
        client, _address = server.accept()
        threading.Thread(
            target=handle_client,
            args=(client,),
            daemon=True,
        ).start()


main()
