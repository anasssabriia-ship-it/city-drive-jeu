"""Low-frequency /proc sampler; observes only the audit's private process group."""
import json
import pathlib
import sys
import time

group = int(sys.argv[1])
target = pathlib.Path(sys.argv[2])
with target.open('w') as output:
    while pathlib.Path(f'/proc/{group}').exists():
        members = []
        for directory in pathlib.Path('/proc').iterdir():
            if not directory.name.isdigit():
                continue
            try:
                raw = (directory / 'stat').read_text()
                fields = raw[raw.rfind(')') + 2:].split()
                if int(fields[2]) != group:
                    continue
                members.append(dict(pid=int(directory.name), minorFaults=int(fields[7]),
                                    majorFaults=int(fields[9]), cpuTicks=int(fields[11])+int(fields[12]),
                                    rssBytes=int(fields[21])*4096,
                                    command=(directory/'cmdline').read_bytes().decode().replace('\0', ' ')))
            except (OSError, ValueError, IndexError):
                continue
        memory = {}
        for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
            key, value = line.split(':', 1)
            if key in ['MemAvailable', 'SwapFree', 'SwapTotal']:
                memory[key+'KiB'] = int(value.split()[0])
        pressure = pathlib.Path('/proc/pressure/memory').read_text()
        output.write(json.dumps(dict(time=time.time(), memory=memory, pressure=pressure, processes=members))+'\n')
        output.flush()
        time.sleep(1)
