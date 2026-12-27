import sys
M = int(sys.stdin.readline().rstrip())

S = set()
for i in range(M):
    command = sys.stdin.readline().rstrip().split()
    op = command[0]

    if len(command) > 1:
        x = int(command[1])

    if op == 'add':
        S.add(x)
    elif op == 'remove':
        S.discard(x)
    elif op == 'check':
        print(1 if x in S else 0)
    elif op == 'toggle':
        if x in S:
            S.remove(x)
        else:
            S.add(x)
    elif op == 'all':
        S = set(range(1,21))
    elif op == 'empty':
        S = set()
