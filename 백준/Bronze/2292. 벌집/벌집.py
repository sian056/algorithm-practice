N = int(input())

# 방이 증가 하는 개수 
# 6, 12, 18, 24 ...

layer = 1
max_num = 1

while N > max_num:
        max_num += 6*layer
        layer += 1


print(layer)