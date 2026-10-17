"""slskd supervision: port picking and reading failures out of its log."""
import socket

from tarab_core import daemon
from tarab_core.config import Settings

LOG_PORT = """[17:51:17 INF] Configuring application...
[17:51:18 INF] Application started
[17:51:18 ERR] Hosting failed to start
Soulseek.ListenException: Failed to start listening on 0.0.0.0:50300; the IP and/or port may be in use
[17:51:18 FTL] Application terminated unexpectedly
"""
LOG_PASS = """[17:51:17 INF] Configuring application...
[17:51:19 WRN] Login failed: The server rejected login attempt: INVALIDPASS
"""
LOG_OK_AFTER_FAIL = LOG_PASS + "[17:51:40 INF] Logged in as jfodi\n"
LOG_OLD_RUN = LOG_PORT + "[17:52:00 INF] Configuring application...\n[17:52:02 INF] Logged in as jfodi\n"


def test_last_error_reads_this_run_only():
    assert daemon.last_error(LOG_PORT) == "a port is in use · try again"
    assert daemon.last_error(LOG_PASS) == "username taken or wrong password · try another"
    assert daemon.last_error(LOG_OK_AFTER_FAIL) == ""
    assert daemon.last_error(LOG_OLD_RUN) == ""
    assert daemon.last_error("") == ""


def test_pick_ports_moves_off_busy_ports(tmp_path, monkeypatch):
    s = Settings(slskd_url="http://127.0.0.1:5130", listen_port=50300)
    with socket.socket() as web, socket.socket() as peer:
        web.bind(("127.0.0.1", 0))
        peer.bind(("0.0.0.0", 0))
        web.listen(); peer.listen()
        s.slskd_url = f"http://127.0.0.1:{web.getsockname()[1]}"
        s.listen_port = peer.getsockname()[1]
        assert daemon.pick_ports(s) is True
        assert s.slskd_url != f"http://127.0.0.1:{web.getsockname()[1]}"
        assert s.listen_port != peer.getsockname()[1]
    assert daemon.pick_ports(s) is False   # now free: nothing changes
