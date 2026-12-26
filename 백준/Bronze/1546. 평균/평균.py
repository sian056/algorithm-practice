import sys

N = int(sys.stdin.readline().rstrip())

scores = list(map(int, sys.stdin.readline().rstrip().split()))

M = max(scores)

new_scores = [x/M*100 for x in scores]

print(sum(new_scores)/N)
