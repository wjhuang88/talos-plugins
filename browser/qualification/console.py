"""One disposable Linux controlling terminal for a locally installed Talos test."""

from contextlib import contextmanager
import errno
import os
from pathlib import Path
import pty
import select
import signal
import tempfile
import termios
import time

from lifecycle import until
from session import require


class Console:
    def __init__(self, command, home):
        self.buffer = b""
        self.code = None
        self.pid, self.fd = pty.fork()
        if not self.pid:
            try:
                os.closerange(3, os.sysconf("SC_OPEN_MAX"))
                attributes = termios.tcgetattr(0)
                attributes[3] &= ~(termios.ECHO | termios.ECHONL)
                termios.tcsetattr(0, termios.TCSANOW, attributes)
                os.chdir(home)
                os.execve(command[0], command, dict(HOME=home, TMPDIR=home, LANG="C.UTF-8",
                                                   TERM="dumb", PATH="/absent", NO_COLOR="1"))
            finally:
                os._exit(125)

    def line(self, data):
        require(b"\n" not in data and len(data) < 4095, "unexpected test line")
        require(os.write(self.fd, data + b"\n") == len(data) + 1, "short terminal write")

    def read(self, deadline):
        remaining = deadline - time.monotonic()
        require(remaining > 0 and select.select([self.fd], [], [], remaining)[0], "terminal timeout")
        try:
            data = os.read(self.fd, 65536)
        except OSError as error:
            if error.errno != errno.EIO:
                raise
            return False
        self.buffer += data.replace(b"\r", b"")
        require(len(self.buffer) <= 65536, "excess terminal output")
        return bool(data)

    def expect(self, marker, seconds=6):
        deadline = time.monotonic() + seconds
        while marker not in self.buffer:
            require(self.read(deadline), "premature terminal exit")
        prefix, self.buffer = self.buffer.split(marker, 1)
        return prefix

    def exited(self):
        if self.code is None:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                self.code = os.waitstatus_to_exitcode(status)
        return self.code is not None

    def finish(self, code):
        deadline = time.monotonic() + 8
        while self.read(deadline):
            pass
        until(self.exited)
        require(self.code == code, "unexpected CLI exit")
        return self.buffer

    def close(self):
        os.close(self.fd)
        # A failed assertion may leave the CLI waiting at an approval prompt.
        # Closing this PTY hangs up only its foreground group. Give it time
        # to reap its own helper before forcing exit of our unreaped child.
        if not self.exited():
            try:
                until(self.exited)
            except ValueError:
                os.kill(self.pid, signal.SIGKILL)
                os.waitpid(self.pid, 0)
                raise


@contextmanager
def terminal(command):
    with tempfile.TemporaryDirectory() as home:
        console = Console(command, home)
        try:
            yield console
            require(console.code is not None, "missing CLI exit observation")
            require(not list(Path(home).iterdir()), "unexpected persistent CLI files")
        finally:
            console.close()
