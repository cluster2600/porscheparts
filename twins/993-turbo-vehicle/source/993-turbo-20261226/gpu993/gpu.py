"""Stdlib CUDA driver runner, receives the PTX and packed grid as appended literals."""
import hashlib, json, sys, time
import ctypes as c

driver = c.CDLL("libcuda.so.1")
ptr = c.c_void_p
ref = c.byref


def call(name, *args):
    status = getattr(driver, name)(*args)
    if status:
        raise RuntimeError(name, status)


call("cuInit", 0)
device, name = c.c_int(), c.create_string_buffer(128)
call("cuDeviceGet", ref(device), 0)
call("cuDeviceGetName", name, len(name), device)
if name.value != b"NVIDIA GeForce RTX 4080":
    raise RuntimeError("Unexpected GPU")

context, module, kernel, out = ptr(), ptr(), ptr(), ptr()
call("cuDevicePrimaryCtxRetain", ref(context), device)
call("cuCtxSetCurrent", context)

def compute(ptx, grid):
    assert len(grid)==6561*34*8
    call("cuModuleLoadData", ref(module), ptx)
    call("cuModuleGetFunction", ref(kernel), module, b"simulate")
    count, sub, base = c.c_uint(6561), c.c_int(), c.c_uint(3280)
    rows=count.value*7
    data, trace = ptr(), ptr()
    buffers=[(data,len(grid)),(out,rows*3*8),(trace,7*1024*10*8)]
    for mem,n in buffers:
        call("cuMemAlloc_v2",ref(mem),c.c_size_t(n))
    call("cuMemcpyHtoD_v2",data,grid,c.c_size_t(len(grid)))
    call("cuMemsetD8_v2",trace,0,c.c_size_t(buffers[2][1]))
    args = (ptr*6)(*(c.addressof(v) for v in (data,out,trace,count,sub,base)))
    start, end = ptr(), ptr()
    for event in (start,end):
        call("cuEventCreate",ref(event),0)
    raw=bytearray()
    timings=[]
    for resolution in (2,8,32):
        sub.value=resolution
        call("cuMemsetD8_v2",out,255,c.c_size_t(buffers[1][1]))
        call("cuEventRecord",start,None)
        call("cuLaunchKernel",kernel,(rows+127)//128,1,1,128,1,1,0,None,args,None)
        call("cuEventRecord",end,None)
        call("cuEventSynchronize",end)
        ms=c.c_float()
        call("cuEventElapsedTime",ref(ms),start,end)
        timings.append(ms.value)
        for mem,n in buffers[1:3 if resolution==32 else 2]:
            dest=c.create_string_buffer(n)
            call("cuMemcpyDtoH_v2",dest,mem,c.c_size_t(n))
            raw.extend(dest.raw)
    for event in (start,end):
        call("cuEventDestroy_v2",event)
    for mem,n in buffers:
        call("cuMemFree_v2",mem)
    call("cuModuleUnload",module)
    call("cuDevicePrimaryCtxRelease_v2",device)
    sha=lambda x:hashlib.sha256(x).hexdigest()
    header=dict(device=name.value.decode(),cuda_event_ms=timings,threads_per_block=128,
                blocks=(rows+127)//128,experiments=rows,levels=[2,8,32],
                ptx=sha(ptx),inputs=sha(grid),results=sha(raw),bytes=len(raw))
    sys.stdout.buffer.write(json.dumps(header).encode()+b"\n"+raw)
