"""
IRC ADMIN command implementation
RFC 1459 Section 4.3.7
"""


class ADMINCommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        server._send_numeric(client_socket, address, 256,
                             f"{server.server_name} :Administrative info")
        server._send_numeric(client_socket, address, 257,
                             f":{server.admin_info['location1']}")
        server._send_numeric(client_socket, address, 258,
                             f":{server.admin_info['location2']}")
        server._send_numeric(client_socket, address, 259,
                             f":{server.admin_info['email']}")

    def to_irc_string(self):
        if self.server_target:
            return f"ADMIN {self.server_target}"
        return "ADMIN"
