"""
WALLOPS command implementation according to RFC 1459 Section 5.6
"""


class WALLOPSCommand:
    def __init__(self, text):
        self.text = text

    def validate(self):
        if not self.text:
            return False
        return True

    def execute(self, server, client_socket, address):
        prefix = server._get_prefix(address)
        wallops_msg = f":{prefix} WALLOPS :{self.text}\r\n"
        for addr, client in server.clients.items():
            if 'w' in client.get('modes', set()):
                server._send(client['socket'], wallops_msg)

    def to_irc_string(self):
        return f"WALLOPS :{self.text}"
