N = int(input())

shirts_list = list(map(int, input().split()))

T, P = map(int, input().split())

shirt_sum = 0
for shirt in shirts_list:
    if shirt == 0:
        continue
    elif shirt % T == 0:
        shirt_sum += shirt//T
    else:
        shirt_sum += shirt//T + 1

pen_list = [N//P, N%P]

print(shirt_sum)
print(N//P, N%P)