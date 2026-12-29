import sys

N, M = map(int, sys.stdin.readline().rstrip().split())

not_heard = set()
not_seen = set()

for i in range(N):
    name = sys.stdin.readline().rstrip()
    not_heard.add(name)

for i in range(M):
    name = sys.stdin.readline().rstrip()
    not_seen.add(name)

answer = list(not_heard & not_seen)
answer.sort()

print(len(answer))
for a in answer:
    print(a)
