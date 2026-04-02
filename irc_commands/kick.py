"""
IRC KICK command implementation
RFC 1459 Section 4.2.8
"""


class KICKCommand:
    def __init__(self, channel, user, comment=None):
        self.channel = channel
        self.user = user
        self.comment = comment

    def validate(self):
        if not self.channel or not self.user:
            return False
        if not (self.channel.startswith('#') or self.channel.startswith('&')):
            return False
        if ' ' in self.channel or '\r' in self.channel or '\n' in self.channel:
            return False
        return True

    def execute(self, server, client_socket, address):
        if self.channel not in server.channels:
            server._send_numeric(client_socket, address, 403,
                                 f"{self.channel} :No such channel")
            return

        chan = server.channels[self.channel]

        if address not in chan['operators'] and not server._is_operator(address):
            server._send_numeric(client_socket, address, 482,
                                 f"{self.channel} :You're not channel operator")
            return

        if address not in chan['members']:
            server._send_numeric(client_socket, address, 442,
                                 f"{self.channel} :You're not on that channel")
            return

        target_lower = self.user.lower()
        if target_lower not in server.nicknames:
            server._send_numeric(client_socket, address, 401,
                                 f"{self.user} :No such nick/channel")
            return

        target_addr = server.nicknames[target_lower]
        if target_addr not in chan['members']:
            server._send_numeric(client_socket, address, 441,
                                 f"{self.user} {self.channel} :They aren't on that channel")
            return

        comment = self.comment or server._get_nick(address)
        prefix = server._get_prefix(address)
        kick_msg = f":{prefix} KICK {self.channel} {self.user} :{comment}\r\n"
        server._send_to_channel(self.channel, kick_msg)

        with server.lock:
            chan['members'].discard(target_addr)
            chan['operators'].discard(target_addr)
            chan['voiced'].discard(target_addr)
            if not chan['members']:
                del server.channels[self.channel]

    def to_irc_string(self):
        if self.comment:
            return f"KICK {self.channel} {self.user} :{self.comment}"
        return f"KICK {self.channel} {self.user}"
