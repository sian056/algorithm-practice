N, M = map(int, input().split())
numbers = list(map(int, input().split()))
max_sum=0

for i in range(N-2):
    for j in range(i+1,N-1):
        for k in range(j+1,N):
                curr_sum = numbers[i]+numbers[j]+numbers[k]
                if curr_sum <= M and max_sum < curr_sum:
                        max_sum = curr_sum

print(max_sum)