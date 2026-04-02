"""
KILL command implementation according to RFC 1459 Section 4.6.1
"""


class KILLCommand:
    def __init__(self, nickname, comment):
        self.nickname = nickname
        self.comment = comment

    def validate(self):
        if not self.nickname or not self.comment:
            return False
        return True

    def execute(self, server, client_socket, address):
        if not server._is_operator(address):
            server._send_numeric(client_socket, address, 481,
                                 ":Permission Denied- You're not an IRC operator")
            return

        nick_lower = self.nickname.lower()
        if nick_lower not in server.nicknames:
            server._send_numeric(client_socket, address, 401,
                                 f"{self.nickname} :No such nick/channel")
            return

        target_addr = server.nicknames[nick_lower]
        target_client = server.clients.get(target_addr)
        if not target_client:
            return

        prefix = server._get_prefix(address)
        server._send(target_client['socket'],
                     f":{prefix} KILL {self.nickname} :{self.comment}\r\n")

        with server.lock:
            server._add_whowas(target_addr)
            server._remove_client_from_channels(target_addr,
                                                 f"Killed ({self.comment})")
            if nick_lower in server.nicknames:
                del server.nicknames[nick_lower]
            if target_addr in server.clients:
                del server.clients[target_addr]

        try:
            target_client['socket'].close()
        except Exception:
            pass

    def to_irc_string(self):
        return f"KILL {self.nickname} :{self.comment}"
