"""
IRC CONNECT command implementation
RFC 1459 Section 4.3.5
"""


class CONNECTCommand:
    def __init__(self, target_server=None, port=None, remote_server=None):
        self.target_server = target_server
        self.port = port
        self.remote_server = remote_server

    def validate(self):
        if not self.target_server:
            return False
        return True

    def execute(self, server, client_socket, address):
        if not server._is_operator(address):
            server._send_numeric(client_socket, address, 481,
                                 ":Permission Denied- You're not an IRC operator")
            return
        # Single-server implementation - cannot connect to other servers
        server._send_numeric(client_socket, address, 402,
                             f"{self.target_server} :No such server")

    def to_irc_string(self):
        if self.remote_server:
            return f"CONNECT {self.target_server} {self.port} {self.remote_server}"
        if self.port:
            return f"CONNECT {self.target_server} {self.port}"
        return f"CONNECT {self.target_server}"
