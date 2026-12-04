"""Small host observation; isolated /proc process IDs are not the full desktop."""
from pathlib import Path
import json,time,os,shutil
OUT=Path(__file__).resolve().parents[2]/'render-backups/freeze_study_20261109'
def sample():
    mem={k:int(v.split()[0])for k,v in(line.split(':',1)for line in Path('/proc/meminfo').read_text().splitlines())if v.strip().split()[0].isdigit()}
    vm={k:int(v)for k,v in(line.split()for line in Path('/proc/vmstat').read_text().splitlines())}
    return {'at_unix':time.time(),'availableKiB':mem['MemAvailable'],'swapUsedKiB':mem['SwapTotal']-mem['SwapFree'],'totalKiB':mem['MemTotal'],
      'pswpin':vm['pswpin'],'pswpout':vm['pswpout'],'majorFaults':vm['pgmajfault'],'memoryPressure':Path('/proc/pressure/memory').read_text()}
a=sample();time.sleep(2);b=sample();disk=shutil.disk_usage(OUT)
report={'scope':'Host counters at audit time, not synchronized to a game hitch. Namespace hides other desktop processes. Occupied swap alone does not prove active paging.',
 'before':a,'after':b,'delta_swapin_pages':b['pswpin']-a['pswpin'],'delta_swapout_pages':b['pswpout']-a['pswpout'],'delta_major_faults':b['majorFaults']-a['majorFaults'],
 'gpu_devices_visible':{p:Path(p).exists()for p in ['/dev/dri','/dev/nvidia0']},'disk':{'total':disk.total,'free':disk.free,'used':disk.used},
 'cpu':next((line.split(':',1)[1].strip()for line in Path('/proc/cpuinfo').read_text().splitlines()if line.startswith('model name')),None)}
(OUT/'system-snapshot.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
