N = int(input())

def factorial(N):
    if N <= 1:
        return 1
    
    return factorial(N-1)*N

cnt=0

for s in list(str(factorial(N)))[::-1]:
    if s != '0':
        break
    else:
        cnt+=1
print(cnt)