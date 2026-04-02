"""
IRC SERVER command implementation
RFC 1459 Section 4.1.4
"""


class SERVERCommand:
    def __init__(self, servername, hopcount, info):
        self.servername = servername
        self.hopcount = hopcount
        self.info = info

    def validate(self):
        if not all([self.servername, self.info]):
            return False
        if not isinstance(self.hopcount, int):
            return False
        return True

    def execute(self, server, client_socket, address):
        # Server-to-server only. Reject from regular clients.
        server._send_numeric(client_socket, address, 462,
                             ":You may not reregister")

    def to_irc_string(self):
        return f"SERVER {self.servername} {self.hopcount} :{self.info}"
