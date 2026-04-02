"""
IRC NICK command implementation
RFC 1459 Section 4.1.2
"""


class NICKCommand:
    def __init__(self, nickname, hopcount=None):
        self.nickname = nickname
        self.hopcount = hopcount

    def validate(self, max_length=9):
        if not self.nickname:
            return False
        if len(self.nickname) > max_length:
            return False
        # First character must be a letter per RFC 1459 section 2.3.1
        if not self.nickname[0].isalpha():
            return False
        valid_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-[]\\`^{}"
        for char in self.nickname:
            if char not in valid_chars:
                return False
        return True

    def execute(self, server, client_socket, address):
        nick_lower = self.nickname.lower()

        with server.lock:
            # Check if nickname is already in use by another client
            if nick_lower in server.nicknames:
                if server.nicknames[nick_lower] != address:
                    server._send_numeric(client_socket, address, 433,
                                         f"{self.nickname} :Nickname is already in use")
                    return

            client = server.clients.get(address)
            if not client:
                return

            old_nickname = client['nickname']

            # Remove old nickname mapping
            if old_nickname:
                old_lower = old_nickname.lower()
                if old_lower in server.nicknames and server.nicknames[old_lower] == address:
                    del server.nicknames[old_lower]
                server._add_whowas(address)

            # Set new nickname
            server.nicknames[nick_lower] = address
            client['nickname'] = self.nickname

            # Notify other users in shared channels about nick change
            if old_nickname and client.get('registered'):
                old_prefix = (f"{old_nickname}!{client.get('username', '*')}"
                              f"@{client.get('hostname', address[0])}")
                nick_msg = f":{old_prefix} NICK {self.nickname}\r\n"
                server._send(client_socket, nick_msg)
                notified = {address}
                for chan_name in server._get_client_channels(address):
                    chan = server.channels.get(chan_name)
                    if chan:
                        for member_addr in chan['members']:
                            if member_addr not in notified:
                                notified.add(member_addr)
                                member = server.clients.get(member_addr)
                                if member:
                                    server._send(member['socket'], nick_msg)

        server._try_complete_registration(client_socket, address)

    def to_irc_string(self):
        if self.hopcount is not None:
            return f"NICK {self.nickname} {self.hopcount}"
        return f"NICK {self.nickname}"
