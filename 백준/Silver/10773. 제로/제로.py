import sys

K = int(sys.stdin.readline())
num_list = []
for i in range(K):
    in_num = int(sys.stdin.readline())
    if num_list and in_num == 0:
        num_list.pop()
        continue
    num_list.append(in_num)

print(sum(num_list))