"""P18 / doc03 #20: numpy 版本、整数溢出与 errstate 的真实作用域。"""
import json, warnings, numpy as np
res = {"numpy_version": np.__version__}

def try_case(tag, fn):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            v = fn()
            res[tag] = {"value": str(v), "warnings": [str(x.message) for x in w]}
        except Exception as e:
            res[tag] = {"error": type(e).__name__ + ": " + str(e), "warnings": [str(x.message) for x in w]}

try_case("uint32_array_mul_plain", lambda: (np.array([2 ** 31], dtype=np.uint32) * np.uint32(2)))
def wrapped():
    with np.errstate(over="ignore"):
        return np.array([2 ** 31], dtype=np.uint32) * np.uint32(2)
try_case("uint32_array_mul_errstate_ignore", wrapped)
def wrapped_raise():
    with np.errstate(over="raise"):
        return np.array([2 ** 31], dtype=np.uint32) * np.uint32(2)
try_case("uint32_array_mul_errstate_raise", wrapped_raise)
res["uint32_python_int_mul"] = None
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    try:
        v = np.uint32(2 ** 31) * 2
        res["uint32_scalar_mul_plain"] = {"value": str(v), "dtype": str(v.dtype),
                                          "warnings": [str(x.message) for x in w]}
    except Exception as e:
        res["uint32_scalar_mul_plain"] = {"error": type(e).__name__ + ": " + str(e)}
res["int32_overflow"] = str(np.array([2 ** 30], dtype=np.int32) * np.int32(2))
res["int64_overflow"] = str(np.array([2 ** 62], dtype=np.int64) * np.int64(4))
# 显式 uint32 后是否真的稳定（同一算式，用 uint32 全程）
a = np.array([123456789], dtype=np.uint32)
res["uint32_hash_like"] = str((a * np.uint32(1103515245) + np.uint32(12345)) & np.uint32(0x7FFFFFFF))
# errstate 对浮点有效，对整数无效的对照
def float_raise():
    with np.errstate(over="raise"):
        return np.float32(3e38) * np.float32(10.0)
try_case("float32_mul_errstate_raise", float_raise)
print("PROBE_JSON " + json.dumps({"id": "P18", "result": res}, ensure_ascii=False))
