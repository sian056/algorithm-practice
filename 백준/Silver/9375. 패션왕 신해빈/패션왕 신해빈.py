import sys

T = int(sys.stdin.readline().rstrip())

for i in range(T):
    n = int(sys.stdin.readline().rstrip())
    clothes = {}
    for j in range(n):
        name, cloth_type = sys.stdin.readline().rstrip().split()

        clothes[cloth_type] = clothes.get(cloth_type, 0) + 1
    answer = 1
    for c in clothes.values():
        answer *= (c+1)

    answer -= 1
    print(answer)