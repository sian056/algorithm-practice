def sum_(N):
    for i in range(N):
        if N == i + sum(list(map(int, str(i)))):
            return i

    return 0

N = int(input())

print(sum_(N))