import sys

N, M = map(int, input().split())

num_list = list(map(int, sys.stdin.readline().split()))

slow = 0
curr_sum = 0
answer = 0

for fast in range(len(num_list)):
    curr_sum += num_list[fast]

    while curr_sum > M:
        curr_sum -= num_list[slow]
        slow += 1

    if curr_sum == M:
        answer += 1

print(answer)
