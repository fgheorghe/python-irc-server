"""
IRC LINKS command implementation
RFC 1459 Section 4.3.3
"""
import fnmatch


class LINKSCommand:
    def __init__(self, remote_server=None, server_mask=None):
        self.remote_server = remote_server
        self.server_mask = server_mask

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        mask = self.server_mask or '*'
        if fnmatch.fnmatch(server.server_name.lower(), mask.lower()):
            server._send_numeric(client_socket, address, 364,
                                 f"{mask} {server.server_name} :0 {server.server_version}")
        server._send_numeric(client_socket, address, 365,
                             f"{mask} :End of /LINKS list")

    def to_irc_string(self):
        if self.remote_server and self.server_mask:
            return f"LINKS {self.remote_server} {self.server_mask}"
        if self.server_mask:
            return f"LINKS {self.server_mask}"
        return "LINKS"
