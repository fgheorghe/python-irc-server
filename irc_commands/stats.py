"""
IRC STATS command implementation
RFC 1459 Section 4.3.2
"""


class STATSCommand:
    def __init__(self, query=None, server_target=None):
        self.query = query
        self.server_target = server_target

    def validate(self):
        if self.query and len(self.query) != 1:
            return False
        return True

    def execute(self, server, client_socket, address):
        if self.query == 'u':
            server._send_numeric(client_socket, address, 242,
                                 f":Server Up since {server.server_created}")
        elif self.query == 'm':
            for cmd, count in sorted(server.command_stats.items()):
                server._send_numeric(client_socket, address, 212,
                                     f"{cmd} {count}")
        elif self.query == 'l':
            for addr, client in server.clients.items():
                nick = client.get('nickname', '*')
                server._send_numeric(client_socket, address, 211,
                                     f"{nick}[{addr[0]}] 0 0 0 0 0 0")
        server._send_numeric(client_socket, address, 219,
                             f"{self.query or '*'} :End of /STATS report")

    def to_irc_string(self):
        if self.server_target:
            return f"STATS {self.query} {self.server_target}"
        if self.query:
            return f"STATS {self.query}"
        return "STATS"
