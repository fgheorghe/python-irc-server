"""
IRC OPER command implementation
RFC 1459 Section 4.1.5
"""


class OPERCommand:
    def __init__(self, user, password):
        self.user = user
        self.password = password

    def validate(self):
        if not all([self.user, self.password]):
            return False
        return True

    def execute(self, server, client_socket, address):
        if (self.user not in server.oper_credentials or
                server.oper_credentials[self.user] != self.password):
            server._send_numeric(client_socket, address, 464,
                                 ":Password incorrect")
            return
        with server.lock:
            server.clients[address]['modes'].add('o')
        server._send_numeric(client_socket, address, 381,
                             ":You are now an IRC operator")

    def to_irc_string(self):
        return f"OPER {self.user} {self.password}"
