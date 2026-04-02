"""
IRC TIME command implementation
RFC 1459 Section 4.3.4
"""
import time


class TIMECommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        server._send_numeric(client_socket, address, 391,
                             f"{server.server_name} "
                             f":{time.strftime('%A %B %d %Y -- %H:%M %z')}")

    def to_irc_string(self):
        if self.server_target:
            return f"TIME {self.server_target}"
        return "TIME"
