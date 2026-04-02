"""
IRC TRACE command implementation
RFC 1459 Section 4.3.6
"""


class TRACECommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        for addr, client in server.clients.items():
            if not client.get('registered'):
                server._send_numeric(client_socket, address, 203,
                                     f"???? 0 [{addr[0]}]")
            elif 'o' in client.get('modes', set()):
                server._send_numeric(client_socket, address, 204,
                                     f"Oper 0 {client['nickname']}")
            else:
                server._send_numeric(client_socket, address, 205,
                                     f"User 0 {client['nickname']}")
        num_clients = sum(1 for c in server.clients.values() if c.get('registered'))
        server._send_numeric(client_socket, address, 206,
                             f"Serv 0 {num_clients}S 0C "
                             f"{server.server_name} *!*@{server.server_name}")

    def to_irc_string(self):
        if self.server_target:
            return f"TRACE {self.server_target}"
        return "TRACE"
