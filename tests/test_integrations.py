import socket
from netcheck import checks

def test_real_port_open_then_closed():
    server = socket.create_server(("127.0.0.1",0)) #making my computer a server, port 9 avoids clashing with something already running
    port = server.getsockname()[1] #tells which port it picked

    result = checks.check_port("127.0.0.1", port, timeout=5)
    assert result.status == "open"

    server.close()
    new_result = checks.check_port("127.0.0.1", port, timeout=5)
    assert new_result.status == "closed"

