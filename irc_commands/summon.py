"""
SUMMON command implementation according to RFC 1459 Section 5.4
"""


class SUMMONCommand:
    def __init__(self, user, server=None):
        self.user = user
        self.server = server

    def validate(self):
        if not self.user:
            return False
        return True

    def execute(self, server, client_socket, address):
        server._send_numeric(client_socket, address, 445,
                             ":SUMMON has been disabled")

    def to_irc_string(self):
        if self.server:
            return f"SUMMON {self.user} {self.server}"
        return f"SUMMON {self.user}"
