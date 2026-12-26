"""One disposable Linux controlling terminal for a locally installed Talos test."""

from contextlib import contextmanager, nullcontext
import errno
import os
from pathlib import Path
import pty
import select
import signal
import tempfile
import termios
import time

from lifecycle import process, until
from session import require


class Console:
    def __init__(self, command, home, image):
        self.buffer = b""
        self.code = None
        self.pid, self.fd = pty.fork()
        if not self.pid:
            try:
                # Keep the pinned ELF open until fexecve. CLOEXEC closes it at exec.
                os.closerange(3, image)
                os.closerange(image + 1, os.sysconf("SC_OPEN_MAX"))
                attributes = termios.tcgetattr(0)
                attributes[1] &= ~termios.ONLCR
                attributes[3] &= ~(termios.ECHO | termios.ECHONL)
                termios.tcsetattr(0, termios.TCSANOW, attributes)
                os.chdir(home)
                os.execve(image, command, dict(HOME=home, TMPDIR=home, LANG="C.UTF-8",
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
        require(all(c == 10 or 32 <= c < 127 for c in data), "terminal control or non-ASCII byte")
        self.buffer += data
        require(len(self.buffer) <= 65536, "excess terminal output")
        return bool(data)

    def expect(self, marker, seconds=6):
        deadline = time.monotonic() + seconds
        while marker not in self.buffer:
            require(self.read(deadline), "premature terminal exit")
        prefix, self.buffer = self.buffer.split(marker, 1)
        require(not self.buffer, "unexpected data after prompt")
        return prefix

    def exited(self):
        flags = os.WNOHANG | os.WNOWAIT | os.WEXITED
        if self.code is None and os.waitid(os.P_PID, self.pid, flags):
            # /proc/PID/stat fields 11 and 13 account for page faults in
            # waited-for children, including a short-lived launched image.
            try:
                fields = (process(self.pid) / "stat").read_bytes().rsplit(b")", 1)[1].split()
                self.child_faults = int(fields[8]) + int(fields[10])
            finally:
                self.code = os.waitstatus_to_exitcode(os.waitpid(self.pid, 0)[1])
        return self.code is not None

    def finish(self, code, *, launched=None):
        deadline = time.monotonic() + 8
        while self.read(deadline):
            pass
        until(self.exited)
        require(self.code == code, "unexpected CLI exit")
        if launched is not None:
            require(bool(self.child_faults) == launched, "unexpected reaped child activity")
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
def terminal(command, image, home=None):
    with (tempfile.TemporaryDirectory() if home is None else nullcontext(home)) as home:
        require(image >= 3 and not os.get_inheritable(image), "expected private executable")
        console = Console(command, home, image)
        try:
            yield console
            require(console.code is not None, "missing CLI exit observation")
            require(not list(Path(home).iterdir()), "unexpected persistent CLI files")
        finally:
            console.close()
