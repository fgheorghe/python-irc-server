"""
IRC PONG command implementation
RFC 1459 Section 4.6.3
"""
import time


class PONGCommand:
    def __init__(self, daemon, daemon2=None):
        self.daemon = daemon
        self.daemon2 = daemon2

    def validate(self):
        if not self.daemon:
            return False
        return True

    def execute(self, server, client_socket, address):
        if address in server.clients:
            server.clients[address]['last_activity'] = time.time()

    def to_irc_string(self):
        if self.daemon2:
            return f"PONG {self.daemon} {self.daemon2}"
        return f"PONG {self.daemon}"
