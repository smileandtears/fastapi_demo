import os
import ctypes
import dmPython

# 获取 dmssl 目录
dmssl_dir = os.path.join(os.path.dirname(dmPython.__file__), 'dmssl')
print('dmssl 目录:', dmssl_dir)
print('dmssl 是否存在:', os.path.isdir(dmssl_dir))

# 方案：SetDllDirectoryW 直接设置 DLL 搜索目录
ctypes.windll.kernel32.SetDllDirectoryW(dmssl_dir)
print('SetDllDirectoryW 已设置')

conn = dmPython.connect(user='SYSDBA', password='Qian002128', server='192.168.239.129', port=5236)
print('连接成功')
cursor = conn.cursor()
cursor.execute('select 1')
print(cursor.fetchall())
cursor.close()
conn.close()
