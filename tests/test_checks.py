import socket
from unittest.mock import MagicMock
import pytest
import json
from netcheck import checks


def test_dns_success(monkeypatch): #test dns success
    def fake_getaddrinfo(hostname, port):
        return [(0, 0, 0, '', ('127.0.0.1', 0))]
    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
        
    result = checks.check_dns("example.com")
    assert result.success
    assert "127.0.0.1" in result.addresses

def test_dns_failure(monkeypatch): #test dns failure
    def fake_getaddrinfo(host,port):
        raise socket.gaierror("name not found")
    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
        
    result = checks.check_dns("fake.invalid")
    assert not result.success
    assert "name not found" in result.error

def test_port_open(monkeypatch): #tests open port
    fake_time= MagicMock()
    fake_time.perf_counter.side_effect = [1.0, 1.05] #start, then 50ms later
    monkeypatch.setattr(checks, "time", fake_time)
    monkeypatch.setattr(socket, "create_connection", MagicMock())

    result = checks.check_port("example.com", 443, 3)
    assert result.status == "open"
    assert result.latency_ms == pytest.approx(50)

def test_port_closed(monkeypatch): #test closed port
    def fake_connect(address, timeout):
        raise ConnectionRefusedError("refused")
    monkeypatch.setattr(socket, "create_connection", fake_connect)

    result = checks.check_port("example.com", 443, 3)
    assert result.status == "closed"

def test_port_timeout(monkeypatch): #test timeout case
    def fake_connect(address, timeout):
        raise socket.timeout("timeout")
    monkeypatch.setattr(socket, "create_connection", fake_connect)

    result = checks.check_port("example.com", 443, 3)
    assert result.status == "timeout"

def test_empty_host_list(tmp_path): #tests empty host list
    hosts_file = tmp_path / "hosts.json"
    hosts_file.write_text("[]")

    assert checks.load_hosts(hosts_file) == []
    checks.print_table([])

def test_valid_port():
    assert not checks.is_valid_port(70000)
    assert not checks.is_valid_port(0)
    assert not checks.is_valid_port("abc")
    assert checks.is_valid_port(443)

def test_malformed_hosts_file(tmp_path):
    hosts_file = tmp_path / "hosts.json"
    hosts_file.write_text("not json")

    with pytest.raises(ValueError, match="not valid JSON"):
        checks.load_hosts(hosts_file)

def test_load_hosts_rejects_bad_port(tmp_path):
    hosts_file = tmp_path / "hosts.json"
    hosts_file.write_text('[{"host": "example.com", "ports": [70000]}]')

    with pytest.raises(ValueError, match="Invalid port"):
        checks.load_hosts(hosts_file)

def test_write_report(tmp_path):
    report_file = tmp_path / "report.json"
    results = [checks.PortCheck("example.com", 443, 12.5, "open")]
    checks.write_report(results, report_file)

    text = json.loads(report_file.read_text())
    assert text == [{"hostname": "example.com", "port": 443, "latency_ms": 12.5, "status": "open"}]

def test_exit_code_all_open(monkeypatch, tmp_path):
    hosts_file = tmp_path / "hosts.json"
    hosts_file.write_text('[{"host": "example.com", "ports": [443]}]')
    monkeypatch.setattr(checks, "check_dns", lambda host: checks.DnsCheck(host, True))
    monkeypatch.setattr(checks, "check_port", lambda host, port, timeout: checks.PortCheck(host, port, 10.0, "open"))

    code = checks.main(["--hosts-file", str(hosts_file), "--output", str(tmp_path / "report.json")])
    assert code == 0

def test_exit_code_failure(monkeypatch, tmp_path):
    hosts_file = tmp_path / "hosts.json"
    hosts_file.write_text('[{"host": "example.com", "ports": [443]}]')
    monkeypatch.setattr(checks, "check_dns", lambda host: checks.DnsCheck(host, False))
    monkeypatch.setattr(checks, "check_port", lambda host, port, timeout: checks.PortCheck(host, port, 10.0, "closed"))
    
    code = checks.main(["--hosts-file", str(hosts_file), "--output", str(tmp_path / "report.json")])
    assert code == 1

