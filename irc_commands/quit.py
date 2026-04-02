"""
IRC QUIT command implementation
RFC 1459 Section 4.1.6
"""


class QUITCommand:
    def __init__(self, quit_message=None):
        self.quit_message = quit_message or "Client quit"

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        with server.lock:
            server._add_whowas(address)
            server._remove_client_from_channels(address, self.quit_message)

            nick = server._get_nick(address)
            if nick != '*':
                nick_lower = nick.lower()
                if (nick_lower in server.nicknames and
                        server.nicknames[nick_lower] == address):
                    del server.nicknames[nick_lower]

            if address in server.clients:
                del server.clients[address]

        server._send(client_socket,
                     f"ERROR :Closing Link: {address[0]} ({self.quit_message})\r\n")
        try:
            client_socket.close()
        except Exception:
            pass

    def to_irc_string(self):
        return f"QUIT :{self.quit_message}"
