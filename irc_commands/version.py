"""
IRC VERSION command implementation
RFC 1459 Section 4.3.1
"""


class VERSIONCommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        server._send_numeric(client_socket, address, 351,
                             f"{server.server_version}.0 {server.server_name} "
                             f":RFC 1459 compliant IRC server")

    def to_irc_string(self):
        if self.server_target:
            return f"VERSION {self.server_target}"
        return "VERSION"
