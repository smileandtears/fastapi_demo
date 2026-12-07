import dmPython
import inspect
print('dmPython 文件:', dmPython.__file__)
try:
    print('connect 签名:', inspect.signature(dmPython.connect))
except Exception as e:
    print('无法获取签名:', e)
print('connect docstring:')
print(dmPython.connect.__doc__)
