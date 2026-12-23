import sys

N = int(sys.stdin.readline())

for i in range(N):
    test = sys.stdin.readline().rstrip('\n')
    stack = []
    answer = True
    for s in test:
        if s == '(':
            stack.append(s)
        elif len(stack) != 0 and s == ')':
            stack.pop()
        else:
            answer = False
            break
    
    if len(stack) != 0:
        answer = False

    print('YES' if answer else 'NO')