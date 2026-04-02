"""
IRC INFO command implementation
RFC 1459 Section 4.3.8
"""


class INFOCommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        info_lines = [
            f"RFC 1459 compliant IRC server",
            f"Version: {server.server_version}",
            f"Created: {server.server_created}",
            f"Running on: {server.server_name}",
        ]
        for line in info_lines:
            server._send_numeric(client_socket, address, 371, f":{line}")
        server._send_numeric(client_socket, address, 374, ":End of /INFO list")

    def to_irc_string(self):
        if self.server_target:
            return f"INFO {self.server_target}"
        return "INFO"
