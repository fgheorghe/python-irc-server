"""
IRC SQUIT command implementation
RFC 1459 Section 4.1.7
"""


class SQUITCommand:
    def __init__(self, server_name, comment):
        self.server_name = server_name
        self.comment = comment

    def validate(self):
        if not all([self.server_name, self.comment]):
            return False
        return True

    def execute(self, server, client_socket, address):
        if not server._is_operator(address):
            server._send_numeric(client_socket, address, 481,
                                 ":Permission Denied- You're not an IRC operator")
            return
        # Single server implementation
        server._send_numeric(client_socket, address, 402,
                             f"{self.server_name} :No such server")

    def to_irc_string(self):
        return f"SQUIT {self.server_name} :{self.comment}"
