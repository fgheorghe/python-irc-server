"""
AWAY command implementation according to RFC 1459 Section 5.1
"""


class AWAYCommand:
    def __init__(self, message=None):
        self.message = message

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        with server.lock:
            server.clients[address]['away_message'] = self.message

        if self.message:
            server._send_numeric(client_socket, address, 306,
                                 ":You have been marked as being away")
        else:
            server._send_numeric(client_socket, address, 305,
                                 ":You are no longer marked as being away")

    def to_irc_string(self):
        if self.message:
            return f"AWAY :{self.message}"
        return "AWAY"
