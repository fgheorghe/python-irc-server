"""
ISON command implementation according to RFC 1459 Section 5.8
"""


class ISONCommand:
    def __init__(self, nicknames):
        self.nicknames = nicknames

    def validate(self):
        if not self.nicknames:
            return False
        return True

    def execute(self, server, client_socket, address):
        nicks = self.nicknames.split()
        online = [nick for nick in nicks if nick.lower() in server.nicknames]
        server._send_numeric(client_socket, address, 303,
                             f":{' '.join(online)}")

    def to_irc_string(self):
        return f"ISON {self.nicknames}"
