"""
USERS command implementation according to RFC 1459 Section 5.5
"""


class USERSCommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        server._send_numeric(client_socket, address, 392, ":UserID   Terminal  Host")
        has_users = False
        for addr, client in server.clients.items():
            if client.get('registered') and client['nickname']:
                has_users = True
                username = client.get('username', '-')
                host = client.get('hostname', '-')
                server._send_numeric(client_socket, address, 393,
                                     ":%-8s %-9s %-8s" % (username, '-', host))
        if not has_users:
            server._send_numeric(client_socket, address, 395, ":Nobody logged in")
        server._send_numeric(client_socket, address, 394, ":End of users")

    def to_irc_string(self):
        if self.server_target:
            return f"USERS {self.server_target}"
        return "USERS"
