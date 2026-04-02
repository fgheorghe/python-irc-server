"""
IRC INVITE command implementation
RFC 1459 Section 4.2.7
"""


class INVITECommand:
    def __init__(self, nickname, channel):
        self.nickname = nickname
        self.channel = channel

    def validate(self):
        if not self.nickname or not self.channel:
            return False
        if not (self.channel.startswith('#') or self.channel.startswith('&')):
            return False
        if ' ' in self.channel or '\r' in self.channel or '\n' in self.channel:
            return False
        return True

    def execute(self, server, client_socket, address):
        nick_lower = self.nickname.lower()
        if nick_lower not in server.nicknames:
            server._send_numeric(client_socket, address, 401,
                                 f"{self.nickname} :No such nick/channel")
            return

        target_addr = server.nicknames[nick_lower]

        if self.channel in server.channels:
            chan = server.channels[self.channel]

            if address not in chan['members']:
                server._send_numeric(client_socket, address, 442,
                                     f"{self.channel} :You're not on that channel")
                return

            if target_addr in chan['members']:
                server._send_numeric(client_socket, address, 443,
                                     f"{self.nickname} {self.channel} :is already on channel")
                return

            if 'i' in chan.get('modes', set()):
                if address not in chan['operators'] and not server._is_operator(address):
                    server._send_numeric(client_socket, address, 482,
                                         f"{self.channel} :You're not channel operator")
                    return

            with server.lock:
                chan['invite_list'].add(target_addr)

        server._send_numeric(client_socket, address, 341,
                             f"{self.channel} {self.nickname}")

        prefix = server._get_prefix(address)
        target_client = server.clients.get(target_addr)
        if target_client:
            server._send(target_client['socket'],
                         f":{prefix} INVITE {self.nickname} {self.channel}\r\n")

            if target_client.get('away_message'):
                server._send_numeric(client_socket, address, 301,
                                     f"{self.nickname} :{target_client['away_message']}")

    def to_irc_string(self):
        return f"INVITE {self.nickname} {self.channel}"
