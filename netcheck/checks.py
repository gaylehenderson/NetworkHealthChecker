import socket
from dataclasses import dataclass, field, asdict
import platform
import time
import json
import argparse
import sys  

@dataclass
class DnsCheck: #DNS check result from running getaddrinfo
    hostname: str
    success: bool
    addresses: set = field(default_factory=set)
    error: str = ""

@dataclass
class PortCheck: #port check result
    hostname: str
    port: int
    latency_ms: float
    status: str = ""

def check_dns(hostname):
    try:
        results = socket.getaddrinfo(hostname, None) #save the result
    except socket.gaierror as e:
        return DnsCheck(hostname, False, error=str(e)) #return an error result
    addresses = set() #create empty set for addresses
    for result in results: #get all addresses
        socketaddr = result[4] #get address tuple
        addresses.add(socketaddr[0]) #add to set
    return DnsCheck(hostname, True, addresses)

def check_port(hostname, port, timeout):
    start = time.perf_counter() #start time to keep track of how long it takes
    try: 
        with socket.create_connection((hostname, port), timeout):
            latency_ms = (time.perf_counter() - start) * 1000
            return PortCheck(hostname, port, latency_ms, "open")
    except socket.timeout:
        return PortCheck(hostname, port, 0.0, "timeout")
    except ConnectionRefusedError:
        return PortCheck(hostname, port, 0.0, "closed")
    except OSError:
        return PortCheck(hostname, port, 0.0, "unreachable")

def is_valid_port(port):
    return isinstance(port, int) and 0 < port < 65536

def load_hosts(path): #read and check the hosts file
    try:
        with open(path) as f:
            hosts = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"Hosts file not found: {path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON (line {e.lineno}): {e.msg}")

    if not isinstance(hosts, list):
        raise ValueError("Hosts file must contain a list")
    for entry in hosts:
        if not isinstance(entry, dict) or "host" not in entry or not isinstance(entry.get("ports"), list):
            raise ValueError(f"Each entry needs a 'host' and a list of 'ports': {entry}")
        for port in entry["ports"]:
            if not is_valid_port(port):
                raise ValueError(f"Invalid port for {entry['host']}: {port}")
    return hosts

def print_table(results): #prints table of results
    print(f"{'HOST':<25}{'PORT':<8}{'STATUS':<14}{'LATENCY':>10}")
    for r in results:
        print(f"{r.hostname:<25}{r.port:<8}{r.status:<14}{r.latency_ms:>7.1f} ms")

def write_report(results, path): #save the results as json file
    with open(path, "w") as f:
        json.dump([asdict(r) for r in results], f, indent=4)

def main(argv=None):  #run checks
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosts-file", default="hosts.example.json")
    parser.add_argument("--output", default="report.json")
    parser.add_argument("--timeout", type=float, default=3)
    args = parser.parse_args(argv)

    try:
        hosts = load_hosts(args.hosts_file)
    except ValueError as e:
        sys.exit(f"Error: {e}")

    results = [] #store port check results
    for entry in load_hosts(args.hosts_file):
        dns = check_dns(entry["host"])
        for port in entry["ports"]:
            if dns.success:
             results.append(check_port(entry["host"], port, args.timeout))
            else:
                results.append(PortCheck(entry["host"],port,0.0,"dns_error"))

    print_table(results)
    write_report(results, args.output)

    if all(r.status == "open" for r in results):
        return 0
    else:
        return 1

if __name__ == "__main__":
    sys.exit(main())
