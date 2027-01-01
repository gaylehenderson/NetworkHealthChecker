# AI Notes

This file describes how I used Claude Code on this project: what went wrong, how it was caught, and what I changed. I was largely new to sockets, argparse, JSON and pytest, so I used the agent to explain concepts, review my code and help with debugging.

## Bugs and how they were caught

### 1. Passing tests but needed to fix exit code
The program always exited with 0 (success), even when a port was closed. `main()` returned the right number, but the last line of `checks.py` never passed it to `sys.exit()`. My tests missed this because they call `main()` directly and never run that last line. The agent had also missed it earlier, when it said the program worked after seeing only the table output. It found the bug later by running the real program against a closed port and checking the exit code. I changed the last line to `sys.exit(main())` and confirmed the fix with `echo $LASTEXITCODE`. 

### 2. Latency that looked valid but was not
My `check_port` function reported a latency of about 0.0003 ms. When I shared the output, the agent pointed out that the number was too small to be real. I was calculating the latency before the connection was made, so I moved the calculation inside the `with` block, after the connection succeeds. The test now uses a fake clock and expects 50 ms, because only checking for "more than 0" would have missed this bug.

### 3. Overwritten timeout
In my first version of `check_port`, I stored the start time in `timeout`, which replaced the value passed into the function. The agent caught this when reviewing my code, and I switched to a separate `start` variable.

### 4. Tests that did not test what they claimed
My closed and timeout tests defined fake errors but never used them. They installed a `MagicMock()` instead, which acts like a successful connection. Later, my exit code failure test also faked a DNS failure, so its "closed" port was never checked. The agent found both problems when reviewing my tests. I changed the tests to use the correct fakes and check for the exact status.

### 5. Invalid ports were accepted
My `is_valid_port` function passed its own test, but `load_hosts` still accepted port 70000. I found this when my `test_load_hosts_rejects_bad_port` test failed. I updated `load_hosts` to check every port and give a clear error.

## Other ways I used the agent
The JSON and report section was the hardest part for me. The agent explained what the JSON files were for and provided code to load the hosts, print the table and save the report. It also helped me replace the hardcoded hostname with command-line flags, provided the error handling in `load_hosts`, and suggested moving the main code into `main()` so that I could test the exit codes. For the unit tests, it gave me examples, and I used the same patterns to write others.
