"""One CUDA thread. Check the value copied back to host memory."""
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
print("CUDA device", name.value.decode(), flush=True)
if name.value != b"NVIDIA GeForce RTX 4080":
    raise RuntimeError("Unexpected GPU")

context, module, kernel, out = ptr(), ptr(), ptr(), ptr()
call("cuDevicePrimaryCtxRetain", ref(context), device)
call("cuCtxSetCurrent", context)
ptx = b""".version 7.0
.target sm_80
.address_size 64
.visible .entry probe(.param .u64 dst, .param .u32 a, .param .u32 b)
{
  .reg .b64 %p;
  .reg .b32 %r<3>;
  ld.param.u64 %p, [dst];
  ld.param.u32 %r0, [a];
  ld.param.u32 %r1, [b];
  add.u32 %r2, %r0, %r1;
  st.global.u32 [%p], %r2;
  ret;
}
"""
call("cuModuleLoadData", ref(module), ptx)
call("cuModuleGetFunction", ref(kernel), module, b"probe")
a, b, value = c.c_uint(19), c.c_uint(23), c.c_uint()
size = c.c_size_t(c.sizeof(value))
call("cuMemAlloc_v2", ref(out), size)
args = (ptr * 3)(c.addressof(out), c.addressof(a), c.addressof(b))
call("cuLaunchKernel", kernel, 1, 1, 1, 1, 1, 1, 0, None, args, None)
call("cuCtxSynchronize")
call("cuMemcpyDtoH_v2", ref(value), out, size)
call("cuMemFree_v2", out)
call("cuModuleUnload", module)
call("cuDevicePrimaryCtxRelease_v2", device)
if value.value != 42:
    raise RuntimeError("Incorrect GPU result", value.value)
print("PASS CUDA 19 + 23 = 42")
