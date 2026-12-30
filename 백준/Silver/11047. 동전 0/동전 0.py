import sys

N, K = map(int, sys.stdin.readline().rstrip().split())
money = []
for i in range(N):
    money.append(int(sys.stdin.readline().rstrip()))

count = 0

for m in money[::-1]:
    if K // m == 0:
        continue

    count += K // m

    K = K % m


print(count)