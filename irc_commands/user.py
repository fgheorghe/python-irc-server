"""
IRC USER command implementation
RFC 1459 Section 4.1.3
"""


class USERCommand:
    def __init__(self, username, hostname, servername, realname):
        self.username = username
        self.hostname = hostname
        self.servername = servername
        self.realname = realname

    def validate(self):
        if not all([self.username, self.hostname, self.servername, self.realname]):
            return False
        return True

    def execute(self, server, client_socket, address):
        with server.lock:
            server.clients[address]['username'] = self.username
            # Per RFC 1459, the server determines the hostname from the
            # actual connection, not from the USER command parameters.
            server.clients[address]['servername'] = self.servername
            server.clients[address]['realname'] = self.realname
        server._try_complete_registration(client_socket, address)

    def to_irc_string(self):
        return f"USER {self.username} {self.hostname} {self.servername} :{self.realname}"
