import sys

N = int(input())

list_ = []
for i in range(N):
    age, name = sys.stdin.readline().split()
    list_.append((int(age), name))


list_.sort(key=lambda x: x[0])

for l in list_:
    print(l[0], l[1])