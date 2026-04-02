"""
IRC PING command implementation
RFC 1459 Section 4.6.2
"""


class PINGCommand:
    def __init__(self, server1, server2=None):
        self.server1 = server1
        self.server2 = server2

    def validate(self):
        if not self.server1:
            return False
        return True

    def execute(self, server, client_socket, address):
        server._send(client_socket,
                      f":{server.server_name} PONG {server.server_name} :{self.server1}\r\n")

    def to_irc_string(self):
        if self.server2:
            return f"PING {self.server1} {self.server2}"
        return f"PING {self.server1}"
