from collections import Counter

A = int(input())
B = int(input())
C = int(input())

count = Counter(str(A*B*C))

for i in range(10):
    print(count.get(str(i), 0))