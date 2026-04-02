"""
RESTART command implementation according to RFC 1459 Section 5.3
"""


class RESTARTCommand:
    def __init__(self):
        pass

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        if not server._is_operator(address):
            server._send_numeric(client_socket, address, 481,
                                 ":Permission Denied- You're not an IRC operator")
            return
        for addr, client in server.clients.items():
            server._send(client['socket'],
                         f":{server.server_name} NOTICE "
                         f"{client['nickname'] or '*'} :Server restarting\r\n")

    def to_irc_string(self):
        return "RESTART"
