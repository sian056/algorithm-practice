import sys

N = int(input())

cords = []

for i in range(N):
    x, y = map(int, sys.stdin.readline().split())
    cords.append((x, y))

cords.sort(key= lambda x: (x[0], x[1]))

for cord in cords:
    print(cord[0], cord[1])