T = int(input())

for i in range(T):
    H, W, N = map(int, input().split())

    r = N % H
    if r != 0:
        q = N // H + 1
    else:
        r = H
        q = N // H

    if q < 10:
        XX = "0"+str(q)
    else:
        XX = str(q)
        
    YY = str(r)

    print(YY+XX)