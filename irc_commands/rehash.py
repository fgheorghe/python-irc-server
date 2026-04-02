"""
REHASH command implementation according to RFC 1459 Section 5.2
"""


class REHASHCommand:
    def __init__(self):
        pass

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        if not server._is_operator(address):
            server._send_numeric(client_socket, address, 481,
                                 ":Permission Denied- You're not an IRC operator")
            return
        server._load_config()
        server._send_numeric(client_socket, address, 382,
                             f"{server.config_path} :Rehashing")

    def to_irc_string(self):
        return "REHASH"
