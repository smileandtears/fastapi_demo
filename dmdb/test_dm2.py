import dmPython

# 测试 loginEncrypt=False 方案
conn = dmPython.connect(user='SYSDBA', password='Qian002128', server='192.168.239.129', port=5236, loginEncrypt=False)
print('loginEncrypt=False 连接成功')
cursor = conn.cursor()
cursor.execute('select 1')
print(cursor.fetchall())
cursor.close()
conn.close()
