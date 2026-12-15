N = int(input())

for i in range(N):
    test = input()
    right_sum = 0
    i=0
    for s in test:
        if s != 'X':
            i += 1
            right_sum += i  
        else:
            i = 0
            continue
    print(right_sum)