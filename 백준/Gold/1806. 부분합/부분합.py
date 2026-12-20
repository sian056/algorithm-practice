import sys

N, S = map(int, sys.stdin.readline().split())

num_list = list(map(int, sys.stdin.readline().split()))

curr_sum = 0
slow = 0

min_len = N + 1 # 최소 길이가 N일 경우와 구별짓기 위해 N+1로 시작.

for fast in range(len(num_list)):
    curr_sum += num_list[fast]

    while curr_sum >= S :
        min_len = min(min_len, fast - slow + 1)
        curr_sum -= num_list[slow]
        slow += 1


print(0 if min_len == N + 1 else min_len)