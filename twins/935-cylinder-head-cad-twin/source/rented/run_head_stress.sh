#!/usr/bin/env bash
# The head stress screen (head_stress.py) on a rented machine, inside the pinned DOLFINx image
# (the instance image itself). Layout: /root/src/{head_stress.py, assembly_thermal.py,
# assembly_heat_paths.py, sim_thermal.py}, /root/params/*.json, /root/lv/level-LEVEL.npz
# Usage: run_head_stress.sh witness NPROC      -> /root/out/witness-nNPROC.json
#        run_head_stress.sh solve LEVEL NPROC  -> /root/out/unit-LEVEL.npz, solve-LEVEL.json; exit code in LEVEL.exit
#        run_head_stress.sh memlog             -> /root/out/memlog.txt, every minute
set -uo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export HOME=/root/out/cache XDG_CACHE_HOME=/root/out/cache
mkdir -p /root/out/cache /root/out/receipts
cd /root/out
{
  echo "date $(date -u +%FT%TZ)"
  echo "script_sha256 $(sha256sum /root/src/head_stress.py | cut -d' ' -f1)"
  echo "nproc $(nproc)"; grep -m1 'model name' /proc/cpuinfo
  echo "cgroup_cpu $(cat /sys/fs/cgroup/cpu.max 2>/dev/null)"
  echo "cgroup_mem $(cat /sys/fs/cgroup/memory.max 2>/dev/null)"
  python3 -c "import dolfinx; print('dolfinx', dolfinx.__version__)"
} > "/root/out/receipts/env-$1-${2:-}-$(date +%s).txt" 2>&1
case "$1" in
  witness)
    mpirun -n "$2" python3 /root/src/head_stress.py witness "/root/out/witness-n$2.json" 1.0 mumps > "/root/out/witness-n$2.log" 2>&1
    echo $? > "/root/out/witness-n$2.exit" ;;
  solve)
    sha256sum /root/src/head_stress.py > "/root/out/$2.script.sha256"
    mpirun -n "$3" python3 /root/src/head_stress.py solve "/root/lv/level-$2.npz" /root/params "/root/out/unit-$2.npz" \
      "/root/out/solve-$2.json" mumps > "/root/out/$2.log" 2>&1
    echo $? > "/root/out/$2.exit" ;;
  memlog)
    while true; do
      cur=$(cat /sys/fs/cgroup/memory.current 2>/dev/null || cat /sys/fs/cgroup/memory/memory.usage_in_bytes 2>/dev/null)
      peak=$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || cat /sys/fs/cgroup/memory/memory.max_usage_in_bytes 2>/dev/null)
      echo "$(date -u +%FT%TZ) current=$cur peak=$peak" >> /root/out/memlog.txt
      sleep 60
    done ;;
esac
