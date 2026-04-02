"""
ERROR command implementation according to RFC 1459 Section 4.6.4
"""


class ERRORCommand:
    def __init__(self, error_message=None):
        self.error_message = error_message

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        print(f"ERROR from {address}: {self.error_message}")

    def to_irc_string(self):
        if self.error_message:
            return f"ERROR :{self.error_message}"
        return "ERROR"
