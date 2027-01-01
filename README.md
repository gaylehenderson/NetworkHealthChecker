# net-health-check

![tests](https://github.com/gaylehenderson/NetworkHealthChecker/actions/workflows/tests.yml/badge.svg)

A command-line tool that checks whether network services are reachable. It reads a list of hosts and ports from a JSON file, checks that each hostname resolves, then tries to connect to each port. It prints a table showing each port's status and connection latency, and saves the results to a JSON report.

## Installation

You need Python 3.11 or newer. The tool itself has no other dependencies.

```bash
git clone https://github.com/gaylehenderson/NetworkHealthChecker.git
cd NetworkHealthChecker
```

## Usage

List the hosts and ports you want to check in a JSON file:

```json
[
    {"host": "ecosia.org", "ports": [443, 80]},
    {"host": "github.com", "ports": [443, 22]}
]
```

Then run:

```bash
python netcheck/checks.py --hosts-file hosts.example.json
```

| Flag | Default | Purpose |
|---|---|---|
| `--hosts-file` | `hosts.example.json` | File listing the hosts and ports to check |
| `--output` | `report.json` | Where to save the report |
| `--timeout` | `3` | Connection timeout in seconds |

The exit code is 0 if every port is open and 1 if any check fails or the hosts file is invalid, so the tool can be used in scripts and CI.

**Only check hosts you own or have permission to test.**

## Sample output

```
HOST                     PORT    STATUS           LATENCY
ecosia.org               443     open            119.9 ms
ecosia.org               80      open             63.3 ms
localhost                1       closed            0.0 ms
github.com               443     open            126.6 ms
github.com               22      open             94.9 ms
```

| Status | Meaning |
|---|---|
| `open` | The connection succeeded |
| `closed` | The host refused the connection |
| `timeout` | No response in time, possibly because of a firewall or slow network |
| `unreachable` | The connection failed for another reason, such as no route to the host |
| `dns_error` | The hostname could not be resolved |

Latency includes DNS lookup time and is only measured for open ports. Failed checks show 0.0 ms.

## How it's tested

```bash
python -m pip install pytest pytest-cov
python -m pytest --cov=netcheck
```

- **Unit tests** fake the network, so they are fast and give the same result every time. They cover DNS results, port statuses, invalid input, the report and exit codes.
- **An integration test** starts a real server on localhost, checks that its port is open, then closes it and checks that the port is closed.
- **GitHub Actions** runs all the tests on Python 3.11 and 3.12 for every push and pull request.

See [AI_NOTES.md](AI_NOTES.md) for how I used and evaluated an AI coding agent on this project.

## What I'd add next

- A test that runs the program as a real command, to catch exit code bugs that calling `main()` directly misses
- Checking several hosts at the same time, so large lists finish faster
- Retries, so one brief network problem doesn't count as a failure
