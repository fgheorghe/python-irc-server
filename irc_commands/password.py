"""
IRC PASS command implementation
RFC 1459 Section 4.1.1
"""


class PASSWORDCommand:
    def __init__(self, password):
        self.password = password

    def validate(self):
        if not self.password:
            return False
        return True

    def execute(self, server, client_socket, address):
        with server.lock:
            server.clients[address]['password'] = self.password

    def to_irc_string(self):
        return f"PASS {self.password}"
