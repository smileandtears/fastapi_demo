import os
import dmPython

# 解决 [CODE:-70089] 加密模块加载失败：
# dmPython 通过 LoadLibrary 加载自带的 OpenSSL 加密模块(libeay32.dll 等)，
# 必须把 dmssl 目录加入 PATH 环境变量，LoadLibrary 才能找到这些 DLL
_dmssl_dir = os.path.join(os.path.dirname(dmPython.__file__), 'dmssl')
if _dmssl_dir not in os.environ.get('PATH', ''):
    os.environ['PATH'] = _dmssl_dir + os.pathsep + os.environ['PATH']

conn=dmPython.connect(user='SYSDBA', password='Qian002128',server='192.168.239.129',port=5236)
cursor=conn.cursor()
cursor.execute('create table if not exists t_test (id int, name varchar(20))')
cursor.execute('insert into t_test values(?,?)', 6, 'AAC')
cursor.execute('insert into t_test values(?,?)', 7, 'BBD')
cursor.execute('select * from t_test')
values = cursor.fetchall()
for i in values:
    print(i)
cursor.close()
conn.close()