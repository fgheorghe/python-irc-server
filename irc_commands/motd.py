"""
IRC MOTD command implementation
RFC 1459 - Numeric replies 375 (RPL_MOTDSTART), 372 (RPL_MOTD), 376 (RPL_ENDOFMOTD), 422 (ERR_NOMOTD)
"""
import os


class MOTDCommand:
    def __init__(self, server_target=None):
        self.server_target = server_target

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        motd_path = getattr(server, 'motd_file', None)

        if not motd_path or not os.path.isfile(motd_path):
            server._send_numeric(client_socket, address, 422,
                                 ":MOTD File is missing")
            return

        try:
            with open(motd_path, 'r') as f:
                lines = f.readlines()
        except Exception:
            server._send_numeric(client_socket, address, 422,
                                 ":MOTD File is missing")
            return

        server._send_numeric(client_socket, address, 375,
                             f":- {server.server_name} Message of the day - ")
        for line in lines:
            server._send_numeric(client_socket, address, 372,
                                 f":- {line.rstrip()}")
        server._send_numeric(client_socket, address, 376,
                             ":End of /MOTD command")

    def to_irc_string(self):
        if self.server_target:
            return f"MOTD {self.server_target}"
        return "MOTD"
