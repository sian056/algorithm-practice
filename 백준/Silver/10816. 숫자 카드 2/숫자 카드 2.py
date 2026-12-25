import sys
from collections import Counter

N = int(sys.stdin.readline())

N_list = list(map(int, sys.stdin.readline().split()))
N_set = set(N_list)
c = Counter(N_list)

M = int(sys.stdin.readline())

M_list = list(map(int, sys.stdin.readline().split()))

for m in M_list:
    if m in N_set:
        print(c[m], end=' ')
    else:
        print('0', end=' ')