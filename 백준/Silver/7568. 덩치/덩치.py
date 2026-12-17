import sys

N = int(input())

size = []
for i in range(N):
    x, y = map(int, sys.stdin.readline().split())
    size.append([x, y])

answer = []
for i in range(N):
    curr = 0
    for j in range(N):
        if i == j:
            continue
        if size[i][0] < size[j][0] and size[i][1] < size[j][1]:
            curr += 1

    print(curr+1, end=' ')