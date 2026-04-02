"""
USERHOST command implementation according to RFC 1459 Section 5.7
"""


class USERHOSTCommand:
    def __init__(self, nicknames):
        self.nicknames = nicknames

    def validate(self):
        if not self.nicknames:
            return False
        return True

    def execute(self, server, client_socket, address):
        nicks = self.nicknames.split()[:5]  # Max 5 per RFC
        replies = []
        for nick in nicks:
            nick_lower = nick.lower()
            if nick_lower in server.nicknames:
                target_addr = server.nicknames[nick_lower]
                target = server.clients.get(target_addr)
                if target:
                    oper_flag = '*' if 'o' in target.get('modes', set()) else ''
                    away_flag = '-' if target.get('away_message') else '+'
                    host = target.get('hostname', '*')
                    replies.append(f"{target['nickname']}{oper_flag}={away_flag}{host}")
        server._send_numeric(client_socket, address, 302,
                             f":{' '.join(replies)}")

    def to_irc_string(self):
        return f"USERHOST {self.nicknames}"
