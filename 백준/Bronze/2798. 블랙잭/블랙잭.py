from itertools import combinations

N, M = map(int, input().split())
numbers = list(map(int, input().split()))

max_sum=0
for l in list(combinations(numbers, 3)):
    curr_sum = sum(l)
    if curr_sum <= M and max_sum < curr_sum:
        max_sum = curr_sum

print(max_sum)