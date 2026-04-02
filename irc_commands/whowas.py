"""
WHOWAS command implementation according to RFC 1459 Section 4.5.3
"""


class WHOWASCommand:
    def __init__(self, nickname, count=None, server_target=None):
        self.nickname = nickname
        self.count = count
        self.server_target = server_target

    def validate(self):
        if not self.nickname:
            return False
        return True

    def execute(self, server, client_socket, address):
        matches = [entry for entry in reversed(server.whowas_history)
                   if entry['nickname'].lower() == self.nickname.lower()]

        if self.count:
            try:
                limit = int(self.count)
                if limit > 0:
                    matches = matches[:limit]
            except ValueError:
                pass

        if not matches:
            server._send_numeric(client_socket, address, 406,
                                 f"{self.nickname} :There was no such nickname")
        else:
            for entry in matches:
                server._send_numeric(client_socket, address, 314,
                                     f"{entry['nickname']} {entry['username']} "
                                     f"{entry['hostname']} * :{entry['realname']}")
                server._send_numeric(client_socket, address, 312,
                                     f"{entry['nickname']} {entry['server']} :*")

        server._send_numeric(client_socket, address, 369,
                             f"{self.nickname} :End of WHOWAS")

    def to_irc_string(self):
        if self.server_target:
            return f"WHOWAS {self.nickname} {self.count} {self.server_target}"
        if self.count:
            return f"WHOWAS {self.nickname} {self.count}"
        return f"WHOWAS {self.nickname}"
