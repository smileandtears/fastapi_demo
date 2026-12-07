dict1={'A':3, 'B':4}
dict2=dict1
dict1['A']=9
result=dict1['A']+dict2['A']
print(result)